"""
bitacora_app.ui.theme
────────────────────────
Paleta de colores, fuentes y helpers de dibujo. Idéntico a v5.1.
"""

from PIL import Image, ImageDraw

C = {
    "bg_dark":    "#07111f",
    "bg_card":    "#0f1e35",
    "bg_input":   "#0a1628",
    "border":     "#1a3352",
    "border_foc": "#00c8f0",
    "accent":     "#00c8f0",
    "accent2":    "#0068a0",
    "accent3":    "#004d78",
    "header":     "#050e1a",
    "text":       "#dde8f5",
    "text_sub":   "#4a6580",
    "success":    "#0fd68a",
    "error":      "#ff3d6b",
    "warn":       "#ffb020",
    "btn_ok":     "#047857",
    "btn_ok_hov": "#065f46",
    "white":      "#ffffff",
    "p_badge":    "#0068a0",
    "lock4":      "#7a0d2e",   # rojo oscuro exclusivo de Nivel 4 (examen)
    "lock4_bg":   "#1a0510",
    "p_badge":    "#0068a0",
}


def rounded_rect(canvas, x1, y1, x2, y2, r=18, **kw):
    pts = [
        x1+r, y1,   x2-r, y1,
        x2,   y1,   x2,   y1+r,
        x2,   y2-r, x2,   y2,
        x2-r, y2,   x1+r, y2,
        x1,   y2,   x1,   y2-r,
        x1,   y1+r, x1,   y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


def gradiente(w: int, h: int, top: str, bot: str) -> Image.Image:
    img = Image.new("RGB", (w, h))
    r1, g1, b1 = int(top[1:3], 16), int(top[3:5], 16), int(top[5:7], 16)
    r2, g2, b2 = int(bot[1:3], 16), int(bot[3:5], 16), int(bot[5:7], 16)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        draw.line(
            [(0, y), (w, y)],
            fill=(
                int(r1 + (r2 - r1) * t),
                int(g1 + (g2 - g1) * t),
                int(b1 + (b2 - b1) * t),
            ),
        )
    return img