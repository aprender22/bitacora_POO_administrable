"""
bitacora_app.logging_.logger
──────────────────────────────
Registro de eventos y errores en disco. Mismo formato y
comportamiento que v5.1 (_log_error_directo / _log_evento_directo),
convertido a clase para inyectarse como dependencia en
ConfigManager, WriteQueue, CryptoManager, etc.

Las escrituras aquí son SIEMPRE directas (no pasan por la cola
de escritura): un log es la última línea de defensa y no debe
depender de que la cola esté sana.
"""

from datetime import datetime


class BitacoraLogger:
    def __init__(self, ruta_errores: str, ruta_eventos: str):
        self._ruta_errores = ruta_errores
        self._ruta_eventos = ruta_eventos

    def error(self, msg: str) -> None:
        self._escribir(self._ruta_errores, msg)

    def evento(self, msg: str) -> None:
        self._escribir(self._ruta_eventos, msg)

    @staticmethod
    def _escribir(ruta: str, msg: str) -> None:
        try:
            with open(
                ruta, "a", encoding="utf-8", errors="replace"
            ) as f:
                ts = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                f.write(f"[{ts}] {str(msg)[:300]}\n")
        except Exception:
            pass