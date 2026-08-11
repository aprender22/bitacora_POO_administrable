"""
Bitácora v6.0 — Punto de entrada único.
"""

import tkinter as tk

from bitacora_app.app import KioskoApp
from bitacora_app.system.single_instance import asegurar_instancia_unica


def main() -> None:
    asegurar_instancia_unica()
    root = tk.Tk()
    KioskoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()