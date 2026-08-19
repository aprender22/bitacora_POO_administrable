"""
bitacora_app.ui.waiting_screen
──────────────────────────────
Pantalla de espera "Cargando reglamento…" con spinner. La animación
se agenda con root.after() en vez de un hilo aparte -- actualizar el
canvas directamente desde un hilo secundario es inseguro en Tkinter
y podía causar cuelgues intermitentes. Solo la DESCARGA de la imagen
(red + PIL, sin tocar Tkinter) sigue corriendo en un hilo.
"""

import threading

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
        self._frame_idx = 0
        self._txt_id = None
        self._spn_id = None

    def mostrar(self) -> None:
        self.limpiar()
        self.crear_canvas()
        self._aplicar_fondo()

        self._txt_id = self.canvas.create_text(
            self.wp // 2, self.hp // 2 - 20,
            text="Cargando reglamento",
            font=("Segoe UI Light", 30, "italic"),
            fill=C["accent"],
        )
        self._spn_id = self.canvas.create_text(
            self.wp // 2, self.hp // 2 + 40,
            text=_SPINS[0],
            font=("Segoe UI", 22),
            fill=C["accent2"],
        )

        self._animar = True
        self._animar_tick()  # animación en el hilo PRINCIPAL vía root.after

        def _cargar():
            img = self._assets.obtener_imagen_reglamento()
            self._animar = False
            self.root.after(0, lambda: self._on_listo(img))

        threading.Thread(target=_cargar, daemon=True).start()

    def _animar_tick(self) -> None:
        if not self._animar:
            return
        try:
            self.canvas.itemconfig(
                self._txt_id,
                text="Cargando reglamento" + _PUNTOS[self._frame_idx % 4],
            )
            self.canvas.itemconfig(self._spn_id, text=_SPINS[self._frame_idx % 10])
            self._frame_idx += 1
            self.root.after(150, self._animar_tick)
        except Exception:
            pass  # el canvas ya pudo haber sido destruido al cambiar de pantalla

    def _aplicar_fondo(self, intentos: int = 0) -> None:
        if self._assets.img_espera:
            try:
                from PIL import ImageTk
                self._fondo_tk = ImageTk.PhotoImage(self._assets.img_espera)
                self.canvas.create_image(0, 0, image=self._fondo_tk, anchor="nw")
                items = self.canvas.find_all()
                if len(items) > 1:
                    self.canvas.tag_lower(items[0])
            except Exception:
                pass
        elif intentos < 25:
            self.root.after(200, lambda: self._aplicar_fondo(intentos + 1))