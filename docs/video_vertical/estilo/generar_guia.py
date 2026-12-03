"""Genera la guía de estilo y una escena de ejemplo del video vertical."""
from pathlib import Path

from PIL import Image, ImageDraw

from estilo import (BLANCO, FALLA, MANTENIMIENTO, MARCA_300, MARCA_400, MARCA_50, MARCA_600, MARCA_800,
                    MARCA_900, MARCA_950, OPERATIVO, H, W, chip, fondo, fuente, logo, marco_celular,
                    subtitulo, titulo)

AQUI = Path(__file__).parent
CAPTURA = AQUI.parent / "capturas" / "00_login.png"


def guia() -> Image.Image:
    img = fondo()
    d = ImageDraw.Draw(img)
    logo(img, 140, 150, 120)
    d.text((230, 150), "Guía de estilo · video vertical", font=fuente("titulo", 54), fill=BLANCO, anchor="lm")

    # Paleta
    d.text((80, 300), "PALETA (de la app)", font=fuente("etiqueta", 34), fill=MARCA_300)
    colores = [(MARCA_950, "Fondo", "#062428"), (MARCA_600, "Principal", "#156d74"),
               (MARCA_300, "Resaltado", "#6cc3c6"), (BLANCO, "Texto", "#ffffff"),
               (OPERATIVO, "Operativo", "#10b981"), (FALLA, "Con falla", "#ef4444"),
               (MANTENIMIENTO, "Mantenim.", "#f59e0b"), (MARCA_900, "Marcos", "#0c3a40")]
    for i, (c, nombre, hexa) in enumerate(colores):
        col, fila = i % 4, i // 4
        x, y = 80 + col * 235, 360 + fila * 250
        d.rounded_rectangle((x, y, x + 205, y + 140), radius=28, fill=c, outline=MARCA_400, width=3)
        d.text((x, y + 165), nombre, font=fuente("etiqueta", 32), fill=BLANCO)
        d.text((x, y + 205), hexa, font=fuente("texto", 26), fill=MARCA_300)

    # Tipografía
    y = 900
    d.text((80, y), "TIPOGRAFÍA (incluida en Windows)", font=fuente("etiqueta", 34), fill=MARCA_300)
    d.text((80, y + 50), "Títulos: Bahnschrift Bold", font=fuente("titulo", 64), fill=BLANCO)
    d.text((80, y + 140), "Subtítulos: Segoe UI Black", font=fuente("subtitulo", 54), fill=BLANCO)
    d.text((80, y + 220), "Etiquetas y textos: Segoe UI Semibold", font=fuente("etiqueta", 40), fill=BLANCO)

    # Subtítulo
    d.text((80, 1220), "SUBTÍTULOS: 2–4 palabras, se resalta la que se dice", font=fuente("etiqueta", 34), fill=MARCA_300)
    subtitulo(img, ["y", "la", "app", "NO", "me", "deja"], 3, 1330)

    # Etiquetas de estado
    d.text((80, 1440), "ETIQUETAS DE ESTADO (iguales a la app)", font=fuente("etiqueta", 34), fill=MARCA_300)
    x = 80
    for texto, c in (("Operativo", OPERATIVO), ("Con falla", FALLA), ("Mantenimiento", MANTENIMIENTO)):
        ancho, _ = chip(d, x, 1500, texto, c, 38)
        x += ancho + 20

    # Zonas seguras
    d.text((80, 1640), "ZONAS SEGURAS", font=fuente("etiqueta", 34), fill=MARCA_300)
    d.text((80, 1690), "Nada importante en los 150 px de arriba, los 380 px de abajo\nni los 160 px de la derecha: ahí van los botones de TikTok.",
           font=fuente("texto", 34), fill=BLANCO, spacing=10)
    return img


def escena() -> Image.Image:
    """Escena tipo: captura real en marco, título arriba y subtítulo abajo."""
    img = fondo()
    d = ImageDraw.Draw(img)
    titulo(img, "LA REGLA", 230, 110, MARCA_300)
    titulo(img, "Falla abierta = NO disponible", 330, 64)
    cap = Image.open(CAPTURA)
    cap = cap.crop((0, 0, cap.width, int(cap.width * 1.45)))
    ancho = 760
    marco_celular(img, cap, (W - ancho) // 2, 430, ancho)
    subtitulo(img, ["ningún", "equipo", "con", "falla"], 1, 1440)
    # guía visual de zonas seguras (solo en el ejemplo)
    d.rectangle((0, H - 380, W, H), outline="#ffffff55", width=2)
    d.text((W / 2, H - 190), "zona de botones de la app (vacía)", font=fuente("texto", 30), fill="#ffffff88", anchor="mm")
    return img


if __name__ == "__main__":
    guia().save(AQUI / "guia_estilo.png")
    escena().save(AQUI / "ejemplo_escena.png")
    print("listo")
