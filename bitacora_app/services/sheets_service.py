"""
bitacora_app.services.sheets_service
────────────────────────────────────
Sesión HTTP compartida + descarga de CSVs publicados, con
reintentos. Usado por ConfigManager, UserRepository y la
pantalla de reglamento — un solo punto de acceso a la red.
"""

import socket
import time

import requests

from bitacora_app.core import constants as K


class SheetsService:
    def __init__(self, logger):
        self._log = logger
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "KioskoLaboratorio/6.0",
            "Connection": "keep-alive",
        })

    def hay_internet(self) -> bool:
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=2)
            return True
        except Exception:
            return False

    def descargar_csv(self, url: str) -> str | None:
        for i in range(1, K.MAX_REINTENTOS + 1):
            try:
                r = self._session.get(url, timeout=K.REQUEST_TIMEOUT)
                r.raise_for_status()
                return r.text
            except Exception as exc:
                self._log.error(
                    f"CSV {i}/{K.MAX_REINTENTOS}: {type(exc).__name__}"
                )
                if i < K.MAX_REINTENTOS:
                    time.sleep(2 * i)
        return None

    def descargar_binario(self, url: str) -> bytes | None:
        try:
            r = self._session.get(url, timeout=K.REQUEST_TIMEOUT)
            r.raise_for_status()
            return r.content
        except Exception as exc:
            self._log.error(f"Binario: {type(exc).__name__}")
            return None