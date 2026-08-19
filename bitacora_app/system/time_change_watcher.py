"""
bitacora_app.system.time_change_watcher
──────────────────────────────────────────
Detecta cuando alguien cambia la fecha/hora del sistema Windows
(vía WM_TIMECHANGE, el mensaje que Windows envía a todas las
ventanas cuando esto ocurre) y lo registra en el log de eventos.
No bloquea el cambio -- solo deja evidencia, útil para detectar
si un alumno intentó manipular la hora para evadir algo basado
en tiempo (ej. el timeout de inactividad).
"""

import threading
from datetime import datetime

import win32con
import win32gui

WM_TIMECHANGE = 0x001E


class TimeChangeWatcher:
    def __init__(self, logger):
        self._log = logger

    def iniciar(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        def _wnd_proc(hwnd, msg, wp, lp):
            if msg == WM_TIMECHANGE:
                self._log.evento(
                    f"⚠ Cambio de hora del sistema detectado -- "
                    f"hora actual tras el cambio: "
                    f"{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
                )
                return 0
            return win32gui.DefWindowProc(hwnd, msg, wp, lp)

        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = _wnd_proc
        wc.lpszClassName = "BitacoraV60TimeWatch"
        wc.hInstance = win32gui.GetModuleHandle(None)
        try:
            win32gui.RegisterClass(wc)
        except Exception:
            pass
        win32gui.CreateWindowEx(
            0, wc.lpszClassName, "BitacoraV60TimeWatch",
            0, 0, 0, 0, 0, 0, 0, wc.hInstance, None,
        )
        win32gui.PumpMessages()