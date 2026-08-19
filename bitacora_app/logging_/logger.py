"""
bitacora_app.logging_.logger
──────────────────────────────
Un archivo de log POR DÍA (errores y eventos por separado),
organizado en carpetas {LOGS_BASE_DIR}/{año}/{mes}/. Todo lo que
pase el mismo día calendario -- sin importar la hora en que se
prendió la PC -- se agrega al mismo archivo.
"""

import os
from datetime import date, datetime


class BitacoraLogger:
    def __init__(self, logs_base_dir: str):
        self._base = logs_base_dir
        self._dia_actual: date | None = None
        self._ruta_errores: str | None = None
        self._ruta_eventos: str | None = None
        self._actualizar_rutas_si_cambio_dia()

    def error(self, msg: str) -> None:
        self._actualizar_rutas_si_cambio_dia()
        self._escribir(self._ruta_errores, msg)

    def evento(self, msg: str) -> None:
        self._actualizar_rutas_si_cambio_dia()
        self._escribir(self._ruta_eventos, msg)

    def _actualizar_rutas_si_cambio_dia(self) -> None:
        hoy = date.today()
        if hoy == self._dia_actual:
            return
        self._dia_actual = hoy
        carpeta = os.path.join(self._base, f"{hoy.year:04d}", f"{hoy.month:02d}")
        try:
            os.makedirs(carpeta, exist_ok=True)
        except Exception:
            pass
        sufijo = hoy.isoformat()
        self._ruta_errores = os.path.join(carpeta, f"errores_{sufijo}.log")
        self._ruta_eventos = os.path.join(carpeta, f"eventos_{sufijo}.log")

    @staticmethod
    def _escribir(ruta: str, msg: str) -> None:
        try:
            with open(ruta, "a", encoding="utf-8", errors="replace") as f:
                ts = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                f.write(f"[{ts}] {str(msg)[:300]}\n")
        except Exception:
            pass