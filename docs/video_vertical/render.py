"""Arma el video vertical (1080x1920, 30 fps) con la narración, las capturas reales de la app,
las ilustraciones, los subtítulos resaltados, la música y los efectos.

Uso: python render.py [--prueba]   (--prueba genera solo algunos cuadros sueltos en PNG)
Salida: salida/BioMedManager_vertical.mp4
"""
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent / "estilo"))
from estilo import (BLANCO, FALLA, MARCA_300, MARCA_400, MARCA_600, MARCA_900, MARCA_950, OPERATIVO, H, W, chip,
                    fondo, fuente, logo, subtitulo, titulo)
import ilustraciones as il
import musica as mu

AQUI = Path(__file__).parent
CAP = AQUI / "capturas"
AUD = AQUI / "audio"
OUT = AQUI / "salida"
FFMPEG = str(next((Path(imageio_ffmpeg.__file__).parent / "binaries").glob("ffmpeg-*.exe")))
FPS = 30
SR = 44100
PAUSA = 0.24       # silencio entre escenas
INICIO = 0.10      # el gancho arranca de inmediato
COLA = 1.6         # cierre final

# --- Datos de tiempos -------------------------------------------------------
tiempos = json.loads((AUD / "tiempos.json").read_text(encoding="utf-8"))
escenas = []
t = INICIO
for e in tiempos:
    dur = e["palabras"][-1]["fin"] + PAUSA
    escenas.append({"id": e["id"], "ini": t, "dur": dur, "palabras": e["palabras"]})
    t += dur
DURACION = t + COLA
escenas[-1]["dur"] += COLA
POR_ID = {e["id"]: e for e in escenas}

# --- Capturas ---------------------------------------------------------------
meta = json.loads((CAP / "demo.json").read_text(encoding="utf-8"))
FOCOS_MANUALES = {
    "alta_llena": [693, 2356, 411, 117],
    "lista_operativo": [117, 1480, 940, 200],
    "ficha_operativo": [126, 2040, 936, 130],
    "operativo_otra_vez": [120, 820, 300, 100],
    "trazabilidad": [111, 1350, 948, 560],
}
_cache = {}


def cap(nombre):
    if nombre not in _cache:
        if nombre.startswith("completa_"):
            _cache[nombre] = Image.open(CAP / f"{nombre}.png").convert("RGB")
        else:
            _cache[nombre] = Image.open(CAP / meta[nombre]["archivo"]).convert("RGB")
    return _cache[nombre]


def foco(nombre):
    return FOCOS_MANUALES.get(nombre) or meta[nombre]["foco"]


# Marco del celular (fijo): se precalcula fondo + sombra + borde
FW, FH = 700, 1080
FX, FY = (W - FW) // 2, 400
ASP = FW / FH
FONDO = fondo()
BASE_MARCO = FONDO.copy()
_sombra = Image.new("L", (W, H), 0)
ImageDraw.Draw(_sombra).rounded_rectangle((FX - 2, FY + 30, FX + FW + 22, FY + FH + 50), radius=60, fill=170)
_sombra = _sombra.filter(ImageFilter.GaussianBlur(35))
BASE_MARCO.paste(Image.new("RGB", (W, H), "#000000"), (0, 0), _sombra)
ImageDraw.Draw(BASE_MARCO).rounded_rectangle((FX - 12, FY - 12, FX + FW + 12, FY + FH + 12), radius=58, fill=MARCA_900)
MASCARA = Image.new("L", (FW, FH), 0)
ImageDraw.Draw(MASCARA).rounded_rectangle((0, 0, FW, FH), radius=46, fill=255)


def rect_ancho_completo(img, centro_y):
    w = img.width
    h = w / ASP
    y0 = min(max(0, centro_y - h / 2), img.height - h)
    return [0, y0, w, y0 + h]


