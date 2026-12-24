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
import re
import shutil
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ilustraciones  # dibujos propios por tema
from urllib.parse import quote, urlsplit

AQUI = Path(__file__).resolve().parent
REGIONES = {"sanjuan": "San Juan", "cuyo": "Cuyo", "provincias": "Provincias", "pais": "País"}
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


def credito(fuentes):
    nombres = [str(f.get("nombre")) for f in fuentes if isinstance(f, dict) and f.get("nombre")]
    if not nombres:
        return ""
    lista = nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]
    return f"Con datos de {lista}."


def pagina_de(n):
    """Nombre del archivo de la nota completa, o None si la nota no tiene texto propio."""
    ident = str(n.get("id") or "")
    if re.fullmatch(r"[0-9a-f]{6,16}", ident) and n.get("cuerpo"):
        return f"nota-{ident}.html"
    return None


def parrafos(texto):
    return [x.strip() for x in re.split(r"\n\s*\n", str(texto or "")) if x.strip()]


def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


LOGO = """<svg class="logo" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><rect width="48" height="48" fill="#0e0e10"/><circle cx="31" cy="19" r="8" fill="#ff5a36"/><polygon points="4,38 13,25 19,29 27,17 35,26 44,38" fill="#f3f0e8"/><rect x="4" y="38" width="40" height="4" fill="#c6ff3d"/></svg>"""

CORTOS = {"sanjuan": "SJ", "cuyo": "CUYO", "pais": "PAÍS"}


# ---------------------------------------------------------------- para Google (mapa del sitio y datos de cada nota)

SITIO = {"dominio": "", "verificacion_google": ""}  # se completa en generar_sitio con sitio.json


def url_absoluta(ruta):
    dominio = SITIO.get("dominio", "")
    if not link_seguro(dominio):
        return ""
    return dominio.rstrip("/") + "/" + ("" if ruta == "index.html" else ruta)


def json_ld(datos):
    """Datos estructurados para buscadores. Es un bloque de datos: el navegador no lo ejecuta."""
    if not datos:
        return ""
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    texto = texto.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return f'<script type="application/ld+json">{texto}</script>\n'


def organizacion(marca):
    org = {"@type": "NewsMediaOrganization", "name": marca}
    if url_absoluta("index.html"):
        org["url"] = url_absoluta("index.html")
        org["publishingPrinciples"] = url_absoluta("como-trabajamos.html")
    return org


def datos_articulo(tipo, titulo, descripcion, ruta, cuando, marca, seccion=""):
    datos = {
        "@context": "https://schema.org", "@type": tipo,
        "headline": str(titulo or "")[:110], "description": str(descripcion or "")[:300],
        "inLanguage": "es-AR", "author": organizacion(marca), "publisher": organizacion(marca),
    }
    if cuando:
        datos["datePublished"] = datos["dateModified"] = (cuando.isoformat(timespec="seconds")
                                                          if isinstance(cuando, dt.datetime) else cuando.isoformat())
    if seccion:
        datos["articleSection"] = seccion
    if url_absoluta(ruta):
        datos["mainEntityOfPage"] = datos["url"] = url_absoluta(ruta)
    return datos


# ---------------------------------------------------------------- compartir en redes

REDES_COMPARTIR = [
    # (nombre, dirección para compartir). Son links comunes: no cargan nada de esas redes en la página.
    ("WhatsApp", "https://wa.me/?text={texto_y_url}"),
    ("Facebook", "https://www.facebook.com/sharer/sharer.php?u={url}"),
    ("X", "https://x.com/intent/post?text={texto}&url={url}"),
    ("Telegram", "https://t.me/share/url?url={url}&text={texto}"),
    ("LinkedIn", "https://www.linkedin.com/sharing/share-offsite/?url={url}"),
    ("Mail", "mailto:?subject={texto}&body={texto_y_url}"),
]

# ---------------------------------------------------------------- el tiempo ahora y la hora

# Una ciudad por cada lugar del que publicamos noticias (la capital de cada provincia, y CABA para el país).
CIUDADES_CLIMA = [
    ("San Juan", -31.537, -68.536), ("Mendoza", -32.889, -68.845), ("San Luis", -33.301, -66.338),
    ("Córdoba", -31.420, -64.188), ("Santa Fe", -31.633, -60.700), ("Tucumán", -26.808, -65.218),
    ("Jujuy", -24.185, -65.299), ("Santiago del Estero", -27.795, -64.261), ("Catamarca", -28.469, -65.779),
    ("Neuquén", -38.952, -68.059), ("Viedma", -40.813, -62.996), ("La Plata", -34.921, -57.955),
    ("Posadas", -27.367, -55.896), ("Resistencia", -27.451, -58.987), ("Corrientes", -27.470, -58.834),
    ("CABA", -34.604, -58.382),
]
ARCHIVO_CLIMA = AQUI / "datos" / "clima.json"
# Códigos del tiempo de la Organización Meteorológica Mundial, en palabras simples.
ESTADOS_CIELO = [((0,), "Despejado"), ((1,), "Casi despejado"), ((2,), "Algo nublado"), ((3,), "Nublado"),
                 ((45, 48), "Niebla"), (tuple(range(51, 58)), "Llovizna"), (tuple(range(61, 68)), "Lluvia"),
                 ((71, 73, 75, 77, 85, 86), "Nieve"), ((80, 81, 82), "Chaparrones"), ((95, 96, 97, 99), "Tormenta")]


def estado_cielo(codigo):
    for codigos, texto in ESTADOS_CIELO:
        if codigo in codigos:
            return texto
    return ""


def obtener_clima(ahora):
    """Pide la temperatura actual de todas las ciudades en un solo pedido, cuando se arma la página (cada media
    hora). Así los lectores no se conectan con nadie de afuera. Si falla, usa lo último guardado si tiene menos
    de 3 horas; si no, la franja no sale."""
    import urllib.request
    from urllib.parse import urlencode
    consulta = urlencode({
        "latitude": ",".join(str(c[1]) for c in CIUDADES_CLIMA),
        "longitude": ",".join(str(c[2]) for c in CIUDADES_CLIMA),
        "current": "temperature_2m,weather_code",
        "timezone": "America/Argentina/Buenos_Aires",
    })
    try:
        req = urllib.request.Request("https://api.open-meteo.com/v1/forecast?" + consulta,
                                     headers={"User-Agent": "PieDePaloBot/0.2"})
        with urllib.request.urlopen(req, timeout=15) as r:
            datos = json.loads(r.read(500_000))
        if isinstance(datos, dict):
            datos = [datos]
        ciudades = []
        for (nombre, _, _), d in zip(CIUDADES_CLIMA, datos):
            actual = d.get("current") or {}
            temp, codigo = actual.get("temperature_2m"), actual.get("weather_code")
            if isinstance(temp, (int, float)) and -40 < temp < 60:
                ciudades.append({"nombre": nombre, "temp": round(temp),
                                 "estado": estado_cielo(codigo) if isinstance(codigo, int) else ""})
        if len(ciudades) < len(CIUDADES_CLIMA) // 2:
            raise ValueError("faltan ciudades")
        clima = {"hora": ahora.isoformat(timespec="minutes"), "ciudades": ciudades}
        ARCHIVO_CLIMA.parent.mkdir(parents=True, exist_ok=True)
        ARCHIVO_CLIMA.write_text(json.dumps(clima, ensure_ascii=False, indent=1), encoding="utf-8")
        return clima
    except Exception:
        try:
            clima = json.loads(ARCHIVO_CLIMA.read_text(encoding="utf-8"))
            hora = dt.datetime.fromisoformat(clima["hora"])
            if ahora.tzinfo and hora.tzinfo and (ahora - hora) < dt.timedelta(hours=3):
                return clima
        except Exception:
            pass
    return None


def franja_clima(clima):
    if not clima or not clima.get("ciudades"):
        return ""
    hora = dt.datetime.fromisoformat(clima["hora"]).strftime("%H:%M")
    filas = []
    for c in clima["ciudades"]:
        estado = f' <span class="clima-estado">{e(c["estado"])}</span>' if c.get("estado") else ""
        filas.append(f'<li><span class="clima-lugar">{e(c["nombre"])}</span> '
                     f'<span class="clima-temp">{int(c["temp"])}°</span>{estado}</li>')
    items = "".join(filas)
    return (f'<section class="clima" aria-labelledby="t-clima"><div class="ancho">'
            f'<h2 id="t-clima" class="clima-titulo">El tiempo ahora</h2>'
            f'<ul class="clima-lista">{items}</ul>'
            f'<p class="clima-fuente">Actualizado a las {hora}. Datos del tiempo de {a_externo("https://open-meteo.com/", "Open-Meteo.com")} (licencia CC BY 4.0).</p>'
            f'</div></section>\n')


RELOJ_JS = """// Noticias Pie de Palo: hora de Argentina en vivo. Archivo propio, no se conecta con nadie.
(function () {
  var el = document.getElementById("reloj");
  if (!el || !window.Intl) return;
  var f;
  try {
    f = new Intl.DateTimeFormat("es-AR", {hour: "2-digit", minute: "2-digit", hour12: false,
                                         timeZone: "America/Argentina/Buenos_Aires"});
  } catch (e) { return; }
  function poner() { el.textContent = f.format(new Date()); }
  poner();
  setInterval(poner, 10000);
})();
"""


# ---------------------------------------------------------------- fiestas en 8 bits

# Letras de 5x7 pixeles, dibujadas a mano (1 = pixel prendido).
LETRAS_PIXEL = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "Ñ": ["01110", "00000", "10001", "11001", "10101", "10011", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}

# Arbolito de 11x14: 1 = verde, 2 = luz (titila), 3 = estrella, 4 = tronco.
ARBOLITO = ["00000300000", "00003330000", "00000300000", "00001110000", "00011211000", "00111111100",
            "00012111200", "01111121110", "00112111111", "01111111211", "11211111111", "11111211111",
            "00004440000", "00004440000"]


