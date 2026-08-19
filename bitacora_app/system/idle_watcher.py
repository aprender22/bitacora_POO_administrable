"""
bitacora_app.system.idle_watcher
───────────────────────────────────
Detecta inactividad global de teclado/mouse con la API nativa de
Windows (GetLastInputInfo) -- más liviano que un hook propio. Solo
se usa DURANTE una sesión activa (Nivel 1, tras login).
"""

import ctypes
import threading
import time
from ctypes import wintypes


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def _minutos_inactivo() -> float:
    lii = _LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(_LASTINPUTINFO)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    ms_inactivo = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
    return ms_inactivo / 1000 / 60


class IdleWatcher:
    def __init__(self, minutos_limite: int, on_timeout, logger, root, intervalo_seg: int = 30):
        self._minutos_limite = minutos_limite
        self._on_timeout = on_timeout
        self._log = logger
        self._root = root
        self._intervalo = intervalo_seg
        self._activo = threading.Event()

    def iniciar(self) -> None:
        self._activo.set()
        threading.Thread(target=self._loop, daemon=True).start()

    def detener(self) -> None:
        self._activo.clear()

    def _loop(self) -> None:
        while self._activo.is_set():
            time.sleep(self._intervalo)
            if not self._activo.is_set():
                break
            try:
                inactivo = _minutos_inactivo()
            except Exception as exc:
                self._log.error(f"IdleWatcher: {type(exc).__name__}")
                continue
            if inactivo >= self._minutos_limite:
                self._log.evento(f"Sesión cerrada por inactividad ({inactivo:.1f} min)")
                self._activo.clear()
                self._root.after(0, self._on_timeout)
                break