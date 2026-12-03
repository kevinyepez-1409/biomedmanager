"""Ilustraciones propias (dibujadas con código) para las escenas sin captura de la app."""
import math

from PIL import Image, ImageDraw

from estilo import (BLANCO, FALLA, MANTENIMIENTO, MARCA_300, MARCA_400, MARCA_600, MARCA_800, MARCA_900,
                    MARCA_950, OPERATIVO, W, chip, fuente, logo)

GRIS = "#e2e8f0"
GRIS_OSC = "#94a3b8"
TINTA = "#0f172a"


def suave(t):
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def rebote(t):
    t = max(0.0, min(1.0, t))
    return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2 if t < 1 else 1.0


def texto_centrado(d, y, texto, tipo, tam, color, ancho_max=900, interlinea=1.15):
    """Texto centrado con salto de línea automático."""
    f = fuente(tipo, tam)
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if d.textlength(prueba, font=f) <= ancho_max:
            actual = prueba
        else:
            lineas.append(actual); actual = p
    lineas.append(actual)
    for i, l in enumerate(lineas):
        d.text((W / 2 - 80 + 80, y + i * tam * interlinea), l, font=f, fill=color, anchor="mm")
    return len(lineas) * tam * interlinea


def desfibrilador(img, cx, cy, escala=1.0, pantalla_viva=False):
    d = ImageDraw.Draw(img)
    s = escala
    def R(x0, y0, x1, y1):
        return (cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s)
    # palas y cables
    for lado in (-1, 1):
        d.arc(R(lado * 60 - 160, -330, lado * 60 + 160, -60), 200 if lado < 0 else 270, 340 if lado < 0 else 20,
              fill=GRIS_OSC, width=int(10 * s))
        d.rounded_rectangle(R(lado * 210 - 70, -300, lado * 210 + 70, -235), radius=int(25 * s), fill="#cbd5e1",
                            outline=GRIS_OSC, width=int(4 * s))
    # cuerpo
    d.rounded_rectangle(R(-280, -200, 280, 200), radius=int(50 * s), fill=GRIS, outline=GRIS_OSC, width=int(6 * s))
    d.rounded_rectangle(R(-280, 120, 280, 200), radius=int(50 * s), fill="#cbd5e1")
    # pantalla
    d.rounded_rectangle(R(-230, -150, 80, 70), radius=int(18 * s), fill="#0b1220", outline="#334155", width=int(5 * s))
    if pantalla_viva:
        pts = [(-210, -40), (-140, -40), (-120, -100), (-95, 30), (-70, -40), (60, -40)]
    else:
        pts = [(-210, -40), (60, -40)]
    d.line([(cx + x * s, cy + y * s) for x, y in pts], fill=OPERATIVO if pantalla_viva else "#334155",
           width=int(7 * s))
    # perillas y botón
    d.ellipse(R(130, -130, 230, -30), fill="#cbd5e1", outline=GRIS_OSC, width=int(5 * s))
    d.line(R(180, -80, 205, -115), fill=TINTA, width=int(6 * s))
    d.rounded_rectangle(R(120, 0, 240, 60), radius=int(14 * s), fill=FALLA)
    # rayo
    rayo = [(-15, -25), (5, -25), (-5, 0), (15, 0), (-12, 32), (-2, 6), (-20, 6)]
    d.polygon([(cx + (x + 180) * s, cy + (y + 30) * s * 0.8) for x, y in rayo], fill=BLANCO)


def alerta(img, cx, cy, tam, color=FALLA):
    d = ImageDraw.Draw(img)
    h = tam * 0.9
    d.polygon([(cx, cy - h / 2), (cx + tam / 2, cy + h / 2), (cx - tam / 2, cy + h / 2)], fill=color)
    d.rounded_rectangle((cx - tam * 0.05, cy - h * 0.18, cx + tam * 0.05, cy + h * 0.2), radius=int(tam * 0.04), fill=BLANCO)
    r = tam * 0.055
    d.ellipse((cx - r, cy + h * 0.28 - r, cx + r, cy + h * 0.28 + r), fill=BLANCO)


def hoja_calculo(img, x, y, ancho, filas, resaltar=None, tachado=0.0, desorden=False, alto_fila=88, cols=None):
    """Tabla tipo hoja de cálculo genérica (sin logos)."""
    d = ImageDraw.Draw(img)
    cols = cols or [0.42, 0.30, 0.28]
    alto = alto_fila * (len(filas) + 1)
    d.rounded_rectangle((x - 14, y - 14, x + ancho + 14, y + alto + 14), radius=22, fill=BLANCO)
    f = fuente("etiqueta", int(alto_fila * 0.38))
    fh = fuente("etiqueta", int(alto_fila * 0.36))
    d.rectangle((x, y, x + ancho, y + alto_fila), fill="#e2e8f0")
    cab = ["Equipo", "Ubicación", "Estado"]
    cx = x
    for c, t in zip(cols, cab):
        d.text((cx + 18, y + alto_fila / 2), t, font=fh, fill="#475569", anchor="lm")
        cx += c * ancho
    for i, fila in enumerate(filas):
        yy = y + alto_fila * (i + 1)
        if resaltar == i:
            d.rectangle((x, yy, x + ancho, yy + alto_fila), fill="#fef9c3")
        cx = x
        for j, (c, t) in enumerate(zip(cols, fila)):
            color = TINTA
            if j == 2 and t.lower().startswith("disp"):
                color = "#15803d"
            if desorden and j == 2 and ("?" in t or "!" in t):
                color = "#b45309"
            d.text((cx + 18, yy + alto_fila / 2), t, font=f, fill=color, anchor="lm")
            cx += c * ancho
    # cuadrícula
    for i in range(len(filas) + 2):
        d.line((x, y + i * alto_fila, x + ancho, y + i * alto_fila), fill="#cbd5e1", width=2)
    cx = x
    for c in cols[:-1]:
        cx += c * ancho
        d.line((cx, y, cx, y + alto), fill="#cbd5e1", width=2)
    if resaltar is not None and tachado > 0:
        yy = y + alto_fila * (resaltar + 1.5)
        x0 = x + (cols[0] + cols[1]) * ancho + 10
        x1 = x0 + (ancho * cols[2] - 20) * suave(tachado)
        d.line((x0, yy, x1, yy), fill=FALLA, width=10)
    return alto