def rect_foco(img, caja, margen=1.35, ancho_min=560):
    x, y, w, h = caja
    ancho = min(img.width, max(ancho_min, w * margen, h * margen * ASP))
    alto = ancho / ASP
    cx, cy = x + w / 2, y + h / 2
    x0 = min(max(0, cx - ancho / 2), img.width - ancho)
    y0 = min(max(0, cy - alto / 2), img.height - alto)
    return [x0, y0, x0 + ancho, y0 + alto]


def mezclar(a, b, p):
    return [u + (v - u) * p for u, v in zip(a, b)]


def vista(img, rect):
    return img.transform((FW, FH), Image.Transform.EXTENT, tuple(rect), Image.Resampling.BICUBIC)


def toque(cuadro, rect, punto, p):
    """Círculo de toque (dedo) sobre el punto de la captura; p de 0 a 1."""
    if p <= 0 or p >= 1:
        return
    x0, y0, x1, y1 = rect
    px = FX + (punto[0] - x0) / (x1 - x0) * FW
    py = FY + (punto[1] - y0) / (y1 - y0) * FH
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    r = 26 + 70 * p
    a = int(200 * (1 - p))
    d.ellipse((px - r, py - r, px + r, py + r), outline=(255, 255, 255, a), width=8)
    if p < 0.5:
        d.ellipse((px - 30, py - 30, px + 30, py + 30), fill=(255, 255, 255, 170))
    cuadro.paste(capa, (0, 0), capa)


def escena_captura(nombre, p, rect_ini, rect_fin, t_zoom=(0.0, 0.85), tap=None, temblor=0.0, extra=None):
    img = cap(nombre)
    q = il.suave((p - t_zoom[0]) / (t_zoom[1] - t_zoom[0]))
    rect = mezclar(rect_ini, rect_fin, q)
    if temblor and p < 0.35:
        dx = math.sin(p * 120) * 14 * (1 - p / 0.35) * temblor
        rect = [rect[0] + dx, rect[1], rect[2] + dx, rect[3]]
    cuadro = BASE_MARCO.copy()
    cuadro.paste(vista(img, rect), (FX, FY), MASCARA)
    if tap:
        caja = foco(nombre)
        punto = (caja[0] + caja[2] / 2, caja[1] + caja[3] / 2)
        toque(cuadro, rect, punto, (p - tap) / 0.22)
    if extra:
        extra(cuadro, p)
    return cuadro


def con_titulo(cuadro, texto, color=BLANCO, tam=84):
    if texto:
        titulo(cuadro, texto, 290, tam, color)
    return cuadro


def captura_foco(nombre, p, titulo_txt, tap=None, color=BLANCO, temblor=0.0, margen=1.35):
    img = cap(nombre)
    caja = foco(nombre)
    r0 = rect_ancho_completo(img, caja[1] + caja[3] / 2)
    r1 = rect_foco(img, caja, margen)
    c = escena_captura(nombre, p, r0, r1, tap=tap, temblor=temblor)
    return con_titulo(c, titulo_txt, color)


# --- Escenas ----------------------------------------------------------------
FILAS_GANCHO = [["Monitor", "UCI 3", "Disponible"], ["Desfibrilador", "Emergencias", "Disponible"],
                ["Bomba infusión", "Hospital.", "Disponible"]]
FILAS_DESORDEN = [["Monitor UCI", "cama 3?", "disp."], ["Desfib. 2", "emerg", "Disponible"],
                  ["Bomba #4", "¿?", "revisar!!"], ["Ventilador", "UCI", "DISP"], ["ECG viejo", "bodega", "?"],
                  ["Monitor 2", "UCI", "disponible"], ["Oxímetro", "?", "ok?"]]
FILAS_EXPORT = [["BM-103 Desfibrilador", "Emergencias", "Operativo"], ["BM-102 Bomba de infusión", "Hospital.", "Operativo"],
                ["BM-101 Monitor", "UCI, cama 3", "Operativo"], ["BM-33 EEG", "UCI", "Operativo"],
                ["BM-00455 ECG", "UCI", "Mantenim."]]


