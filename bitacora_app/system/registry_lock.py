"""
bitacora_app.system.registry_lock
──────────────────────────────────
Bloqueo de Administrador de Tareas y CMD vía winreg (sin admin,
sin subprocess). Idéntico a v5.1.
"""

import winreg

_REG_POLICIES = r"Software\Microsoft\Windows\CurrentVersion\Policies\System"
_REG_CMD = r"Software\Policies\Microsoft\Windows\System"


class RegistryLock:
    def __init__(self, logger):
        self._log = logger

    def bloquear(self) -> None:
        for path, name, val in (
            (_REG_POLICIES, "DisableTaskMgr", 1),
            (_REG_CMD, "DisableCMD", 2),
        ):
            try:
                key = winreg.CreateKeyEx(
                    winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE
                )
                winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, val)
                winreg.CloseKey(key)
            except Exception as exc:
                self._log.error(f"Bloqueo registro: {type(exc).__name__}")

    def restaurar(self) -> None:
        for path, name in ((_REG_POLICIES, "DisableTaskMgr"), (_REG_CMD, "DisableCMD")):
            try:
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE
                )
                winreg.DeleteValue(key, name)
                winreg.CloseKey(key)
            except Exception:
                pass