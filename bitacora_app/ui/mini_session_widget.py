"""
bitacora_app.ui.mini_session_widget
───────────────────────────────────
Ventanita flotante de sesión activa. Colapsado: se puede arrastrar
libremente por la pantalla (el punto verde funciona como "asa").
Expandido: siempre vuelve a la posición fija de origen -- nunca se
puede arrastrar mientras muestra toda la información, para que
nunca "se pierda" fuera de vista.
"""

import ctypes
import threading
import time
import tkinter as tk
from datetime import datetime

from bitacora_app.ui.theme import C

ALTURA = 36
ANCHO_COLAPSADO = 60
CONFIRMAR_TIMEOUT_MS = 5000
ALPHA_TRANSPARENCIA = 0.88
POSICION_FIJA_X = 20
POSICION_FIJA_Y = 20


class MiniSessionWidget:
    def __init__(self, identificador: str, on_cerrar=None, on_apagar=None):
        self._id = identificador
        self._on_cerrar = on_cerrar
        self._on_apagar = on_apagar
        self.mini: tk.Toplevel | None = None
        self._activo = True
        self._colapsado = False
        self._confirmando_apagado = False
        self._procesando = False
        self._job_confirmacion = None
        self._drag_offset_x = 0
        self._drag_offset_y = 0

    def mostrar(self) -> None:
        self.mini = tk.Toplevel()
        mini = self.mini
        mini.geometry(f"200x{ALTURA}+{POSICION_FIJA_X}+{POSICION_FIJA_Y}")
        mini.attributes("-topmost", True)
        try:
            mini.attributes("-alpha", ALPHA_TRANSPARENCIA)
        except Exception:
            pass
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

        self._fila = tk.Frame(mini, bg=C["bg_dark"])
        self._fila.pack(fill="both", expand=True, padx=6, pady=3)

        # ── Punto de estado -- funciona como "asa" para arrastrar
        # SOLO cuando está colapsado (la validación está dentro de
        # los handlers, así que el bind puede quedarse siempre puesto
        # sin efecto cuando está expandido) ──
        self._lbl_punto = tk.Label(
            self._fila, text="●", fg=C["success"], bg=C["bg_dark"], font=("Segoe UI", 9),
        )
        self._lbl_punto.pack(side="left", padx=(2, 0))
        self._lbl_punto.bind("<ButtonPress-1>", self._iniciar_drag)
        self._lbl_punto.bind("<B1-Motion>", self._mover_drag)

        # ── Botón colapsar/expandir (siempre visible, nunca arrastra) ──
        self._btn_toggle = tk.Label(
            self._fila, text="◂", fg=C["text_sub"], bg=C["bg_dark"],
            cursor="hand2", font=("Arial", 10, "bold"),
        )
        self._btn_toggle.pack(side="right", padx=(4, 0))
        self._btn_toggle.bind("<Button-1>", lambda _: self._toggle_colapso())

        # ── Contenido que se oculta al colapsar ──
        self._contenido = tk.Frame(self._fila, bg=C["bg_dark"])
        self._contenido.pack(side="left", fill="x", expand=True)

        tk.Label(
            self._contenido, text=f" {self._id}", fg=C["white"], bg=C["bg_dark"],
            font=("Consolas", 10, "bold"),
        ).pack(side="left")

        self._lbl_reloj = tk.Label(
            self._contenido, text="", fg=C["text_sub"], bg=C["bg_dark"], font=("Consolas", 9),
        )
        self._lbl_reloj.pack(side="right", padx=(6, 4))

        marco_apagar = tk.Frame(
            self._contenido, bg=C["bg_dark"],
            highlightbackground=C["warn"], highlightthickness=1,
        )
        marco_apagar.pack(side="right", padx=(4, 0))
        self._btn_apagar = tk.Label(
            marco_apagar, text=" Apagar ", fg=C["warn"], bg=C["bg_dark"],
            cursor="hand2", font=("Segoe UI Semibold", 9), padx=4, pady=1,
        )
        self._btn_apagar.pack()
        self._btn_apagar.bind("<Button-1>", lambda _: self._click_apagar())

        marco_cerrar = tk.Frame(
            self._contenido, bg=C["bg_dark"],
            highlightbackground=C["error"], highlightthickness=1,
        )
        marco_cerrar.pack(side="right", padx=(4, 0))
        btn_cerrar = tk.Label(
            marco_cerrar, text=" Cerrar sesión ", fg=C["error"], bg=C["bg_dark"],
            cursor="hand2", font=("Segoe UI Semibold", 9), padx=4, pady=1,
        )
        btn_cerrar.pack()
        btn_cerrar.bind("<Button-1>", lambda _: self._solicitar_cierre())

        self._tick_reloj(mini)
        self._ajustar_ancho()

        def _guardia():
            while self._activo:
                try:
                    if mini.winfo_exists():
                        mini.lift()
                        mini.attributes("-topmost", True)
                    time.sleep(1)
                except Exception:
                    break

        threading.Thread(target=_guardia, daemon=True).start()

    # ── Arrastrar (SOLO activo mientras está colapsado) ──────

    def _iniciar_drag(self, event) -> None:
        if not self._colapsado:
            return
        self._drag_offset_x = event.x
        self._drag_offset_y = event.y
        try:
            self._lbl_punto.config(cursor="fleur")
        except Exception:
            pass

    def _mover_drag(self, event) -> None:
        if not self._colapsado or not self.mini:
            return
        try:
            x = self.mini.winfo_pointerx() - self._drag_offset_x
            y = self.mini.winfo_pointery() - self._drag_offset_y
            self.mini.geometry(f"+{x}+{y}")
        except Exception:
            pass

    # ── Colapsar / expandir ────────────────────────────

    def _toggle_colapso(self) -> None:
        self._colapsado = not self._colapsado
        if self._colapsado:
            self._contenido.pack_forget()
            self._btn_toggle.config(text="▸")
            try:
                self._lbl_punto.config(cursor="fleur")
            except Exception:
                pass
        else:
            self._contenido.pack(side="left", fill="x", expand=True)
            self._contenido.pack_configure(before=self._btn_toggle)
            self._btn_toggle.config(text="◂")
            try:
                self._lbl_punto.config(cursor="")
            except Exception:
                pass
        self._ajustar_ancho()
        if not self._colapsado:
            self._fijar_posicion_expandido()

    def _fijar_posicion_expandido(self) -> None:
        """Al expandirse, SIEMPRE regresa a la posición de origen --
        nunca se queda flotando donde el alumno lo haya arrastrado
        mientras estaba colapsado."""
        if not self.mini:
            return
        try:
            self.mini.update_idletasks()
            ancho = self._fila.winfo_reqwidth() + 16
            self.mini.geometry(f"{ancho}x{ALTURA}+{POSICION_FIJA_X}+{POSICION_FIJA_Y}")
        except Exception:
            pass

    # ── Redimensión automática (evita desalineación) ────

    def _ajustar_ancho(self) -> None:
        if not self.mini:
            return
        try:
            self.mini.update_idletasks()
            if self._colapsado:
                ancho = ANCHO_COLAPSADO
            else:
                ancho = self._fila.winfo_reqwidth() + 16
            x = self.mini.winfo_x()
            y = self.mini.winfo_y()
            self.mini.geometry(f"{ancho}x{ALTURA}+{x}+{y}")
        except Exception:
            pass

    # ── Cerrar sesión (sin apagar) ────────────────────

    def _solicitar_cierre(self) -> None:
        if self._on_cerrar:
            self._on_cerrar()

    # ── Apagar (con confirmación de un segundo clic) ──

    def _click_apagar(self) -> None:
        if self._procesando:
            return
        if not self._confirmando_apagado:
            self._confirmando_apagado = True
            self._btn_apagar.config(text=" ¿Seguro? Confirmar ", fg=C["error"])
            if self._job_confirmacion:
                self.mini.after_cancel(self._job_confirmacion)
            self._job_confirmacion = self.mini.after(
                CONFIRMAR_TIMEOUT_MS, self._cancelar_confirmacion
            )
        else:
            self._procesando = True
            if self._job_confirmacion:
                self.mini.after_cancel(self._job_confirmacion)
            self._btn_apagar.config(text=" Apagando… ", fg=C["text_sub"])
            if self._on_apagar:
                self._on_apagar()
        self._ajustar_ancho()

    def _cancelar_confirmacion(self) -> None:
        self._confirmando_apagado = False
        try:
            self._btn_apagar.config(text=" Apagar ", fg=C["warn"])
            self._ajustar_ancho()
        except Exception:
            pass

    def mostrar_error_apagado(self) -> None:
        try:
            self._confirmando_apagado = False
            self._procesando = False
            self._btn_apagar.config(text=" Error — avisa al admin ", fg=C["error"])
            self._ajustar_ancho()
            if self.mini:
                self.mini.after(6000, self._cancelar_confirmacion)
        except Exception:
            pass

    # ── Ciclo de vida ──────────────────────────────────

    def cerrar(self) -> None:
        self._activo = False
        try:
            if self.mini is not None:
                self.mini.destroy()
        except Exception:
            pass

    def _tick_reloj(self, mini) -> None:
        try:
            self._lbl_reloj.config(text=datetime.now().strftime("%H:%M:%S"))
            mini.after(1000, lambda: self._tick_reloj(mini))
        except Exception:
            pass