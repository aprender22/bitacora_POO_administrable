"""
Bitácora v6.0 — Punto de entrada único.
Solo se ejecuta bajo el perfil de Windows "Alumnos" (o sinónimos
en constants.PERFILES_PERMITIDOS). En cualquier otro perfil
(ej. "ICEL", el administrativo), se cierra de inmediato y en
silencio, sin crear ninguna ventana ni dejar rastro visible.
"""

import sys
import tkinter as tk

from bitacora_app.app import KioskoApp
from bitacora_app.system.single_instance import asegurar_instancia_unica
from bitacora_app.system.user_check import es_perfil_permitido, obtener_usuario_actual


def main() -> None:
    if not es_perfil_permitido():
        # Silencioso a propósito: no se debe notar ningún indicio de
        # la app en perfiles administrativos como "ICEL".
        sys.exit(0)

    asegurar_instancia_unica()
    root = tk.Tk()
    KioskoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()