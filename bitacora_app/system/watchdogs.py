"""
bitacora_app.system.watchdogs
────────────────────────────────
Watchdog de foco (fuerza que la ventana kiosko siga al frente
mientras el hook esté activo) y watchdog de fullscreen. Idéntico
a v5.1.
"""

import threading
import time

import win32gui


class FocusWatchdog:
    def __init__(self, root, titulo_ventana: str, hook_activo_fn):
        self._root = root
        self._titulo = titulo_ventana
        self._hook_activo_fn = hook_activo_fn  # callable -> bool

    def iniciar(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while True:
            if self._hook_activo_fn():
                try:
                    titulo = win32gui.GetWindowText(win32gui.GetForegroundWindow())
                    if titulo != self._titulo:
                        self._root.after(0, self._forzar_foco)
                except Exception:
                    pass
            time.sleep(0.5)

    def _forzar_foco(self) -> None:
        self._root.attributes("-topmost", True)
        self._root.lift()
        self._root.focus_force()


class WindowWatchdog:
    def __init__(self, root):
        self._root = root

    def iniciar(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while True:
            try:
                if self._root.winfo_exists():
                    self._root.attributes("-topmost", True)
                    if not self._root.attributes("-fullscreen"):
                        self._root.attributes("-fullscreen", True)
            except Exception:
                pass
            time.sleep(3)