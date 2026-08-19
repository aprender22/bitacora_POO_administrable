"""
bitacora_app.app
───────────────────
Orquestador principal.
"""

import sys
import threading
import tkinter as tk
from datetime import date

from bitacora_app.system.time_change_watcher import TimeChangeWatcher
from bitacora_app.core import constants as K
from bitacora_app.core.config_manager import ConfigManager
from bitacora_app.core.crypto_manager import CryptoManager
from bitacora_app.core.log_rotator import preparar_carpetas_anio, limpiar_logs_antiguos
from bitacora_app.core.state_machine import KioskoStateMachine
from bitacora_app.core.write_queue import WriteQueue
from bitacora_app.logging_.logger import BitacoraLogger
from bitacora_app.services.bitacora_repository import BitacoraRepository
from bitacora_app.services.sheets_service import SheetsService
from bitacora_app.services.telemetry_service import TelemetryService
from bitacora_app.services.user_repository import UserRepository
from bitacora_app.system.idle_watcher import IdleWatcher
from bitacora_app.system.keyboard_hook import KeyboardHook
from bitacora_app.system.power_actions import reiniciar_pc, apagar_pc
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
        preparar_carpetas_anio(K.LOGS_BASE_DIR, date.today().year)
        _logs_eliminados = limpiar_logs_antiguos(K.LOGS_BASE_DIR, K.LOG_RETENCION_DIAS)

        self.root = root
        self.root.title(TITULO_VENTANA)
        self.root.attributes("-fullscreen", True, "-topmost", True)
        self.root.config(bg="#07111f")
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)

        self.logger = BitacoraLogger(K.LOGS_BASE_DIR)

        # Ícono de la app (root + todos los Toplevel futuros).
        try:
            self._icono_app = tk.PhotoImage(file=K.PNG_FILE)
            self.root.iconphoto(True, self._icono_app)
        except Exception as exc:
            self.logger.error(f"Icono app: {type(exc).__name__}")

        self.write_queue = WriteQueue(self.logger)
        self.crypto = CryptoManager(self.logger)
        self.sheets = SheetsService(self.logger)
        self.hostname = self.crypto._hostname

        self.logger.evento(f"Bitácora v{K.VERSION_APP} iniciando en {self.hostname}")
        if _logs_eliminados:
            self.logger.evento(
                f"Limpieza de logs: {_logs_eliminados} archivo(s) eliminado(s) "
                f"(>{K.LOG_RETENCION_DIAS} días)"
            )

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

        self._pantalla_actual = None
        self._mini_sesion = None
        self.idle_watcher = None

        self._detener_watchdogs = threading.Event()

        self._mostrar_pantalla_inicial()
        self.root.bind_all("<Button-3>", lambda e: "break")

        self.bitacora_repo.cerrar_sesion_previa_si_existe()
        self.registry_lock.bloquear()
        self.keyboard_hook.instalar()
        self.process_monitor.iniciar()
        self.shutdown_listener.iniciar()
        self.time_watcher = TimeChangeWatcher(self.logger)
        self.time_watcher.iniciar()
        FocusWatchdog(
            root, TITULO_VENTANA,
            lambda: self.keyboard_hook.bloqueo_activo,
            self._detener_watchdogs,
        ).iniciar()
        WindowWatchdog(root, self._detener_watchdogs).iniciar()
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

    # ── Pantalla inicial (feedback inmediato) ────────────

    def _mostrar_pantalla_inicial(self) -> None:
        canvas = tk.Canvas(self.root, bg="#07111f", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        wp = self.root.winfo_screenwidth()
        hp = self.root.winfo_screenheight()
        canvas.create_text(
            wp // 2, hp // 2,
            text="Iniciando sistema…",
            font=("Segoe UI Light", 28, "italic"),
            fill="#00c8f0",
        )
        self.root.update()

    # ── Flujos por nivel ────────────────────────────────

    def _flujo_nivel_1(self) -> None:
        waiting = WaitingScreen(self.root, self.assets, on_listo=self._mostrar_reglamento)
        self._pantalla_actual = waiting
        waiting.mostrar()

    def _mostrar_reglamento(self, img) -> None:
        pantalla = ReglamentoScreen(self.root, self.assets, self.hostname)
        self._pantalla_actual = pantalla
        pantalla.mostrar(img, interactivo=True, on_aceptar=self._ir_a_login)

    def _flujo_nivel_2(self) -> None:
        waiting = WaitingScreen(self.root, self.assets, on_listo=self._mostrar_reglamento_libre)
        self._pantalla_actual = waiting
        waiting.mostrar()

    def _mostrar_reglamento_libre(self, img) -> None:
        pantalla = ReglamentoScreen(self.root, self.assets, self.hostname)
        self._pantalla_actual = pantalla
        pantalla.mostrar(img, interactivo=True, on_aceptar=self._salir_silencioso)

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
            on_limite_intentos=self._reiniciar_por_intentos_fallidos,
        )
        self._pantalla_actual = pantalla
        pantalla.mostrar()

    def _reiniciar_por_intentos_fallidos(self) -> None:
        self.logger.evento("Reinicio de PC por límite de intentos fallidos de login")
        reiniciar_pc(self.logger, K.REINICIO_DELAY_SEGUNDOS)

    def _on_login_exitoso(self, id_valor: str) -> None:
        self.bitacora_repo.registrar_entrada(id_valor)
        self.keyboard_hook.desactivar_bloqueos()
        self.process_monitor.barra_activa = False
        Taskbar.restaurar()
        self.root.withdraw()

        self._mini_sesion = MiniSessionWidget(
            id_valor,
            on_cerrar=lambda: self._finalizar_sesion("manual"),
            on_apagar=self._apagar_solicitado_por_alumno,
        )
        self._mini_sesion.mostrar()

        cfg = self.config_manager.obtener_config_actual()
        minutos = cfg.inactividad_min if cfg else K.IDLE_TIMEOUT_DEFAULT_MIN
        if minutos > 0:
            self.idle_watcher = IdleWatcher(
                minutos_limite=minutos,
                on_timeout=lambda: self._finalizar_sesion("inactividad"),
                logger=self.logger,
                root=self.root,
            )
            self.idle_watcher.iniciar()

    def _finalizar_sesion(self, motivo: str) -> None:
        self.bitacora_repo.registrar_salida_sesion_actual()
        self.logger.evento(f"Sesión finalizada ({motivo})")

        if self.idle_watcher:
            self.idle_watcher.detener()
            self.idle_watcher = None
        if self._mini_sesion:
            self._mini_sesion.cerrar()
            self._mini_sesion = None

        self.keyboard_hook.bloqueo_activo = True
        self.process_monitor.barra_activa = True
        Taskbar.ocultar()
        self.root.deiconify()
        self.root.attributes("-fullscreen", True, "-topmost", True)
        self._flujo_nivel_1()

    def _apagar_solicitado_por_alumno(self) -> None:
        self.bitacora_repo.registrar_salida_sesion_actual()
        self.user_repo.refrescar_cache_disco_best_effort()
        self.logger.evento("Apagado de PC solicitado por el alumno desde el widget")

        if self.idle_watcher:
            self.idle_watcher.detener()
            self.idle_watcher = None

        self._detener_watchdogs.set()
        try:
            Taskbar.restaurar()
            self.registry_lock.restaurar()
        except Exception:
            pass

        exito = apagar_pc(self.logger, K.REINICIO_DELAY_SEGUNDOS)
        if not exito:
            self.logger.error(
                "Apagado solicitado por alumno FALLÓ -- revisar permisos "
                "de shutdown (SeShutdownPrivilege) en esta PC"
            )
            if self._mini_sesion:
                self._mini_sesion.mostrar_error_apagado()

    # ── Salidas ──────────────────────────────────────

    def _salir_admin(self) -> None:
        self._detener_watchdogs.set()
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
        self._detener_watchdogs.set()
        try:
            Taskbar.restaurar()
            self.registry_lock.restaurar()
        except Exception:
            pass
        try:
            self.root.attributes("-fullscreen", False)
            self.root.attributes("-topmost", False)
            self.root.attributes("-alpha", 0)
            self.root.withdraw()
            self.root.update()
        except Exception:
            pass
        self.root.after(120, self._cerrar_definitivo)

    def _cerrar_definitivo(self) -> None:
        try:
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)