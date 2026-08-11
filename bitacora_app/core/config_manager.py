"""
bitacora_app.core.config_manager
─────────────────────────────────
First-offline por LABORATORIO. Solo 4 filas en CONFIG_LABORATORIOS,
así que se descarga completa en cada arranque con internet — no
hay check de versión (pospuesto a fase futura).
"""

from __future__ import annotations

import csv
import io
import json
import os
import random
import re
import socket
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional

from bitacora_app.core import constants as K


_NIVEL_SINONIMOS: dict[str, int] = {
    "1": 1, "nivel1": 1, "nivel 1": 1, "normal": 1,
    "activo": 1, "activado": 1, "habilitado": 1,
    "on": 1, "enable": 1, "enabled": 1,

    "2": 2, "nivel2": 2, "nivel 2": 2,
    "reglamento": 2, "solo_reglamento": 2, "avisos": 2,

    "3": 3, "nivel3": 3, "nivel 3": 3,
    "desactivado": 3, "deshabilitado": 3, "inactivo": 3,
    "off": 3, "disable": 3, "disabled": 3, "libre": 3,

    "4": 4, "nivel4": 4, "nivel 4": 4,
    "examen": 4, "modo_examen": 4, "modo examen": 4,
    "bloqueo_absoluto": 4, "bloqueo total": 4, "absoluto": 4,
}

_PATRON_HOSTNAME = re.compile(r"LAB(B?)(\d{1,2})PC", re.IGNORECASE)


def normalizar_texto(valor: str) -> str:
    return str(valor).strip().lower().replace("\n", "").replace("\r", "")


def resolver_nivel(valor_crudo: str) -> Optional[int]:
    return _NIVEL_SINONIMOS.get(normalizar_texto(valor_crudo))


def extraer_laboratorio(hostname: str) -> Optional[str]:
    m = _PATRON_HOSTNAME.search(hostname.upper())
    if not m:
        return None
    return f"LAB{m.group(2).zfill(2)}"


@dataclass
class ConfigKiosko:
    hostname: str
    laboratorio: str
    nivel: int = K.NIVEL_POR_DEFECTO
    timestamp: str = ""

    def to_json(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_json(data: dict) -> "ConfigKiosko":
        return ConfigKiosko(
            hostname=data.get("hostname", ""),
            laboratorio=data.get("laboratorio", ""),
            nivel=int(data.get("nivel", K.NIVEL_POR_DEFECTO)),
            timestamp=data.get("timestamp", ""),
        )


class ConfigManager:
    def __init__(self, sheets_service, logger, ruta_cache_json: str = K.CONFIG_LAB_CACHE):
        self._sheets = sheets_service
        self._log = logger
        self._ruta_cache = ruta_cache_json
        self.hostname = socket.gethostname()
        self.laboratorio = extraer_laboratorio(self.hostname)

        if self.laboratorio is None:
            self._log.error(
                f"Hostname '{self.hostname}' no coincide con "
                f"el patrón LABxx/LABBx -> NIVEL_POR_DEFECTO"
            )

    # ── API pública ─────────────────────────────────

    def arrancar(self, aplicar_jitter: bool = True) -> ConfigKiosko:
        if self.laboratorio is None:
            return self._config_segura_por_defecto()

        if aplicar_jitter:
            self._esperar_jitter()

        local = self._leer_cache_local()

        if not self._sheets.hay_internet():
            self._log.evento("Sin internet: usando cache local")
            return local or self._config_segura_por_defecto()

        nueva = self._descargar_nivel_laboratorio()
        if nueva is None:
            self._log.error(
                "Falló descarga de CONFIG_LABORATORIOS, "
                "usando cache anterior"
            )
            return local or self._config_segura_por_defecto()

        self._guardar_cache_local(nueva)
        self._log.evento(f"{self.laboratorio}: nivel={nueva.nivel}")
        return nueva

    def verificar_nivel_activo(self) -> Optional[int]:
        """
        Chequeo ligero, SOLO se llama mientras el nivel local es 4
        (examen), cada K.POLL_NIVEL4_SEGUNDOS. Sin jitter: aquí sí
        queremos la respuesta lo antes posible.
        """
        if not self._sheets.hay_internet():
            return None
        nueva = self._descargar_nivel_laboratorio()
        if nueva is None:
            return None
        self._guardar_cache_local(nueva)
        return nueva.nivel

    # ── Jitter de arranque ───────────────────────────

    def _esperar_jitter(self) -> None:
        espera = random.uniform(
            K.SYNC_JITTER_MIN_SEGUNDOS, K.SYNC_JITTER_MAX_SEGUNDOS
        )
        if espera > 0:
            time.sleep(espera)

    # ── Descarga ─────────────────────────────────────

    def _descargar_nivel_laboratorio(self) -> Optional[ConfigKiosko]:
        texto = self._sheets.descargar_csv(K.URL_CONFIG_LABORATORIOS)
        if texto is None:
            return None
        try:
            filas = list(csv.reader(io.StringIO(texto)))
            if len(filas) < 2:
                return None
            headers = [h.strip().lower() for h in filas[0]]

            def col(nombre):
                for i, h in enumerate(headers):
                    if nombre in h:
                        return i
                return None

            i_lab, i_nivel = col("laboratorio"), col("nivel")
            if i_lab is None or i_nivel is None:
                self._log.error(f"Columnas no encontradas: {headers}")
                return None

            for fila in filas[1:]:
                if len(fila) <= max(i_lab, i_nivel):
                    continue
                if fila[i_lab].strip().upper() != self.laboratorio:
                    continue
                nivel = resolver_nivel(fila[i_nivel])
                if nivel is None:
                    self._log.error(
                        f"Nivel irreconocible '{fila[i_nivel]}' "
                        f"-> NIVEL_POR_DEFECTO"
                    )
                    nivel = K.NIVEL_POR_DEFECTO
                return ConfigKiosko(
                    hostname=self.hostname,
                    laboratorio=self.laboratorio,
                    nivel=nivel,
                    timestamp=datetime.now().isoformat(),
                )

            self._log.error(f"{self.laboratorio} no está en la hoja -> defecto")
            return ConfigKiosko(
                hostname=self.hostname,
                laboratorio=self.laboratorio,
                nivel=K.NIVEL_POR_DEFECTO,
                timestamp=datetime.now().isoformat(),
            )
        except Exception as exc:
            self._log.error(f"Parseo config: {type(exc).__name__}")
            return None

    # ── Cache local ──────────────────────────────────

    def _leer_cache_local(self) -> Optional[ConfigKiosko]:
        try:
            if not os.path.exists(self._ruta_cache):
                return None
            with open(self._ruta_cache, "r", encoding="utf-8", errors="replace") as f:
                return ConfigKiosko.from_json(json.load(f))
        except Exception as exc:
            self._log.error(f"Cache local corrupta: {type(exc).__name__}")
            return None

    def _guardar_cache_local(self, cfg: ConfigKiosko) -> None:
        try:
            tmp = self._ruta_cache + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cfg.to_json(), f, ensure_ascii=False)
            os.replace(tmp, self._ruta_cache)
        except Exception as exc:
            self._log.error(f"Guardar cache: {type(exc).__name__}")

    def _config_segura_por_defecto(self) -> ConfigKiosko:
        return ConfigKiosko(
            hostname=self.hostname,
            laboratorio=self.laboratorio or "DESCONOCIDO",
            nivel=K.NIVEL_POR_DEFECTO,
            timestamp="",
        )