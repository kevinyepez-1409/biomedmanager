"""Portada del video (1080x1920). Lo importante queda en el centro 3:4 (y 240–1680),
que es lo que se ve en la cuadrícula del perfil de TikTok e Instagram."""
from pathlib import Path
import sys

from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).parent / "estilo"))
from estilo import BLANCO, FALLA, MARCA_300, OPERATIVO, chip, fondo, fuente, logo, titulo  # noqa: E402
import ilustraciones as il  # noqa: E402

AQUI = Path(__file__).parent

img = fondo()
d = ImageDraw.Draw(img)
titulo(img, "Este desfibrilador", 390, 96)
titulo(img, "está DAÑADO…", 500, 120, FALLA)
il.desfibrilador(img, 540, 900, 1.05)
il.alerta(img, 780, 690, 190)
chip(d, 345, 1140, "Disponible", OPERATIVO, 58)
d.line((360, 1197, 740, 1197), fill=FALLA, width=10)
titulo(img, "…y el Excel dice", 1340, 84)
titulo(img, "«DISPONIBLE»", 1440, 104, MARCA_300)
logo(img, 330, 1590, 90)
d.text((395, 1590), "BioMedManager", font=fuente("titulo", 60), fill=BLANCO, anchor="lm")
img.save(AQUI / "salida" / "portada.png")
print("portada lista")
