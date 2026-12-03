"""Genera la narración por escenas con edge-tts (voz es-MX-JorgeNeural) y guarda el tiempo de cada palabra.

Cada escena se genera aparte: así la duración de cada escena sale de la voz real.
Para la voz se usa la pronunciación (Bio Med Mánayer, cu erre, Yáchai Tec); los subtítulos usan la forma escrita.
Salida: audio/escena_XX.mp3 y audio/tiempos.json
"""
import asyncio
import json
import re
from pathlib import Path

import edge_tts

AQUI = Path(__file__).parent
SALIDA = AQUI / "audio"
VOZ = "es-MX-JorgeNeural"
VELOCIDAD = "+8%"

# (id, texto escrito para subtítulos)
ESCENAS = [
    ("gancho1", "Este desfibrilador está dañado…"),
    ("gancho2", "pero en el Excel dice: disponible."),
    ("excel", "En muchas clínicas pequeñas, el inventario de equipos médicos vive en una hoja de cálculo…"),
    ("chat", "o en un grupo de WhatsApp."),
    ("riesgo", "Y nada impide que un equipo con una falla llegue a un paciente."),
    ("logo", "Por eso creé BioMedManager."),
    ("panel", "Una app web gratuita para controlar cada equipo y cada falla, de principio a fin."),
    ("alta", "Mira: registro el desfibrilador…"),
    ("operativo", "y aparece como operativo."),
    ("reporte", "Alguien nota que la pantalla no enciende y reporta la falla."),
    ("confalla", "El equipo pasa solo a «Con falla»."),
    ("intento", "Ahora intento marcarlo operativo otra vez…"),
    ("bloqueo", "y la app no me deja."),
    ("regla", "Esa es la regla: ningún equipo con una falla abierta puede figurar como disponible."),
    ("bd", "Y está en la base de datos, no solo en el botón."),
    ("cierre", "Cuando el técnico lo repara, cierra la falla con una nota…"),
    ("vuelve", "y recién ahí vuelve al servicio."),
    ("historial", "Cada cambio queda en un historial que nadie puede editar."),
    ("qr", "Cada equipo tiene su código QR."),
    ("escaneo", "Lo escaneas y llegas directo a su ficha."),
    ("indicadores", "En el panel ves cuántos equipos están disponibles y cuánto tardan en repararse."),
    ("excelexport", "Y con un clic, todo el inventario a Excel."),
    ("instalar", "Además, se instala en el celular como cualquier app."),
    ("autor", "La hice para mi proyecto de Programación Avanzada en Yachay Tech."),
    ("pregunta", "¿Qué función le agregarías tú? Déjamelo en los comentarios…"),
    ("compartir", "y compártelo con alguien que trabaje en salud."),
]

# escrito -> como lo debe decir la voz
PRONUNCIACION = {
    "BioMedManager": "Bio Med Mánayer",
    "QR": "Q R",
    "Yachay Tech": "Yáchai Tec",
    "WhatsApp": "guatsap",
}


# Ajustes solo en ciertas escenas (comprobados transcribiendo el audio con faster-whisper)
PRONUNCIACION_ESCENA = {
    "panel": [("app", "áp")],
    "instalar": [("app", "ap")],
    "escaneo": [("escaneas y", "escaneas, y")],
}


def para_voz(texto: str, eid: str = "") -> str:
    for escrito, dicho in PRONUNCIACION_ESCENA.get(eid, []):
        texto = texto.replace(escrito, dicho)
    for escrito, dicho in PRONUNCIACION.items():
        texto = texto.replace(escrito, dicho)
    return texto.replace("«", "").replace("»", "")


def palabras_escritas(texto: str) -> list[str]:
    """Palabras del subtítulo, con la puntuación pegada para mostrarla."""
    return texto.replace("«", "").replace("»", "").split()


def normal(p: str) -> str:
    return re.sub(r"[^\wáéíóúñü]", "", p.lower())


async def generar(eid: str, texto: str) -> dict:
    com = edge_tts.Communicate(para_voz(texto, eid), VOZ, rate=VELOCIDAD, boundary="WordBoundary")
    audio = bytearray()
    limites = []
    async for parte in com.stream():
        if parte["type"] == "audio":
            audio.extend(parte["data"])
        elif parte["type"] == "WordBoundary":
            limites.append({"dicho": parte["text"], "ini": parte["offset"] / 1e7,
                            "fin": (parte["offset"] + parte["duration"]) / 1e7})
    (SALIDA / f"{eid}.mp3").write_bytes(bytes(audio))

    # Emparejar palabras dichas con palabras escritas (las sustituidas ocupan varias dichas).
    escritas = palabras_escritas(texto)
    dichas_por_escrita = []
    for w in escritas:
        base = w.strip("…,.:;!?¿¡")
        n = len(para_voz(base).split()) if base else 1
        dichas_por_escrita.append(n)
    # "Yachay Tech" son dos palabras escritas que se dicen como dos: ya cuadra.
    palabras, i = [], 0
    for w, n in zip(escritas, dichas_por_escrita):
        grupo = limites[i:i + n]
        if not grupo:
            break
        palabras.append({"texto": w, "ini": grupo[0]["ini"], "fin": grupo[-1]["fin"]})
        i += n
    if len(palabras) != len(escritas) or i != len(limites):
        print(f"AVISO {eid}: {len(escritas)} escritas, {len(limites)} dichas ->",
              [l["dicho"] for l in limites])
    return {"id": eid, "texto": texto, "palabras": palabras}


async def main():
    SALIDA.mkdir(exist_ok=True)
    datos = []
    for eid, texto in ESCENAS:
        datos.append(await generar(eid, texto))
    (SALIDA / "tiempos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("escenas:", len(datos))


if __name__ == "__main__":
    asyncio.run(main())
