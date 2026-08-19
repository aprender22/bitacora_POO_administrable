"""
bitacora_app.ui.login_screen
─────────────────────────────
Nivel 1 — Formulario de acceso. El campo ID pide solo 9 dígitos
en pantalla; el prefijo "P" se agrega internamente antes de
validar contra el hash de Sheets, sin mostrarse nunca al usuario.
El segundo campo (CURP/Clave) tiene botón de revelar/ocultar.
"""

import threading
import tkinter as tk
from datetime import datetime

from bitacora_app.core import constants as K
from bitacora_app.ui.base_screen import BaseScreen
from bitacora_app.ui.theme import C, rounded_rect

PREFIJO_ID = "P"  # se antepone en silencio, nunca se muestra en pantalla


class LoginScreen(BaseScreen):
    def __init__(self, root, asset_manager, user_repository, hostname, on_login_exitoso, on_limite_intentos=None):
        super().__init__(root)
        self._assets = asset_manager
        self._repo = user_repository
        self._hostname = hostname
        self._on_login_exitoso = on_login_exitoso
        self._on_limite_intentos = on_limite_intentos
        self._verificando = False
        self._ver_seg = False
        self._intentos_fallidos = 0

    def mostrar(self) -> None:
        self.limpiar()
        self.crear_canvas()
        self._aplicar_fondo()
        self._dibujar_header()
        self._dibujar_formulario()

    # ── Fondo / header ───────────────────────────────

    def _aplicar_fondo(self) -> None:
        if self._assets.img_login:
            try:
                from PIL import ImageTk
                self._fondo_tk = ImageTk.PhotoImage(self._assets.img_login)
                self.canvas.create_image(0, 0, image=self._fondo_tk, anchor="nw")
                items = self.canvas.find_all()
                if len(items) > 1:
                    self.canvas.tag_lower(items[0])
            except Exception:
                pass

    def _dibujar_header(self) -> None:
        HDR = 68
        self.canvas.create_rectangle(0, 0, self.wp, HDR, fill=C["header"], outline="")
        self.canvas.create_rectangle(0, HDR - 2, self.wp, HDR, fill=C["accent"], outline="")
        self.canvas.create_text(
            self.wp // 2, HDR // 2,
            text="LABORATORIO DE CÓMPUTO  ·  SISTEMA DE CONTROL DE ACCESO",
            font=("Segoe UI Semibold", 13), fill=C["text"],
        )
        tk.Label(
            self.root, text=f"  {self._hostname}", font=("Consolas", 11),
            bg=C["header"], fg=C["text_sub"],
        ).place(x=18, y=HDR // 2 - 10)
        self._lbl_reloj = tk.Label(
            self.root, text="", font=("Consolas", 13, "bold"),
            bg=C["header"], fg=C["accent"],
        )
        self._lbl_reloj.place(x=self.wp - 175, y=HDR // 2 - 10)
        self._tick_reloj()

    def _tick_reloj(self) -> None:
        try:
            self._lbl_reloj.config(text=datetime.now().strftime(" %H:%M:%S "))
            self.root.after(1000, self._tick_reloj)
        except Exception:
            pass

    # ── Formulario ────────────────────────────────────

    def _on_seg_changed(self, *_):
        v = self.var_seg.get().upper()
        if v != self.var_seg.get():
            self.var_seg.set(v)

    def _dibujar_formulario(self) -> None:
        CW, CH = 570, 500
        CX = (self.wp - CW) // 2
        CY = (self.hp - CH) // 2 + 16

        rounded_rect(
            self.canvas, CX, CY, CX + CW, CY + CH, r=18,
            fill=C["bg_card"], outline=C["border"], width=1,
        )
        BH = 74
        rounded_rect(self.canvas, CX, CY, CX + CW, CY + BH, r=18, fill=C["accent2"], outline="")
        self.canvas.create_rectangle(CX, CY + BH - 18, CX + CW, CY + BH, fill=C["accent2"], outline="")
        self.canvas.create_text(
            CX + CW // 2, CY + BH // 2,
            text="🔐   REGISTRO DE ACCESO",
            font=("Segoe UI Black", 18), fill=C["white"],
        )

        form = tk.Frame(self.root, bg=C["bg_card"], padx=46)
        form.place(x=CX, y=CY + BH + 2, width=CW, height=CH - BH - 2)

        tk.Label(
            form, text="ID", font=("Segoe UI Semibold", 11),
            bg=C["bg_card"], fg=C["accent"],
        ).pack(anchor="w", pady=(20, 0))
        tk.Label(
            form,
            text="9 dígitos — Matrícula (alumnos) o Número de Empleado (profesores)",
            font=("Segoe UI", 9), bg=C["bg_card"], fg=C["text_sub"],
        ).pack(anchor="w")

        self.var_id = tk.StringVar()
        vcmd_id = (self.root.register(
            lambda s: (s.isdigit() and len(s) <= K.MAX_ID) or s == ""
        ), "%P")
        self.ent_id = tk.Entry(
            form, textvariable=self.var_id, font=("Consolas", 22),
            justify="left", bd=0, relief="flat",
            bg=C["bg_input"], fg=C["text"],
            insertbackground=C["accent"], selectbackground=C["accent3"],
            validate="key", validatecommand=vcmd_id,
        )
        self.ent_id.pack(fill="x", pady=(5, 0), ipady=11)

        tk.Label(
            form, text="CURP / NÚM. EMPLEADO", font=("Segoe UI Semibold", 11),
            bg=C["bg_card"], fg=C["accent"],
        ).pack(anchor="w", pady=(14, 0))
        tk.Label(
            form,
            text="10 caracteres — CURP (alumnos) o Número de Empleado (profesores)",
            font=("Segoe UI", 9), bg=C["bg_card"], fg=C["text_sub"],
        ).pack(anchor="w")

        f_seg = tk.Frame(form, bg=C["bg_card"])
        f_seg.pack(fill="x", pady=(5, 0))

        self.var_seg = tk.StringVar()
        vcmd_seg = (self.root.register(lambda s: len(s) <= K.MAX_SEGUNDO_CAMPO), "%P")
        self.ent_seg = tk.Entry(
            f_seg, textvariable=self.var_seg, font=("Consolas", 22),
            justify="center", show="•", bd=0, relief="flat",
            bg=C["bg_input"], fg=C["text"],
            insertbackground=C["accent"], selectbackground=C["accent3"],
            validate="key", validatecommand=vcmd_seg,
        )
        self.ent_seg.pack(side="left", expand=True, fill="x", ipady=11)

        self.btn_ojo = tk.Label(
            f_seg, text="👁️", font=("Segoe UI Emoji", 15),
            bg=C["bg_input"], fg=C["text_sub"], cursor="hand2", padx=10,
        )
        self.btn_ojo.pack(side="right", fill="y")
        self.btn_ojo.bind("<Button-1>", lambda _: self._toggle_seg())

        self.ent_id.bind("<<Paste>>", self._filtrar_paste_id)
        self.ent_seg.bind("<<Paste>>", self._filtrar_paste_seg)

        self.lbl_msg = tk.Label(
            form, text="", font=("Segoe UI", 9),
            bg=C["bg_card"], fg=C["text_sub"],
        )
        self.lbl_msg.pack(anchor="w", pady=(6, 0))

        self.btn_entrar = tk.Label(
            form, text="  INICIAR SESIÓN  →", font=("Segoe UI Black", 16),
            bg=C["btn_ok"], fg=C["white"], pady=15, cursor="hand2",
        )
        self.btn_entrar.pack(fill="x", pady=(20, 0))
        self.btn_entrar.bind("<Button-1>", lambda _: self.validar())

        self.ent_id.bind("<Return>", lambda _: self.ent_seg.focus_set())
        self.ent_seg.bind("<Return>", lambda _: self.validar())
        self.ent_id.focus_set()
        self.var_seg.trace_add("write", self._on_seg_changed)

    def _toggle_seg(self) -> None:
        self._ver_seg = not self._ver_seg
        self.ent_seg.config(show="" if self._ver_seg else "•")
        self.btn_ojo.config(text="🙈" if self._ver_seg else "👁️")

    # ── Validación (sin cambios de lógica) ─────────────

    def _flash(self, msg: str) -> None:
        try:
            self.lbl_msg.config(text=msg, fg=C["error"])
            self.root.after(4000, lambda: self.lbl_msg.config(fg=C["text_sub"]))
        except Exception:
            pass

    def validar(self) -> None:
        if self._verificando:
            return

        sufijo = self.var_id.get().strip()
        id_valor = f"{PREFIJO_ID}{sufijo}" if sufijo else ""
        seg_valor = self.var_seg.get().strip().upper()

        if len(sufijo) < K.MAX_ID:
            self._flash(f"⚠  Se requieren {K.MAX_ID} dígitos en el ID")
            return
        if len(seg_valor) < K.MAX_SEGUNDO_CAMPO:
            self._flash(f"⚠  Se requieren {K.MAX_SEGUNDO_CAMPO} caracteres")
            return

        self._verificando = True
        self.btn_entrar.config(text="   ⏳  Procesando…", bg=C["accent3"])
        self.ent_id.config(state="disabled")
        self.ent_seg.config(state="disabled")
        self.root.update_idletasks()

        def _restaurar(msg=""):
            self._verificando = False
            self.btn_entrar.config(text="  INICIAR SESIÓN  →", bg=C["btn_ok"])
            try:
                self.ent_id.config(state="normal")
                self.ent_seg.config(state="normal")
            except Exception:
                pass
            if msg:
                self._flash(msg)
            try:
                self.ent_id.focus_set()
            except Exception:
                pass


        def _run():
            ok = self._repo.cache_listo.wait(timeout=3)
            if not ok:
                self.root.after(0, lambda: _restaurar("⚠  Sistema iniciando, intenta de nuevo"))
                return
            try:
                encontrado = self._repo.validar_usuario(id_valor, seg_valor)
            except Exception:
                self.root.after(0, lambda: _restaurar("⚠  Error interno"))
                return

            if encontrado:
                self.root.after(0, lambda: self._on_login_exitoso(id_valor))
            else:
                self._intentos_fallidos += 1
                if self._intentos_fallidos >= K.MAX_INTENTOS_LOGIN:
                    self.root.after(0, self._activar_bloqueo_por_intentos)
                else:
                    self.root.after(0, lambda: _restaurar("✗  Datos incorrectos, verifica tu ID y segundo campo"))

        threading.Thread(target=_run, daemon=True).start()

    # ── AQUÍ va el método nuevo, como el último método de la clase ──
    def _activar_bloqueo_por_intentos(self) -> None:
        self._verificando = True
        self.lbl_msg.config(
            text="⚠ Demasiados intentos fallidos. La PC se reiniciará…",
            fg=C["error"],
        )
        try:
            self.ent_id.config(state="disabled")
            self.ent_seg.config(state="disabled")
            self.btn_entrar.config(state="disabled")
        except Exception:
            pass
        if self._on_limite_intentos:
            self.root.after(K.REINICIO_DELAY_SEGUNDOS * 1000, self._on_limite_intentos)

    def _filtrar_paste_id(self, event):
        try:
            texto = self.root.clipboard_get()
        except Exception:
            return "break"
        limpio = "".join(c for c in texto if c.isdigit())[:K.MAX_ID]
        self.var_id.set(limpio)
        return "break"  # evita que Tkinter también pegue el texto original sin filtrar

    def _filtrar_paste_seg(self, event):
        try:
            texto = self.root.clipboard_get()
        except Exception:
            return "break"
        limpio = texto.strip()[:K.MAX_SEGUNDO_CAMPO].upper()
        self.var_seg.set(limpio)
        return "break"