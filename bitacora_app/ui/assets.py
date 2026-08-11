"""
bitacora_app.ui.assets
─────────────────────────
Fondos generados por defecto (gradiente + textura) + fondos
personalizables opcionales desde RECURSOS_DEPENDENCIAS (tipo=fondo)
+ imagen de reglamento (tipo=reglamento). Desenvuelve automáticamente
links de Google envueltos en el redireccionador de seguridad
(https://www.google.com/url?q=...).
"""

import csv
import io
import os
from io import BytesIO
from urllib.parse import urlparse, parse_qs, unquote

from PIL import Image, ImageEnhance, ImageTk

from bitacora_app.core import constants as K
from bitacora_app.ui.theme import gradiente


class AssetManager:
    def __init__(self, sheets_service, logger):
        self._sheets = sheets_service
        self._log = logger
        self._cache_fondos: dict = {}
        self._recursos_csv_cache: str | None = None
        self.img_espera: Image.Image | None = None
        self.img_login: Image.Image | None = None

    # ── Fondos ───────────────────────────────────────

    def generar_fondos(self, wp: int, hp: int) -> None:
        key = (wp, hp)
        if key in self._cache_fondos:
            self.img_espera, self.img_login = self._cache_fondos[key]
            return

        self.img_espera = self._obtener_fondo_personalizado("FONDO_ESPERA", wp, hp) \
            or self._generar_fondo_defecto(wp, hp, con_textura=False)
        self.img_login = self._obtener_fondo_personalizado("FONDO_LOGIN", wp, hp) \
            or self._generar_fondo_defecto(wp, hp, con_textura=True)

        self._cache_fondos[key] = (self.img_espera, self.img_login)

    def _generar_fondo_defecto(self, wp: int, hp: int, con_textura: bool) -> Image.Image:
        img = gradiente(wp, hp, "#040c18", "#0a1e30" if con_textura else "#081525")
        if con_textura:
            try:
                tile = (
                    Image.open(K.PNG_FILE)
                    .convert("RGBA")
                    .resize((80, 80), Image.LANCZOS)
                )
                alfa = ImageEnhance.Brightness(tile.split()[3]).enhance(0.05)
                tile.putalpha(alfa)
                for x in range(0, wp, 130):
                    for y in range(0, hp, 130):
                        img.paste(tile, (x, y), tile)
            except Exception:
                pass
        return img

    def _obtener_fondo_personalizado(self, clave: str, wp: int, hp: int) -> Image.Image | None:
        ruta_cache = K.fondo_cache_path(clave)
        ruta_link = K.fondo_link_path(clave)

        link = self._buscar_link_recurso(tipo="fondo", clave=clave)
        link_previo = self._leer_texto(ruta_link)

        if link and (link != link_previo or not os.path.exists(ruta_cache)):
            contenido = self._sheets.descargar_binario(link)
            if contenido:
                try:
                    with open(ruta_cache, "wb") as f:
                        f.write(contenido)
                    self._guardar_texto(ruta_link, link)
                except Exception as exc:
                    self._log.error(f"Guardar fondo {clave}: {type(exc).__name__}")

        if os.path.exists(ruta_cache):
            try:
                img = Image.open(ruta_cache).convert("RGB")
                ratio = max(wp / img.width, hp / img.height)
                nuevo = img.resize(
                    (int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS
                )
                x0 = (nuevo.width - wp) // 2
                y0 = (nuevo.height - hp) // 2
                return nuevo.crop((x0, y0, x0 + wp, y0 + hp))
            except Exception as exc:
                self._log.error(f"Abrir fondo {clave}: {type(exc).__name__}")

        return None

    # ── Imagen de reglamento ───────────────────────────

    def obtener_imagen_reglamento(self) -> Image.Image:
        link = self._buscar_link_recurso(tipo="reglamento", clave=None)
        if not link:
            link = self._link_guardado()
            self._log.evento(f"Reglamento: usando link guardado previamente: '{link}'")
        else:
            self._log.evento(f"Reglamento: link encontrado en Sheets: '{link}'")

        if link and (link != self._link_guardado() or not os.path.exists(K.IMG_REG_CACHE)):
            self._log.evento("Reglamento: descargando imagen nueva...")
            contenido = self._sheets.descargar_binario(link)
            if contenido:
                try:
                    img = Image.open(BytesIO(contenido)).copy()
                    with open(K.IMG_REG_CACHE, "wb") as f:
                        f.write(contenido)
                    self._guardar_link(link)
                    self._log.evento(
                        f"Reglamento: descarga OK, tamaño={img.size}"
                    )
                    return img
                except Exception as exc:
                    self._log.error(f"Imagen reglamento: {type(exc).__name__}")
            else:
                self._log.error("Reglamento: descargar_binario devolvió vacío/None")

        if os.path.exists(K.IMG_REG_CACHE):
            try:
                img = Image.open(K.IMG_REG_CACHE).copy()
                self._log.evento(f"Reglamento: usando cache local, tamaño={img.size}")
                return img
            except Exception as exc:
                self._log.error(f"Reglamento cache corrupto: {type(exc).__name__}")

        if os.path.exists(K.IMG_REG_LOCAL):
            try:
                img = Image.open(K.IMG_REG_LOCAL).copy()
                self._log.evento(f"Reglamento: usando fallback local (resources), tamaño={img.size}")
                return img
            except Exception as exc:
                self._log.error(f"Reglamento fallback local corrupto: {type(exc).__name__}")

        self._log.error(
            "Reglamento: SIN datos en ninguna fuente (Sheets, cache, resources) "
            "-> mostrando placeholder de aviso"
        )
        return self._placeholder_sin_reglamento()

    @staticmethod
    def _placeholder_sin_reglamento() -> Image.Image:
        """
        Se usa SOLO si fallan las 3 fuentes (Sheets, cache local,
        resources/). Antes esto devolvía un rectángulo sólido del
        mismo color que el fondo -> se veía invisible en pantalla,
        haciendo parecer que la app estaba "congelada" cuando en
        realidad sí había una imagen (vacía). Ahora se dibuja un
        aviso visible para distinguir claramente este caso.
        """
        from PIL import ImageDraw

        img = Image.new("RGB", (900, 500), "#3a0a0a")  # rojo oscuro, NO se confunde con el fondo
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, 890, 490], outline="#ff3d6b", width=4)
        draw.text(
            (450, 220), "⚠ REGLAMENTO NO DISPONIBLE",
            fill="#ffffff", anchor="mm",
        )
        draw.text(
            (450, 260), "Revisa conexión y el archivo local de respaldo",
            fill="#ffb020", anchor="mm",
        )
        return img

    # ── Lectura genérica de RECURSOS_DEPENDENCIAS ─────

    def _buscar_link_recurso(self, tipo: str, clave: str | None) -> str:
        if self._recursos_csv_cache is None:
            self._recursos_csv_cache = self._sheets.descargar_csv(
                K.URL_RECURSOS_DEPENDENCIAS
            ) or ""
        if not self._recursos_csv_cache:
            return ""
        try:
            reader = csv.reader(io.StringIO(self._recursos_csv_cache))
            headers = [h.strip().lower() for h in next(reader)]

            def col(nombre):
                for i, h in enumerate(headers):
                    if nombre in h:
                        return i
                return None

            i_tipo, i_clave, i_link = col("tipo"), col("clave"), col("link_recurso")
            if i_tipo is None or i_link is None:
                return ""
            for fila in reader:
                if len(fila) <= max(i_tipo, i_link):
                    continue
                if fila[i_tipo].strip().lower() != tipo:
                    continue
                if clave is not None and i_clave is not None and len(fila) > i_clave:
                    if fila[i_clave].strip().upper() != clave.upper():
                        continue
                if fila[i_link].strip():
                    return self._desenvolver_link(fila[i_link].strip())
        except Exception as exc:
            self._log.error(f"Parseo recursos ({tipo}): {type(exc).__name__}")
        return ""

    @staticmethod
    def _desenvolver_link(link: str) -> str:
        """
        Si el link viene envuelto en el redireccionador de seguridad
        de Google (https://www.google.com/url?q=...), extrae la URL
        real desde el parámetro 'q'. Si no está envuelto, se devuelve
        tal cual.
        """
        try:
            partes = urlparse(link)
            if "google.com" in partes.netloc and partes.path == "/url":
                qs = parse_qs(partes.query)
                if "q" in qs and qs["q"]:
                    return unquote(qs["q"][0])
        except Exception:
            pass
        return link

    # ── Helpers de texto (link guardado) ────────────────

    @staticmethod
    def _link_guardado() -> str:
        return AssetManager._leer_texto(K.LINK_REG_GUARDADO)

    @staticmethod
    def _guardar_link(link: str) -> None:
        AssetManager._guardar_texto(K.LINK_REG_GUARDADO, link)

    @staticmethod
    def _leer_texto(ruta: str) -> str:
        try:
            if os.path.exists(ruta):
                with open(ruta, "r", encoding="utf-8", errors="replace") as f:
                    return f.read().strip()
        except Exception:
            pass
        return ""

    @staticmethod
    def _guardar_texto(ruta: str, texto: str) -> None:
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(texto)
        except Exception:
            pass