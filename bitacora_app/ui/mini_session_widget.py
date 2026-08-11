"""
bitacora_app.ui.mini_session_widget
───────────────────────────────────
Ventanita flotante de sesión activa. Diseño compacto: oscura,
semitransparente, en una sola fila que se ensancha según el largo
del ID (nunca se corta el texto). Incluye reloj en vivo. Sin barra
de título nativa de Windows, siempre al frente.
"""

import ctypes
import threading
import time
import tkinter as tk
from datetime import datetime

from bitacora_app.ui.theme import C

ALTURA = 34                # antes 60px — reducción solicitada
ANCHO_MINIMO = 230
ANCHO_POR_CARACTER = 11    # se ensancha según el largo del ID
ALPHA_TRANSPARENCIA = 0.88  # 1.0 = opaco, valores menores = más transparente


class MiniSessionWidget:
    def __init__(self, identificador: str):
        self._id = identificador
        self._ancho = max(ANCHO_MINIMO, 70 + len(identificador) * ANCHO_POR_CARACTER)

    def mostrar(self) -> None:
        mini = tk.Toplevel()
        mini.geometry(f"{self._ancho}x{ALTURA}+20+20")
        mini.attributes("-topmost", True)
        try:
            mini.attributes("-alpha", ALPHA_TRANSPARENCIA)
        except Exception:
            pass  # por si el Windows de esa PC no soporta transparencia
        mini.resizable(False, False)
        mini.config(bg=C["bg_dark"])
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
                mini.config(highlightbackground=C["accent"], highlightthickness=1)
            except Exception:
                pass

        mini.after(50, _cfg)

        fila = tk.Frame(mini, bg=C["bg_dark"])
        fila.pack(fill="both", expand=True, padx=8)

        tk.Label(
            fila, text="●", fg=C["success"], bg=C["bg_dark"],
            font=("Segoe UI", 9),
        ).pack(side="left")

        tk.Label(
            fila, text=f" {self._id}", fg=C["white"], bg=C["bg_dark"],
            font=("Consolas", 10, "bold"),
        ).pack(side="left")

        btn_min = tk.Label(
            fila, text="─", fg=C["text_sub"], bg=C["bg_dark"],
            cursor="hand2", font=("Arial", 9, "bold"),
        )
        btn_min.pack(side="right")
        btn_min.bind("<Button-1>", lambda _: mini.iconify())

        self._lbl_reloj = tk.Label(
            fila, text="", fg=C["text_sub"], bg=C["bg_dark"],
            font=("Consolas", 9),
        )
        self._lbl_reloj.pack(side="right", padx=(0, 6))

        self._tick_reloj(mini)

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

    def _tick_reloj(self, mini) -> None:
        try:
            self._lbl_reloj.config(text=datetime.now().strftime("%H:%M:%S"))
            mini.after(1000, lambda: self._tick_reloj(mini))
        except Exception:
            pass