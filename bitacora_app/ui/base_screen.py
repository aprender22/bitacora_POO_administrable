"""
bitacora_app.ui.base_screen
───────────────────────────
Pantalla base: limpia el root y crea el canvas. Todas las
pantallas (waiting, reglamento, exam_lock, login) heredan de aquí.
"""

import tkinter as tk

from bitacora_app.ui.theme import C


class BaseScreen:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.canvas: tk.Canvas | None = None
        self.wp = root.winfo_screenwidth()
        self.hp = root.winfo_screenheight()

    def limpiar(self) -> None:
        try:
            self.root.unbind("<Return>")
            self.root.unbind("<space>")
        except Exception:
            pass
        for w in self.root.winfo_children():
            try:
                w.destroy()
            except Exception:
                pass

    def crear_canvas(self) -> tk.Canvas:
        self.canvas = tk.Canvas(self.root, bg=C["bg_dark"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        return self.canvas