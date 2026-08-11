"""
bitacora_app.services.telemetry_service
────────────────────────────────────────
Monitoreo LOCAL pasivo. Un único archivo por PC que se SOBRESCRIBE
una vez al día (no se acumula, no crece con el tiempo, no se envía
a ningún lado). Sirve solo como snapshot de salud reciente por si
alguien necesita revisar el estado de una PC físicamente.
"""

import json
import os
import time
from datetime import date, datetime

from bitacora_app.core import constants as K

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

CHECK_INTERVAL_SEGUNDOS = 1800  # revisa cada 30 min si ya cambió el día


class TelemetryService:
    def __init__(self, logger, hostname: str):
        self._log = logger
        self._hostname = hostname
        self._ruta = os.path.join(K.TELEMETRIA_DIR, f"{hostname}_snapshot.json")
        self._ultima_fecha_escrita: str | None = None

    def iniciar_en_hilo(self) -> None:
        if not HAS_PSUTIL:
            self._log.error("psutil no disponible: telemetría deshabilitada")
            return
        import threading
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        # Primera escritura inmediata al arrancar (útil para revisar
        # la PC recién encendida sin esperar 30 min).
        self._escribir_si_corresponde()
        while True:
            time.sleep(CHECK_INTERVAL_SEGUNDOS)
            self._escribir_si_corresponde()

    def _escribir_si_corresponde(self) -> None:
        hoy = date.today().isoformat()
        if hoy == self._ultima_fecha_escrita:
            return  # ya se escribió el snapshot de hoy, no se toca de nuevo
        try:
            self._escribir_snapshot(hoy)
            self._ultima_fecha_escrita = hoy
        except Exception as exc:
            self._log.error(f"Telemetría: {type(exc).__name__}")

    def _escribir_snapshot(self, fecha: str) -> None:
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory().percent
        try:
            disco_libre_gb = psutil.disk_usage("C:\\").free // (1024 ** 3)
        except Exception:
            disco_libre_gb = -1

        data = {
            "hostname": self._hostname,
            "fecha": fecha,
            "hora_ultima_lectura": datetime.now().strftime("%H:%M:%S"),
            "cpu_pct": cpu,
            "ram_pct": ram,
            "disco_libre_gb": disco_libre_gb,
        }

        # Escritura atómica: mismo patrón que config_manager, evita
        # dejar el JSON corrupto si se corta la luz a mitad de escritura.
        tmp = self._ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, self._ruta)