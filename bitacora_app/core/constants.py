"""
bitacora_app.core.constants
─────────────────────────────
Rutas, límites y parámetros de red centralizados.

IMPORTANTE: los valores de rutas, timeouts y reintentos son
IDÉNTICOS a los de v5.1 (ya validados en ~100 PCs con HDD).
No se optimiza ni se reinterpreta nada aquí, solo se centraliza.
"""

import os
import sys


# ═══════════════════════════════════════════════════
#  RUTAS BASE
# ═══════════════════════════════════════════════════
# Se mantiene Public\Pictures: es escribible sin permisos de
# administrador en Windows 10/11, requisito no negociable.
DATOS_DIR = os.path.join(r"C:\Users\Public\Pictures", "icel")

SUBCARPETAS = (
    "", "db", "logs", "sesiones",
    "bitacora", "reglamento", "telemetria", "fondos",  # + fondos (v6.0)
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
        # bitacora_app/core/constants.py -> sube 2 niveles -> bitacora_app/resources/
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
LOG_ERRORES       = dato("logs", "errores.log")
LOG_EVENTOS       = dato("logs", "eventos.log")
IMG_REG_CACHE     = dato("reglamento", "reglamento_offline.png")
LINK_REG_GUARDADO = dato("reglamento", "link_reglamento.txt")
TELEMETRIA_DIR    = dato("telemetria", "")

PNG_FILE      = recurso("0.png")
IMG_REG_LOCAL = recurso("reglamento_offline.png")


def bitacora_csv_path(hostname: str) -> str:
    return dato("bitacora", f"{hostname}_Bitacora.csv")


# ═══════════════════════════════════════════════════
#  GOOGLE SHEETS — un solo spreadsheet, 4 pestañas
# ═══════════════════════════════════════════════════
_GS_BASE = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vT30Qa5JJLhBckvEq-n9Ne3c5bQnVmv6ygM"
    "_iVPl-itrfvJ0-J8SyX55sCh5otZ-jge2SLm2dXqADmS"
)

URL_BD_USUARIOS           = _GS_BASE + "/pub?gid=2507526&single=true&output=csv"
URL_CONFIG_LABORATORIOS   = _GS_BASE + "/pub?gid=1187738980&single=true&output=csv"
URL_RECURSOS_DEPENDENCIAS = _GS_BASE + "/pub?gid=60716561&single=true&output=csv"
# gid=1645893434 (TELEMETRIA_DIARIA) NO se consulta desde el código:
# telemetría 100% local en v6.0, se retoma en fase futura.


# ═══════════════════════════════════════════════════
#  RED
# ═══════════════════════════════════════════════════
REQUEST_TIMEOUT = 10
MAX_REINTENTOS  = 3

# Jitter de sincronización: al arrancar, cada PC espera un retraso
# aleatorio antes de consultar Sheets, para no golpear la red con
# ~100 peticiones simultáneas si todo el laboratorio enciende a
# la misma hora (ej. 8:00 AM en punto).
SYNC_JITTER_MIN_SEGUNDOS = 0
SYNC_JITTER_MAX_SEGUNDOS = 45


# ═══════════════════════════════════════════════════
#  VALIDACIÓN DE FORMULARIO
# ═══════════════════════════════════════════════════
# Alumnos y profesores comparten formato: 9 dígitos de ID
# (matrícula o número de empleado) + 10 caracteres en el
# segundo campo (CURP o número de empleado, según el tipo).
MAX_ID            = 9
MAX_SEGUNDO_CAMPO = 10


# ═══════════════════════════════════════════════════
#  NIVELES DE CONTROL (CONFIG_LABORATORIOS)
# ═══════════════════════════════════════════════════
NIVEL_LOGIN            = 1  # Formulario normal ID/CURP-empleado
NIVEL_SOLO_REGLAMENTO  = 2  # Bloqueo con reglamento/avisos, sin login
NIVEL_DESACTIVADO      = 3  # App se cierra/minimiza, libera la PC
NIVEL_BLOQUEO_ABSOLUTO = 4  # Modo examen: bloqueo total, solo backdoor

NIVEL_POR_DEFECTO = NIVEL_LOGIN

# Mientras el nivel activo sea 4, se revisa cada 5 min si cambió
# (para no requerir reinicio manual al terminar un examen).
POLL_NIVEL4_SEGUNDOS = 300

# ── Fondos personalizables ─────────────────────────
FONDOS_DIR = dato("fondos", "")


def fondo_cache_path(clave: str) -> str:
    return dato("fondos", f"{clave}.jpg")


def fondo_link_path(clave: str) -> str:
    return dato("fondos", f"{clave}_link.txt")