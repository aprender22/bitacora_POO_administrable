"""
bitacora_app.system.keyboard_hook
────────────────────────────────────
Hook de teclado low-level: bloquea Alt+Tab, Win, Ctrl+Esc, flechas
+ Win, etc. mientras el bloqueo esté activo, y SIEMPRE escucha el
backdoor Ctrl+Alt+Shift+F+9 (nunca se desactiva, ni en Nivel 4).
"""

import ctypes
import threading
from ctypes import wintypes


class KeyboardHook:
    def __init__(self, logger, on_backdoor):
        """
        on_backdoor: callback sin argumentos, se ejecuta cuando se
        detecta Ctrl+Alt+Shift+F+9. Debe estar SIEMPRE activo,
        sin importar el nivel actual del kiosko.
        """
        self._log = logger
        self._on_backdoor = on_backdoor
        self._hook_handle = None
        self._hook_proc = None
        self.bloqueo_activo = False  # True en niveles 1/2/4, False al salir a admin

    def instalar(self) -> None:
        try:
            WH_KEYBOARD_LL = 13
            u32 = ctypes.WinDLL("user32", use_last_error=True)
            VK = {
                "TAB": 0x09, "F4": 0x73, "LWIN": 0x5B, "RWIN": 0x5C,
                "ALT": 0x12, "ESC": 0x1B, "CTRL": 0x11, "SHIFT": 0x10,
            }
            BLOQ = {VK["TAB"], VK["F4"], 0x44, 0x46, 0x4C, 0x45, 0x25, 0x26, 0x27, 0x28}
            _bd = {"ctrl": False, "alt": False, "shift": False, "f": False, "9": False}

            class KBDLL(ctypes.Structure):
                _fields_ = [
                    ("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                    ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
                ]

            HOOKPROC = ctypes.WINFUNCTYPE(
                ctypes.c_long, ctypes.c_int, wintypes.WPARAM, ctypes.POINTER(KBDLL)
            )

            @HOOKPROC
            def _proc(n, wp, lp):
                if n >= 0:
                    vk = lp.contents.vkCode
                    down = wp in (0x0100, 0x0104)
                    if vk in (0x11, 0xA2, 0xA3):
                        _bd["ctrl"] = down
                    elif vk in (0x12, 0xA4, 0xA5):
                        _bd["alt"] = down
                    elif vk in (0x10, 0xA0, 0xA1):
                        _bd["shift"] = down
                    elif vk == 0x46:
                        _bd["f"] = down
                    elif vk == 0x39:
                        _bd["9"] = down

                    # Backdoor: SIEMPRE se evalúa, sin importar bloqueo_activo
                    if all(_bd.values()):
                        for k in _bd:
                            _bd[k] = False
                        self._on_backdoor()
                        return 1

                    if self.bloqueo_activo:
                        lw = u32.GetAsyncKeyState(VK["LWIN"]) & 0x8000
                        rw = u32.GetAsyncKeyState(VK["RWIN"]) & 0x8000
                        if vk in BLOQ and (lw or rw):
                            return 1
                        alt = u32.GetAsyncKeyState(VK["ALT"]) & 0x8000
                        if vk in (VK["TAB"], VK["F4"]) and alt:
                            return 1
                        ctrl = u32.GetAsyncKeyState(VK["CTRL"]) & 0x8000
                        if vk == VK["ESC"] and ctrl:
                            return 1
                        if vk in (VK["LWIN"], VK["RWIN"]):
                            return 1
                return u32.CallNextHookEx(self._hook_handle, n, wp, lp)

            self._hook_proc = _proc
            self._hook_handle = u32.SetWindowsHookExW(WH_KEYBOARD_LL, _proc, None, 0)
            self.bloqueo_activo = True

            def _loop():
                msg = wintypes.MSG()
                while True:
                    r = u32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                    if r > 0:
                        u32.TranslateMessage(ctypes.byref(msg))
                        u32.DispatchMessageW(ctypes.byref(msg))
                    elif r == 0:
                        break

            threading.Thread(target=_loop, daemon=True).start()
        except Exception as exc:
            self._log.error(f"Hook teclado: {type(exc).__name__}")

    def desactivar_bloqueos(self) -> None:
        """Se usa tras un login exitoso: deja de bloquear teclas, pero
        el backdoor sigue escuchando (el hook completo sigue instalado)."""
        self.bloqueo_activo = False

    def desinstalar(self) -> None:
        """Solo se llama al SALIR de la app completamente (modo admin)."""
        self.bloqueo_activo = False
        if self._hook_handle:
            try:
                ctypes.windll.user32.UnhookWindowsHookEx(self._hook_handle)
            except Exception:
                pass
            self._hook_handle = None