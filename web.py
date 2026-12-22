#!/usr/bin/env python3
"""
Genera la página web estática de la gaceta a partir de notas.json.

  python3 web.py salida/<fecha>/notas.json            # deja el sitio en sitio/
  python3 web.py salida/<fecha>/notas.json --salida otra_carpeta

Seguridad (por qué está hecho así):
  - Sitio 100 % estático: no hay servidor, base de datos, formularios ni JavaScript
    que atacar. Solo archivos HTML y CSS.
  - Todo el texto que viene de los feeds se escapa antes de ponerlo en la página,
    así nadie puede colar código a través de un título o un resumen.
  - Solo se aceptan links que empiezan con http:// o https:// (se descartan
    javascript:, data: y cualquier otra cosa rara).
  - Los links externos abren en otra pestaña con rel="noopener noreferrer nofollow".
  - vercel.json agrega cabeceras de seguridad (CSP estricta, HSTS, anti-iframe, etc.).
  - No hay claves ni datos privados en ningún archivo del sitio.
"""

import argparse
import sys
import datetime as dt
import html
import json
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ilustraciones  # dibujos propios por tema
from urllib.parse import urlsplit

AQUI = Path(__file__).resolve().parent
REGIONES = {"sanjuan": "San Juan", "cuyo": "Cuyo", "pais": "País"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def e(texto):
    """Escapa texto para HTML (incluye comillas, sirve dentro de atributos)."""
    return html.escape(str(texto or ""), quote=True)


def link_seguro(url):
    """Devuelve la URL solo si es http/https y tiene dominio; si no, None."""
    try:
        partes = urlsplit(str(url or "").strip())
    except ValueError:
        return None
    if partes.scheme not in ("http", "https") or not partes.netloc:
        return None
    if any(c in str(url) for c in '"<>\\ \n\r\t'):
        return None
    return partes.geturl()


def a_externo(url, texto):
    seguro = link_seguro(url)
    if not seguro:
        return e(texto)
    return (f'<a href="{e(seguro)}" target="_blank" '
            f'rel="noopener noreferrer nofollow">{e(texto)}</a>')


def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


LOGO = """<svg class="logo" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><rect width="48" height="48" fill="#0e0e10"/><circle cx="31" cy="19" r="8" fill="#ff5a36"/><polygon points="4,38 13,25 19,29 27,17 35,26 44,38" fill="#f3f0e8"/><rect x="4" y="38" width="40" height="4" fill="#c6ff3d"/></svg>"""

CORTOS = {"sanjuan": "SJ", "cuyo": "CUYO", "pais": "PAÍS"}


def plantilla(titulo, marca, cuerpo, redes, descripcion, hoy=None, actual="inicio", total=None):
    enlaces_redes = "".join(
        f"<li>{a_externo(url, nombre)}</li>" for nombre, url in redes.items() if link_seguro(url))
    redes_html = (f'<ul class="redes">{enlaces_redes}</ul>' if enlaces_redes
                  else '<p class="pronto">Muy pronto nos vas a encontrar en Instagram, Facebook, WhatsApp y TikTok.</p>')
    if hoy:
        partes = [f"Edición {hoy.strftime('%H:%M')}", fecha_larga(hoy)]
        if total is not None:
            partes.append(f"{total} notas con fuente")
        barra = "".join(f"<span>{e(x)}</span>" for x in partes)
    else:
        barra = "<span>Noticias sin vueltas</span><span>San Juan · Cuyo · País</span>"
    if actual == "inicio":
        enlaces = ('<a href="#sanjuan" class="pill pill-sanjuan">San Juan</a>'
                   '<a href="#cuyo" class="pill pill-cuyo">Cuyo</a>'
                   '<a href="#pais" class="pill pill-pais">País</a>'
                   '<a href="como-trabajamos.html" class="pill">Cómo trabajamos</a>')
    else:
        enlaces = ('<a href="index.html" class="pill">← Hoy</a>'
                   '<a href="como-trabajamos.html" class="pill" aria-current="page">Cómo trabajamos</a>')
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="stylesheet" href="estilos.css">
<link rel="icon" href="icono.svg" type="image/svg+xml">
</head>
<body>
<a class="saltar" href="#contenido">Saltar al contenido</a>
<div class="ticker"><div class="ancho">{barra}</div></div>
<header class="tope">
  <div class="ancho tope-fila">
    <a class="marca" href="index.html" aria-label="{e(marca)}, inicio">{LOGO}<span>{e(marca)}</span></a>
    <nav class="secciones" aria-label="Secciones">{enlaces}</nav>
  </div>
</header>
<main id="contenido">
{cuerpo}
</main>
<footer class="pie">
  <div class="ancho">
    <p class="pie-frase">Lo que pasó.<br>Quién lo dijo.<br><span>Sin vueltas.</span></p>
    <div class="pie-grilla">
      <div><h2>Seguinos</h2>{redes_html}</div>
      <div><h2>Transparencia</h2><p><a href="como-trabajamos.html">Cómo trabajamos y qué fuentes leemos</a></p></div>
      <div><h2>Errores</h2><p>¿Viste uno? Avisanos y lo corregimos a la vista.</p></div>
    </div>
    <p class="pie-marca">{LOGO}<span>{e(marca)}</span> · Cada nota es un resumen propio. La nota completa está en el medio citado.</p>
  </div>
</footer>
</body>
</html>
"""


def tarjeta(n, numero, region):
    fuentes = [f for f in n.get("fuentes", []) if isinstance(f, dict)]
    links = "".join(f"<li>{a_externo(f.get('link'), 'Leer en ' + str(f.get('nombre', 'la fuente')))}</li>"
                    for f in fuentes)
    cat = n.get("categoria", "")
    chips = [f'<span class="tag tag-{e(region)}">{e(REGIONES.get(region, region))}</span>']
    if cat and cat != "otros":
        chips.append(f'<span class="tag">{e(cat)}</span>')
    if len(fuentes) > 1:
        chips.append(f'<span class="tag tag-ok">✓ {len(fuentes)} medios</span>')
    return f"""<article class="ficha" id="nota-{numero}">
  <div class="ficha-ilustracion">{ilustraciones.svg(cat, region, titulo=n.get("titulo", ""))}</div>
  <div class="ficha-cabeza"><span class="num">{numero:02d}</span><div class="tags">{"".join(chips)}</div></div>
  <h3 class="titular">{e(n.get("titulo"))}</h3>
  <p class="resumen">{e(n.get("resumen"))}</p>
  <ul class="fuentes" aria-label="Fuentes">{links}</ul>
</article>"""


def pagina_inicio(notas, marca, hoy, redes):
    numeradas, bloques, resumen = [], [], []
    k = 0
    for region in REGIONES:
        for n in [n for n in notas if n.get("region") == region]:
            k += 1
            numeradas.append((k, region, n))
    for region, nombre in REGIONES.items():
        de_region = [(k, n) for k, r, n in numeradas if r == region]
        if not de_region:
            continue
        k0, n0 = de_region[0]
        resumen.append(f'<li><a href="#nota-{k0}"><span class="tag tag-{e(region)}">{e(nombre)}</span>'
                       f'<span class="linea">{e(n0.get("titulo"))}</span></a></li>')
        cantidad = len(de_region)
        fichas = "\n".join(tarjeta(n, k, region) for k, n in de_region)
        bloques.append(
            f'<section class="region region-{e(region)}" id="{e(region)}" aria-labelledby="t-{e(region)}">\n'
            f'<div class="ancho"><header class="region-cabeza"><h2 id="t-{e(region)}">{e(nombre)}</h2>'
            f'<span class="cuenta">{cantidad:02d} {"nota" if cantidad == 1 else "notas"}</span></header>\n'
            f'<div class="grilla">\n{fichas}\n</div></div>\n</section>')
    if not bloques:
        cuerpo = '<div class="ancho"><p class="vacio">Todavía no hay notas en esta edición. Volvé en un rato.</p></div>'
    else:
        cuerpo = (f'<section class="portada"><div class="ancho portada-fila">'
                  f'<h1 class="lema">Noticias de San Juan, Cuyo y el país. <span>Sin vueltas.</span> Con fuente.</h1>'
                  f'<div class="briefing"><p class="briefing-titulo">Lo que tenés que saber hoy</p>'
                  f'<ol>{"".join(resumen)}</ol></div>'
                  f'</div></section>\n' + "\n".join(bloques))
    return plantilla(f"{marca} · Noticias de San Juan, Cuyo y el país", marca, cuerpo, redes,
                     "Resumen diario y objetivo de las noticias de San Juan, Cuyo y Argentina, siempre con la fuente.",
                     hoy=hoy, actual="inicio", total=len(numeradas))


def pagina_como_trabajamos(marca, fuentes, redes):
    fuentes = [f for f in fuentes if f.get("activo", True) and f.get("tipo") != "radar"]  # solo medios que se leen hoy
    lista = "".join(f"<li>{e(n)}</li>" for n in sorted({f["nombre"] for f in fuentes}))
    reglas = [
        ("Resúmenes propios", "Cortos, con nuestras palabras y en sanjuanino. No copiamos notas ni usamos fotos de otros medios: las imágenes son ilustraciones propias."),
        ("Todo con fuente", "Cada nota dice qué medio la publicó, con el link para leerla completa."),
        ("Lo no comprobado, atribuido", "Usamos “según” o “informó” cuando algo no está confirmado."),
        ("Sin opinión", "Nada de adjetivos de opinión ni títulos gancho."),
        ("Dos medios mejor que uno", "Preferimos noticias que confirman dos medios o una fuente oficial."),
        ("Un programa y una persona", "Un programa junta, ordena y resume las noticias. Lo sensible no sale hasta que una persona lo revisa."),
        ("Cuidado con lo sensible", "Menores, víctimas y policiales siempre pasan por revisión, y ahí no hay chiste que valga."),
        ("Errores a la vista", "Si nos equivocamos, corregimos y decimos qué cambió."),
    ]
    items = "".join(f'<li class="ficha"><span class="num">{i:02d}</span><strong>{e(t)}</strong><span class="regla-texto">{e(d)}</span></li>'
                    for i, (t, d) in enumerate(reglas, 1))
    cuerpo = f"""<section class="portada"><div class="ancho">
<h1 class="lema">Cómo <span>trabajamos.</span></h1>
<p class="bajada">{e(marca)} resume lo más importante de San Juan, Cuyo y el país. No opinamos: te contamos lo que pasó, al toque y sin vueltas, y siempre te decimos quién lo publicó.</p>
</div></section>
<section class="region"><div class="ancho">
<header class="region-cabeza"><h2>Reglas</h2><span class="cuenta">{len(reglas):02d}</span></header>
<ol class="grilla reglas">{items}</ol>
<p class="nota-aparte">La publicidad, si la hay, va marcada y nunca decide qué noticias contamos.</p>
<header class="region-cabeza"><h2>Fuentes</h2><span class="cuenta">{len(set(f["nombre"] for f in fuentes)):02d}</span></header>
<ul class="lista-fuentes">{lista}</ul>
</div></section>"""
    return plantilla(f"Cómo trabajamos · {marca}", marca, cuerpo, redes,
                     f"Las reglas editoriales y las fuentes de {marca}.", actual="reglas")


ESTILOS = """/* Noticias Pie de Palo. Estilo directo: bordes gruesos, sombras duras, color por región. Sin recursos externos. */
@font-face{font-family:"Big Shoulders";src:url("fuentes/bigshoulders.woff2") format("woff2");font-weight:600 900;font-style:normal;font-display:swap}
:root{
  --tinta:#0e0e10;--papel:#f3f0e8;--sup:#ffffff;--gris:#5a5a63;--borde:#0e0e10;
  --sol:#ff5a36;--violeta:#8b7bff;--cielo:#2fb8ff;--lima:#c6ff3d;
  --s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:32px;--s7:48px;--s8:64px;--s9:96px;
  --linea:2px;--sombra:6px 6px 0 var(--borde);--sombra-chica:3px 3px 0 var(--borde);
  --sans:"Inter","Helvetica Neue",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
  --display:"Big Shoulders","Arial Narrow","Helvetica Neue",system-ui,sans-serif;
  --t:150ms ease;
}
@media (prefers-color-scheme:dark){
  :root{--tinta:#f3f0e8;--papel:#0e0e10;--sup:#17171b;--gris:#a7a7b0;--borde:#f3f0e8}
}
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:var(--sans);font-size:1rem;line-height:1.55;background:var(--papel);color:var(--tinta)}
a{color:inherit}
a:focus-visible{outline:3px solid var(--sol);outline-offset:3px}
.ancho{width:100%;max-width:1200px;margin:0 auto;padding:0 var(--s4)}
@media (min-width:700px){.ancho{padding:0 var(--s6)}}
.saltar{position:absolute;left:var(--s2);top:-100px;background:var(--lima);color:#0e0e10;padding:var(--s2) var(--s4);font-weight:800;z-index:10;border:var(--linea) solid #0e0e10}
.saltar:focus{top:var(--s2)}

/* Barra superior tipo ticker */
.ticker{background:#0e0e10;color:var(--lima);font-family:var(--display);font-size:.9375rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em}
.ticker .ancho{display:flex;flex-wrap:wrap;gap:var(--s1) var(--s5);padding-top:var(--s2);padding-bottom:var(--s2)}
.ticker span::before{content:"● ";color:var(--sol)}

/* Tope: marca + secciones */
.tope{background:var(--papel);border-bottom:var(--linea) solid var(--borde)}
@media (min-width:700px){.tope{position:sticky;top:0;z-index:5}.secciones{flex:none;flex-wrap:nowrap}}
.tope-fila{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s3);padding-top:var(--s3);padding-bottom:var(--s3)}
.marca{font-family:var(--display);display:inline-flex;align-items:center;gap:var(--s2);text-decoration:none;font-weight:900;text-transform:uppercase;letter-spacing:.01em;font-size:1.625rem;line-height:1;white-space:nowrap}
.logo{width:36px;height:36px;flex:none;border:var(--linea) solid var(--borde)}
.secciones{display:flex;flex-wrap:wrap;gap:var(--s2)}
.pill{font-family:var(--display);display:inline-block;white-space:nowrap;padding:6px var(--s3);border:var(--linea) solid var(--borde);background:var(--sup);font-weight:800;font-size:1rem;text-decoration:none;text-transform:uppercase;letter-spacing:.05em;box-shadow:var(--sombra-chica);transition:transform var(--t),box-shadow var(--t)}
.pill:hover{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--borde)}
.pill:active{transform:translate(2px,2px);box-shadow:0 0 0 var(--borde)}
.pill-sanjuan{background:var(--sol);color:#0e0e10}
.pill-cuyo{background:var(--violeta);color:#0e0e10}
.pill-pais{background:var(--cielo);color:#0e0e10}
.pill[aria-current="page"]{background:var(--lima);color:#0e0e10}

/* Portada: frase grande + resumen del día */
.portada{border-bottom:var(--linea) solid var(--borde);padding:var(--s7) 0}
.portada-fila{display:grid;gap:var(--s6)}
@media (min-width:1024px){.portada-fila{grid-template-columns:1.25fr 1fr;align-items:end}}
.lema{margin:0;font-family:var(--display);font-size:3rem;line-height:.92;font-weight:900;letter-spacing:-.01em;text-transform:uppercase;max-width:14ch}
@media (max-width:379px){.lema{font-size:2.5rem}}
@media (min-width:700px){.lema{font-size:5rem}}
@media (min-width:1024px){.lema{font-size:6.5rem}}
.lema span{background:var(--lima);color:#0e0e10;padding:0 .12em;box-decoration-break:clone;-webkit-box-decoration-break:clone}
.bajada{font-size:1.25rem;max-width:52ch;margin:var(--s5) 0 0;color:var(--gris)}
.briefing{background:var(--sup);border:var(--linea) solid var(--borde);box-shadow:var(--sombra);padding:var(--s5)}
.briefing-titulo{margin:0 0 var(--s3);font-family:var(--display);font-size:1rem;font-weight:800;text-transform:uppercase;letter-spacing:.1em;color:var(--gris)}
.briefing ol{list-style:none;margin:0;padding:0;display:grid;gap:var(--s3)}
.briefing li+li{border-top:1px dashed var(--borde);padding-top:var(--s3)}
.briefing a{display:grid;gap:var(--s1);text-decoration:none}
.briefing a:hover .linea{text-decoration:underline;text-underline-offset:3px}
.linea{font-family:var(--display);font-size:1.25rem;font-weight:700;line-height:1.15}
.briefing .tag{justify-self:start}

/* Regiones */
.region{padding:var(--s7) 0;border-bottom:var(--linea) solid var(--borde);scroll-margin-top:72px}
.region-cabeza{display:flex;align-items:flex-end;justify-content:space-between;gap:var(--s3);margin-bottom:var(--s5)}
.region-cabeza h2{margin:0;white-space:nowrap;font-family:var(--display);font-size:3.25rem;line-height:.9;font-weight:900;text-transform:uppercase;letter-spacing:-.01em}
@media (min-width:700px){.region-cabeza h2{font-size:5.5rem}}
.cuenta{font-family:var(--display);font-size:1rem;font-weight:800;letter-spacing:.06em;text-transform:uppercase;border:var(--linea) solid var(--borde);padding:2px var(--s2);background:var(--sup)}
.region-sanjuan{--acento:var(--sol)}
.region-cuyo{--acento:var(--violeta)}
.region-pais{--acento:var(--cielo)}
.region-cabeza h2::after{content:"";display:block;height:10px;margin-top:var(--s2);background:var(--acento,var(--lima));border:var(--linea) solid var(--borde)}

/* Grilla de fichas: 1, 2 o 3 columnas */
.grilla{display:grid;grid-template-columns:1fr;gap:var(--s5);margin:0;padding:0;list-style:none}
@media (min-width:700px){.grilla{grid-template-columns:1fr 1fr}}
@media (min-width:1024px){.grilla{grid-template-columns:1fr 1fr 1fr}}
.ficha{display:flex;flex-direction:column;background:var(--sup);border:var(--linea) solid var(--borde);box-shadow:var(--sombra);padding:var(--s5);transition:transform var(--t),box-shadow var(--t)}
.ficha:hover{transform:translate(-3px,-3px);box-shadow:9px 9px 0 var(--acento,var(--borde))}
.ficha-ilustracion{margin:calc(-1 * var(--s5)) calc(-1 * var(--s5)) var(--s4);border-bottom:var(--linea) solid var(--borde);line-height:0}
.il{display:block;width:100%;height:auto}
.ficha-cabeza{display:flex;align-items:center;justify-content:space-between;gap:var(--s3);margin-bottom:var(--s4)}
.num{font-family:var(--display);font-weight:900;font-size:2.75rem;line-height:.9;color:var(--tinta)}
.tags{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:var(--s1)}
.tag{display:inline-block;font-family:var(--display);font-size:.875rem;font-weight:800;text-transform:uppercase;letter-spacing:.06em;padding:2px 6px;border:1.5px solid var(--borde);background:var(--papel);color:var(--tinta)}
.tag-sanjuan{background:var(--sol);color:#0e0e10;border-color:#0e0e10}
.tag-cuyo{background:var(--violeta);color:#0e0e10;border-color:#0e0e10}
.tag-pais{background:var(--cielo);color:#0e0e10;border-color:#0e0e10}
.tag-ok{background:var(--lima);color:#0e0e10;border-color:#0e0e10}
.titular{margin:0 0 var(--s3);font-family:var(--display);font-size:1.5rem;line-height:1.08;font-weight:800;letter-spacing:0}
.resumen{margin:0 0 var(--s5);color:var(--gris);max-width:65ch}
.fuentes{list-style:none;margin:auto 0 0;padding:0;display:flex;flex-wrap:wrap;gap:var(--s2)}
.fuentes a{display:inline-block;font-weight:800;font-size:.8125rem;text-decoration:none;padding:6px var(--s3);border:var(--linea) solid var(--borde);background:var(--papel);transition:background var(--t)}
.fuentes a::after{content:" →"}
.fuentes a:hover{background:var(--acento,var(--lima));color:#0e0e10}
.vacio{padding:var(--s9) 0;font-family:var(--display);font-size:2.25rem;font-weight:800}

/* Página de reglas */
.reglas .ficha{display:grid;grid-template-columns:auto 1fr;column-gap:var(--s4);align-items:start}
.reglas .num{grid-row:span 2;font-size:3rem;color:var(--sol)}
.reglas strong{font-family:var(--display);font-size:1.375rem;font-weight:800;line-height:1.1}
.regla-texto{color:var(--gris)}
.nota-aparte{margin:var(--s6) 0 var(--s7);font-weight:700}
.lista-fuentes{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:var(--s2)}
.lista-fuentes li{border:var(--linea) solid var(--borde);background:var(--sup);padding:6px var(--s3);font-weight:700;box-shadow:var(--sombra-chica)}

/* Pie */
.pie{background:#0e0e10;color:#f3f0e8;padding:var(--s8) 0 var(--s6)}
.pie-frase{margin:0 0 var(--s7);font-family:var(--display);font-size:3rem;line-height:.92;font-weight:900;text-transform:uppercase;letter-spacing:-.01em}
@media (min-width:700px){.pie-frase{font-size:5rem}}
.pie-frase span{color:var(--lima)}
.pie-grilla{display:grid;gap:var(--s5);padding:var(--s5) 0;border-top:var(--linea) solid #f3f0e8;border-bottom:var(--linea) solid #f3f0e8}
@media (min-width:700px){.pie-grilla{grid-template-columns:1fr 1fr 1fr}}
.pie h2{font-family:var(--display);font-size:1rem;font-weight:800;text-transform:uppercase;letter-spacing:.1em;color:#a7a7b0;margin:0 0 var(--s2)}
.pie p{margin:0}
.pie a{color:var(--lima)}
.pronto{color:var(--lima)}
.redes{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:var(--s2) var(--s4)}
.pie-marca{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2);margin-top:var(--s5)!important;font-size:.8125rem;color:#a7a7b0}
.pie-marca span{font-family:var(--display);font-size:1.125rem;font-weight:900;text-transform:uppercase;color:#f3f0e8}
.pie-marca .logo{width:24px;height:24px;border-color:#f3f0e8}

@media (prefers-reduced-motion:reduce){*{transition:none!important}.ficha:hover,.pill:hover{transform:none}}
"""

ICONO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" fill="#0e0e10"/><circle cx="31" cy="19" r="8" fill="#ff5a36"/><polygon points="4,38 13,25 19,29 27,17 35,26 44,38" fill="#f3f0e8"/><rect x="4" y="38" width="40" height="4" fill="#c6ff3d"/></svg>
"""

# Cabeceras de seguridad para Vercel. La CSP no permite scripts, iframes ni formularios.
VERCEL = {
    "cleanUrls": False,
    "trailingSlash": False,
    "headers": [{
        "source": "/(.*)",
        "headers": [
            {"key": "Content-Security-Policy", "value":
                "default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; "
                "form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests"},
            {"key": "Strict-Transport-Security", "value": "max-age=63072000; includeSubDomains"},
            {"key": "X-Content-Type-Options", "value": "nosniff"},
            {"key": "X-Frame-Options", "value": "DENY"},
            {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"},
            {"key": "Permissions-Policy", "value":
                "camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()"},
            {"key": "Cross-Origin-Opener-Policy", "value": "same-origin"},
            {"key": "Cross-Origin-Resource-Policy", "value": "same-origin"},
        ],
    }],
}


def generar_sitio(notas, carpeta, marca, hoy, redes, fuentes):
    carpeta = Path(carpeta)
    if carpeta.exists():
        shutil.rmtree(carpeta)
    carpeta.mkdir(parents=True)
    (carpeta / "index.html").write_text(pagina_inicio(notas, marca, hoy, redes), encoding="utf-8")
    (carpeta / "como-trabajamos.html").write_text(pagina_como_trabajamos(marca, fuentes, redes), encoding="utf-8")
    (carpeta / "estilos.css").write_text(ESTILOS, encoding="utf-8")
    (carpeta / "icono.svg").write_text(ICONO, encoding="utf-8")
    # Fuente propia (Big Shoulders, licencia libre OFL): servida desde el mismo sitio, sin terceros.
    (carpeta / "fuentes").mkdir()
    for archivo in (AQUI / "recursos" / "fuentes").iterdir():
        shutil.copy(archivo, carpeta / "fuentes" / archivo.name)
    (carpeta / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    (carpeta / "vercel.json").write_text(json.dumps(VERCEL, indent=2), encoding="utf-8")
    return carpeta


def main():
    ap = argparse.ArgumentParser(description="Genera la página web estática de la gaceta")
    ap.add_argument("notas", help="ruta a notas.json de una corrida de gaceta.py")
    ap.add_argument("--salida", default=str(AQUI / "sitio"))
    ap.add_argument("--config", default=str(AQUI / "sitio.json"))
    ap.add_argument("--fuentes", default=str(AQUI / "fuentes.json"))
    a = ap.parse_args()

    notas = json.loads(Path(a.notas).read_text(encoding="utf-8"))
    config = json.loads(Path(a.config).read_text(encoding="utf-8"))
    fuentes = json.loads(Path(a.fuentes).read_text(encoding="utf-8"))["fuentes"]
    hoy = dt.datetime.fromtimestamp(Path(a.notas).stat().st_mtime,
                                    dt.timezone(dt.timedelta(hours=-3)))
    destino = generar_sitio(notas, a.salida, config.get("marca", "Noticias Pie de Palo"), hoy,
                            config.get("redes", {}), fuentes)
    print(f"Sitio listo en {destino}. Abrí index.html para verlo.")


if __name__ == "__main__":
    main()
