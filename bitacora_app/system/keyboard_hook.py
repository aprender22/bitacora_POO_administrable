"""
bitacora_app.system.keyboard_hook
────────────────────────────────────
Hook de teclado low-level. Bloquea (mientras bloqueo_activo=True):
  Alt+Tab, Alt+F4, Alt+Esc, Alt+Space, Alt+Enter, Ctrl+Esc,
  Ctrl+Shift+Esc, tecla de menú contextual, cualquier combinación
  con la tecla Windows (se bloquea la tecla Win en sí, lo que
  automáticamente cubre Win+R/U/X/P/K/A/N/D/E/L sin necesidad de
  listarlas una por una).

Backdoor: SIEMPRE activo, sin importar bloqueo_activo. Requiere
10 teclas simultáneas (Ctrl + Alt + Shift + F1 a F7) -- deliberadamente
imposible de presionar por accidente, requiere ambas manos cubriendo
casi todo el teclado a propósito.
"""

import ctypes
import threading
from ctypes import wintypes

# Backdoor: Ctrl + Alt + Shift + F1..F7 = 10 teclas
_BACKDOOR_COMBO = frozenset({
    0x11, 0x12, 0x10,          # CTRL, ALT, SHIFT (genéricos)
    0x70, 0x71, 0x72, 0x73, 0x74, 0x75, 0x76,  # F1-F7
})


class KeyboardHook:
    def __init__(self, logger, on_backdoor):
        self._log = logger
        self._on_backdoor = on_backdoor
        self._hook_handle = None
        self._hook_proc = None
        self.bloqueo_activo = False

    def instalar(self) -> None:
        try:
            WH_KEYBOARD_LL = 13
            u32 = ctypes.WinDLL("user32", use_last_error=True)

            VK = {
                "TAB": 0x09, "F4": 0x73, "LWIN": 0x5B, "RWIN": 0x5C,
                "ALT": 0x12, "ESC": 0x1B, "CTRL": 0x11, "SHIFT": 0x10,
                "SPACE": 0x20, "RETURN": 0x0D, "APPS": 0x5D,
            }
            # Win+D/F/L/E + flechas (snap de ventanas)
            BLOQ_WIN = {VK["TAB"], VK["F4"], 0x44, 0x46, 0x4C, 0x45, 0x25, 0x26, 0x27, 0x28}

            teclas_presionadas: set[int] = set()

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

                    if down:
                        teclas_presionadas.add(vk)
                    else:
                        teclas_presionadas.discard(vk)

                    # ── Backdoor: SIEMPRE se evalúa, sin importar bloqueo ──
                    if _BACKDOOR_COMBO.issubset(teclas_presionadas):
                        teclas_presionadas.clear()
                        self._on_backdoor()
                        return 1

                    if self.bloqueo_activo:
                        lw = u32.GetAsyncKeyState(VK["LWIN"]) & 0x8000
                        rw = u32.GetAsyncKeyState(VK["RWIN"]) & 0x8000
                        alt = u32.GetAsyncKeyState(VK["ALT"]) & 0x8000
                        ctrl = u32.GetAsyncKeyState(VK["CTRL"]) & 0x8000
                        shift = u32.GetAsyncKeyState(VK["SHIFT"]) & 0x8000

                        if vk in BLOQ_WIN and (lw or rw):
                            return 1
                        if vk in (VK["TAB"], VK["F4"]) and alt:
                            return 1
                        if vk == VK["ESC"] and alt:                 # Alt+Esc
                            return 1
                        if vk == VK["SPACE"] and alt:                # Alt+Space
                            return 1
                        if vk == VK["RETURN"] and alt:               # Alt+Enter
                            return 1
                        if vk == VK["ESC"] and ctrl:                 # Ctrl+Esc
                            return 1
                        if vk == VK["ESC"] and ctrl and shift:       # Ctrl+Shift+Esc
                            return 1
                        if vk == VK["APPS"]:                          # tecla de menú contextual
                            return 1
                        if vk in (VK["LWIN"], VK["RWIN"]):            # cualquier combo con Win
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
        self.bloqueo_activo = False

    def desinstalar(self) -> None:
        self.bloqueo_activo = False
        if self._hook_handle:
            try:
                ctypes.windll.user32.UnhookWindowsHookEx(self._hook_handle)
            except Exception:
                pass
            self._hook_handle = None