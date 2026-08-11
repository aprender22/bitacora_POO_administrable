"""
bitacora_app.system.taskbar
─────────────────────────────
Ocultar/restaurar la barra de tareas (Shell_TrayWnd), idéntico a v5.1.
"""

import ctypes


class Taskbar:
    @staticmethod
    def ocultar() -> None:
        try:
            u32 = ctypes.windll.user32
            for cls in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
                hwnd = u32.FindWindowW(cls, None)
                if hwnd:
                    u32.ShowWindow(hwnd, 0)
        except Exception:
            pass

    @staticmethod
    def restaurar() -> None:
        try:
            u32 = ctypes.windll.user32
            for cls in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
                hwnd = u32.FindWindowW(cls, None)
                if hwnd:
                    u32.ShowWindow(hwnd, 5)
                    u32.SendMessageW(hwnd, 0x0018, 1, 0)
                    u32.SetWindowPos(
                        hwnd, 0, 0, 0, 0, 0,
                        0x0001 | 0x0002 | 0x0040 | 0x0020,
                    )
                    u32.InvalidateRect(hwnd, None, True)
                    u32.UpdateWindow(hwnd)
        except Exception:
            pass