COLOR_PIXEL = {"px-verde": "#2fd16b", "px-luz": "#ff5a36", "px-luz px-luz-b": "#2fb8ff", "px-estrella": "#ffd23f",
               "px-tronco": "#8a5a2b", "px-texto": "#f3f0e8", "px-rojo": "#ff5a36", "px-amarillo": "#ffd23f",
               "px-celeste": "#2fb8ff", "px-rosa": "#ff7ad9"}


def _pixeles(filas, x0, y0, p, colores):
    rects = []
    for fy, fila in enumerate(filas):
        for fx, c in enumerate(fila):
            if c != "0":
                clase = colores[c]
                rects.append(f'<rect class="{clase}" fill="{COLOR_PIXEL[clase]}" x="{x0 + fx * p}" y="{y0 + fy * p}" '
                             f'width="{p}" height="{p}"/>')
    return "".join(rects)


def texto_pixel(texto, x0, y0, p, clase):
    rects, x = [], x0
    for ch in texto.upper():
        filas = LETRAS_PIXEL.get(ch)
        if not filas:
            continue
        rects.append(_pixeles(filas, x, y0, p, {"1": clase}))
        x += (len(filas[0]) + 1) * p
    return "".join(rects), x - x0


def _fuego(cx, cy, p, clase, demora):
    """Fuego artificial de pixeles: un centro y 8 rayos que se abren y se apagan."""
    puntos = [(0, 0)] + [(dx * k, dy * k) for k in (2, 3) for dx, dy in
                         ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))]
    rects = "".join(f'<rect x="{cx + dx * p}" y="{cy + dy * p}" width="{p}" height="{p}"/>' for dx, dy in puntos)
    return f'<g class="fuego {clase} demora-{demora}" fill="{COLOR_PIXEL[clase]}">{rects}</g>'


def svg_navidad():
    arbol = _pixeles(ARBOLITO, 6, 2, 3, {"1": "px-verde", "2": "px-luz", "3": "px-estrella", "4": "px-tronco"})
    arbol2 = _pixeles(ARBOLITO, 286, 2, 3, {"1": "px-verde", "2": "px-luz px-luz-b", "3": "px-estrella", "4": "px-tronco"})
    letras, ancho = texto_pixel("FELIZ NAVIDAD!", 0, 0, 3, "px-texto")
    x = (330 - ancho) // 2
    return (f'<svg class="fiesta-svg" viewBox="0 0 330 46" shape-rendering="crispEdges" focusable="false" aria-hidden="true">'
            f'{arbol}<g transform="translate({x} 12)">{letras}</g>{arbol2}</svg>')


def svg_anio_nuevo(anio):
    letras, ancho = texto_pixel(f"FELIZ {anio}!", 0, 0, 3, "px-texto")
    x = (330 - ancho) // 2
    fuegos = (_fuego(24, 14, 3, "px-rojo", 1) + _fuego(60, 28, 3, "px-amarillo", 2) +
              _fuego(272, 16, 3, "px-celeste", 3) + _fuego(306, 30, 3, "px-rosa", 1))
    return (f'<svg class="fiesta-svg" viewBox="0 0 330 46" shape-rendering="crispEdges" focusable="false" aria-hidden="true">'
            f'{fuegos}<g transform="translate({x} 12)">{letras}</g></svg>')


def franja_fiestas(hoy):
    """Las dos franjas se arman solo cerca de las fechas (del 15/12 al 2/1). Igual, el navegador mira la fecha de
    Argentina y las muestra únicamente en su ventana: Navidad el 24 y el 25 de diciembre, Año Nuevo el 31 de
    diciembre y el 1 de enero. Pasada la fecha se van solas, aunque la página no se haya vuelto a armar."""
    if not ((hoy.month == 12 and hoy.day >= 15) or (hoy.month == 1 and hoy.day <= 2)):
        return ""
    anio = hoy.year if hoy.month == 12 else hoy.year - 1
    ventanas = [("navidad", f"{anio}-12-24", f"{anio}-12-26", svg_navidad(), "¡Feliz Navidad!"),
                ("anio-nuevo", f"{anio}-12-31", f"{anio + 1}-01-02", svg_anio_nuevo(anio + 1), f"¡Feliz {anio + 1}!")]
    return "".join(
        f'<div class="fiesta fiesta-{clave}" data-desde="{desde}" data-hasta="{hasta}" hidden>'
        f'<p class="solo-lectores">{e(saludo)}</p>{svg}</div>\n'
        for clave, desde, hasta, svg, saludo in ventanas)


FIESTAS_JS = """
// Fiestas: muestra cada franja solo en su ventana, con la fecha de Argentina.
(function () {
  var franjas = document.querySelectorAll(".fiesta[data-desde]");
  if (!franjas.length || !window.Intl) return;
  var f;
  try {
    f = new Intl.DateTimeFormat("en-CA", {year: "numeric", month: "2-digit", day: "2-digit",
                                         timeZone: "America/Argentina/Buenos_Aires"});
  } catch (e) { return; }
  function revisar() {
    var hoy = f.format(new Date());
    for (var i = 0; i < franjas.length; i++) {
      var d = franjas[i].getAttribute("data-desde"), h = franjas[i].getAttribute("data-hasta");
      franjas[i].hidden = !(hoy >= d && hoy < h);
    }
  }
  revisar();
  setInterval(revisar, 60000);
})();
"""



COMPARTIR_JS = """// Noticias Pie de Palo: botones de compartir. Archivo propio, sin nada de terceros ni rastreo.
(function () {
  var cajas = document.querySelectorAll(".compartir");
  for (var i = 0; i < cajas.length; i++) {
    (function (caja) {
      var url = caja.getAttribute("data-url"), titulo = caja.getAttribute("data-titulo");
      var nativo = caja.querySelector(".compartir-nativo");
      if (nativo && navigator.share) {
        nativo.hidden = false;
        nativo.addEventListener("click", function () {
          navigator.share({ title: titulo, text: titulo, url: url }).catch(function () {});
        });
      }
      var copiar = caja.querySelector(".compartir-copiar");
      if (copiar && navigator.clipboard) {
        copiar.hidden = false;
        copiar.addEventListener("click", function () {
          navigator.clipboard.writeText(url).then(function () {
            copiar.textContent = "¡Copiado!";
            setTimeout(function () { copiar.textContent = "Copiar enlace"; }, 2000);
          });
        });
      }
    })(cajas[i]);
  }
})();
"""


# ---------------------------------------------------------------- fotos libres por tema

