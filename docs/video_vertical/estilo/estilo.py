"""Estilo visual del video vertical de BioMedManager.

Colores tomados de la app (src/app/globals.css y GraficosPanel) y fuentes que trae Windows,
asi no hay que descargar nada ni pagar licencias.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920

# Paleta (de la app)
MARCA_950 = "#062428"   # fondo
MARCA_900 = "#0c3a40"   # marcos
MARCA_800 = "#10464c"
MARCA_600 = "#156d74"   # color principal de la app
MARCA_400 = "#3aa4a9"
MARCA_300 = "#6cc3c6"   # resaltado de la palabra que se dice
MARCA_50 = "#ecf8f8"
BLANCO = "#ffffff"
OPERATIVO = "#10b981"
FALLA = "#ef4444"
MANTENIMIENTO = "#f59e0b"

FUENTES = "C:/Windows/Fonts/"


def fuente(tipo: str, tam: int) -> ImageFont.FreeTypeFont:
    if tipo == "titulo":
        f = ImageFont.truetype(FUENTES + "bahnschrift.ttf", tam)
        try:
            f.set_variation_by_name("Bold")
        except Exception:
            pass
        return f
    archivo = {"subtitulo": "seguibl.ttf", "etiqueta": "seguisb.ttf", "texto": "segoeui.ttf"}[tipo]
    return ImageFont.truetype(FUENTES + archivo, tam)


def fondo() -> Image.Image:
    """Degradado radial suave de marca-800 (centro arriba) a marca-950."""
    img = Image.new("RGB", (W, H), MARCA_950)
    capa = Image.new("RGB", (W, H), MARCA_950)
    d = ImageDraw.Draw(capa)
    d.ellipse((-300, -500, W + 300, 1100), fill=MARCA_800)
    capa = capa.filter(ImageFilter.GaussianBlur(220))
    return Image.blend(img, capa, 0.9)


def chip(d: ImageDraw.ImageDraw, x: int, y: int, texto: str, color: str, tam: int = 44) -> tuple[int, int]:
    """Etiqueta de estado tipo pastilla, como en la app. Devuelve (ancho, alto)."""
    f = fuente("etiqueta", tam)
    tw = d.textlength(texto, font=f)
    pad_x, alto = int(tam * 0.7), int(tam * 1.6)
    ancho = int(tw + pad_x * 2 + tam * 0.9)
    d.rounded_rectangle((x, y, x + ancho, y + alto), radius=alto // 2, fill=color)
    r = tam // 4
    cx, cy = x + pad_x + r, y + alto // 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BLANCO)
    d.text((x + pad_x + tam * 0.9, y + alto / 2), texto, font=f, fill=BLANCO, anchor="lm")
    return ancho, alto


ANCHO_MAX_SUB = 820  # deja libre la columna de botones de la derecha


def subtitulo(img: Image.Image, palabras: list[str], activa: int, y_centro: int, tam: int = 80,
              respaldo: bool = True) -> None:
    """Subtitulo de pocas palabras; la palabra que se dice va en una pastilla turquesa clara.
    Si no cabe en ANCHO_MAX_SUB, se reduce la letra. Con respaldo, va sobre una franja oscura
    translúcida para leerse sobre cualquier captura."""
    d = ImageDraw.Draw(img)
    while True:
        f = fuente("subtitulo", tam)
        esp = tam * 0.28
        anchos = [d.textlength(p, font=f) for p in palabras]
        total = sum(anchos) + esp * (len(palabras) - 1)
        if total <= ANCHO_MAX_SUB or tam <= 54:
            break
        tam -= 4
    x = (W - 160 - total) / 2 + 80  # centrado en la zona segura (sin la columna derecha)
    if respaldo:
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(capa).rounded_rectangle(
            (x - 40, y_centro - tam * 0.95, x + total + 40, y_centro + tam * 0.95),
            radius=int(tam * 0.5), fill=(6, 36, 40, 205))
        img.paste(capa, (0, 0), capa)
        d = ImageDraw.Draw(img)
    for i, (p, a) in enumerate(zip(palabras, anchos)):
        if i == activa:
            pad = tam * 0.18
            d.rounded_rectangle((x - pad, y_centro - tam * 0.62, x + a + pad, y_centro + tam * 0.62),
                                radius=int(tam * 0.25), fill=MARCA_300)
            d.text((x, y_centro), p, font=f, fill=MARCA_950, anchor="lm")
        else:
            d.text((x, y_centro), p, font=f, fill=BLANCO, anchor="lm",
                   stroke_width=max(4, tam // 14), stroke_fill=MARCA_950)
        x += a + esp


def marco_celular(img: Image.Image, captura: Image.Image, x: int, y: int, ancho: int) -> tuple[int, int]:
    """Pega una captura dentro de un marco redondeado con sombra. Devuelve (ancho, alto)."""
    alto = int(captura.height * ancho / captura.width)
    cap = captura.resize((ancho, alto), Image.LANCZOS)
    radio, borde = 48, 12
    sombra = Image.new("L", img.size, 0)
    ImageDraw.Draw(sombra).rounded_rectangle((x - borde + 10, y - borde + 30, x + ancho + borde + 10, y + alto + borde + 30),
                                             radius=radio + borde, fill=170)
    sombra = sombra.filter(ImageFilter.GaussianBlur(35))
    img.paste(Image.new("RGB", img.size, "#000000"), (0, 0), sombra)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x - borde, y - borde, x + ancho + borde, y + alto + borde), radius=radio + borde, fill=MARCA_900)
    mascara = Image.new("L", (ancho, alto), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, ancho, alto), radius=radio, fill=255)
    img.paste(cap.convert("RGB"), (x, y), mascara)
    return ancho, alto


def logo(img: Image.Image, cx: int, cy: int, lado: int) -> None:
    """Logo de la app (cuadro turquesa con la linea de pulso), dibujado igual que src/app/icon.svg."""
    escala = lado / 64
    s = 4
    capa = Image.new("RGBA", (lado * s, lado * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.rounded_rectangle((0, 0, lado * s - 1, lado * s - 1), radius=int(16 * escala * s), fill=MARCA_600)
    pts = [(10, 32), (21, 32), (26, 17), (37, 47), (42, 32), (54, 32)]
    pts = [(px * escala * s, py * escala * s) for px, py in pts]
    d.line(pts, fill=BLANCO, width=int(5.5 * escala * s), joint="curve")
    for p in (pts[0], pts[-1]):
        r = 2.75 * escala * s
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=BLANCO)
    capa = capa.resize((lado, lado), Image.LANCZOS)
    img.paste(capa, (cx - lado // 2, cy - lado // 2), capa)


def titulo(img: Image.Image, texto: str, y: int, tam: int = 96, color: str = BLANCO) -> None:
    d = ImageDraw.Draw(img)
    d.text((W / 2, y), texto, font=fuente("titulo", tam), fill=color, anchor="mm")