def burbujas(img, mensajes, t, x0=120, y0=560, ancho=840):
    """Conversación genérica: (texto, derecha?) que aparecen una tras otra."""
    d = ImageDraw.Draw(img)
    f = fuente("texto", 46)
    y = y0
    for i, (texto, derecha) in enumerate(mensajes):
        aparece = suave((t - i * 0.32) / 0.2)
        if aparece <= 0:
            break
        tw = d.textlength(texto, font=f)
        bw, bh = tw + 70, 110
        bx = x0 + ancho - bw if derecha else x0
        dy = (1 - aparece) * 40
        color = MARCA_600 if derecha else "#1e293b"
        d.rounded_rectangle((bx, y + dy, bx + bw, y + bh + dy), radius=40, fill=color)
        d.text((bx + 35, y + bh / 2 + dy), texto, font=f, fill=BLANCO, anchor="lm")
        y += bh + 34


def base_datos(img, cx, cy, tam):
    d = ImageDraw.Draw(img)
    w, h, e = tam, tam * 1.1, tam * 0.28
    for k in range(3):
        top = cy - h / 2 + k * h / 3
        d.rectangle((cx - w / 2, top + e / 2, cx + w / 2, top + h / 3 + e / 2), fill=MARCA_600)
        d.ellipse((cx - w / 2, top + h / 3, cx + w / 2, top + h / 3 + e), fill=MARCA_400 if k < 2 else MARCA_600)
        d.ellipse((cx - w / 2, top, cx + w / 2, top + e), fill=MARCA_300)
    # candado
    lx, ly, lw = cx + w * 0.35, cy + h * 0.25, tam * 0.55
    d.arc((lx - lw * 0.32, ly - lw * 0.75, lx + lw * 0.32, ly - lw * 0.05), 180, 360, fill=BLANCO, width=int(lw * 0.13))
    d.rounded_rectangle((lx - lw / 2, ly - lw * 0.4, lx + lw / 2, ly + lw * 0.4), radius=int(lw * 0.12), fill=MANTENIMIENTO,
                        outline=BLANCO, width=int(lw * 0.05))
    d.ellipse((lx - lw * 0.08, ly - lw * 0.12, lx + lw * 0.08, ly + lw * 0.04), fill=TINTA)


def celular(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x - 16, y - 16, x + w + 16, y + h + 16), radius=70, fill="#020617")
    d.rounded_rectangle((x, y, x + w, y + h), radius=56, fill=MARCA_800)
    d.rounded_rectangle((x + w / 2 - 70, y + 18, x + w / 2 + 70, y + 46), radius=14, fill="#020617")


def pantalla_inicio(img, x, y, w, h, t):
    """Pantalla de inicio genérica con íconos neutros; el de la app aparece con rebote."""
    celular(img, x, y, w, h)
    d = ImageDraw.Draw(img)
    colores = ["#334155", "#475569", "#3f3f46", "#52525b", "#374151", "#44403c"]
    lado, mx, my = 120, (w - 4 * 120) / 5, 70
    k = 0
    for fila in range(4):
        for col in range(4):
            ix = x + mx + col * (lado + mx)
            iy = y + 130 + fila * (lado + my)
            if fila == 2 and col == 1:
                esc = rebote((t - 0.25) / 0.45)
                if esc > 0:
                    lt = int(lado * esc)
                    logo(img, int(ix + lado / 2), int(iy + lado / 2), max(lt, 2))
                    if esc > 0.6:
                        d.text((ix + lado / 2, iy + lado + 26), "BioMed", font=fuente("etiqueta", 26),
                               fill=BLANCO, anchor="mm")
            else:
                d.rounded_rectangle((ix, iy, ix + lado, iy + lado), radius=30, fill=colores[k % len(colores)])
            k += 1


def compartir_icono(img, cx, cy, tam):
    d = ImageDraw.Draw(img)
    pts = [(cx + tam * 0.3, cy - tam * 0.35), (cx - tam * 0.3, cy), (cx + tam * 0.3, cy + tam * 0.35)]
    d.line([pts[0], pts[1], pts[2]], fill=MARCA_300, width=int(tam * 0.08))
    r = tam * 0.15
    for px, py in pts:
        d.ellipse((px - r, py - r, px + r, py + r), fill=MARCA_300)


def globo_pregunta(img, cx, cy, tam):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - tam, cy - tam * 0.7, cx + tam, cy + tam * 0.6), radius=int(tam * 0.4), fill=MARCA_600)
    d.polygon([(cx - tam * 0.4, cy + tam * 0.55), (cx - tam * 0.7, cy + tam * 0.95), (cx - tam * 0.05, cy + tam * 0.55)],
              fill=MARCA_600)
    d.text((cx, cy - tam * 0.05), "?", font=fuente("titulo", int(tam * 1.1)), fill=BLANCO, anchor="mm")
