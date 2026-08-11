"""
bitacora_app.system.single_instance
────────────────────────────────────
Mutex de Windows: evita que la app se abra dos veces en la misma PC.
"""

import sys

import win32api
import win32event
import winerror


def asegurar_instancia_unica(nombre_mutex: str = "BITACORA_SISTEMA_V60") -> None:
    mutex = win32event.CreateMutex(None, False, nombre_mutex)
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        sys.exit(0)