# Banco propio de fotos libres (licencia de Unsplash: uso gratis, comercial incluido, sin pedir permiso ni dar
# crédito obligatorio). Se bajan una sola vez a datos/fotos/ y quedan guardadas en el repositorio.
# Son fotos ilustrativas: la página las marca así, porque no muestran el hecho puntual.
# Para sumar una foto: agregá una línea con el código de la foto en Unsplash (lo que sigue a "photo-" en la
# dirección de la imagen), las categorías y las palabras que la llaman. Nunca fotos de medios ni de buscadores.
BANCO_FOTOS = [
    # archivo, código de imagen, página en Unsplash, autor, categorías, palabras clave, descripción
    ("mineria-1", "1616694906857-2c938fe630bf", "https://unsplash.com/photos/hv2aH0nQFPo", "Aedrian Salazar",
     {"minería"}, ["mina", "mineria", "minero", "minera", "cobre", "oro", "litio", "veladero", "josemaria", "pachon"],
     "Mina a cielo abierto"),
    ("mineria-2", "1709489662983-3674d790b224", "https://unsplash.com/photos/YG0qc-e6hgg", "MiningWatch Portugal",
     {"minería"}, ["mina", "mineria", "minera", "yacimiento", "extraccion", "cantera"], "Camión en una cantera a cielo abierto"),
    ("educacion-1", "1740635341299-3b8e3490f546", "https://unsplash.com/photos/Qw6wa96IvvQ", "Nathan Cima",
     {"educación"}, ["escuela", "escuelas", "clases", "aula", "alumnos", "docentes", "inscripcion", "grado",
                     "secundaria", "primaria", "egresados", "ciclo lectivo", "alfabetizacion"], "Aula de una escuela"),
    ("educacion-2", "1757193714692-44cdf07a5377", "https://unsplash.com/photos/rkH8YVmjQ4w", "Allen Y",
     {"educación"}, ["escuela", "aula", "clases", "universidad", "estudiantes", "docentes"], "Aula vacía con pupitres"),
    ("salud-1", "1777269749032-d8d458ae594d", "https://unsplash.com/photos/Pk-KuizxQv8", "Tasha Kostyuk",
     {"salud"}, ["hospital", "salud", "guardia", "medicos", "centro de salud", "vacuna", "pacientes"],
     "Pasillo de un hospital"),
    ("luz-1", "id:_tFu9cL_keY", "https://unsplash.com/photos/broken-light-bulb-sits-in-a-socket-_tFu9cL_keY", "Iain",
     {"sociedad", "economía"}, ["corte de luz", "cortes de luz", "sin luz", "apagon", "apagones", "sin energia",
                                "suministro electrico", "servicio electrico"], "Lamparita rota en su portalámparas"),
    ("luz-2", "id:z7jBfO-sPI8", "https://unsplash.com/photos/a-tall-metal-power-line-tower-against-a-cloudy-sky-z7jBfO-sPI8",
     "Anna Ozola", {"sociedad", "economía"}, ["tendido electrico", "alta tension", "electricidad", "tarifa de luz",
                                             "tarifas de luz", "distribuidora electrica", "energia electrica"],
     "Torre de alta tensión"),
    ("agua-1", "id:mKpjaVSueCE", "https://unsplash.com/photos/a-metal-bucket-filled-with-water-beneath-a-faucet-mKpjaVSueCE",
     "George Lopez", {"sociedad"}, ["corte de agua", "cortes de agua", "sin agua", "agua potable", "baja presion",
                                    "obras sanitarias"], "Balde con agua debajo de una canilla"),
    ("agua-2", "id:Vve7XkiUq_Y", "https://unsplash.com/photos/person-opening-faucet-Vve7XkiUq_Y", "Jacek Dylag",
     {"sociedad", "economía"}, ["consumo de agua", "tarifa de agua", "tarifas de agua", "ahorro de agua",
                                "uso del agua"], "Persona abriendo una canilla"),
    ("vino-1", "1765850257843-aa029ab7769c", "https://unsplash.com/photos/Sx15E8AtZh0", "Joao Vitor Marcilio",
     {"economía"}, ["vino", "vinos", "bodega", "bodegas", "vendimia", "vitivinicola", "uvas", "mosto"],
     "Botellas de vino en una bodega"),
    ("dolar-1", "1593672755342-741a7f868732", "https://unsplash.com/photos/BRl69uNXr7g", "Giorgio Trovato",
     {"economía"}, ["dolar", "dolares", "divisas", "reservas", "deuda", "bonos", "riesgo pais", "fmi", "swap",
                    "tipo de cambio"], "Billetes de dólar"),
    ("precios-1", "1578916171728-46686eac8d58", "https://unsplash.com/photos/rWMIbqmOxrY", "Nathália Rosa",
     {"economía"}, ["precios", "inflacion", "supermercado", "consumo", "canasta", "alimentos", "ventas", "ipc"],
     "Góndola de supermercado"),
    ("precios-2", "1685640206182-c51b8aa9b686", "https://unsplash.com/photos/CZtK_E89omo", "Karsten Winegeart",
     {"economía"}, ["compras", "consumo", "ventas", "comercio", "comercios", "juguetes", "jugueterias", "promociones"],
     "Carrito de compras"),
    ("calor-1", "1594315590298-329f49c8dcb9", "https://unsplash.com/photos/i4QIqfcTkN8", "Rajiv Bajaj",
     {"clima"}, ["calor", "temperatura", "temperaturas", "maxima", "ola de calor", "pronostico", "sol"],
     "Sol fuerte en el cielo"),
    ("tormenta-1", "1560928863-e140ee0fc733", "https://unsplash.com/photos/AtxeOe04PQ8", "Paul Zoetemeijer",
     {"clima"}, ["tormenta", "tormentas", "lluvia", "lluvias", "granizo", "alerta", "nubes", "temporal"],
     "Nubes de tormenta"),
    ("congreso-1", "1589909634237-717751180967", "https://unsplash.com/photos/i3A-_KjB1Io", "Nestor Barbitta",
     {"política", "economía"}, ["congreso", "diputados", "senado", "senadores", "sesion", "media sancion", "presupuesto"],
     "Edificio del Congreso de la Nación, en Buenos Aires"),
    ("futbol-1", "1629217855633-79a6925d6c47", "https://unsplash.com/photos/hQBIJsBtyBw", "Krzysztof Dubiel",
     {"deportes"}, ["futbol", "partido", "torneo", "club", "estadio", "liga", "copa", "hinchas"],
     "Estadio de fútbol con público"),
    ("recital-1", "1729553199933-c897fea4f41f", "https://unsplash.com/photos/9lUGIJsf9iw", "Bennie Bates",
     {"cultura"}, ["recital", "show", "festival", "musica", "concierto", "escenario", "banda"],
     "Público en un recital"),
    ("obras-1", "1503708928676-1cb796a0891e", "https://unsplash.com/photos/ZgmGq_eFmUs", "Jamar Penny",
     {"sociedad", "economía", "política"}, ["obra", "obras", "pavimento", "pavimentacion", "construccion", "viviendas",
                                            "doble via", "ruta", "rutas", "licitacion"], "Máquina en una obra"),
]
CARPETA_FOTOS = AQUI / "datos" / "fotos"


