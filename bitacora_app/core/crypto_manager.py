"""
bitacora_app.core.crypto_manager
───────────────────────────────────
Cifrado AES-256-GCM con clave derivada de hardware + hashing
SHA-256 con salt fijo, para el ID (matrícula/núm. empleado) y
el segundo campo (CURP/núm. empleado). Comportamiento idéntico
a v5.1, convertido a clase con la clave cacheada en instancia
en vez de variable global.

⚠️ _SEMILLA y _SALT de abajo son valores actualizados de "V51"
a "V60" siguiendo el mismo patrón. Si ya definieron otros
valores específicos para v6.0, reemplázalos aquí antes de
desplegar — cambiar la semilla no rompe nada crítico (el .enc
se regenera solo en el siguiente arranque con internet), pero
conviene que las ~100 PCs arranquen con el mismo valor desde
el día uno para evitar descargas redundantes de más.
"""

import hashlib
import os
import platform
import socket
import uuid

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


class CryptoManager:
    _SEMILLA: bytes = b"KioskoICEL_V60_AES_KEY_2026"
    _SALT: bytes = b"puntoicel_2026_informatica_V60_salt"

    def __init__(self, logger, hostname: str | None = None):
        self._logger = logger
        self._hostname = hostname or socket.gethostname()
        self._aes_key_cache: bytes | None = None

    # ── Clave AES ────────────────────────────────────

    def _obtener_id_hardware(self) -> bytes:
        try:
            nid = platform.node()
            if nid:
                return nid.encode("utf-8")
        except Exception:
            pass
        try:
            mac = uuid.getnode()
            if mac:
                return str(mac).encode("utf-8")
        except Exception:
            pass
        return self._hostname.encode("utf-8")

    def _obtener_clave_aes(self) -> bytes:
        if self._aes_key_cache is not None:
            return self._aes_key_cache
        mat = (
            self._SEMILLA
            + self._obtener_id_hardware()
            + self._hostname.encode("utf-8")
        )
        self._aes_key_cache = hashlib.sha256(mat).digest()
        return self._aes_key_cache

    # ── Cifrado AES-256-GCM ────────────────────────────

    def cifrar_bytes(self, datos: bytes) -> bytes:
        if not HAS_CRYPTO:
            self._logger.error("CRITICAL: cryptography no disponible")
            return datos
        key = self._obtener_clave_aes()
        nonce = os.urandom(12)
        return nonce + AESGCM(key).encrypt(nonce, datos, None)

    def descifrar_bytes(self, blob: bytes) -> bytes:
        if not HAS_CRYPTO:
            return blob
        if len(blob) < 12:
            raise ValueError("Archivo .enc corrupto")
        key = self._obtener_clave_aes()
        return AESGCM(key).decrypt(blob[:12], blob[12:], None)

    # ── Hashing (ID + segundo campo) ────────────────────

    def generar_hash(self, id_valor: str, segundo_campo: str) -> str:
        raw = (
            self._SALT
            + id_valor.upper().encode()
            + b":"
            + segundo_campo.upper().encode()
        )
        return hashlib.sha256(raw).hexdigest()