def e_gancho1(p, dur):
    c = FONDO.copy()
    esc = 0.92 + 0.08 * il.suave(p / 0.2)
    il.desfibrilador(c, 540, 860, 1.25 * esc, pantalla_viva=False)
    d = ImageDraw.Draw(c)
    chip(d, 330, 1180, "Disponible", OPERATIVO, 60)
    a = il.rebote((p - 0.45) / 0.3)
    if a > 0:
        il.alerta(c, 760, 560, 230 * a)
        titulo(c, "DAÑADO", 330, int(120 * min(1, a)), FALLA)
    return c


def e_gancho2(p, dur):
    c = FONDO.copy()
    titulo(c, "En el Excel:", 330, 90)
    il.hoja_calculo(c, 110, 560, 860, FILAS_GANCHO, resaltar=1, tachado=(p - 0.55) / 0.25, alto_fila=110)
    if p > 0.75:
        il.alerta(c, 540, 1100, 180)
    return c


def e_excel(p, dur):
    c = FONDO.copy()
    titulo(c, "Hoja de cálculo", 300, 84)
    capa = Image.new("RGBA", (W, 1100), (0, 0, 0, 0))
    il.hoja_calculo(capa, 110, 40, 860, FILAS_DESORDEN, alto_fila=104, desorden=True)
    y = 470 - 120 * il.suave(p)
    c.paste(capa, (0, int(y)), capa)
    titulo(c, "Hoja de cálculo", 300, 84)
    return c


def e_chat(p, dur):
    c = FONDO.copy()
    titulo(c, "Grupo de chat", 300, 84)
    il.burbujas(c, [("¿El monitor de la UCI ya funciona?", False), ("Creo que sí", True),
                    ("¿Quién lo revisó?", False), ("Ni idea…", True)], p * 1.3)
    return c


def e_riesgo(p, dur):
    c = FONDO.copy()
    d = ImageDraw.Draw(c)
    pulso = 1 + 0.04 * math.sin(p * 12)
    il.alerta(c, 540, 700, int(300 * pulso))
    il.texto_centrado(d, 1010, "Falla sin resolver", "titulo", 96, BLANCO)
    if p > 0.35:
        il.texto_centrado(d, 1130, "+ paciente = riesgo", "titulo", 96, FALLA)
    return c


def e_logo(p, dur):
    c = FONDO.copy()
    a = il.rebote(p / 0.4)
    if a > 0:
        lado = int(300 * a)
        brillo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        r = 200 + 160 * il.suave(p)
        ImageDraw.Draw(brillo).ellipse((540 - r, 780 - r, 540 + r, 780 + r), fill=(108, 195, 198, int(60 * (1 - p))))
        c.paste(brillo, (0, 0), brillo)
        logo(c, 540, 780, max(lado, 4))
    if p > 0.3:
        d = ImageDraw.Draw(c)
        f = fuente("titulo", 104)
        a1 = d.textlength("BioMed", font=f); a2 = d.textlength("Manager", font=f)
        x = 540 - (a1 + a2) / 2
        d.text((x, 1060), "BioMed", font=f, fill=BLANCO, anchor="lm")
        d.text((x + a1, 1060), "Manager", font=f, fill=MARCA_300, anchor="lm")
    return c


def e_panel(p, dur):
    img = cap("panel_arriba")
    r0 = rect_ancho_completo(img, 0)
    r1 = rect_foco(img, [40, 650, 1090, 1100], 1.05)
    return con_titulo(escena_captura("panel_arriba", p, r0, r1), "App web · gratis")


def e_alta(p, dur):
    img = cap("alta_llena")
    r0 = rect_foco(img, [0, 500, 1170, 1300], 1.0)
    r1 = rect_foco(img, foco("alta_llena"), 2.2)
    return con_titulo(escena_captura("alta_llena", p, r0, r1, t_zoom=(0.2, 0.8), tap=0.72), "1 · Registro")