def preparar_fotos():
    """Baja (una sola vez) las fotos del banco que falten. Solo desde images.unsplash.com. Si algo falla,
    esa foto no se usa y la nota lleva su ilustración propia."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return {}
    import io
    import urllib.request
    CARPETA_FOTOS.mkdir(parents=True, exist_ok=True)
    listas = {}
    for nombre, codigo, pagina, autor, cats, palabras, desc in BANCO_FOTOS:
        destino = CARPETA_FOTOS / f"{nombre}.jpg"
        if destino.exists():
            pass
        elif re.fullmatch(r"[0-9]{10,16}-[0-9a-f]{8,16}", codigo) or re.fullmatch(r"id:[A-Za-z0-9_-]{11}", codigo):
            if codigo.startswith("id:"):  # enlace público de descarga de la foto; termina en images.unsplash.com
                url = f"https://unsplash.com/photos/{codigo[3:]}/download?force=true&w=1400"
            else:
                url = f"https://images.unsplash.com/photo-{codigo}?fm=jpg&q=80&w=1400"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "PieDePaloBot/0.2"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    if urlsplit(r.geturl()).hostname not in ("images.unsplash.com", "unsplash.com"):
                        continue  # solo fotos servidas por Unsplash
                    datos = r.read(12_000_000)
                img = Image.open(io.BytesIO(datos))
                img.verify()
                img = Image.open(io.BytesIO(datos)).convert("RGB")
                img = ImageOps.fit(img, (1200, 675), method=Image.LANCZOS)
                img.save(destino, "JPEG", quality=78, optimize=True, progressive=True)
            except Exception:
                continue
        if destino.exists():
            listas[nombre] = destino
    if listas:
        filas = [f"{n}.jpg · {desc} · Foto de {autor} en Unsplash · {pagina} · Licencia de Unsplash"
                 for n, c, pagina, autor, cats, pal, desc in BANCO_FOTOS if n in listas]
        (CARPETA_FOTOS / "LICENCIAS.txt").write_text(
            "Fotos libres usadas por la gaceta (licencia de Unsplash: https://unsplash.com/license).\n"
            + "\n".join(filas) + "\n", encoding="utf-8")
    return listas


def _texto_busqueda(texto):
    return " " + re.sub(r"[^a-z0-9 ]+", " ", _sin_tildes((texto or "").lower())) + " "


def _aciertos(palabras, texto):
    """Cuántas palabras distintas del banco aparecen (obra y obras cuentan como una)."""
    return len({w.rstrip("s") for w in palabras if f" {w} " in texto or f" {w}s " in texto})


def elegir_foto(n, disponibles, usadas):
    """La foto que mejor encaja con la nota, o None (entonces va la ilustración). No repite en la misma portada."""
    cat = n.get("categoria", "")
    if cat == "policiales" or not disponibles:
        return None
    titulo, resumen = _texto_busqueda(n.get("titulo")), _texto_busqueda(n.get("resumen"))
    mejor, puntos_mejor = None, 0
    for nombre, codigo, pagina, autor, cats, palabras, desc in BANCO_FOTOS:
        # La foto tiene que ser del mismo tema que la nota: una nota de tránsito que nombra la Navidad
        # no lleva la foto del supermercado.
        if nombre not in disponibles or nombre in usadas or cat not in cats:
            continue
        # Una palabra en el título alcanza; en el resumen pesa menos, para no elegir por una mención al pasar.
        en_titulo, en_resumen = _aciertos(palabras, titulo), _aciertos(palabras, resumen)
        if not en_titulo and not en_resumen:
            continue  # sin una palabra que la llame, el tema solo no alcanza: va el dibujo
        puntos = en_titulo * 3 + en_resumen + 1
        if n.get("region") == "sanjuan" and nombre.startswith("sanjuan"):
            puntos += 1
        if puntos > puntos_mejor:
            mejor, puntos_mejor = nombre, puntos
    if puntos_mejor < 3:  # sin una palabra que la llame (o una categoría clara), mejor la ilustración
        return None
    usadas.add(mejor)
    return mejor


# ---------------------------------------------------------------- fotos de las localidades

# Lugares que reconocemos en las notas. Cada uno: nombre que se muestra, palabras que lo nombran (sin tildes,
# en minúscula), artículo de Wikipedia en español, coordenadas aproximadas y dónde vale (sanjuan, cuyo o el
# nombre de la provincia). La foto es la imagen principal de ese artículo, tomada de Wikimedia Commons solo si
# su licencia permite el uso comercial. Si el artículo no queda cerca de esas coordenadas, no se usa.
LUGARES = [
    # San Juan
    ("la ciudad de San Juan", ["ciudad de san juan", "capital sanjuanina"], "San Juan (Argentina)", -31.537, -68.536, "sanjuan"),
    ("Rawson", ["rawson", "villa krause"], "Departamento Rawson (San Juan)", -31.60, -68.55, "sanjuan"),
    ("Rivadavia", ["departamento rivadavia", "en rivadavia"], "Departamento Rivadavia (San Juan)", -31.53, -68.62, "sanjuan"),
    ("Chimbas", ["chimbas"], "Departamento Chimbas", -31.49, -68.53, "sanjuan"),
    ("Santa Lucía", ["santa lucia"], "Departamento Santa Lucía (San Juan)", -31.54, -68.48, "sanjuan"),
    ("Pocito", ["pocito"], "Departamento Pocito", -31.68, -68.58, "sanjuan"),
    ("Caucete", ["caucete"], "Caucete", -31.65, -68.28, "sanjuan"),
    ("Albardón", ["albardon"], "Departamento Albardón", -31.43, -68.52, "sanjuan"),
    ("Angaco", ["angaco"], "Departamento Angaco", -31.45, -68.40, "sanjuan"),
    ("San Martín", ["departamento san martin"], "Departamento San Martín (San Juan)", -31.51, -68.32, "sanjuan"),
    ("9 de Julio", ["departamento 9 de julio", "departamento nueve de julio"], "Departamento Nueve de Julio (San Juan)", -31.66, -68.39, "sanjuan"),
    ("25 de Mayo", ["departamento 25 de mayo", "departamento veinticinco de mayo"], "Departamento Veinticinco de Mayo (San Juan)", -31.80, -67.90, "sanjuan"),
    ("Sarmiento", ["departamento sarmiento", "media agua"], "Departamento Sarmiento (San Juan)", -31.98, -68.42, "sanjuan"),
    ("Zonda", ["departamento zonda", "villa basilio nievas", "quebrada de zonda"], "Departamento Zonda", -31.55, -68.73, "sanjuan"),
    ("Ullum", ["ullum"], "Departamento Ullum", -31.40, -68.75, "sanjuan"),
    ("Calingasta", ["calingasta", "barreal"], "Departamento Calingasta", -31.33, -69.43, "sanjuan"),
    ("Iglesia", ["departamento iglesia"], "Departamento Iglesia", -30.40, -69.20, "sanjuan"),
    ("Jáchal", ["jachal"], "San José de Jáchal", -30.24, -68.75, "sanjuan"),
    ("Valle Fértil", ["valle fertil", "san agustin del valle fertil"], "Departamento Valle Fértil", -30.63, -67.47, "sanjuan"),
    ("Ischigualasto", ["ischigualasto", "valle de la luna"], "Parque provincial Ischigualasto", -30.00, -67.90, "sanjuan"),
    # Cuyo
    ("Mendoza", ["mendoza"], "Mendoza (Argentina)", -32.889, -68.845, "cuyo"),
    ("San Luis", ["san luis"], "San Luis (Argentina)", -33.301, -66.338, "cuyo"),
    ("San Luis", ["san luis"], "San Luis (Argentina)", -33.301, -66.338, "San Luis"),
    # Otras provincias (la primera de cada provincia es su capital, la que va si la nota no nombra otro lugar)
    ("Córdoba", ["ciudad de cordoba", "cordoba"], "Córdoba (Argentina)", -31.420, -64.188, "Córdoba"),
    ("Villa Carlos Paz", ["carlos paz"], "Villa Carlos Paz", -31.42, -64.50, "Córdoba"),
    ("Río Cuarto", ["rio cuarto"], "Río Cuarto", -33.12, -64.35, "Córdoba"),
    ("Santa Fe", ["ciudad de santa fe", "santa fe"], "Santa Fe (Argentina)", -31.633, -60.700, "Santa Fe"),
    ("Rosario", ["rosario"], "Rosario (Argentina)", -32.95, -60.65, "Santa Fe"),
    ("San Miguel de Tucumán", ["san miguel de tucuman", "tucuman"], "San Miguel de Tucumán", -26.808, -65.218, "Tucumán"),
    ("San Salvador de Jujuy", ["san salvador de jujuy", "jujuy"], "San Salvador de Jujuy", -24.185, -65.299, "Jujuy"),
    ("Purmamarca", ["purmamarca"], "Purmamarca", -23.74, -65.50, "Jujuy"),
    ("Santiago del Estero", ["santiago del estero"], "Santiago del Estero", -27.795, -64.261, "Santiago del Estero"),
    ("Termas de Río Hondo", ["termas de rio hondo"], "Termas de Río Hondo", -27.49, -64.86, "Santiago del Estero"),
    ("Catamarca", ["catamarca"], "San Fernando del Valle de Catamarca", -28.469, -65.779, "Catamarca"),
    ("Neuquén", ["neuquen"], "Neuquén", -38.952, -68.059, "Neuquén"),
    ("Viedma", ["viedma", "rio negro"], "Viedma", -40.813, -62.996, "Río Negro"),
    ("Bariloche", ["bariloche"], "San Carlos de Bariloche", -41.13, -71.31, "Río Negro"),
    ("La Plata", ["la plata", "provincia de buenos aires"], "La Plata", -34.921, -57.955, "Buenos Aires"),
    ("Mar del Plata", ["mar del plata"], "Mar del Plata", -38.00, -57.55, "Buenos Aires"),
    ("Posadas", ["posadas", "misiones"], "Posadas (Argentina)", -27.367, -55.896, "Misiones"),
    ("Puerto Iguazú", ["iguazu"], "Puerto Iguazú", -25.60, -54.57, "Misiones"),
    ("Resistencia", ["resistencia", "chaco"], "Resistencia (Chaco)", -27.451, -58.987, "Chaco"),
    ("Corrientes", ["corrientes"], "Corrientes (Argentina)", -27.470, -58.834, "Corrientes"),
]
CARPETA_LUGARES = AQUI / "datos" / "lugares"
REGISTRO_LUGARES = AQUI / "datos" / "lugares.json"
LICENCIAS_LIBRES = {"cc0", "public domain", "dominio publico", "pd", "cc by 2.0", "cc by 2.5", "cc by 3.0", "cc by 4.0",
                    "cc by-sa 2.0", "cc by-sa 2.5", "cc by-sa 3.0", "cc by-sa 4.0"}
AGENTE_WIKI = "PieDePaloBot/0.3 (https://www.piedepalo.com)"


def _distancia_km(a, b):
    import math
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def _pedir_json(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE_WIKI})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read(2_000_000))


def _bajar_foto_lugar(lugar, destino):
    """Busca la foto principal del artículo del lugar y la baja si su licencia es libre. Devuelve los datos para
    el crédito, o None. Todo se comprueba: que sea el lugar correcto, el dominio y la licencia."""
    from urllib.parse import quote, urlencode
    nombre, palabras, articulo, lat, lon, ambito = lugar
    resumen = _pedir_json("https://es.wikipedia.org/api/rest_v1/page/summary/" + quote(articulo.replace(" ", "_")))
    if resumen.get("type") != "standard":
        return None
    coord = resumen.get("coordinates") or {}
    if not isinstance(coord.get("lat"), (int, float)) or _distancia_km((lat, lon), (coord["lat"], coord["lon"])) > 60:
        return None  # el artículo no es de este lugar
    fuente = (resumen.get("originalimage") or {}).get("source", "")
    if not fuente.startswith("https://upload.wikimedia.org/"):
        return None
    archivo = urlsplit(fuente).path.rsplit("/", 1)[-1]
    datos = _pedir_json("https://commons.wikimedia.org/w/api.php?" + urlencode({
        "action": "query", "format": "json", "titles": "File:" + unquote_seguro(archivo),
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": "1400"}))
    info = next(iter(datos.get("query", {}).get("pages", {}).values()), {}).get("imageinfo", [{}])[0]
    meta = info.get("extmetadata", {})
    licencia = re.sub(r"<[^>]+>", "", (meta.get("LicenseShortName") or {}).get("value", "")).strip()
    if _sin_tildes(licencia.lower()) not in LICENCIAS_LIBRES:
        return None
    autor = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value", "")))).strip()[:80]
    pagina = info.get("descriptionurl", "")
    imagen = info.get("thumburl") or info.get("url", "")
    if not pagina.startswith("https://commons.wikimedia.org/") or not imagen.startswith("https://upload.wikimedia.org/"):
        return None
    from PIL import Image, ImageOps
    import io
    import urllib.request
    req = urllib.request.Request(imagen, headers={"User-Agent": AGENTE_WIKI})
    with urllib.request.urlopen(req, timeout=30) as r:
        bruto = r.read(12_000_000)
    img = Image.open(io.BytesIO(bruto))
    img.verify()
    img = ImageOps.fit(Image.open(io.BytesIO(bruto)).convert("RGB"), (1200, 675), method=Image.LANCZOS)
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "JPEG", quality=78, optimize=True, progressive=True)
    return {"lugar": nombre, "autor": autor or "autor en Wikimedia Commons", "licencia": licencia, "pagina": pagina}


def unquote_seguro(texto):
    from urllib.parse import unquote
    return unquote(texto)


def clave_lugar(lugar):
    return re.sub(r"[^a-z0-9]+", "-", _sin_tildes(f"{lugar[0]} {lugar[5]}".lower())).strip("-")


def preparar_lugares(necesarios, hoy):
    """Baja una sola vez la foto de cada lugar que aparece en las notas de hoy y guarda el crédito. Si no hay
    foto libre del lugar, lo anota y vuelve a probar en una semana."""
    try:
        registro = json.loads(REGISTRO_LUGARES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        registro = {}
    cambiado = False
    for lugar in necesarios:
        clave = clave_lugar(lugar)
        datos = registro.get(clave, {})
        archivo = CARPETA_LUGARES / f"{clave}.jpg"
        if datos.get("autor") and archivo.exists():
            continue
        if datos.get("sin_foto"):
            try:
                if hoy - dt.datetime.fromisoformat(datos["sin_foto"]) < dt.timedelta(days=7):
                    continue
            except (ValueError, TypeError):
                pass
        try:
            credito = _bajar_foto_lugar(lugar, archivo)
        except Exception:
            credito = None
        registro[clave] = credito if credito else {"sin_foto": hoy.isoformat(timespec="minutes")}
        cambiado = True
    if cambiado:
        REGISTRO_LUGARES.parent.mkdir(parents=True, exist_ok=True)
        REGISTRO_LUGARES.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    return {k: v for k, v in registro.items() if v.get("autor") and (CARPETA_LUGARES / f"{k}.jpg").exists()}


def lugar_de_nota(n):
    """El lugar que nombra la nota, solo entre los que valen para su región o provincia. Primero el título,
    después la bajada; en las notas de otra provincia, si no nombra ninguno, va su capital. Las del país, no."""
    region, provincia = n.get("region", ""), n.get("provincia", "")
    if n.get("categoria") == "policiales" or region not in ("sanjuan", "cuyo", "provincias"):
        return None
    candidatos = [l for l in LUGARES if l[5] == region or (provincia and l[5] == provincia)]
    for campo in ("titulo", "resumen"):
        texto = _texto_busqueda(n.get(campo))
        if "viento zonda" in texto:
            texto = texto.replace("viento zonda", " ")
        for lugar in candidatos:
            if any(f" {p} " in texto for p in lugar[1]):
                return lugar
    if region == "provincias" and provincia:
        return next((l for l in LUGARES if l[5] == provincia), None)
    return None


def imagen_nota(n, cat, region, clase_contenedor):
    """HTML de la imagen de una nota: la foto elegida (marcada como ilustrativa) o la ilustración propia."""
    foto = SITIO.get("fotos", {}).get(pagina_de(n) or "") or SITIO.get("fotos_portada", {}).get(n.get("id", ""))
    if foto and foto.startswith("lugar:"):
        clave = foto[6:]
        c = SITIO.get("creditos_lugares", {}).get(clave, {})
        autor, licencia, pagina = c.get("autor", ""), c.get("licencia", ""), c.get("pagina", "")
        enlace = a_externo(pagina, "Wikimedia Commons") if pagina.startswith("https://commons.wikimedia.org/") else "Wikimedia Commons"
        return (f'<figure class="foto-lugar"><div class="{clase_contenedor} con-foto"><img class="foto" '
                f'src="lugares/{e(clave)}.jpg" alt="Vista de {e(c.get("lugar", ""))}" width="1200" height="675" loading="lazy">'
                f'<span class="foto-aviso">Foto ilustrativa de {e(c.get("lugar", ""))}</span></div>'
                f'<figcaption class="foto-credito">Foto: {e(autor)} · {e(licencia)} · {enlace}</figcaption></figure>')
    if foto:
        desc = next((d for x, c, pg, a, cs, pal, d in BANCO_FOTOS if x == foto), "Foto ilustrativa")
        return (f'<div class="{clase_contenedor} con-foto"><img class="foto" src="fotos/{e(foto)}.jpg" '
                f'alt="{e(desc)}" width="1200" height="675" loading="lazy">'
                f'<span class="foto-aviso">Foto ilustrativa</span></div>')
    return f'<div class="{clase_contenedor}">{ilustraciones.svg(cat, region, titulo=n.get("titulo", ""))}</div>'


def barra_compartir(titulo, ruta):
    """Botones para compartir. En el celu aparece «Compartir», que abre el menú del teléfono
    (ahí están Instagram, TikTok y todas las apps que tenga la persona). Los links andan aunque no haya JavaScript."""
    url = url_absoluta(ruta)
    if not url:
        return ""
    datos = {"url": quote(url, safe=""), "texto": quote(titulo, safe=""),
             "texto_y_url": quote(f"{titulo} {url}", safe="")}
    enlaces = "".join(
        f'<li><a class="compartir-red" href="{e(molde.format(**datos))}" target="_blank" '
        f'rel="noopener noreferrer nofollow">{e(nombre)}</a></li>' for nombre, molde in REDES_COMPARTIR)
    return f"""<section class="compartir" aria-label="Compartir esta nota" data-url="{e(url)}" data-titulo="{e(titulo)}">
