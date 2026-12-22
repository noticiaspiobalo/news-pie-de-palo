import sys, re, weasyprint, pypdfium2, logging, pathlib
from weasyprint.text.fonts import FontConfiguration
fc = FontConfiguration()
logging.getLogger('weasyprint').setLevel(logging.ERROR)
src, ancho, salida = sys.argv[1], int(sys.argv[2]), sys.argv[3]
oscuro = len(sys.argv) > 4 and sys.argv[4] == "oscuro"
css = (pathlib.Path(src).parent / "estilos.css").read_text()
def bloque(css, i):
    # devuelve el índice de la llave que cierra el bloque que abre en i
    n = 0
    for j in range(i, len(css)):
        if css[j] == "{": n += 1
        elif css[j] == "}":
            n -= 1
            if n == 0: return j
def aplanar(css):
    out, i = "", 0
    while True:
        m = re.compile(r"@media\s*\(([^)]*)\)\s*\{").search(css, i)
        if not m: return out + css[i:]
        fin = bloque(css, m.end() - 1)
        cond, cuerpo = m.group(1), css[m.end():fin]
        ok = False
        if cond.startswith("min-width"): ok = ancho >= int(re.findall(r"\d+", cond)[0])
        elif "prefers-color-scheme" in cond: ok = oscuro
        out += css[i:m.start()] + (cuerpo if ok else "")
        i = fin + 1
html = pathlib.Path(src).read_text().replace('<link rel="stylesheet" href="estilos.css">', "")
extra = f"@page{{size:{ancho}px 7000px;margin:0}} .secciones{{position:static}}"
doc = weasyprint.HTML(string=html, base_url=str(pathlib.Path(src).parent)+"/").render(
    stylesheets=[weasyprint.CSS(string=aplanar(css).replace("font-weight:500 900;",""), base_url=str(pathlib.Path(src).parent)+"/", font_config=fc), weasyprint.CSS(string=extra)], font_config=fc)
html_box = doc.pages[0]._page_box.children[0]
alto = int(html_box.margin_height()) + 2
img = pypdfium2.PdfDocument(doc.write_pdf())[0].render(scale=4/3).to_pil()
img.crop((0, 0, img.width, min(img.height, alto))).save(salida)
print(salida, img.width, alto)
