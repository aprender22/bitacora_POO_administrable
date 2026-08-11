"""
bitacora_app.app
───────────────────
Orquestador principal. IMPORTANTE: cada pantalla creada se guarda
en self._pantalla_actual (o similar) para evitar que Python destruya
el objeto -> Tkinter pierde la referencia a sus imágenes (PhotoImage)
y estas desaparecen del canvas sin generar ningún error. Este bug
fue la causa real de que el reglamento no se mostrara.
"""

import sys
import threading
import tkinter as tk

from bitacora_app.core import constants as K
from bitacora_app.core.config_manager import ConfigManager
from bitacora_app.core.crypto_manager import CryptoManager
from bitacora_app.core.state_machine import KioskoStateMachine
from bitacora_app.core.write_queue import WriteQueue
from bitacora_app.logging_.logger import BitacoraLogger
from bitacora_app.services.bitacora_repository import BitacoraRepository
from bitacora_app.services.sheets_service import SheetsService
from bitacora_app.services.telemetry_service import TelemetryService
from bitacora_app.services.user_repository import UserRepository
from bitacora_app.system.keyboard_hook import KeyboardHook
from bitacora_app.system.process_monitor import ProcessMonitor
from bitacora_app.system.registry_lock import RegistryLock
from bitacora_app.system.shutdown_listener import ShutdownListener
from bitacora_app.system.taskbar import Taskbar
from bitacora_app.system.watchdogs import FocusWatchdog, WindowWatchdog
from bitacora_app.ui.assets import AssetManager
from bitacora_app.ui.exam_lock_screen import ExamLockScreen
from bitacora_app.ui.login_screen import LoginScreen
from bitacora_app.ui.mini_session_widget import MiniSessionWidget
from bitacora_app.ui.reglamento_screen import ReglamentoScreen
from bitacora_app.ui.waiting_screen import WaitingScreen

TITULO_VENTANA = "Sistema de Acceso Laboratorio"


class KioskoApp:
    def __init__(self, root: tk.Tk):
        K.inicializar_directorios()

        self.root = root
        self.root.title(TITULO_VENTANA)
        self.root.attributes("-fullscreen", True, "-topmost", True)
        self.root.config(bg="#07111f")
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)

        self.logger = BitacoraLogger(K.LOG_ERRORES, K.LOG_EVENTOS)
        self.write_queue = WriteQueue(self.logger)
        self.crypto = CryptoManager(self.logger)
        self.sheets = SheetsService(self.logger)
        self.hostname = self.crypto._hostname

        self.config_manager = ConfigManager(self.sheets, self.logger)
        self.user_repo = UserRepository(self.sheets, self.crypto, self.logger)
        self.bitacora_repo = BitacoraRepository(
            self.crypto, self.write_queue, self.logger, self.hostname
        )
        self.telemetry = TelemetryService(self.logger, self.hostname)

        self.registry_lock = RegistryLock(self.logger)
        self.keyboard_hook = KeyboardHook(self.logger, on_backdoor=self._salir_admin)
        self.process_monitor = ProcessMonitor()
        self.shutdown_listener = ShutdownListener(
            on_shutdown=self.bitacora_repo.registrar_salida_sesion_actual,
            logger=self.logger,
        )

        self.assets = AssetManager(self.sheets, self.logger)
        self._wp = root.winfo_screenwidth()
        self._hp = root.winfo_screenheight()

        # ⚠️ CLAVE DEL FIX: mantiene viva la pantalla actual para que
        # sus imágenes (PhotoImage) no sean destruidas por el garbage
        # collector mientras están en pantalla.
        self._pantalla_actual = None

        self.bitacora_repo.cerrar_sesion_previa_si_existe()
        self.registry_lock.bloquear()
        self.keyboard_hook.instalar()
        self.process_monitor.iniciar()
        self.shutdown_listener.iniciar()
        FocusWatchdog(root, TITULO_VENTANA, lambda: self.keyboard_hook.bloqueo_activo).iniciar()
        WindowWatchdog(root).iniciar()
        self.telemetry.iniciar_en_hilo()

        threading.Thread(
            target=self.assets.generar_fondos, args=(self._wp, self._hp), daemon=True
        ).start()
        self.user_repo.cargar_en_hilo()

        self.state_machine = KioskoStateMachine(
            self.config_manager, self.logger, root,
            callbacks={
                K.NIVEL_LOGIN: self._flujo_nivel_1,
                K.NIVEL_SOLO_REGLAMENTO: self._flujo_nivel_2,
                K.NIVEL_DESACTIVADO: self._flujo_nivel_3,
                K.NIVEL_BLOQUEO_ABSOLUTO: self._flujo_nivel_4,
            },
        )
        threading.Thread(target=self.state_machine.iniciar, daemon=True).start()

    # ── Flujos por nivel ────────────────────────────────

    def _flujo_nivel_1(self) -> None:
        waiting = WaitingScreen(self.root, self.assets, on_listo=self._mostrar_reglamento_login)
        self._pantalla_actual = waiting
        waiting.mostrar()

    def _mostrar_reglamento_login(self, img) -> None:
        pantalla = ReglamentoScreen(self.root, self.assets, self.hostname)
        self._pantalla_actual = pantalla  # <- se conserva la referencia
        pantalla.mostrar(img, interactivo=True, on_aceptar=self._ir_a_login)

    def _flujo_nivel_2(self) -> None:
        waiting = WaitingScreen(self.root, self.assets, on_listo=self._mostrar_reglamento_bloqueo)
        self._pantalla_actual = waiting
        waiting.mostrar()

    def _mostrar_reglamento_bloqueo(self, img) -> None:
        pantalla = ReglamentoScreen(self.root, self.assets, self.hostname)
        self._pantalla_actual = pantalla
        pantalla.mostrar(img, interactivo=False)

    def _flujo_nivel_3(self) -> None:
        self._salir_silencioso()

    def _flujo_nivel_4(self) -> None:
        pantalla = ExamLockScreen(self.root)
        self._pantalla_actual = pantalla
        pantalla.mostrar()
        self.keyboard_hook.bloqueo_activo = True

    # ── Login ────────────────────────────────────────

    def _ir_a_login(self) -> None:
        pantalla = LoginScreen(
            self.root, self.assets, self.user_repo, self.hostname,
            on_login_exitoso=self._on_login_exitoso,
        )
        self._pantalla_actual = pantalla
        pantalla.mostrar()

    def _on_login_exitoso(self, id_valor: str) -> None:
        self.bitacora_repo.registrar_entrada(id_valor)
        self.user_repo.liberar_cache_tras_login()
        self.keyboard_hook.desactivar_bloqueos()
        self.process_monitor.barra_activa = False
        Taskbar.restaurar()
        self.root.withdraw()
        self._mini_sesion = MiniSessionWidget(id_valor)  # también se conserva
        self._mini_sesion.mostrar()

    # ── Salidas ──────────────────────────────────────

    def _salir_admin(self) -> None:
        self.process_monitor.barra_activa = False
        self.keyboard_hook.desinstalar()
        Taskbar.restaurar()
        self.registry_lock.restaurar()
        self.write_queue.detener()
        try:
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)

    def _salir_silencioso(self) -> None:
        try:
            Taskbar.restaurar()
            self.registry_lock.restaurar()
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)