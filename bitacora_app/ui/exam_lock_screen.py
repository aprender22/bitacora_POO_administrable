"""
bitacora_app.ui.exam_lock_screen
──────────────────────────────────
Nivel 4 — Bloqueo Absoluto (modo examen). Pantalla fija, sin
reglamento, sin botones, sin ninguna interacción posible. Solo el
backdoor (Ctrl+Alt+Shift+F+9) puede sacar de esta pantalla, y
únicamente para apagar/reiniciar — nunca para usar la PC.
"""

from bitacora_app.ui.base_screen import BaseScreen
from bitacora_app.ui.theme import C


class ExamLockScreen(BaseScreen):
    def mostrar(self) -> None:
        self.limpiar()
        self.crear_canvas()
        self.canvas.config(bg=C["lock4_bg"])
        self.canvas.create_rectangle(
            0, 0, self.wp, self.hp, fill=C["lock4_bg"], outline=""
        )
        self.canvas.create_text(
            self.wp // 2, self.hp // 2 - 60,
            text="🔒",
            font=("Segoe UI Emoji", 80),
            fill=C["lock4"],
        )
        self.canvas.create_text(
            self.wp // 2, self.hp // 2 + 40,
            text="EQUIPO BLOQUEADO",
            font=("Segoe UI Black", 26),
            fill=C["white"],
        )
        self.canvas.create_text(
            self.wp // 2, self.hp // 2 + 90,
            text="Esta computadora no está disponible para uso general",
            font=("Segoe UI", 14),
            fill=C["text_sub"],
        )
        
    def mostrar_mensaje_liberado(self, segundos: int) -> None:
        """
        Se llama justo antes del reinicio programado, para avisar
        visualmente (útil para quien esté cerca de la PC en ese
        momento — profesor, soporte técnico).
        """
        try:
            self.canvas.create_text(
                self.wp // 2, self.hp // 2 + 150,
                text=f"✔ Laboratorio liberado — reiniciando en {segundos}s...",
                font=("Segoe UI Semibold", 15),
                fill="#0fd68a",
            )
        except Exception:
            pass