<p class="compartir-titulo">Compartila</p>
<div class="compartir-fila"><button type="button" class="compartir-nativo" hidden>Compartir</button>
<button type="button" class="compartir-copiar" hidden>Copiar enlace</button></div>
<ul class="compartir-redes">{enlaces}</ul>
</section>"""


def imagen_compartir(titulo, region, marca, destino, etiqueta=""):
    """Imagen de 1200x630 que muestran WhatsApp, Facebook y X al compartir. Dibujo propio, sin fotos de nadie."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    colores = {"sanjuan": "#ff5a36", "cuyo": "#8b7bff", "pais": "#2fb8ff", "analisis": "#c6ff3d"}
    acento = colores.get(region, "#c6ff3d")
    fuente = AQUI / "recursos" / "fuentes" / "bigshoulders.woff2"

    def letra(tam):
        try:
            f = ImageFont.truetype(str(fuente), tam)
            try:
                f.set_variation_by_axes([800])
            except Exception:
                pass
            return f
        except Exception:
            try:
                return ImageFont.load_default(tam)
            except TypeError:
                return ImageFont.load_default()

    img = Image.new("RGB", (1200, 630), "#f3f0e8")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1199, 629], outline="#0e0e10", width=12)
    d.rectangle([0, 0, 1199, 110], fill="#0e0e10")
    # logo: sol, montaña y base, como en la página
    d.rectangle([48, 25, 108, 85], fill="#0e0e10", outline="#f3f0e8", width=3)
    d.ellipse([84, 37, 104, 57], fill="#ff5a36")
    d.polygon([(53, 75), (64, 59), (72, 64), (82, 50), (92, 61), (103, 75)], fill="#f3f0e8")
    d.rectangle([53, 75, 103, 80], fill="#c6ff3d")
    d.text((128, 55), marca.upper(), font=letra(54), fill="#f3f0e8", anchor="lm")
    if etiqueta:
        caja = d.textbbox((0, 0), etiqueta.upper(), font=letra(34))
        ancho = caja[2] - caja[0] + 36
        d.rectangle([60, 150, 60 + ancho, 205], fill=acento, outline="#0e0e10", width=4)
        d.text((78, 178), etiqueta.upper(), font=letra(34), fill="#0e0e10", anchor="lm")
    # título en hasta 4 renglones
    tam = 74
    palabras_t = str(titulo or "").split()
    while True:
        f = letra(tam)
        renglones, actual = [], ""
        for w in palabras_t:
            prueba = (actual + " " + w).strip()
            if d.textlength(prueba, font=f) <= 1060:
                actual = prueba
            else:
                renglones.append(actual)
                actual = w
        if actual:
            renglones.append(actual)
        if len(renglones) <= 4 or tam <= 44:
            break
        tam -= 6
    renglones = renglones[:4]
    y = 240
    for r in renglones:
        d.text((60, y), r, font=f, fill="#0e0e10")
        y += int(tam * 1.05)
    d.rectangle([0, 590, 1199, 629], fill=acento)
    d.rectangle([0, 586, 1199, 590], fill="#0e0e10")
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "PNG", optimize=True)
    return True


def cabecera_google(titulo, descripcion, ruta, datos, tipo_og="website"):
    partes = []
    canonica = url_absoluta(ruta) if ruta else ""
    if canonica:
        partes.append(f'<link rel="canonical" href="{e(canonica)}">')
        partes.append(f'<meta property="og:url" content="{e(canonica)}">')
    partes.append(f'<meta property="og:type" content="{e(tipo_og)}">')
    partes.append(f'<meta property="og:title" content="{e(titulo)}">')
    partes.append(f'<meta property="og:description" content="{e(descripcion)}">')
    partes.append('<meta property="og:locale" content="es_AR">')
    partes.append(f'<meta property="og:site_name" content="{e(SITIO.get("marca", ""))}">')
    imagen = SITIO.get("imagenes", {}).get(ruta) or SITIO.get("imagenes", {}).get("index.html")
    if imagen and url_absoluta(imagen):
        partes.append(f'<meta property="og:image" content="{e(url_absoluta(imagen))}">')
        partes.append('<meta property="og:image:width" content="1200">')
        partes.append('<meta property="og:image:height" content="630">')
        partes.append('<meta name="twitter:card" content="summary_large_image">')
        partes.append(f'<meta name="twitter:image" content="{e(url_absoluta(imagen))}">')
    else:
        partes.append('<meta name="twitter:card" content="summary">')
    partes.append(f'<meta name="twitter:title" content="{e(titulo)}">')
    partes.append(f'<meta name="twitter:description" content="{e(descripcion)}">')
    verif = str(SITIO.get("verificacion_google") or "")
    if ruta == "index.html" and re.fullmatch(r"[A-Za-z0-9_-]{10,100}", verif):
        partes.append(f'<meta name="google-site-verification" content="{e(verif)}">')
    return "\n".join(partes) + "\n" + json_ld(datos)


def plantilla(titulo, marca, cuerpo, redes, descripcion, hoy=None, actual="inicio", total=None, hay_propias=False,
              ruta="", datos=None, tipo_og="website", con_script=False):
    enlaces_redes = "".join(
        f"<li>{a_externo(url, nombre)}</li>" for nombre, url in redes.items() if link_seguro(url))
    redes_html = (f'<ul class="redes">{enlaces_redes}</ul>' if enlaces_redes
                  else '<p class="pronto">Muy pronto nos vas a encontrar en Instagram, Facebook, WhatsApp y TikTok.</p>')
    if hoy:
        partes = [f"Edición {hoy.strftime('%H:%M')}", fecha_larga(hoy)]
        if total is not None:
            partes.append(f"{total} notas")
        barra = "".join(f"<span>{e(x)}</span>" for x in partes)
    else:
        barra = "<span>Noticias sin vueltas</span><span>San Juan · Cuyo · Provincias · País</span>"
    barra += (f'<span class="hora-ar">Hora de Argentina <time id="reloj">'
              f'{e(SITIO.get("hora_armado", ""))}</time></span>')
    if actual == "inicio":
        enlaces = ('<a href="#sanjuan" class="pill pill-sanjuan">San Juan</a>'
                   '<a href="#cuyo" class="pill pill-cuyo">Cuyo</a>'
                   '<a href="#provincias" class="pill pill-provincias">Provincias</a>'
                   '<a href="#pais" class="pill pill-pais">País</a>'
                   + ('<a href="#analisis" class="pill pill-analisis">Análisis</a>' if hay_propias else '')
                   + '<a href="como-trabajamos.html" class="pill">Cómo trabajamos</a>')
    else:
        marca_reglas = ' aria-current="page"' if actual == "reglas" else ""
        enlaces = ('<a href="index.html" class="pill">← Hoy</a>'
                   f'<a href="como-trabajamos.html" class="pill"{marca_reglas}>Cómo trabajamos</a>')
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
{cabecera_google(titulo, descripcion, ruta, datos, tipo_og)}<link rel="stylesheet" href="estilos.css">
<link rel="icon" href="icono.svg" type="image/svg+xml">
<script src="reloj.js" defer></script>
{'<script src="compartir.js" defer></script>' if con_script else ''}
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
{franja_fiestas(SITIO["armado"]) if SITIO.get("armado") else ""}<main id="contenido">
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
    <p class="pie-marca">{LOGO}<span>{e(marca)}</span> · Escribimos cada nota con nuestras palabras, con información de medios y organismos públicos.</p>
  </div>
