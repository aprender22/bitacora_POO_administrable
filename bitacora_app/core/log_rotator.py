"""
bitacora_app.core.log_rotator
────────────────────────────────
Prepara las 12 carpetas de mes del año actual, y limpia archivos
de log con más de LOG_RETENCION_DIAS de antigüedad (ventana móvil).
"""

import os
import re
from datetime import date, datetime

_PATRON_ARCHIVO = re.compile(r"^(errores|eventos)_(\d{4}-\d{2}-\d{2})\.log$")


def preparar_carpetas_anio(logs_base_dir: str, anio: int | None = None) -> None:
    anio = anio or date.today().year
    for mes in range(1, 13):
        carpeta = os.path.join(logs_base_dir, f"{anio:04d}", f"{mes:02d}")
        try:
            os.makedirs(carpeta, exist_ok=True)
        except Exception:
            pass


def limpiar_logs_antiguos(logs_base_dir: str, retencion_dias: int) -> int:
    if not os.path.isdir(logs_base_dir):
        return 0

    hoy = date.today()
    eliminados = 0

    for nombre_anio in os.listdir(logs_base_dir):
        ruta_anio = os.path.join(logs_base_dir, nombre_anio)
        if not os.path.isdir(ruta_anio) or not re.fullmatch(r"\d{4}", nombre_anio):
            continue

        for nombre_mes in os.listdir(ruta_anio):
            ruta_mes = os.path.join(ruta_anio, nombre_mes)
            if not os.path.isdir(ruta_mes) or not re.fullmatch(r"\d{2}", nombre_mes):
                continue

            for nombre_archivo in os.listdir(ruta_mes):
                m = _PATRON_ARCHIVO.match(nombre_archivo)
                if not m:
                    continue
                try:
                    fecha_archivo = datetime.strptime(m.group(2), "%Y-%m-%d").date()
                except ValueError:
                    continue
                if (hoy - fecha_archivo).days > retencion_dias:
                    try:
                        os.remove(os.path.join(ruta_mes, nombre_archivo))
                        eliminados += 1
                    except Exception:
                        pass

            try:
                if not os.listdir(ruta_mes):
                    os.rmdir(ruta_mes)
            except Exception:
                pass

        try:
            if not os.listdir(ruta_anio):
                os.rmdir(ruta_anio)
        except Exception:
            pass

    return eliminados