"""
bitacora_app.core.constants
─────────────────────────────
Rutas, límites y parámetros de red centralizados.
"""

import os
import sys


# ═══════════════════════════════════════════════════
#  RUTAS BASE
# ═══════════════════════════════════════════════════
DATOS_DIR = os.path.join(r"C:\Users\Public\Pictures", "icel")

SUBCARPETAS = (
    "", "db", "logs", "sesiones",
    "bitacora", "reglamento", "telemetria", "fondos",
)


def inicializar_directorios() -> None:
    for sub in SUBCARPETAS:
        os.makedirs(os.path.join(DATOS_DIR, sub), exist_ok=True)


def dato(sub: str, nombre: str) -> str:
    return os.path.join(DATOS_DIR, sub, nombre)


def recurso(nombre: str) -> str:
    """Ruta a un recurso empaquetado (imagen local, etc.)."""
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "resources",
        )
    return os.path.join(base, nombre)


# ── Archivos de datos ───────────────────────────────
ENC_USUARIOS      = dato("db", "usuarios.enc")
ENC_USUARIOS_META = dato("db", "usuarios_meta.json")
CONFIG_LAB_CACHE  = dato("db", "config_laboratorio.json")
SESION_TMP        = dato("sesiones", "sesion_activa.tmp")
IMG_REG_CACHE     = dato("reglamento", "reglamento_offline.png")
LINK_REG_GUARDADO = dato("reglamento", "link_reglamento.txt")
TELEMETRIA_DIR    = dato("telemetria", "")

PNG_FILE      = recurso("0.png")
IMG_REG_LOCAL = recurso("reglamento_offline.png")


def bitacora_csv_path(hostname: str) -> str:
    return dato("bitacora", f"{hostname}_Bitacora.csv")


# ── Fondos personalizables ─────────────────────────
def fondo_cache_path(clave: str) -> str:
    return dato("fondos", f"{clave}.jpg")


def fondo_link_path(clave: str) -> str:
    return dato("fondos", f"{clave}_link.txt")


# ── Logs por día, organizados en carpetas año/mes ───
LOGS_BASE_DIR = dato("logs", "")
LOG_RETENCION_DIAS = 600

VERSION_APP = "6.0"


# ═══════════════════════════════════════════════════
#  GOOGLE SHEETS — un solo spreadsheet, varias pestañas
# ═══════════════════════════════════════════════════
_GS_BASE = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vT30Qa5JJLhBckvEq-n9Ne3c5bQnVmv6ygM"
    "_iVPl-itrfvJ0-J8SyX55sCh5otZ-jge2SLm2dXqADmS"
)

URL_BD_USUARIOS           = _GS_BASE + "/pub?gid=1599522049&single=true&output=csv"
URL_CONFIG_LABORATORIOS   = _GS_BASE + "/pub?gid=1187738980&single=true&output=csv"
URL_RECURSOS_DEPENDENCIAS = _GS_BASE + "/pub?gid=60716561&single=true&output=csv"


# ═══════════════════════════════════════════════════
#  RED
# ═══════════════════════════════════════════════════
REQUEST_TIMEOUT = 8
MAX_REINTENTOS  = 2

SYNC_JITTER_MIN_SEGUNDOS = 0
SYNC_JITTER_MAX_SEGUNDOS = 15


# ═══════════════════════════════════════════════════
#  VALIDACIÓN DE FORMULARIO
# ═══════════════════════════════════════════════════
MAX_ID            = 9
MAX_SEGUNDO_CAMPO = 10

MAX_INTENTOS_LOGIN = 3
REINICIO_DELAY_SEGUNDOS = 5


# ═══════════════════════════════════════════════════
#  NIVELES DE CONTROL (CONFIG_LABORATORIOS)
# ═══════════════════════════════════════════════════
NIVEL_LOGIN            = 1
NIVEL_SOLO_REGLAMENTO  = 2
NIVEL_DESACTIVADO      = 3
NIVEL_BLOQUEO_ABSOLUTO = 4

NIVEL_POR_DEFECTO = NIVEL_LOGIN

POLL_NIVEL4_MIN_SEGUNDOS = 30
POLL_NIVEL4_MAX_SEGUNDOS = 180


# ═══════════════════════════════════════════════════
#  CIERRE DE SESIÓN POR INACTIVIDAD
# ═══════════════════════════════════════════════════
IDLE_TIMEOUT_DEFAULT_MIN = 15
IDLE_CHECK_INTERVAL_SEGUNDOS = 30


# ═══════════════════════════════════════════════════
#  PERFILES DE WINDOWS PERMITIDOS
# ═══════════════════════════════════════════════════
PERFILES_PERMITIDOS = {
    "alumnos", "alumno", "estudiante", "estudiantes",
    "student", "students",
}