</footer>
</body>
</html>
"""


def _sin_puntos_suspensivos(texto):
    texto = (texto or "").strip()
    if not texto.endswith("…"):
        return texto
    corte = texto.rfind(". ")
    return texto[:corte + 1] if corte > 40 else texto[:-1].rstrip(" ,;:") + "."


def etiqueta_region(n, region):
    """En las notas de otras provincias se ve el nombre de la provincia (Córdoba, Jujuy...)."""
    if region == "provincias" and n.get("provincia"):
        return n["provincia"]
    return REGIONES.get(region, region)


def tarjeta(n, numero, region):
    fuentes = [f for f in n.get("fuentes", []) if isinstance(f, dict)]
    destino = pagina_de(n)
    titular = (f'<a href="{e(destino)}">{e(n.get("titulo"))}</a>' if destino else e(n.get("titulo")))
    leer = f'<a class="leer" href="{e(destino)}">Leé la nota completa</a>' if destino else ""
    cat = n.get("categoria", "")
    chips = [f'<span class="tag tag-{e(region)}">{e(etiqueta_region(n, region))}</span>']
    if cat and cat != "otros":
        chips.append(f'<span class="tag">{e(cat)}</span>')
    if len(fuentes) > 1:
        chips.append(f'<span class="tag tag-ok">✓ {len(fuentes)} medios</span>')
    return f"""<article class="ficha" id="nota-{numero}">
  {imagen_nota(n, cat, region, "ficha-ilustracion")}
  <div class="ficha-cabeza"><span class="num">{numero:02d}</span><div class="tags">{"".join(chips)}</div></div>
  <h3 class="titular">{titular}</h3>
  <p class="resumen">{e(n.get("resumen"))}</p>
  <div class="ficha-pie">{leer}</div>
</article>"""


def pagina_nota(n, marca, redes, hoy):
    fuentes = [f for f in n.get("fuentes", []) if isinstance(f, dict)]
    region, cat = n.get("region", ""), n.get("categoria", "")
    chips = [f'<span class="tag tag-{e(region)}">{e(etiqueta_region(n, region))}</span>']
    if cat and cat != "otros":
        chips.append(f'<span class="tag">{e(cat)}</span>')
    try:
        cuando = dt.datetime.fromisoformat(n["publicada"]) if n.get("publicada") else hoy
    except ValueError:
        cuando = hoy
    texto = "".join(f"<p>{e(x)}</p>" for x in parrafos(n.get("cuerpo")))
    cuerpo = f"""<article class="nota region-{e(region)}"><div class="ancho ancho-texto">
<p class="volver"><a href="index.html">← Volver a la portada</a></p>
<div class="tags tags-nota">{"".join(chips)}</div>
<h1 class="nota-titulo">{e(n.get("titulo"))}</h1>
<p class="nota-bajada">{e(n.get("resumen"))}</p>
<p class="nota-fecha">{e(fecha_larga(cuando)) if cuando else ""}</p>
{imagen_nota(n, cat, region, "nota-ilustracion")}
<div class="nota-texto">{texto}</div>
{barra_compartir(n.get("titulo", ""), pagina_de(n) or "")}
<p class="credito credito-nota">Nota de la redacción, con información de medios y organismos públicos. <a href="como-trabajamos.html#fuentes">Qué fuentes leemos</a>.</p>
</div></article>"""
    ruta = pagina_de(n) or ""
    datos = datos_articulo("NewsArticle", n.get("titulo"), n.get("resumen"), ruta, cuando, marca,
                           etiqueta_region(n, region))
    return plantilla(f"{n.get('titulo')} · {marca}", marca, cuerpo, redes, n.get("resumen", ""), actual="nota",
                     ruta=ruta, datos=datos, tipo_og="article", con_script=True)


# ---------------------------------------------------------------- notas propias (análisis y opinión)

def _sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


ALIAS_REGION = {"sanjuan": "sanjuan", "san juan": "sanjuan", "cuyo": "cuyo", "provincias": "provincias",
                "pais": "pais", "argentina": "pais"}


def leer_propias(carpeta, avisos=None):
    """Lee las notas propias de la carpeta propias/. Solo salen las que dicen «estado: publicar»."""
    carpeta = Path(carpeta)
    salida = []
    if not carpeta.is_dir():
        return salida
    for ruta in sorted(carpeta.glob("*.txt")):
        if ruta.name.startswith("_"):  # _MODELO.txt y otros ayudamemoria no salen
            continue
        try:
            texto = ruta.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        except (OSError, UnicodeDecodeError):
            continue
        cabeza, separador, resto = texto.partition("\n---")
        if not separador:
            if avisos is not None:
                avisos.append(f"{ruta.name}: falta la línea --- entre los datos y el texto")
            continue
        datos = {}
        for linea in cabeza.splitlines():
            if ":" in linea:
                k, v = linea.split(":", 1)
                datos[_sin_tildes(k.strip().lower())] = v.strip()
        if _sin_tildes(datos.get("estado", "").lower()) not in ("publicar", "publicada", "si"):
            continue
        cuerpo = resto.lstrip("-").strip()
        if not datos.get("titulo") or not cuerpo:
            if avisos is not None:
                avisos.append(f"{ruta.name}: le falta el título o el texto")
            continue
        try:
            fecha = dt.date.fromisoformat(datos.get("fecha", ""))
        except ValueError:
            fecha = None
        slug = re.sub(r"[^a-z0-9]+", "-", _sin_tildes(ruta.stem.lower())).strip("-")[:60] or "nota"
        salida.append({
            "slug": slug,
            "titulo": datos["titulo"][:140],
            "bajada": datos.get("bajada", "")[:300],
            "tipo": "Opinión" if _sin_tildes(datos.get("tipo", "").lower()).startswith("opin") else "Análisis",
            "fecha": fecha,
            "region": ALIAS_REGION.get(_sin_tildes(datos.get("region", "").lower()), "pais"),
            "categoria": next((k for k in ilustraciones.DIBUJOS
                               if _sin_tildes(k) == _sin_tildes(datos.get("categoria", "").strip().lower())), "otros"),
            "fuentes": [x.strip() for x in datos.get("fuentes", "").split(",") if x.strip()][:12],
            "parrafos": parrafos(cuerpo),
        })
    salida.sort(key=lambda x: x["fecha"] or dt.date.min, reverse=True)
    return salida


def tarjeta_propia(p):
    destino = f"analisis-{p['slug']}.html"
    fecha = f'<span class="tag">{e(p["fecha"].strftime("%d/%m"))}</span>' if p["fecha"] else ""
    return f"""<article class="ficha ficha-propia">
  <div class="ficha-ilustracion">{ilustraciones.svg(p["categoria"], p["region"], titulo=p["titulo"])}</div>
  <div class="ficha-cabeza"><span class="tag tag-analisis">{e(p["tipo"])}</span><div class="tags">{fecha}</div></div>
  <h3 class="titular"><a href="{e(destino)}">{e(p["titulo"])}</a></h3>
  <p class="resumen">{e(p["bajada"])}</p>
  <div class="ficha-pie"><a class="leer" href="{e(destino)}">Leé el {e(p["tipo"].lower())}</a><p class="credito">Nota propia de la redacción.</p></div>
</article>"""


def pagina_propia(p, marca, redes):
    texto = []
    for x in p["parrafos"]:
        if x.startswith("## "):
            texto.append(f"<h2>{e(x[3:].strip())}</h2>")
        else:
            texto.append(f"<p>{e(x)}</p>")
    aviso = ("Esto es un análisis: nuestra mirada sobre el tema, separada de las noticias. "
             "Al final contamos también qué dicen quienes piensan distinto." if p["tipo"] == "Análisis" else
             "Esto es una opinión de la redacción, separada de las noticias.")
    fuentes = (f'<p class="credito credito-nota">Fuentes consultadas: {e(", ".join(p["fuentes"]))}.</p>'
               if p["fuentes"] else "")
    fecha = e(fecha_larga(p["fecha"])) if p["fecha"] else ""
    cuerpo = f"""<article class="nota region-analisis"><div class="ancho ancho-texto">