def e_operativo(p, dur):
    return captura_foco("lista_operativo", p, "1 · Registro", margen=1.2)


def e_reporte(p, dur):
    img = cap("reporte")
    r0 = rect_foco(img, [111, 950, 950, 400], 1.15)
    r1 = rect_foco(img, foco("reporte"), 1.4)
    return con_titulo(escena_captura("reporte", p, r0, r1, t_zoom=(0.35, 0.8), tap=0.75), "2 · Reporte de falla")


def e_confalla(p, dur):
    return captura_foco("con_falla", p, "2 · Reporte de falla", margen=2.0)


def e_intento(p, dur):
    return captura_foco("intento", p, "3 · ¿Operativo?", tap=0.7, margen=1.3)


def e_bloqueo(p, dur):
    return captura_foco("bloqueo", p, "BLOQUEADO", color=FALLA, temblor=1.0, margen=1.25)


def e_regla(p, dur):
    c = FONDO.copy()
    d = ImageDraw.Draw(c)
    titulo(c, "LA REGLA", 330, 120, MARCA_300)
    a = il.suave(p / 0.25)
    chip(d, 100, 645, "Con falla", FALLA, 54)
    if a > 0:
        d.line((470, 688, 470 + 90 * a, 688), fill=BLANCO, width=10)
    chip(d, 590, 645, "Operativo", OPERATIVO, 54)
    if p > 0.3:
        k = il.rebote((p - 0.3) / 0.25)
        cx, cy, r = 780, 688, 100 * k
        d.line((cx - r, cy - r, cx + r, cy + r), fill=FALLA, width=26)
        d.line((cx - r, cy + r, cx + r, cy - r), fill=FALLA, width=26)
    il.texto_centrado(d, 930, "Ningún equipo con una falla abierta figura como disponible", "titulo", 76, BLANCO,
                      ancho_max=860)
    return c


def e_bd(p, dur):
    c = FONDO.copy()
    d = ImageDraw.Draw(c)
    il.base_datos(c, 540, 760, int(380 * (0.9 + 0.1 * il.suave(p / 0.3))))
    alto = il.texto_centrado(d, 1080, "La regla vive en la base de datos", "titulo", 76, BLANCO, ancho_max=820)
    il.texto_centrado(d, 1080 + alto + 10, "no solo en la pantalla", "etiqueta", 54, MARCA_300)
    return c


def e_cierre(p, dur):
    img = cap("nota_cierre")
    r0 = rect_foco(img, [111, 1650, 950, 650], 1.1)
    r1 = rect_foco(img, foco("nota_cierre"), 1.9)
    return con_titulo(escena_captura("nota_cierre", p, r0, r1, t_zoom=(0.3, 0.8), tap=0.72), "4 · Reparación")


def e_vuelve(p, dur):
    return captura_foco("operativo_otra_vez", p, "4 · De vuelta al servicio", margen=2.0)


def e_historial(p, dur):
    return captura_foco("trazabilidad", p, "Trazabilidad", margen=1.08)


def e_qr(p, dur):
    return captura_foco("etiqueta_qr", p, "Etiqueta QR", margen=1.25)


