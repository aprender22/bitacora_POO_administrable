"""
bitacora_app.core.state_machine
──────────────────────────────────
Árbol de decisión de los 4 niveles.

Mientras el laboratorio esté en Nivel 4 (examen), se revisa cada
K.POLL_NIVEL4_SEGUNDOS si ya lo liberaron. El cache local YA se
actualiza dentro de config_manager.verificar_nivel_activo() antes
de devolver el nuevo nivel — así que aunque el reinicio falle o no
haya internet en el siguiente arranque, la PC ya sabe el nivel
correcto desde su propio cache.

Al detectar el cambio, se intenta REINICIAR la PC (estado 100%
limpio, sin hooks/registro residuales). Si el reinicio no se puede
programar (permisos, política de grupo), se cae al comportamiento
anterior: aplicar el nuevo nivel en vivo, sin reiniciar.
"""

from __future__ import annotations

import threading
import time
import random

from bitacora_app.core import constants as K


class KioskoStateMachine:
    def __init__(self, config_manager, logger, root, callbacks: dict,
                 power_manager=None, on_aviso_reinicio=None):
        """
        power_manager: instancia de PowerManager (opcional). Si no se
        provee, el polling de Nivel 4 siempre usa la transición en
        vivo (comportamiento anterior).

        on_aviso_reinicio: callback sin argumentos, se llama justo
        antes de programar el reinicio, para mostrar un mensaje en
        pantalla ("Laboratorio liberado, reiniciando..."). Opcional.
        """
        self._config = config_manager
        self._log = logger
        self._root = root
        self._callbacks = callbacks
        self._power = power_manager
        self._on_aviso_reinicio = on_aviso_reinicio

        self.nivel_actual: int | None = None
        self._poll_activo = threading.Event()

    # ── API pública ─────────────────────────────────

    def iniciar(self) -> None:
        cfg = self._config.arrancar()
        self._root.after(0, lambda: self._aplicar_nivel(cfg.nivel))

    def detener(self) -> None:
        self._poll_activo.clear()

    # ── Transición de nivel (SIEMPRE en hilo principal) ──

    def _aplicar_nivel(self, nivel: int) -> None:
        self.nivel_actual = nivel
        self._poll_activo.clear()

        callback = self._callbacks.get(nivel)
        if callback is None:
            self._log.error(f"Nivel desconocido '{nivel}' -> NIVEL_LOGIN")
            callback = self._callbacks[K.NIVEL_LOGIN]
        callback()

        if nivel == K.NIVEL_BLOQUEO_ABSOLUTO:
            self._iniciar_poll_examen()

    # ── Polling exclusivo de Nivel 4 ──────────────────

    def _iniciar_poll_examen(self) -> None:
        self._poll_activo.set()

        def _loop():
            while self._poll_activo.is_set():
                espera = random.uniform(
                    K.POLL_NIVEL4_MIN_SEGUNDOS, K.POLL_NIVEL4_MAX_SEGUNDOS
                )
                time.sleep(espera)
                if not self._poll_activo.is_set():
                    break
                nuevo_nivel = self._config.verificar_nivel_activo()
                if nuevo_nivel is None:
                    continue
                if nuevo_nivel != K.NIVEL_BLOQUEO_ABSOLUTO:
                    self._log.evento(
                        f"Examen liberado: {K.NIVEL_BLOQUEO_ABSOLUTO} "
                        f"-> {nuevo_nivel}"
                    )
                    self._root.after(0, lambda n=nuevo_nivel: self._aplicar_nivel(n))
                    break

        threading.Thread(target=_loop, daemon=True).start()

    def _salir_de_examen(self, nuevo_nivel: int) -> None:
        """
        Se llama en el hilo principal al detectar que el examen
        terminó. Intenta reiniciar la PC (estado limpio); si no se
        puede, aplica el nuevo nivel en vivo como respaldo.
        """
        if self._power is None:
            self._aplicar_nivel(nuevo_nivel)
            return

        if self._on_aviso_reinicio:
            try:
                self._on_aviso_reinicio()
            except Exception as exc:
                self._log.error(f"Aviso de reinicio: {type(exc).__name__}")

        exito = self._power.reiniciar(
            segundos=K.SEGUNDOS_ANTES_REINICIO_EXAMEN,
            motivo="Bitácora: laboratorio liberado, reiniciando...",
        )
        if not exito:
            self._log.error(
                "Reinicio falló (posible restricción de permisos) "
                "-> aplicando nivel en vivo como respaldo"
            )
            self._aplicar_nivel(nuevo_nivel)
        # Si sí se programó el reinicio, Windows se encarga de
        # cerrar la app en los próximos K.SEGUNDOS_ANTES_REINICIO_EXAMEN
        # segundos; no hace falta hacer nada más aquí.