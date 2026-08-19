"""
bitacora_app.system.power_manager
────────────────────────────────────
Reinicio controlado del sistema, usado SOLO al salir de Nivel 4
(examen) cuando se detecta que el laboratorio fue liberado. No
requiere privilegios de administrador en la mayoría de los casos:
el privilegio de reinicio (SeShutdownPrivilege) está otorgado por
defecto al grupo "Usuarios" en estaciones de trabajo Windows,
salvo que una Política de Grupo lo restrinja explícitamente.

Si el comando falla (por permisos, política de grupo, etc.), se
reporta el error y el llamador debe usar un plan B (transición
en vivo sin reiniciar) — este módulo NUNCA deja la PC bloqueada
por un fallo aquí.
"""

import subprocess


class PowerManager:
    def __init__(self, logger):
        self._log = logger

    def reiniciar(self, segundos: int, motivo: str) -> bool:
        """
        Devuelve True si el reinicio se programó correctamente,
        False si falló (el llamador debe manejar el respaldo).
        """
        try:
            subprocess.run(
                ["shutdown", "/r", "/t", str(segundos), "/c", motivo],
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            self._log.evento(f"Reinicio programado en {segundos}s: {motivo}")
            return True
        except Exception as exc:
            self._log.error(f"No se pudo programar reinicio: {type(exc).__name__}")
            return False

    def cancelar_reinicio_pendiente(self) -> None:
        """Por si se necesita abortar un reinicio ya programado."""
        try:
            subprocess.run(["shutdown", "/a"], creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception:
            pass