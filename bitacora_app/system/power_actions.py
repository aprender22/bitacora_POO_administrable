"""
bitacora_app.system.power_actions
────────────────────────────────────
Reinicio y apagado de PC. Captura el detalle real del error
(código de salida + stderr de shutdown.exe) en vez de solo el tipo
de excepción -- sin esto es imposible diagnosticar por qué falla en
una PC específica. Si el comando de CMD falla, intenta una segunda
vía por API de Windows (ExitWindowsEx) como respaldo: en algunas
PCs restringidas por GPO, el comando de consola está bloqueado pero
el privilegio de apagado sigue asignado al perfil, y esta ruta
alterna puede funcionar donde la primera no. Si la política de
grupo quitó el privilegio de apagado por completo del perfil, ambas
rutas fallarán -- eso ya no se puede resolver desde código sin
permisos de administrador, habría que pedirle a IT que le otorgue
"Apagar el sistema" (SeShutdownPrivilege) al perfil Alumnos.
"""

import ctypes
import subprocess


def _log_fallo(logger, accion: str, exc: Exception) -> None:
    detalle = ""
    if isinstance(exc, subprocess.CalledProcessError):
        detalle = f" (código={exc.returncode}, stderr={exc.stderr!r})"
    logger.error(f"No se pudo {accion} la PC: {type(exc).__name__}{detalle}")


def _shutdown_cmd(bandera: str, delay_seg: int, logger, accion: str) -> bool:
    try:
        subprocess.run(
            ["shutdown", bandera, "/f", "/t", str(delay_seg)],
            creationflags=subprocess.CREATE_NO_WINDOW,
            capture_output=True, text=True, check=True,
        )
        return True
    except subprocess.CalledProcessError as exc:
        if exc.returncode == 1190:
            # "Ya se programó un cierre del sistema" -- un intento
            # ANTERIOR ya tuvo éxito y sigue contando su temporizador.
            # No es un fallo real: no hay que reintentar por WinAPI.
            logger.evento(
                f"{accion.capitalize()}: ya había una operación en curso "
                f"(código 1190) -- se ignora, el apagado/reinicio anterior "
                f"sigue en marcha"
            )
            return True
        _log_fallo(logger, accion, exc)
        return False
    except Exception as exc:
        _log_fallo(logger, accion, exc)
        return False

def _shutdown_api(tipo: str, logger, accion: str) -> bool:
    try:
        advapi32 = ctypes.windll.advapi32
        kernel32 = ctypes.windll.kernel32
        user32 = ctypes.windll.user32

        TOKEN_ADJUST_PRIVILEGES = 0x0020
        TOKEN_QUERY = 0x0008
        SE_PRIVILEGE_ENABLED = 0x0002

        class LUID(ctypes.Structure):
            _fields_ = [("LowPart", ctypes.c_ulong), ("HighPart", ctypes.c_long)]

        class LUID_AND_ATTRIBUTES(ctypes.Structure):
            _fields_ = [("Luid", LUID), ("Attributes", ctypes.c_ulong)]

        class TOKEN_PRIVILEGES(ctypes.Structure):
            _fields_ = [("PrivilegeCount", ctypes.c_ulong),
                        ("Privileges", LUID_AND_ATTRIBUTES * 1)]

        hToken = ctypes.c_void_p()
        advapi32.OpenProcessToken(
            kernel32.GetCurrentProcess(),
            TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
            ctypes.byref(hToken),
        )

        luid = LUID()
        advapi32.LookupPrivilegeValueW(None, "SeShutdownPrivilege", ctypes.byref(luid))

        tp = TOKEN_PRIVILEGES()
        tp.PrivilegeCount = 1
        tp.Privileges[0] = LUID_AND_ATTRIBUTES(luid, SE_PRIVILEGE_ENABLED)

        advapi32.AdjustTokenPrivileges(hToken, False, ctypes.byref(tp), 0, None, None)
        err = kernel32.GetLastError()
        if err != 0:
            raise OSError(f"AdjustTokenPrivileges falló, error={err}")

        EWX_SHUTDOWN = 0x00000001
        EWX_REBOOT = 0x00000002
        EWX_FORCE = 0x00000004
        flag = EWX_REBOOT if tipo == "reiniciar" else EWX_SHUTDOWN

        ok = user32.ExitWindowsEx(flag | EWX_FORCE, 0)
        if not ok:
            raise OSError(f"ExitWindowsEx falló, error={kernel32.GetLastError()}")
        return True
    except Exception as exc:
        _log_fallo(logger, f"{accion} (vía WinAPI)", exc)
        return False


def reiniciar_pc(logger, delay_seg: int = 5) -> bool:
    if _shutdown_cmd("/r", delay_seg, logger, "reiniciar"):
        logger.evento(f"Reinicio de PC solicitado (en {delay_seg}s)")
        return True
    logger.evento("shutdown.exe falló, reintentando reinicio vía WinAPI...")
    if _shutdown_api("reiniciar", logger, "reiniciar"):
        logger.evento("Reinicio de PC ejecutado vía WinAPI")
        return True
    return False


def apagar_pc(logger, delay_seg: int = 5) -> bool:
    if _shutdown_cmd("/s", delay_seg, logger, "apagar"):
        logger.evento(f"Apagado de PC solicitado (en {delay_seg}s)")
        return True
    logger.evento("shutdown.exe falló, reintentando apagado vía WinAPI...")
    if _shutdown_api("apagar", logger, "apagar"):
        logger.evento("Apagado de PC ejecutado vía WinAPI")
        return True
    return False