"""
bitacora_app.system.shutdown_listener
───────────────────────────────────────
Escucha WM_QUERYENDSESSION / WM_ENDSESSION de Windows para poder
cerrar la salida en la bitácora ANTES de que la PC se apague,
sin depender de que el usuario cierre sesión manualmente.
Idéntico a v5.1.
"""

import threading

import win32con
import win32gui


class ShutdownListener:
    def __init__(self, on_shutdown, logger):
        self._on_shutdown = on_shutdown  # callback sin argumentos
        self._log = logger

    def iniciar(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        def _wnd_proc(hwnd, msg, wp, lp):
            if msg == win32con.WM_QUERYENDSESSION:
                return 1
            if msg == win32con.WM_ENDSESSION and wp:
                try:
                    self._on_shutdown()
                except Exception as exc:
                    self._log.error(f"Shutdown listener: {type(exc).__name__}")
                return 0
            return win32gui.DefWindowProc(hwnd, msg, wp, lp)

        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = _wnd_proc
        wc.lpszClassName = "BitacoraV60Svc"
        wc.hInstance = win32gui.GetModuleHandle(None)
        try:
            win32gui.RegisterClass(wc)
        except Exception:
            pass
        win32gui.CreateWindowEx(
            0, wc.lpszClassName, "BitacoraV60Svc",
            0, 0, 0, 0, 0, 0, 0, wc.hInstance, None,
        )
        win32gui.PumpMessages()