<p class="volver"><a href="index.html">← Volver a la portada</a></p>
<div class="tags tags-nota"><span class="tag tag-analisis">{e(p["tipo"])}</span><span class="tag">Nota propia</span></div>
<h1 class="nota-titulo">{e(p["titulo"])}</h1>
<p class="nota-bajada">{e(p["bajada"])}</p>
<p class="nota-fecha">Por la redacción de {e(marca)}{" · " + fecha if fecha else ""}</p>
<p class="aviso-analisis">{e(aviso)}</p>
<div class="nota-texto">{"".join(texto)}</div>
{barra_compartir(p["titulo"], f"analisis-{p['slug']}.html")}
{fuentes}
</div></article>"""
    ruta = f"analisis-{p['slug']}.html"
    tipo = "OpinionNewsArticle" if p["tipo"] == "Opinión" else "AnalysisNewsArticle"
    cuando = (dt.datetime.combine(p["fecha"], dt.time(8, 0), dt.timezone(dt.timedelta(hours=-3)))
              if p["fecha"] else None)
    datos = datos_articulo(tipo, p["titulo"], p["bajada"], ruta, cuando, marca, "Análisis")
    return plantilla(f"{p['titulo']} · {marca}", marca, cuerpo, redes, p["bajada"], actual="nota",
                     ruta=ruta, datos=datos, tipo_og="article", con_script=True)


def datos_portada(marca):
    datos = {"@context": "https://schema.org", "@graph": [organizacion(marca)]}
    if url_absoluta("index.html"):
        datos["@graph"].append({"@type": "WebSite", "name": marca, "url": url_absoluta("index.html"),
                                "inLanguage": "es-AR"})
    return datos


def mapa_del_sitio(paginas):
    """sitemap.xml: le dice a Google qué páginas hay y de cuándo es cada una. paginas = [(ruta, fecha)]."""
    filas = []
    for ruta, cuando in paginas:
        url = url_absoluta(ruta)
        if not url:
            continue
        fila = f"  <url><loc>{e(url)}</loc>"
        if cuando:
            fila += f"<lastmod>{e(cuando.isoformat(timespec='seconds') if isinstance(cuando, dt.datetime) else cuando.isoformat())}</lastmod>"
        filas.append(fila + "</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(filas) + "\n</urlset>\n")


def pagina_inicio(notas, marca, hoy, redes, propias=()):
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
    if propias:
        fichas = "\n".join(tarjeta_propia(p) for p in list(propias)[:6])
        bloques.append(
            '<section class="region region-analisis" id="analisis" aria-labelledby="t-analisis">\n'
            '<div class="ancho"><header class="region-cabeza"><h2 id="t-analisis">Análisis</h2>'
            '<span class="cuenta">Notas propias</span></header>\n'
            '<p class="aviso-analisis">Nuestra mirada sobre temas que te tocan. Van aparte de las noticias, '
            'con datos y con lo que dice cada parte.</p>\n'
            f'<div class="grilla">\n{fichas}\n</div></div>\n</section>')
    if not bloques:
        cuerpo = '<div class="ancho"><p class="vacio">Todavía no hay notas en esta edición. Volvé en un rato.</p></div>'
    else:
        cuerpo = (franja_clima(SITIO.get("clima")) + f'<section class="portada"><div class="ancho portada-fila">'
                  f'<h1 class="lema">Noticias de San Juan, Cuyo y todo el país. <span>Sin vueltas.</span> Contadas por nosotros.</h1>'
                  f'<div class="briefing"><p class="briefing-titulo">Lo que tenés que saber hoy</p>'
                  f'<ol>{"".join(resumen)}</ol></div>'
                  f'</div></section>\n' + "\n".join(bloques))
    return plantilla(f"{marca} · Noticias de San Juan, Cuyo y todo el país", marca, cuerpo, redes,
                     "Las noticias de San Juan, Cuyo y Argentina, contadas con nuestras palabras y sin vueltas.",
                     hoy=hoy, actual="inicio", total=len(numeradas), hay_propias=bool(propias),
                     ruta="index.html", datos=datos_portada(marca))


def pagina_como_trabajamos(marca, fuentes, redes):
    fuentes = [f for f in fuentes if f.get("activo", True) and f.get("tipo") != "radar"]  # solo medios que se leen hoy
    lista = "".join(f"<li>{e(n)}</li>" for n in sorted({f["nombre"] for f in fuentes}))
    reglas = [
        ("Notas propias", "Contamos cada noticia de nuevo, con nuestras palabras y en sanjuanino. No copiamos notas ni usamos fotos de otros medios."),
        ("Fotos ilustrativas", "Las fotos son de bancos de fotos libres y van marcadas como ilustrativas, porque no muestran el hecho puntual. Cuando ninguna encaja, usamos un dibujo propio."),
        ("Cada dato, con su dueño", "En cada nota contamos quién dio el dato: un ministerio, la Policía, un juzgado o el protagonista. Los medios que leemos para armar las notas están en la lista de abajo."),
        ("Lo no comprobado, atribuido", "Usamos “según” o “informó” cuando algo no está confirmado."),
        ("Noticias sin opinión", "En las noticias, nada de adjetivos de opinión ni títulos gancho."),
        ("Análisis, aparte", "Cuando damos nuestra mirada, va marcada como Análisis u Opinión, separada de las noticias y con lo que dice cada parte."),
        ("Dos medios mejor que uno", "Preferimos noticias que confirman dos medios o una fuente oficial."),
        ("Un programa y una persona", "Un programa junta, ordena y resume las noticias. Lo sensible no sale hasta que una persona lo revisa."),
        ("Cuidado con lo sensible", "Menores, víctimas y policiales siempre pasan por revisión, y ahí no hay chiste que valga."),
        ("Errores a la vista", "Si nos equivocamos, corregimos y decimos qué cambió."),
    ]
    items = "".join(f'<li class="ficha"><span class="num">{i:02d}</span><strong>{e(t)}</strong><span class="regla-texto">{e(d)}</span></li>'
                    for i, (t, d) in enumerate(reglas, 1))
    cuerpo = f"""<section class="portada"><div class="ancho">
