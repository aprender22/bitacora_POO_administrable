"""
bitacora_app.services.user_repository
─────────────────────────────────────
Carga BD_USUARIOS (alumnos + profesores) en memoria como hashes,
respetando el filtro de `estatus`. Cifra/descifra el cache local.

Encabezados aceptados (case-insensitive, por coincidencia parcial):
  - ID:            "id"
  - Segundo campo: "clave", "segundo_campo" o "curp"
  - Estatus:       "estatus" (opcional; vacío = activo)
"""

from __future__ import annotations

import csv
import gc
import hashlib
import io
import json
import os
import threading
from datetime import datetime
import itertools
import re

from bitacora_app.core import constants as K


class UserRepository:
    def __init__(self, sheets_service, crypto_manager, logger):
        self._sheets = sheets_service
        self._crypto = crypto_manager
        self._log = logger

        self._hashes_cache: dict[str, bool] = {}
        self._cache_lock = threading.Lock()
        self.cache_listo = threading.Event()

    # ── API pública ─────────────────────────────────

    def cargar_en_hilo(self) -> None:
        threading.Thread(target=self._cargar_cache, daemon=True).start()

    def validar_usuario(self, id_valor: str, segundo_campo: str) -> bool:
        h = self._crypto.generar_hash(id_valor, segundo_campo)
        with self._cache_lock:
            return h in self._hashes_cache

    def liberar_cache_tras_login(self) -> None:
        with self._cache_lock:
            self._hashes_cache.clear()
        gc.collect(0)

    # ── Carga / cache ────────────────────────────────

    def _cargar_cache(self) -> None:
        try:
            tiene_inet = self._sheets.hay_internet()
            if tiene_inet:
                contenido = self._sheets.descargar_csv(K.URL_BD_USUARIOS)
                if contenido:
                    hn = hashlib.sha256(contenido.encode()).hexdigest()
                    meta = self._cargar_meta()
                    if meta.get("sha256_csv") != hn or not os.path.exists(K.ENC_USUARIOS):
                        self._cifrar_a_disco(contenido)
                    nuevos = self._parsear(contenido)
                    with self._cache_lock:
                        self._hashes_cache = nuevos
                    return

            contenido = self._descifrar_disco()
            if contenido:
                nuevos = self._parsear(contenido)
                with self._cache_lock:
                    self._hashes_cache = nuevos
            else:
                self._log.error("Sin datos: sin internet ni .enc local")
        finally:
            self.cache_listo.set()

    def _parsear(self, contenido: str) -> dict[str, bool]:
        hashes: dict[str, bool] = {}
        try:
            reader = csv.reader(io.StringIO(contenido))
            try:
                primera_fila = next(reader)
            except StopIteration:
                self._log.error("CSV de usuarios vacío")
                return hashes

            headers = [h.strip().lower() for h in primera_fila]

            def col(candidatos: list[str]):
                for i, h in enumerate(headers):
                    for c in candidatos:
                        if c in h:
                            return i
                return None

            i_id = col(["id"])
            i_seg = col(["clave", "segundo_campo", "curp"])
            i_estatus = col(["estatus"])

            primera_fila_es_dato = False

            if i_id is None and len(headers) >= 1:
                # Si el "encabezado" ya trae pinta de dato real (ej.
                # empieza con P + puros dígitos, como una matrícula),
                # es que el CSV no traía fila de títulos y esta
                # primera fila SÍ debe contarse como usuario válido.
                if re.match(r"^p?\d{6,}$", headers[0]):
                    primera_fila_es_dato = True
                self._log.error(
                    f"Encabezado ID no reconocido ('{headers[0]}') "
                    f"-> usando primera columna por posición"
                )
                i_id = 0

            if i_seg is None and len(headers) >= 2:
                self._log.error(
                    f"Encabezado Clave/CURP no reconocido ('{headers[1]}') "
                    f"-> usando segunda columna por posición"
                )
                i_seg = 1

            if i_id is None or i_seg is None:
                self._log.error(f"CSV con menos de 2 columnas: {headers}")
                return hashes

            filas = reader
            if primera_fila_es_dato:
                self._log.error(
                    f"Primera fila parece dato real, no encabezado "
                    f"-> se incluye en la carga: {primera_fila}"
                )
                filas = itertools.chain([primera_fila], reader)

            for fila in filas:
                if len(fila) <= max(i_id, i_seg):
                    continue
                if i_estatus is not None and len(fila) > i_estatus:
                    estatus = fila[i_estatus].strip().lower()
                    if estatus and estatus != "activo":
                        continue
                id_valor = fila[i_id].strip().upper()
                segundo = fila[i_seg].strip().upper()
                if id_valor and segundo:
                    hashes[self._crypto.generar_hash(id_valor, segundo)] = True
        except Exception as exc:
            self._log.error(f"Carga memoria: {type(exc).__name__}")
        return hashes

    # ── Cifrado local (usuarios.enc) ────────────────

    def _cifrar_a_disco(self, contenido: str) -> None:
        try:
            datos = contenido.encode("utf-8")
            cifrado = self._crypto.cifrar_bytes(datos)
            with open(K.ENC_USUARIOS, "wb") as f:
                f.write(cifrado)
            meta = self._cargar_meta()
            meta["sha256_enc"] = hashlib.sha256(cifrado).hexdigest()
            meta["sha256_csv"] = hashlib.sha256(datos).hexdigest()
            meta["timestamp"] = datetime.now().isoformat()
            self._guardar_meta(meta)
        except Exception as exc:
            self._log.error(f"Cifrado usuarios.enc: {type(exc).__name__}")

    def _descifrar_disco(self) -> str | None:
        if not os.path.exists(K.ENC_USUARIOS):
            return None
        if not self._verificar_integridad():
            self._log.error("Integridad usuarios.enc falló")
            self._reparar()
            return None
        try:
            with open(K.ENC_USUARIOS, "rb") as f:
                blob = f.read()
            return self._crypto.descifrar_bytes(blob).decode("utf-8")
        except Exception as exc:
            self._log.error(f"Descifrado usuarios: {type(exc).__name__}")
            self._reparar()
            return None

    def _verificar_integridad(self) -> bool:
        if not os.path.exists(K.ENC_USUARIOS):
            return False
        h = self._cargar_meta().get("sha256_enc", "")
        if not h:
            return True
        try:
            with open(K.ENC_USUARIOS, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest() == h
        except Exception:
            return False

    def _reparar(self) -> None:
        for fp in (K.ENC_USUARIOS, K.ENC_USUARIOS_META):
            try:
                if os.path.exists(fp):
                    os.remove(fp)
            except Exception:
                pass

    def _cargar_meta(self) -> dict:
        try:
            if os.path.exists(K.ENC_USUARIOS_META):
                with open(K.ENC_USUARIOS_META, "r", encoding="utf-8", errors="replace") as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def _guardar_meta(self, meta: dict) -> None:
        try:
            with open(K.ENC_USUARIOS_META, "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False)
        except Exception:
            pass
    def refrescar_cache_disco_best_effort(self) -> None:
        """
        Intento silencioso de refrescar el .enc en disco justo antes
        de apagar -- para que el siguiente arranque tenga una copia
        más reciente si esa vez no hay internet. Corre en un hilo
        aparte: NO bloquea el apagado. Si no hay red o tarda, no pasa
        nada -- el apagado sigue su curso de cualquier forma.
        """
        def _run():
            try:
                if not self._sheets.hay_internet():
                    return
                contenido = self._sheets.descargar_csv(K.URL_BD_USUARIOS)
                if contenido:
                    self._cifrar_a_disco(contenido)
                    self._log.evento("Cache de usuarios refrescado antes de apagar")
            except Exception as exc:
                self._log.error(f"Refresco pre-apagado: {type(exc).__name__}")

        threading.Thread(target=_run, daemon=True).start()