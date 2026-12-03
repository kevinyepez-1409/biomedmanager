"""Captura la app en tamaño de celular (390x844, x3 = 1170x2532) desde la ventana de Edge abierta
con --remote-debugging-port=9333. La sesión la inicia el usuario en esa ventana.

Uso:
  python capturar.py foto  <archivo.png> [url]       -> una captura
  python capturar.py video <carpeta> <segundos> [url] -> cuadros a 30 fps (screencast)
"""
import base64
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ANCHO, ALTO, ESCALA = 390, 844, 3


def pagina_app(navegador):
    for ctx in navegador.contexts:
        for p in ctx.pages:
            if "biomedmanager" in p.url:
                return p
    return navegador.contexts[0].pages[0]


def preparar(p, url=None):
    cdp = p.context.new_cdp_session(p)
    cdp.send("Emulation.setDeviceMetricsOverride",
             {"width": ANCHO, "height": ALTO, "deviceScaleFactor": ESCALA, "mobile": True})
    cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
    if url:
        p.goto(url, wait_until="networkidle")
    p.wait_for_timeout(800)
    return cdp


def main():
    modo = sys.argv[1]
    with sync_playwright() as pw:
        nav = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
        p = pagina_app(nav)
        if modo == "foto":
            salida = Path(sys.argv[2])
            cdp = preparar(p, sys.argv[3] if len(sys.argv) > 3 else None)
            datos = cdp.send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
            salida.parent.mkdir(parents=True, exist_ok=True)
            salida.write_bytes(base64.b64decode(datos["data"]))
            print("ok", salida, p.url)
        elif modo == "video":
            carpeta = Path(sys.argv[2]); seg = float(sys.argv[3])
            carpeta.mkdir(parents=True, exist_ok=True)
            cdp = preparar(p, sys.argv[4] if len(sys.argv) > 4 else None)
            cuadros = []

            def al_cuadro(ev):
                cuadros.append((time.time(), ev["data"]))
                cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})

            cdp.on("Page.screencastFrame", al_cuadro)
            cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92,
                                              "maxWidth": ANCHO * ESCALA, "maxHeight": ALTO * ESCALA})
            fin = time.time() + seg
            while time.time() < fin:
                p.wait_for_timeout(50)
            cdp.send("Page.stopScreencast")
            for i, (t, d) in enumerate(cuadros):
                (carpeta / f"{i:05d}_{t:.3f}.jpg").write_bytes(base64.b64decode(d))
            print("cuadros:", len(cuadros))


if __name__ == "__main__":
    main()
