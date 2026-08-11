"""
bitacora_app.core.state_machine
──────────────────────────────────
Árbol de decisión de los 4 niveles. La consulta a Sheets (arrancar/
verificar_nivel_activo) puede correr en un hilo secundario sin
problema, pero el DIBUJO de cualquier pantalla (callbacks) SIEMPRE
debe regresar al hilo principal vía root.after(0, ...) — Tkinter no
es seguro para usarse desde hilos secundarios, y dibujar fuera del
hilo principal puede fallar en silencio (esto causaba que el
reglamento nunca se mostrara, aunque la descarga sí funcionara).
"""

from __future__ import annotations

import threading
import time

from bitacora_app.core import constants as K


class KioskoStateMachine:
    def __init__(self, config_manager, logger, root, callbacks: dict):
        self._config = config_manager
        self._log = logger
        self._root = root
        self._callbacks = callbacks

        self.nivel_actual: int | None = None
        self._poll_activo = threading.Event()

    # ── API pública ─────────────────────────────────

    def iniciar(self) -> None:
        """
        Se llama UNA vez, típicamente desde un hilo secundario
        (para no bloquear la UI mientras se consulta Sheets).
        La consulta de red ocurre aquí, en este hilo. El dibujo
        de la pantalla resultante se agenda de vuelta al hilo
        principal.
        """
        cfg = self._config.arrancar()
        self._root.after(0, lambda: self._aplicar_nivel(cfg.nivel))

    def detener(self) -> None:
        self._poll_activo.clear()

    # ── Transición de nivel (SIEMPRE en hilo principal) ──

    def _aplicar_nivel(self, nivel: int) -> None:
        self.nivel_actual = nivel
        self._poll_activo.clear()  # cancela polling previo si lo había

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
                time.sleep(K.POLL_NIVEL4_SEGUNDOS)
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