"""
bitacora_app.services.bitacora_repository
─────────────────────────────────────────
Registro de entrada/salida por matrícula/núm. empleado en el CSV
de bitácora por PC, más el manejo de sesion_activa.tmp (cifrado)
para poder cerrar la salida automáticamente si la PC se apaga con
una sesión abierta. Idéntico comportamiento a v5.1.
"""

import csv
import os
from datetime import datetime

from bitacora_app.core import constants as K


class BitacoraRepository:
    def __init__(self, crypto_manager, write_queue, logger, hostname: str):
        self._crypto = crypto_manager
        self._queue = write_queue
        self._log = logger
        self._hostname = hostname
        self._ruta_csv = K.bitacora_csv_path(hostname)
        self.sesion_activa_id: str | None = None

    # ── API pública ─────────────────────────────────

    def cerrar_sesion_previa_si_existe(self) -> None:
        """
        Se llama UNA vez al arrancar la app. Si la PC se apagó de
        golpe (corte de luz, falla) con una sesión abierta, aquí se
        cierra esa salida pendiente antes de mostrar cualquier pantalla.
        """
        if not os.path.exists(K.SESION_TMP):
            return
        try:
            with open(K.SESION_TMP, "rb") as f:
                blob = f.read()
            try:
                id_valor = self._crypto.descifrar_bytes(blob).decode("utf-8").strip()
            except Exception:
                self._log.error("sesion_activa.tmp corrupto")
                os.remove(K.SESION_TMP)
                return
            if id_valor:
                self._escribir_salida_disco(id_valor)
            os.remove(K.SESION_TMP)
        except Exception as exc:
            self._log.error(f"Cerrar sesión anterior: {type(exc).__name__}")

    def registrar_entrada(self, id_valor: str) -> None:
        self.sesion_activa_id = id_valor
        self._queue.encolar(self._escribir_entrada_disco, id_valor)
        self._queue.encolar(self._guardar_sesion_tmp, id_valor)

    def registrar_salida_sesion_actual(self) -> None:
        """Se llama desde el listener de apagado (WM_ENDSESSION)."""
        if self.sesion_activa_id:
            self._escribir_salida_disco(self.sesion_activa_id)
        self._eliminar_sesion_tmp()

    # ── Escritura a disco ────────────────────────────

    def _escribir_entrada_disco(self, id_valor: str) -> None:
        fecha = datetime.now().strftime("%d/%m/%Y")
        hora = datetime.now().strftime("%H:%M:%S")
        try:
            existe = os.path.exists(self._ruta_csv)
            with open(self._ruta_csv, "a", newline="", encoding="utf-8", errors="replace") as f:
                w = csv.writer(f)
                if not existe:
                    w.writerow(["id", "PC", "Fecha", "Hora Entrada", "Hora Salida"])
                w.writerow([id_valor, self._hostname, fecha, hora, ""])
            self._log.evento(f"ENTRADA: {id_valor}")
        except Exception as exc:
            self._log.error(f"Bitácora entrada: {type(exc).__name__}")

    def _escribir_salida_disco(self, id_valor: str) -> None:
        hora = datetime.now().strftime("%H:%M:%S")
        try:
            if not os.path.exists(self._ruta_csv):
                return
            with open(self._ruta_csv, "r", encoding="utf-8", errors="replace") as f:
                rows = list(csv.reader(f))
            modificado = False
            for i in range(len(rows) - 1, 0, -1):
                if len(rows[i]) > 4 and rows[i][0] == id_valor and rows[i][4].strip() == "":
                    rows[i][4] = hora
                    modificado = True
                    break
            if modificado:
                with open(self._ruta_csv, "w", newline="", encoding="utf-8", errors="replace") as f:
                    csv.writer(f).writerows(rows)
                self._log.evento(f"SALIDA: {id_valor}")
        except Exception as exc:
            self._log.error(f"Bitácora salida: {type(exc).__name__}")

    def _guardar_sesion_tmp(self, id_valor: str) -> None:
        try:
            cifrado = self._crypto.cifrar_bytes(id_valor.encode("utf-8"))
            with open(K.SESION_TMP, "wb") as f:
                f.write(cifrado)
        except Exception as exc:
            self._log.error(f"Guardar sesión tmp: {type(exc).__name__}")

    def _eliminar_sesion_tmp(self) -> None:
        try:
            if os.path.exists(K.SESION_TMP):
                os.remove(K.SESION_TMP)
        except Exception:
            pass