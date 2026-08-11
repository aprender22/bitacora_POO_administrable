"""
bitacora_app.ui.waiting_screen
──────────────────────────────
Pantalla de espera "Cargando reglamento…" con spinner, mientras
se descarga la imagen en un hilo aparte. Al terminar, llama
on_listo(imagen) para que app.py decida qué pantalla sigue.
"""

import threading
import time
import tkinter as tk

from bitacora_app.ui.base_screen import BaseScreen
from bitacora_app.ui.theme import C

_SPINS = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
_PUNTOS = ["", "  .", "  . .", "  . . ."]


class WaitingScreen(BaseScreen):
    def __init__(self, root, asset_manager, on_listo):
        super().__init__(root)
        self._assets = asset_manager
        self._on_listo = on_listo
        self._animar = True

    def mostrar(self) -> None:
        self.limpiar()
        self.crear_canvas()
        self._aplicar_fondo()

        txt = self.canvas.create_text(
            self.wp // 2, self.hp // 2 - 20,
            text="Cargando reglamento",
            font=("Segoe UI Light", 30, "italic"),
            fill=C["accent"],
        )
        spn = self.canvas.create_text(
            self.wp // 2, self.hp // 2 + 40,
            text=_SPINS[0],
            font=("Segoe UI", 22),
            fill=C["accent2"],
        )

        def _animar_loop():
            i = 0
            while self._animar:
                try:
                    self.canvas.itemconfig(txt, text="Cargando reglamento" + _PUNTOS[i % 4])
                    self.canvas.itemconfig(spn, text=_SPINS[i % 10])
                    i += 1
                    time.sleep(0.15)
                except Exception:
                    break

        threading.Thread(target=_animar_loop, daemon=True).start()

        def _cargar():
            img = self._assets.obtener_imagen_reglamento()
            self._animar = False
            self.root.after(0, lambda: self._on_listo(img))

        threading.Thread(target=_cargar, daemon=True).start()

    def _aplicar_fondo(self, intentos: int = 0) -> None:
        if self._assets.img_espera:
            try:
                self._fondo_tk = tk_photo = __import__(
                    "PIL.ImageTk", fromlist=["ImageTk"]
                ).PhotoImage(self._assets.img_espera)
                self.canvas.create_image(0, 0, image=tk_photo, anchor="nw")
                items = self.canvas.find_all()
                if len(items) > 1:
                    self.canvas.tag_lower(items[0])
            except Exception:
                pass
        elif intentos < 25:
            self.root.after(200, lambda: self._aplicar_fondo(intentos + 1))