<h1 class="lema">Cómo <span>trabajamos.</span></h1>
<p class="bajada">{e(marca)} resume lo más importante de San Juan, Cuyo y todo el país. Te contamos lo que pasó, con nuestras palabras, al toque y sin vueltas, y te decimos quién dio cada dato. Cuando damos nuestra mirada, la marcamos como Análisis.</p>
</div></section>
<section class="region"><div class="ancho">
<header class="region-cabeza"><h2>Reglas</h2><span class="cuenta">{len(reglas):02d}</span></header>
<ol class="grilla reglas">{items}</ol>
<p class="nota-aparte">La publicidad, si la hay, va marcada y nunca decide qué noticias contamos.</p>
<header class="region-cabeza" id="fuentes"><h2>Fuentes</h2><span class="cuenta">{len(set(f["nombre"] for f in fuentes)):02d}</span></header>
<ul class="lista-fuentes">{lista}</ul>
</div></section>"""
    return plantilla(f"Cómo trabajamos · {marca}", marca, cuerpo, redes,
                     f"Las reglas editoriales y las fuentes de {marca}.", actual="reglas",
                     ruta="como-trabajamos.html")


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
.hora-ar time{font-variant-numeric:tabular-nums}
.clima{border-bottom:var(--linea) solid var(--borde);padding:var(--s4) 0}
.clima-titulo{margin:0 0 var(--s3);font-family:var(--display);font-size:1.5rem;font-weight:900;text-transform:uppercase;line-height:1}
.clima-lista{list-style:none;margin:0;padding:0 0 var(--s2);display:flex;gap:var(--s2);overflow-x:auto;scroll-snap-type:x proximity}
.clima-lista li{flex:none;scroll-snap-align:start;border:var(--linea) solid var(--borde);padding:var(--s2) var(--s3);display:flex;flex-direction:column;min-width:7.5rem}
.clima-lugar{font-size:.8125rem;font-weight:700}
.clima-temp{font-family:var(--display);font-size:2rem;font-weight:900;line-height:1;font-variant-numeric:tabular-nums}
.clima-estado{font-size:.8125rem;opacity:.8}
.clima-fuente{margin:var(--s2) 0 0;font-size:.75rem;opacity:.75}
/* Fiestas en 8 bits */
.fiesta{background:#0e0e10;border-bottom:var(--linea) solid var(--borde);padding:6px 0;line-height:0}
.fiesta[hidden]{display:none}
.fiesta-svg{display:block;width:100%;max-width:660px;height:auto;margin:0 auto}
.px-verde{fill:#2fd16b}.px-tronco{fill:#8a5a2b}.px-estrella{fill:#ffd23f}.px-texto{fill:#f3f0e8}
.px-luz{fill:#ff5a36;animation:titilar 1.2s steps(2,end) infinite}
.px-luz-b{fill:#2fb8ff;animation-delay:.6s}
.fuego rect{transform-box:fill-box}
.fuego{transform-box:fill-box;transform-origin:center;animation:estallar 2.4s steps(6,end) infinite}
.px-rojo{fill:#ff5a36}.px-amarillo{fill:#ffd23f}.px-celeste{fill:#2fb8ff}.px-rosa{fill:#ff7ad9}
.demora-2{animation-delay:.8s}.demora-3{animation-delay:1.6s}
@keyframes titilar{0%{opacity:1}50%{opacity:.25}100%{opacity:1}}
@keyframes estallar{0%{transform:scale(.2);opacity:0}20%{opacity:1}70%{transform:scale(1);opacity:1}100%{transform:scale(1.1);opacity:0}}
@media (prefers-reduced-motion:reduce){.px-luz,.fuego{animation:none}.fuego{opacity:1}}
.solo-lectores{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;margin:0}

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
.pill-provincias{background:var(--lima);color:#0e0e10}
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
.region-provincias{--acento:var(--lima)}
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
.tag-provincias{background:var(--lima);color:#0e0e10;border-color:#0e0e10}
.tag-pais{background:var(--cielo);color:#0e0e10;border-color:#0e0e10}
.tag-ok{background:var(--lima);color:#0e0e10;border-color:#0e0e10}
.titular{margin:0 0 var(--s3);font-family:var(--display);font-size:1.5rem;line-height:1.08;font-weight:800;letter-spacing:0}
.resumen{margin:0 0 var(--s5);color:var(--gris);max-width:65ch}
.titular a{text-decoration:none}
.titular a:hover{text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:4px}
.ficha-pie{margin-top:auto;display:grid;gap:var(--s2);justify-items:start}
.leer{display:inline-block;font-weight:800;font-size:.875rem;text-decoration:none;padding:6px var(--s3);border:var(--linea) solid var(--borde);background:var(--papel);transition:background var(--t)}
.leer::after{content:" →"}
.leer:hover{background:var(--acento,var(--lima));color:#0e0e10}
.credito{margin:0;font-size:.6875rem;line-height:1.3;letter-spacing:.02em;color:var(--gris)}

/* Página de cada nota */
.nota{padding:var(--s6) 0 var(--s8);border-bottom:var(--linea) solid var(--borde)}
.ancho-texto{max-width:760px}
.volver{margin:0 0 var(--s5);font-weight:800}
.volver a{text-decoration:none}
.volver a:hover{text-decoration:underline}
.tags-nota{justify-content:flex-start;margin-bottom:var(--s4)}
.nota-titulo{margin:0 0 var(--s4);font-family:var(--display);font-size:2.5rem;line-height:.98;font-weight:900;letter-spacing:-.005em}
@media (min-width:700px){.nota-titulo{font-size:3.5rem}}
.nota-bajada{margin:0 0 var(--s3);font-size:1.25rem;line-height:1.45;font-weight:600}
.nota-fecha{margin:0 0 var(--s5);font-size:.875rem;color:var(--gris)}
.nota-ilustracion{border:var(--linea) solid var(--borde);box-shadow:var(--sombra);line-height:0;margin:0 0 var(--s6)}
.nota-texto{font-size:1.125rem;line-height:1.7}
.nota-texto p{margin:0 0 var(--s5)}
.nota-texto h2{font-family:var(--display);font-size:1.75rem;line-height:1.05;font-weight:900;text-transform:uppercase;margin:var(--s6) 0 var(--s3)}
.credito-nota{margin-top:var(--s6);padding-top:var(--s3);border-top:1px solid var(--borde)}

/* Fotos ilustrativas */
.con-foto{position:relative}
.foto{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}
.foto-credito{margin:0;padding:4px 8px;font-size:.6875rem;line-height:1.4;opacity:.8}
.foto-credito a{color:inherit}
.foto-lugar{margin:0}
.foto-lugar .nota-ilustracion{margin-bottom:var(--s2)}
.foto-lugar .foto-credito{padding:0 0 var(--s4)}
.foto-aviso{position:absolute;left:8px;bottom:8px;background:rgba(14,14,16,.78);color:#f3f0e8;font-size:.6875rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:2px 6px;line-height:1.4}

/* Compartir */
.compartir{margin:var(--s6) 0 0;padding:var(--s4);border:var(--linea) solid var(--borde);background:var(--sup);box-shadow:var(--sombra-chica)}
.compartir-titulo{margin:0 0 var(--s3);font-family:var(--display);font-size:1.25rem;font-weight:900;text-transform:uppercase;letter-spacing:.04em}
.compartir-fila{display:flex;flex-wrap:wrap;gap:var(--s2)}
.compartir-fila button{font-family:var(--display);font-size:1.0625rem;font-weight:800;text-transform:uppercase;letter-spacing:.04em;padding:8px var(--s4);border:var(--linea) solid var(--borde);background:var(--lima);color:#0e0e10;cursor:pointer;box-shadow:var(--sombra-chica);margin-bottom:var(--s3)}
.compartir-fila button.compartir-copiar{background:var(--papel);color:var(--tinta)}
.compartir-fila button[hidden]{display:none}
.compartir-redes{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:var(--s2)}
.compartir-red{display:inline-block;font-weight:800;font-size:.875rem;text-decoration:none;padding:6px var(--s3);border:var(--linea) solid var(--borde);background:var(--papel);color:var(--tinta)}
.compartir-red:hover{background:var(--acento,var(--lima));color:#0e0e10}

/* Análisis y opinión (notas propias) */
.region-analisis{--acento:var(--lima)}
.pill-analisis{background:var(--lima);color:#0e0e10}
.tag-analisis{background:var(--lima);color:#0e0e10;border-color:#0e0e10}
.aviso-analisis{margin:0 0 var(--s5);padding:var(--s3) var(--s4);border:var(--linea) dashed var(--borde);font-weight:600;max-width:65ch}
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
                "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
                "base-uri 'none'; object-src 'none'; "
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


def generar_sitio(notas, carpeta, marca, hoy, redes, fuentes, archivo=None, propias=None, config=None):
    carpeta = Path(carpeta)
    if config is None:
        try:
            config = json.loads((AQUI / "sitio.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            config = {}
    # Notas guardadas de antes del arreglo: la bajada queda en sus oraciones completas, sin "..." al final.
    archivo = [dict(n, resumen=_sin_puntos_suspensivos(n.get("resumen", ""))) for n in (archivo or [])]
    SITIO["hora_armado"] = hoy.strftime("%H:%M")
    SITIO["armado"] = hoy
    SITIO["clima"] = obtener_clima(hoy)
    SITIO["dominio"] = config.get("dominio", "")
    SITIO["verificacion_google"] = config.get("verificacion_google", "")
    if propias is None:
        propias = leer_propias(AQUI / "propias")
    if carpeta.exists():
        shutil.rmtree(carpeta)
    carpeta.mkdir(parents=True)
    SITIO["marca"] = marca
    # Una página por nota: las de hoy y las de los últimos días (así siguen andando los links viejos).
    con_pagina = {}
    for n in list(archivo or []) + list(notas):
        if pagina_de(n):
            con_pagina[pagina_de(n)] = {**con_pagina.get(pagina_de(n), {}), **n}
    # Fotos libres: primero las notas de la portada (sin repetir entre ellas), después las de días anteriores.
    disponibles = preparar_fotos()
    SITIO["fotos"], SITIO["fotos_portada"] = {}, {}
    usadas = set()
    # Primero la foto del lugar que nombra la nota (Wikimedia Commons, con licencia libre y crédito).
    lugar_por_nota = {}
    for n in list(notas) + list(con_pagina.values()):
        lugar = lugar_de_nota(n)
        if lugar:
            lugar_por_nota[id(n)] = lugar
    SITIO["creditos_lugares"] = preparar_lugares(list({clave_lugar(l): l for l in lugar_por_nota.values()}.values()), hoy)
    usados_lugar = set()
    for n in notas:
        lugar = lugar_por_nota.get(id(n))
        clave = clave_lugar(lugar) if lugar else ""
        if clave in SITIO["creditos_lugares"] and clave not in usados_lugar:
            usados_lugar.add(clave)
            SITIO["fotos_portada"][n.get("id", "")] = "lugar:" + clave
            if pagina_de(n):
                SITIO["fotos"][pagina_de(n)] = "lugar:" + clave
    for nombre, n in con_pagina.items():
        lugar = lugar_por_nota.get(id(n))
        clave = clave_lugar(lugar) if lugar else ""
        if nombre not in SITIO["fotos"] and nombre not in {pagina_de(x) for x in notas} and clave in SITIO["creditos_lugares"]:
            SITIO["fotos"][nombre] = "lugar:" + clave
    for n in notas:
        if n.get("id", "") in SITIO["fotos_portada"]:
            continue
        elegida = elegir_foto(n, disponibles, usadas)
        if elegida:
            SITIO["fotos_portada"][n.get("id", "")] = elegida
            if pagina_de(n):
                SITIO["fotos"][pagina_de(n)] = elegida
    en_portada = {pagina_de(n) for n in notas}
    for nombre, n in con_pagina.items():
        if nombre not in SITIO["fotos"] and nombre not in en_portada:  # en la portada, nunca repetida
            elegida = elegir_foto(n, disponibles, set())
            if elegida:
                SITIO["fotos"][nombre] = elegida
    en_uso = {x for x in set(SITIO["fotos"].values()) | set(SITIO["fotos_portada"].values()) if not x.startswith("lugar:")}
    lugares_en_uso = {x[6:] for x in set(SITIO["fotos"].values()) | set(SITIO["fotos_portada"].values()) if x.startswith("lugar:")}
    if lugares_en_uso:
        (carpeta / "lugares").mkdir()
        for clave in lugares_en_uso:
            shutil.copy(CARPETA_LUGARES / f"{clave}.jpg", carpeta / "lugares" / f"{clave}.jpg")
    if en_uso:
        (carpeta / "fotos").mkdir()
        for nombre in en_uso:
            shutil.copy(disponibles[nombre], carpeta / "fotos" / f"{nombre}.jpg")
    # Imágenes para cuando se comparte en redes (solo si hay dominio, porque las redes piden la dirección completa).
    SITIO["imagenes"] = {}
    if url_absoluta("index.html"):
        piezas = [("index.html", "Noticias de San Juan, Cuyo y todo el país, contadas sin vueltas", "analisis", "")]
        piezas += [(nombre, n.get("titulo", ""), n.get("region", ""), etiqueta_region(n, n.get("region", "")))
                   for nombre, n in con_pagina.items()]
        piezas += [(f"analisis-{x['slug']}.html", x["titulo"], "analisis", x["tipo"]) for x in propias]
        for ruta, titulo, region, etiqueta in piezas:
            archivo_img = "compartir/" + ruta.replace(".html", ".png")
            if imagen_compartir(titulo, region, marca, carpeta / archivo_img, etiqueta):
                SITIO["imagenes"][ruta] = archivo_img
    (carpeta / "index.html").write_text(pagina_inicio(notas, marca, hoy, redes, propias), encoding="utf-8")
    mapa = [("index.html", hoy), ("como-trabajamos.html", None)]
    for nombre, n in con_pagina.items():
        (carpeta / nombre).write_text(pagina_nota(n, marca, redes, hoy), encoding="utf-8")
        try:
            cuando = dt.datetime.fromisoformat(n["publicada"]) if n.get("publicada") else hoy
        except ValueError:
            cuando = hoy
        mapa.append((nombre, cuando))
    for p in propias:
        (carpeta / f"analisis-{p['slug']}.html").write_text(pagina_propia(p, marca, redes), encoding="utf-8")
        mapa.append((f"analisis-{p['slug']}.html", p["fecha"]))
    (carpeta / "como-trabajamos.html").write_text(pagina_como_trabajamos(marca, fuentes, redes), encoding="utf-8")
    (carpeta / "estilos.css").write_text(ESTILOS, encoding="utf-8")
    (carpeta / "icono.svg").write_text(ICONO, encoding="utf-8")
    (carpeta / "compartir.js").write_text(COMPARTIR_JS, encoding="utf-8")
    (carpeta / "reloj.js").write_text(RELOJ_JS + FIESTAS_JS, encoding="utf-8")
    # Fuente propia (Big Shoulders, licencia libre OFL): servida desde el mismo sitio, sin terceros.
    (carpeta / "fuentes").mkdir()
    for archivo in (AQUI / "recursos" / "fuentes").iterdir():
        shutil.copy(archivo, carpeta / "fuentes" / archivo.name)
    robots = "User-agent: *\nAllow: /\n"
    if url_absoluta("index.html"):
        (carpeta / "sitemap.xml").write_text(mapa_del_sitio(mapa), encoding="utf-8")
        robots += f"\nSitemap: {url_absoluta('sitemap.xml')}\n"
    (carpeta / "robots.txt").write_text(robots, encoding="utf-8")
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