def e_escaneo(p, dur):
    if p < 0.5:
        img = cap("etiqueta_qr")
        r = rect_foco(img, foco("etiqueta_qr"), 1.5)
        def visor(cuadro, q):
            d = ImageDraw.Draw(cuadro)
            m, L = 120, 90
            x0, y0, x1, y1 = FX + m, FY + 230, FX + FW - m, FY + 230 + (FW - 2 * m)
            for (ax, ay, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                d.line((ax, ay, ax + sx * L, ay), fill=MARCA_300, width=12)
                d.line((ax, ay, ax, ay + sy * L), fill=MARCA_300, width=12)
            yy = y0 + (y1 - y0) * (0.5 + 0.5 * math.sin(q * 14))
            d.line((x0 + 20, yy, x1 - 20, yy), fill=OPERATIVO, width=8)
        c = escena_captura("etiqueta_qr", p, r, r, extra=visor)
    else:
        img = cap("ficha_operativo")
        r0 = rect_ancho_completo(img, 0)
        r1 = rect_foco(img, [40, 300, 1100, 1100], 1.0)
        c = escena_captura("ficha_operativo", (p - 0.5) / 0.5, r0, r1)
    return con_titulo(c, "Escaneas el QR")


def e_indicadores(p, dur):
    img = cap("completa_panel")
    r0 = rect_ancho_completo(img, 1500)
    r1 = rect_ancho_completo(img, 3400)
    return con_titulo(escena_captura("completa_panel", p, r0, r1, t_zoom=(0.15, 0.9)), "Indicadores")


def e_excelexport(p, dur):
    if p < 0.45:
        img = cap("panel_arriba")
        r0 = rect_ancho_completo(img, 0)
        r1 = rect_foco(img, foco("panel_arriba"), 1.8)
        c = escena_captura("panel_arriba", p / 0.45, r0, r1, t_zoom=(0, 0.6), tap=0.62)
    else:
        c = FONDO.copy()
        q = il.suave((p - 0.45) / 0.2)
        capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        y = 560 + (1 - q) * 400
        d = ImageDraw.Draw(c)
        d.text((540, y - 70), "Inventario.xlsx", font=fuente("etiqueta", 54), fill=MARCA_300, anchor="mm")
        il.hoja_calculo(c, 80, int(y), 920, FILAS_EXPORT, alto_fila=96, cols=[0.52, 0.26, 0.22])
    return con_titulo(c, "Exportar a Excel")


def e_instalar(p, dur):
    c = FONDO.copy()
    il.pantalla_inicio(c, 250, 430, 580, 1040, p)
    titulo(c, "Se instala en el celular", 290, 72)
    return c


def e_autor(p, dur):
    c = FONDO.copy()
    d = ImageDraw.Draw(c)
    logo(c, 540, 560, 200)
    titulo(c, "Kevin Yépez", 790, 110)
    il.texto_centrado(d, 900, "Ingeniería Biomédica · Yachay Tech", "etiqueta", 50, MARCA_300)
    il.texto_centrado(d, 980, "Proyecto de Programación Avanzada", "texto", 46, BLANCO)
    d.rounded_rectangle((200, 1080, 880, 1170), radius=45, fill=MARCA_600)
    d.text((540, 1125), "biomedmanager.vercel.app", font=fuente("etiqueta", 46), fill=BLANCO, anchor="mm")
    return c


def e_pregunta(p, dur):
    c = FONDO.copy()
    d = ImageDraw.Draw(c)
    il.globo_pregunta(c, 540, 650, int(190 * il.rebote(p / 0.35)) or 1)
    il.texto_centrado(d, 980, "¿Qué función le agregarías?", "titulo", 92, BLANCO, ancho_max=820)
    if p > 0.5:
        il.texto_centrado(d, 1230, "Déjalo en los comentarios ↓", "etiqueta", 56, MARCA_300)
    return c


def e_compartir(p, dur):
    c = FONDO.copy()
    d = ImageDraw.Draw(c)
    il.compartir_icono(c, 540, 600, int(260 * il.rebote(p / 0.3)) or 1)
    il.texto_centrado(d, 900, "Compártelo con alguien que trabaje en salud", "titulo", 78, BLANCO, ancho_max=820)
    logo(c, 380, 1230, 110)
    d.text((460, 1230), "BioMedManager", font=fuente("titulo", 64), fill=BLANCO, anchor="lm")
    return c


ESCENA_FN = {
    "gancho1": e_gancho1, "gancho2": e_gancho2, "excel": e_excel, "chat": e_chat, "riesgo": e_riesgo,
    "logo": e_logo, "panel": e_panel, "alta": e_alta, "operativo": e_operativo, "reporte": e_reporte,
    "confalla": e_confalla, "intento": e_intento, "bloqueo": e_bloqueo, "regla": e_regla, "bd": e_bd,
    "cierre": e_cierre, "vuelve": e_vuelve, "historial": e_historial, "qr": e_qr, "escaneo": e_escaneo,
    "indicadores": e_indicadores, "excelexport": e_excelexport, "instalar": e_instalar, "autor": e_autor,
    "pregunta": e_pregunta, "compartir": e_compartir,
}

# --- Subtítulos -------------------------------------------------------------
def grupos_subtitulo(esc):
    """Divide las palabras de la escena en grupos de hasta 3 palabras (o ~18 letras)."""
    grupos, actual = [], []
    for w in esc["palabras"]:
        actual.append(w)
        letras = sum(len(x["texto"]) for x in actual)
        corta = w["texto"][-1] in ",.:;…?!" or len(actual) >= 3 or letras >= 16
        if corta:
            grupos.append(actual); actual = []
    if actual:
        grupos.append(actual)
    return grupos


SUBS = []
for esc in escenas:
    gs = grupos_subtitulo(esc)
    for i, g in enumerate(gs):
        ini = esc["ini"] + g[0]["ini"]
        fin = esc["ini"] + (gs[i + 1][0]["ini"] if i + 1 < len(gs) else min(esc["dur"], g[-1]["fin"] + 0.5))
        SUBS.append({"ini": ini, "fin": fin, "palabras": [(esc["ini"] + w["ini"], esc["ini"] + w["fin"], w["texto"]) for w in g]})


def dibujar_subtitulo(cuadro, t):
    for s in SUBS:
        if s["ini"] <= t < s["fin"]:
            textos = [w[2].strip(",.:;…") for w in s["palabras"]]
            activa = 0
            for i, (a, b, _) in enumerate(s["palabras"]):
                if t >= a:
                    activa = i
            subtitulo(cuadro, textos, activa, 1440)
            return


# --- Cuadros ------------------------------------------------------------------
def cuadro_en(t):
    for esc in escenas:
        if esc["ini"] <= t < esc["ini"] + esc["dur"] or esc is escenas[-1]:
            p = (t - esc["ini"]) / esc["dur"]
            c = ESCENA_FN[esc["id"]](max(0.0, min(1.0, p)), esc["dur"])
            break
    if t < escenas[0]["ini"]:
        c = ESCENA_FN["gancho1"](0, 1)
    dibujar_subtitulo(c, t)
    # pequeño destello al cambiar de escena
    for esc in escenas[1:]:
        dt = t - esc["ini"]
        if 0 <= dt < 0.12:
            capa = Image.new("RGB", (W, H), "#ffffff")
            c = Image.blend(c, capa, 0.18 * (1 - dt / 0.12))
            break
    return c


# --- Audio ----------------------------------------------------------------------
def leer_audio(ruta):
    datos = subprocess.run([FFMPEG, "-v", "error", "-i", str(ruta), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(datos, dtype=np.float32).astype(np.float64)


def leer_wav(ruta):
    with wave.open(str(ruta)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1) if w.getnchannels() > 1 else x


EVENTOS = [  # (escena, fracción, efecto, ganancia)
    ("gancho1", 0.0, "impacto", 0.55), ("gancho1", 0.45, "error", 0.25), ("gancho2", 0.55, "error", 0.25),
    ("logo", 0.0, "whoosh", 0.35), ("logo", 0.1, "exito", 0.25), ("alta", 0.0, "whoosh", 0.3),
    ("alta", 0.72, "toque", 0.4), ("reporte", 0.75, "toque", 0.4), ("confalla", 0.05, "error", 0.22),
    ("intento", 0.7, "toque", 0.4), ("bloqueo", 0.0, "error", 0.45), ("regla", 0.0, "whoosh", 0.3),
    ("regla", 0.3, "impacto", 0.3), ("cierre", 0.72, "toque", 0.4), ("vuelve", 0.05, "exito", 0.35),
    ("qr", 0.0, "whoosh", 0.3), ("escaneo", 0.5, "exito", 0.3), ("indicadores", 0.0, "whoosh", 0.25),
    ("excelexport", 0.28, "toque", 0.4), ("excelexport", 0.45, "whoosh", 0.25), ("instalar", 0.3, "exito", 0.28),
    ("pregunta", 0.0, "whoosh", 0.3), ("compartir", 0.0, "toque", 0.3),
]


def mezcla_audio():
    n = int(DURACION * SR) + SR
    voz = np.zeros(n)
    for esc in escenas:
        x = leer_audio(AUD / f"{esc['id']}.mp3")
        i = int(esc["ini"] * SR)
        voz[i:i + len(x)] += x[: n - i]
    inicio_ritmo = POR_ID["logo"]["ini"]
    mus = mu.musica(DURACION + 1, inicio_ritmo).mean(axis=1)
    mus = np.pad(mus, (0, max(0, n - len(mus))))[:n]
    mus /= np.max(np.abs(mus)) or 1
    # bajar la música cuando hay voz (ducking suave)
    activa = (np.abs(voz) > 0.02).astype(float)
    ventana = int(0.25 * SR)
    activa = np.convolve(activa, np.ones(ventana) / ventana, mode="same")
    activa = np.clip(activa * 4, 0, 1)
    gan = 0.16 - 0.08 * activa
    sfx = np.zeros(n)
    mu.sfx()
    for eid, frac, nombre, g in EVENTOS:
        esc = POR_ID[eid]
        x = leer_wav(AUD / f"sfx_{nombre}.wav")
        i = int((esc["ini"] + frac * esc["dur"]) * SR)
        sfx[i:i + len(x)] += x[: n - i] * g * 0.5
    voz /= np.max(np.abs(voz)) or 1
    total = voz * 0.9 + mus * gan + sfx
    total = total[: int(DURACION * SR)]
    total /= max(1.0, np.max(np.abs(total)) / 0.95)
    OUT.mkdir(exist_ok=True)
    ruta = OUT / "mezcla.wav"
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((total * 32767).astype("<i2").tobytes())
    return ruta


def normalizar(entrada, salida):
    """Normaliza a -14 LUFS integrados con pico real de -1.5 dBTP (dos pasadas de loudnorm).
    Antes comprime un poco y limita los picos para que loudnorm pueda subir el volumen en modo lineal."""
    comprimido = entrada.with_name("mezcla_comp.wav")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(entrada), "-af",
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=4,alimiter=limit=0.5:level=false",
                    str(comprimido)], check=True)
    entrada = comprimido
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(entrada), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    txt = r.stderr[r.stderr.rfind("{"): r.stderr.rfind("}") + 1]
    m = json.loads(txt)
    filtro = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(entrada), "-af", filtro, "-ar", str(SR), "-ac", "2", str(salida)],
                   check=True)


def main():
    OUT.mkdir(exist_ok=True)
    if "--prueba" in sys.argv:
        for esc in escenas:
            t = esc["ini"] + esc["dur"] * 0.6
            cuadro_en(t).resize((360, 640)).save(OUT / f"prueba_{esc['id']}.png")
        print("pruebas listas; duración:", round(DURACION, 2))
        return
    audio = normalizar(mezcla_audio(), OUT / "mezcla_norm.wav") or OUT / "mezcla_norm.wav"
    total = int(DURACION * FPS)
    cmd = [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(OUT / "BioMedManager_vertical.mp4")]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k in range(total):
        proc.stdin.write(cuadro_en(k / FPS).tobytes())
        if k % 150 == 0:
            print(f"{k}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("video listo:", round(DURACION, 2), "s")


if __name__ == "__main__":
    main()
