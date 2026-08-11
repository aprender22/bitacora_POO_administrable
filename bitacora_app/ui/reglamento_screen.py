"""
bitacora_app.ui.reglamento_screen
──────────────────────────────────
Pantalla de reglamento. Se usa en DOS modos:

  - interactivo=True  (Nivel 1): muestra botón "Acepto" que lleva
    al login. Es el mismo flujo que v5.1.
  - interactivo=False (Nivel 2): SOLO muestra el reglamento/avisos,
    sin ningún botón ni forma de continuar. Bloqueo puro.
"""

import tkinter as tk

from PIL import ImageTk

from bitacora_app.ui.base_screen import BaseScreen
from bitacora_app.ui.theme import C


class ReglamentoScreen(BaseScreen):
    def __init__(self, root, asset_manager, hostname: str):
        super().__init__(root)
        self._assets = asset_manager
        self._hostname = hostname
        self._img_tk = None

    def mostrar(self, imagen, interactivo: bool, on_aceptar=None) -> None:
        self.limpiar()
        self.crear_canvas()
        self._aplicar_fondo()

        ratio = min((self.wp * 0.88) / imagen.width, (self.hp * 0.80) / imagen.height)
        img_r = imagen.resize(
            (int(imagen.width * ratio), int(imagen.height * ratio)),
            __import__("PIL.Image", fromlist=["Image"]).LANCZOS,
        )
        self._img_tk = ImageTk.PhotoImage(img_r)
        self.canvas.create_image(self.wp // 2, self.hp // 2 - 24, image=self._img_tk)

        if interactivo:
            self._boton_aceptar(on_aceptar)
        else:
            self._etiqueta_solo_lectura()

    def _boton_aceptar(self, on_aceptar) -> None:
        btn_f = tk.Frame(self.root, bg=C["btn_ok"], cursor="hand2")
        btn_f.place(relx=0.5, rely=0.935, anchor="center")
        btn_l = tk.Label(
            btn_f,
            text="  ✔   HE LEÍDO Y ACEPTO EL REGLAMENTO  ",
            font=("Segoe UI Black", 15),
            bg=C["btn_ok"], fg=C["white"],
            padx=24, pady=13, cursor="hand2",
        )
        btn_l.pack()

        def on(_):
            btn_f.config(bg=C["btn_ok_hov"]); btn_l.config(bg=C["btn_ok_hov"])

        def off(_):
            btn_f.config(bg=C["btn_ok"]); btn_l.config(bg=C["btn_ok"])

        def aceptar(_=None):
            on_aceptar()

        for w in (btn_f, btn_l):
            w.bind("<Enter>", on)
            w.bind("<Leave>", off)
            w.bind("<Button-1>", aceptar)
        self.root.bind("<Return>", aceptar)
        self.root.bind("<space>", aceptar)

    def _etiqueta_solo_lectura(self) -> None:
        self.canvas.create_text(
            self.wp // 2, self.hp - 40,
            text="🔒  Laboratorio no disponible en este momento — consulta el reglamento/avisos",
            font=("Segoe UI Semibold", 13),
            fill=C["text_sub"],
        )

    def _aplicar_fondo(self) -> None:
        if self._assets.img_espera:
            try:
                self._fondo_tk = ImageTk.PhotoImage(self._assets.img_espera)
                self.canvas.create_image(0, 0, image=self._fondo_tk, anchor="nw")
                items = self.canvas.find_all()
                if len(items) > 1:
                    self.canvas.tag_lower(items[0])
            except Exception:
                pass