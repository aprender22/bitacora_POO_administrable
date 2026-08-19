"""
bitacora_app.system.user_check
─────────────────────────────────
Verifica que la app solo corra bajo el perfil de Windows destinado
a alumnos (nunca en el perfil administrativo "ICEL" u otro). Se
llama ANTES de crear cualquier ventana -- si el perfil no coincide,
la app debe cerrarse en silencio, sin dejar ningún rastro visible.
"""

import getpass
import os

from bitacora_app.core import constants as K


def obtener_usuario_actual() -> str:
    try:
        return getpass.getuser().strip()
    except Exception:
        return os.environ.get("USERNAME", "").strip()


def es_perfil_permitido() -> bool:
    usuario = obtener_usuario_actual().lower()
    return usuario in K.PERFILES_PERMITIDOS