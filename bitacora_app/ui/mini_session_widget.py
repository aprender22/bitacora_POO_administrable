"""
bitacora_app.ui.mini_session_widget
───────────────────────────────────
Ventanita flotante "SESIÓN ACTIVA" tras un login exitoso. Idéntico
comportamiento a v5.1 (sin barra de título nativa, siempre al frente).
"""

import ctypes
import threading
import time
import tkinter as tk

from bitacora_app.ui.theme import C


class MiniSessionWidget:
    def __init__(self, identificador: str):
        self._id = identificador

    def mostrar(self) -> None:
        mini = tk.Toplevel()
        mini.geometry("240x60+20+20")
        mini.attributes("-topmost", True)
        mini.resizable(False, False)
        mini.config(bg=C["bg_card"])
        mini.protocol("WM_DELETE_WINDOW", lambda: None)

        def _cfg():
            try:
                u32 = ctypes.windll.user32
                hwnd = u32.GetParent(mini.winfo_id()) or mini.winfo_id()
                e = u32.GetWindowLongW(hwnd, -16)
                e &= ~(0x00C00000 | 0x00040000 | 0x00080000)
                u32.SetWindowLongW(hwnd, -16, e)
                ex = u32.GetWindowLongW(hwnd, -20)
                ex = (ex | 0x00000080) & ~0x00040000
                u32.SetWindowLongW(hwnd, -20, ex)
                u32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)
                mini.config(highlightbackground=C["accent"], highlightthickness=2)
            except Exception:
                pass

        mini.after(50, _cfg)
        tk.Label(
            mini, text=f"  👤  {self._id}", fg=C["white"], bg=C["bg_card"],
            font=("Consolas", 11, "bold"),
        ).place(x=0, y=10, width=220)
        tk.Label(
            mini, text="  ●  SESIÓN ACTIVA", fg=C["success"], bg=C["bg_card"],
            font=("Consolas", 9),
        ).place(x=0, y=34, width=220)
        btn_min = tk.Label(
            mini, text="─", fg=C["text_sub"], bg=C["bg_card"],
            cursor="hand2", font=("Arial", 10, "bold"),
        )
        btn_min.place(x=216, y=4, width=20, height=16)
        btn_min.bind("<Button-1>", lambda _: mini.iconify())

        def _guardia():
            while True:
                try:
                    if mini.state() == "normal":
                        mini.lift()
                        mini.attributes("-topmost", True)
                    time.sleep(3)
                except Exception:
                    break

        threading.Thread(target=_guardia, daemon=True).start()