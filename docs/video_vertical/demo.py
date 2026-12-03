"""Hace la demostración real en la app (ventana de Edge con la sesión del usuario) y guarda
capturas de celular (1170x2532) con la posición de los elementos importantes para hacer zoom.

Salida: capturas/demo_XX_nombre.png y capturas/demo.json
Crea en la cuenta: BM-101 (monitor), BM-102 (bomba) y BM-103 (desfibrilador de la demo).
"""
import base64
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).parent
CAP = AQUI / "capturas"
URL = "https://biomedmanager.vercel.app"
ANCHO, ALTO, ESCALA = 390, 844, 3
meta = {}


JSON = CAP / "demo.json"
if JSON.exists():
    meta.update(json.loads(JSON.read_text(encoding="utf-8")))


def foto(p, cdp, nombre, foco=None, extra=None):
    p.wait_for_timeout(700)
    datos = cdp.send("Page.captureScreenshot", {"format": "png"})
    numero = meta[nombre]["archivo"][5:7] if nombre in meta else f"{len(meta) + 1:02d}"
    archivo = CAP / f"demo_{numero}_{nombre}.png"
    archivo.write_bytes(base64.b64decode(datos["data"]))
    caja = None
    if foco is not None:
        b = foco.bounding_box(timeout=8000)
        if b:
            caja = [round(v * ESCALA) for v in (b["x"], b["y"], b["width"], b["height"])]
    meta[nombre] = {"archivo": archivo.name, "foco": caja, **(extra or {})}
    JSON.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(nombre, caja, flush=True)


def alta(p, codigo, nombre, marca, modelo, ubicacion, cdp=None):
    p.get_by_role("button", name="Agregar equipo").first.click()
    d = p.get_by_role("dialog")
    d.wait_for()
    if cdp:
        foto(p, cdp, "alta_vacia", d)
    for campo, valor in (("codigo", codigo), ("nombre", nombre), ("marca", marca),
                         ("modelo", modelo), ("ubicacion", ubicacion)):
        d.locator(f"input[name={campo}]").fill(valor)
    if cdp:
        foto(p, cdp, "alta_llena", d.get_by_role("button", name="Guardar equipo"))
    d.get_by_role("button", name="Guardar equipo").click()
    d.wait_for(state="detached", timeout=15000)
    p.wait_for_timeout(1200)


def main():
    CAP.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        nav = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
        p = [pg for c in nav.contexts for pg in c.pages if "biomedmanager" in pg.url][0]
        cdp = p.context.new_cdp_session(p)
        cdp.send("Emulation.setDeviceMetricsOverride",
                 {"width": ANCHO, "height": ALTO, "deviceScaleFactor": ESCALA, "mobile": True})
        p.set_default_timeout(15000)
        if len(sys.argv) > 1 and sys.argv[1] == "panel":
            return panel(p, cdp)
        if len(sys.argv) > 1 and sys.argv[1] == "resto":
            # La falla ya está registrada en la ficha abierta: seguir desde ahí.
            href = p.url.replace(URL, "")
            return resto(p, cdp, href)
        p.goto(URL + "/", wait_until="networkidle")
        p.wait_for_timeout(1500)

        existentes = p.locator("main").inner_text()
        if "BM-101" not in existentes:
            alta(p, "BM-101", "Monitor multiparámetro", "Philips", "IntelliVue MX450", "UCI, cama 3")
        if "BM-102" not in existentes:
            alta(p, "BM-102", "Bomba de infusión", "B. Braun", "Infusomat Space", "Hospitalización")
        if "BM-103" in existentes:
            raise SystemExit("BM-103 ya existe: cambia el código de la demo")
        alta(p, "BM-103", "Desfibrilador", "Zoll", "R Series", "Emergencias", cdp)

        # Lista filtrada con los equipos nuevos
        p.get_by_placeholder("Buscar por código, nombre, marca…").fill("BM-10")
        p.wait_for_timeout(600)
        fila = p.locator("a[href^='/equipos/']").filter(has_text="BM-103").last
        fila.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, 200)")
        foto(p, cdp, "lista_operativo", fila)
        href = fila.get_attribute("href")

        # Ficha
        p.goto(URL + href, wait_until="networkidle")
        p.wait_for_timeout(1500)
        foto(p, cdp, "ficha_operativo", p.get_by_text("Estado actual").first)

        # Reporte de falla
        p.get_by_role("radio", name="Falla").click()
        texto = p.locator("textarea").first
        texto.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, 150)")
        texto.fill("La pantalla no enciende al conectar la alimentación.")
        foto(p, cdp, "reporte", p.get_by_role("button", name="Registrar falla"))
        p.get_by_role("button", name="Registrar falla").click()
        p.wait_for_timeout(2500)
        resto(p, cdp, href)


def resto(p, cdp, href):
    if True:
        p.evaluate("window.scrollTo(0, 0)")
        foto(p, cdp, "con_falla", p.get_by_text("Con falla", exact=True).first)

        # Intento de marcar operativo -> bloqueo
        boton_op = p.get_by_role("button", name="Marcar operativo")
        boton_op.scroll_into_view_if_needed()
        foto(p, cdp, "intento", boton_op)
        boton_op.click()
        p.wait_for_timeout(1200)
        aviso = p.get_by_text("No se puede marcar como Operativo").first
        aviso.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, -120)")
        foto(p, cdp, "bloqueo", aviso)

        # Resolver con nota
        p.get_by_role("button", name="Resolver").first.click()
        p.wait_for_timeout(500)
        nota = p.locator("textarea").last
        nota.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, 150)")
        nota.fill("Se reemplazó el cable de alimentación y se verificó el equipo.")
        foto(p, cdp, "nota_cierre", p.get_by_role("button", name="Confirmar resolución"))
        p.get_by_role("button", name="Confirmar resolución").click()
        p.wait_for_timeout(2500)

        boton_op = p.get_by_role("button", name="Marcar operativo")
        boton_op.scroll_into_view_if_needed()
        boton_op.click()
        p.wait_for_timeout(2500)
        p.evaluate("window.scrollTo(0, 0)")
        foto(p, cdp, "operativo_otra_vez", p.get_by_text("Estado actual").first)

        # Trazabilidad
        traz = p.get_by_role("heading", name="Trazabilidad de estados")
        traz.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, -40)")
        foto(p, cdp, "trazabilidad", traz)

        # Etiqueta QR
        p.goto(URL + href + "/etiqueta", wait_until="networkidle")
        p.wait_for_timeout(2000)
        foto(p, cdp, "etiqueta_qr", p.locator("img[alt^='Código QR']").first)

        panel(p, cdp)


def panel(p, cdp):
    if True:
        # Panel: indicadores y gráficos
        p.goto(URL + "/", wait_until="networkidle")
        p.wait_for_timeout(2000)
        foto(p, cdp, "panel_arriba", p.get_by_role("button", name="Exportar a Excel"))
        p.get_by_text("Tiempo medio de reparación").first.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, -250)")
        foto(p, cdp, "panel_indicadores", p.get_by_text("Tiempo medio de reparación").first)
        graf = p.get_by_text("Estado del inventario").first
        graf.scroll_into_view_if_needed()
        p.evaluate("window.scrollBy(0, -60)")
        foto(p, cdp, "panel_graficos", graf)

        # Restaurar el tamaño normal de la ventana
        cdp.send("Emulation.clearDeviceMetricsOverride")
        (CAP / "demo.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
