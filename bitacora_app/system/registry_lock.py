"""
bitacora_app.system.registry_lock
──────────────────────────────────
Bloqueo por registro, sin admin. Incluye:
- Task Manager y CMD (ya existía)
- Bloquear PC y Cambiar contraseña, para reducir las opciones
  visibles en la pantalla de Ctrl+Alt+Del (esa pantalla en sí
  NUNCA se puede evitar -- es una protección de Windows a nivel
  kernel, imposible de interceptar desde una app de usuario)
- Atajo de teclado de Sticky Keys / Filter Keys / Toggle Keys
  (Shift x5, Shift x8, Num Lock 5seg) -- esto vive en una rama de
  registro distinta (Accessibility), no en Policies\\System
"""

import winreg

_REG_POLICIES = r"Software\Microsoft\Windows\CurrentVersion\Policies\System"
_REG_CMD = r"Software\Policies\Microsoft\Windows\System"
_REG_STICKY = r"Control Panel\Accessibility\StickyKeys"
_REG_FILTER = r"Control Panel\Accessibility\FilterKeys"
_REG_TOGGLE = r"Control Panel\Accessibility\ToggleKeys"


class RegistryLock:
    def __init__(self, logger):
        self._log = logger

    def bloquear(self) -> None:
        for path, name, val in (
            (_REG_POLICIES, "DisableTaskMgr", 1),
            (_REG_POLICIES, "DisableLockWorkstation", 1),
            (_REG_POLICIES, "DisableChangePassword", 1),
            (_REG_CMD, "DisableCMD", 2),
        ):
            self._set_dword(path, name, val)

        # Desactiva el ATAJO de teclado de estas 3 funciones de
        # accesibilidad (Shift x5, Shift x8, Num Lock 5s). Los
        # valores "506"/"122"/"58" son los publicados oficialmente
        # por Microsoft para desactivar el hotkey sin quitar la
        # función en sí (por si algún alumno sí la necesita desde
        # el Panel de Accesibilidad).
        self._set_string(_REG_STICKY, "Flags", "506")
        self._set_string(_REG_FILTER, "Flags", "122")
        self._set_string(_REG_TOGGLE, "Flags", "58")

    def restaurar(self) -> None:
        for path, name in (
            (_REG_POLICIES, "DisableTaskMgr"),
            (_REG_POLICIES, "DisableLockWorkstation"),
            (_REG_POLICIES, "DisableChangePassword"),
            (_REG_CMD, "DisableCMD"),
        ):
            self._delete_value(path, name)

        # Regresa los valores de accesibilidad a su default de Windows
        self._set_string(_REG_STICKY, "Flags", "510")
        self._set_string(_REG_FILTER, "Flags", "126")
        self._set_string(_REG_TOGGLE, "Flags", "62")

    # ── Helpers ──────────────────────────────────────

    def _set_dword(self, path: str, name: str, val: int) -> None:
        try:
            key = winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE
            )
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, val)
            winreg.CloseKey(key)
        except Exception as exc:
            self._log.error(f"Registro DWORD {name}: {type(exc).__name__}")

    def _set_string(self, path: str, name: str, val: str) -> None:
        try:
            key = winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE
            )
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, val)
            winreg.CloseKey(key)
        except Exception as exc:
            self._log.error(f"Registro string {name}: {type(exc).__name__}")

    def _delete_value(self, path: str, name: str) -> None:
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE
            )
            winreg.DeleteValue(key, name)
            winreg.CloseKey(key)
        except Exception:
            pass