"""
bitacora_app.system.process_monitor
──────────────────────────────────────
Mata taskmgr/regedit/msconfig vía psutil (sin subprocess) y oculta
la barra de tareas en el mismo ciclo. Idéntico a v5.1.
"""

import ctypes
import threading
import time

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

_PROCESOS_BLOQUEADOS = {"taskmgr.exe", "regedit.exe", "msconfig.exe"}


class ProcessMonitor:
    def __init__(self):
        self.barra_activa = True  # controla intervalo + ocultar barra

    def iniciar(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while True:
            intervalo = 1.0 if self.barra_activa else 4.0
            try:
                if HAS_PSUTIL:
                    for proc in psutil.process_iter(["name"]):
                        try:
                            if proc.info["name"].lower() in _PROCESOS_BLOQUEADOS:
                                proc.kill()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
            except Exception:
                pass
            if self.barra_activa:
                try:
                    u32 = ctypes.windll.user32
                    hwnd = u32.FindWindowW("Shell_TrayWnd", None)
                    if hwnd and u32.IsWindowVisible(hwnd):
                        u32.ShowWindow(hwnd, 0)
                except Exception:
                    pass
            time.sleep(intervalo)