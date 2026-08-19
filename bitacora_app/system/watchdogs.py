"""
bitacora_app.system.watchdogs
────────────────────────────────
Watchdog de foco y de fullscreen. AMBOS reciben un threading.Event
de "detener" — sin esto, los watchdogs pueden seguir forzando
-fullscreen/-topmost EXACTAMENTE mientras la app intenta cerrarse
(Nivel 3 o salida admin), causando que Windows deje un frame
"fantasma" en pantalla hasta que el usuario hace clic. Por eso
app.py debe llamar detener_evento.set() ANTES de tocar la ventana
al salir.
"""

import threading
import time

import win32gui


class FocusWatchdog:
    def __init__(self, root, titulo_ventana: str, hook_activo_fn, detener_evento: threading.Event):
        self._root = root
        self._titulo = titulo_ventana
        self._hook_activo_fn = hook_activo_fn
        self._detener = detener_evento

    def iniciar(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while not self._detener.is_set():
            if self._hook_activo_fn():
                try:
                    titulo = win32gui.GetWindowText(win32gui.GetForegroundWindow())
                    if titulo != self._titulo:
                        self._root.after(0, self._forzar_foco)
                except Exception:
                    pass
            time.sleep(0.5)

    def _forzar_foco(self) -> None:
        if self._detener.is_set():
            return
        try:
            self._root.attributes("-topmost", True)
            self._root.lift()
            self._root.focus_force()
        except Exception:
            pass


class WindowWatchdog:
    def __init__(self, root, detener_evento: threading.Event):
        self._root = root
        self._detener = detener_evento

    def iniciar(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while not self._detener.is_set():
            try:
                if self._root.winfo_exists():
                    self._root.attributes("-topmost", True)
                    if not self._root.attributes("-fullscreen"):
                        self._root.attributes("-fullscreen", True)
            except Exception:
                pass
            time.sleep(3)