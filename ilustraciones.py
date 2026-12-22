"""
Ilustraciones propias de la gaceta, una por tema.

Son dibujos geométricos hechos a mano en SVG para este proyecto: no usan fotos ni
imágenes de otros medios, así que no hay derechos de terceros de por medio.
A propósito NO son realistas: una imagen hiperrealista de un hecho real puede
confundirse con una foto de lo que pasó, y la gaceta promete no inventar nada.

Los colores salen de clases CSS (il-fondo, il-blanco, ...), así sirven igual en la
web (sin estilos en línea, por la política de seguridad) y en las placas para redes.
"""

FONDO = '<rect class="il-fondo" width="320" height="160"/>'

DIBUJOS = {
    "salud": """
<polyline class="il-trazo" points="16,124 86,124 102,98 118,144 134,112 186,112 202,86 218,134 234,124 304,124"/>
<path class="il-blanco il-linea" d="M140 28h40v32h32v40h-32v32h-40v-32h-32v-40h32z"/>
<circle class="il-lima il-linea" cx="266" cy="42" r="15"/>""",
    "política": """
<polygon class="il-blanco il-linea" points="86,62 160,26 234,62"/>
<rect class="il-blanco il-linea" x="90" y="62" width="140" height="13"/>
<rect class="il-blanco il-linea" x="102" y="75" width="18" height="48"/>
<rect class="il-blanco il-linea" x="132" y="75" width="18" height="48"/>
<rect class="il-blanco il-linea" x="162" y="75" width="18" height="48"/>
<rect class="il-blanco il-linea" x="192" y="75" width="18" height="48"/>
<rect class="il-blanco il-linea" x="82" y="123" width="156" height="15"/>
<line class="il-trazo" x1="262" y1="28" x2="262" y2="104"/>
<polygon class="il-lima il-linea" points="262,28 300,40 262,54"/>""",
    "economía": """
<rect class="il-blanco il-linea" x="56" y="102" width="28" height="44"/>
<rect class="il-blanco il-linea" x="96" y="82" width="28" height="64"/>
<rect class="il-blanco il-linea" x="136" y="60" width="28" height="86"/>
<polyline class="il-trazo" points="46,92 106,62 134,72 196,36"/>
<polygon class="il-tinta" points="208,30 186,32 202,50"/>
<ellipse class="il-lima il-linea" cx="252" cy="134" rx="34" ry="10"/>
<ellipse class="il-lima il-linea" cx="252" cy="120" rx="34" ry="10"/>
<ellipse class="il-lima il-linea" cx="252" cy="106" rx="34" ry="10"/>
<ellipse class="il-lima il-linea" cx="252" cy="92" rx="34" ry="10"/>""",
    "sociedad": """
<rect class="il-blanco il-linea" x="78" y="74" width="52" height="110" rx="24"/>
<circle class="il-blanco il-linea" cx="104" cy="52" r="17"/>
<rect class="il-papel il-linea" x="194" y="84" width="52" height="100" rx="24"/>
<circle class="il-papel il-linea" cx="220" cy="62" r="17"/>
<rect class="il-lima il-linea" x="134" y="54" width="56" height="130" rx="26"/>
<circle class="il-lima il-linea" cx="162" cy="30" r="18"/>""",
    "educación": """
<polygon class="il-blanco il-linea" points="66,48 160,62 160,134 66,120"/>
<polygon class="il-blanco il-linea" points="254,48 160,62 160,134 254,120"/>
<line class="il-fino" x1="82" y1="70" x2="144" y2="79"/>
<line class="il-fino" x1="82" y1="88" x2="144" y2="97"/>
<line class="il-fino" x1="82" y1="106" x2="144" y2="115"/>
<polygon class="il-lima il-linea" points="262,18 284,40 226,98 204,76"/>
<polygon class="il-blanco il-linea" points="204,76 226,98 194,108"/>""",
    "clima": """
<g class="il-trazo">
<line x1="120" y1="20" x2="120" y2="34"/><line x1="120" y1="126" x2="120" y2="140"/>
<line x1="60" y1="80" x2="74" y2="80"/><line x1="166" y1="80" x2="180" y2="80"/>
<line x1="78" y1="38" x2="88" y2="48"/><line x1="152" y1="112" x2="162" y2="122"/>
<line x1="162" y1="38" x2="152" y2="48"/><line x1="88" y1="112" x2="78" y2="122"/>
</g>
<circle class="il-lima il-linea" cx="120" cy="80" r="34"/>
<rect class="il-blanco il-linea" x="222" y="26" width="26" height="90" rx="13"/>
<circle class="il-blanco il-linea" cx="235" cy="122" r="21"/>
<rect class="il-tinta" x="229" y="58" width="12" height="62"/>
<circle class="il-tinta" cx="235" cy="122" r="12"/>""",
    "minería": """
<polygon class="il-blanco il-linea" points="20,146 106,48 156,104 198,66 300,146"/>
<polygon class="il-papel il-linea" points="106,48 126,71 112,78 98,68 88,69"/>
<line class="il-trazo" x1="214" y1="44" x2="272" y2="124"/>
<path class="il-lima il-linea" d="M186 62Q226 18 280 42L272 56Q228 36 196 74Z"/>""",
    "cultura": """
<circle class="il-lima il-linea" cx="78" cy="50" r="17"/>
<polygon class="il-tinta" points="136,38 222,24 222,42 136,56"/>
<line class="il-trazo" x1="136" y1="42" x2="136" y2="120"/>
<line class="il-trazo" x1="222" y1="28" x2="222" y2="106"/>
<ellipse class="il-tinta" cx="120" cy="120" rx="20" ry="14"/>
<ellipse class="il-tinta" cx="206" cy="106" rx="20" ry="14"/>""",
    "deportes": """
<circle class="il-blanco il-linea" cx="160" cy="80" r="54"/>
<polygon class="il-tinta" points="160,61 178,74 171,95 149,95 142,74"/>
<g class="il-trazo">
<line x1="160" y1="61" x2="160" y2="27"/><line x1="178" y1="74" x2="211" y2="63"/>
<line x1="171" y1="95" x2="191" y2="123"/><line x1="149" y1="95" x2="129" y2="123"/>
<line x1="142" y1="74" x2="109" y2="63"/>
</g>""",
    "otros": """
<rect class="il-blanco il-linea" x="90" y="30" width="140" height="102"/>
<rect class="il-tinta" x="104" y="44" width="112" height="16"/>
<line class="il-fino" x1="104" y1="78" x2="216" y2="78"/>
<line class="il-fino" x1="104" y1="94" x2="216" y2="94"/>
<line class="il-fino" x1="104" y1="110" x2="168" y2="110"/>
<rect class="il-lima il-linea" x="178" y="102" width="38" height="18"/>""",
}
DIBUJOS["lluvia"] = """
<path class="il-blanco il-linea" d="M92 96a30 30 0 0 1 8-58a40 40 0 0 1 76-8a32 32 0 0 1 50 30a22 22 0 0 1 -4 36z"/>
<g class="il-trazo">
<line x1="110" y1="112" x2="100" y2="136"/><line x1="146" y1="112" x2="136" y2="136"/>
<line x1="182" y1="112" x2="172" y2="136"/><line x1="218" y1="112" x2="208" y2="136"/>
</g>
<path class="il-lima il-linea" d="M250 70l-18 34h16l-10 30l30-42h-17l12-22z"/>"""
DIBUJOS["policiales"] = DIBUJOS["otros"]  # sin dibujos de violencia ni de personas reales

# Colores de las clases, para la web (ESTILOS) y para las placas.
CSS = """.il-fondo{fill:var(--acento,#c6ff3d)}
.il-blanco{fill:#fff}.il-papel{fill:#f3f0e8}.il-lima{fill:#c6ff3d}.il-tinta{fill:#0e0e10}
.il-linea{stroke:#0e0e10;stroke-width:5;stroke-linejoin:round}
.il-trazo,.il-trazo line{fill:none;stroke:#0e0e10;stroke-width:6;stroke-linecap:round;stroke-linejoin:round}
.il-fino{fill:none;stroke:#0e0e10;stroke-width:4;stroke-linecap:round}"""


# Las mismas clases pasadas a atributos de presentación: funcionan en cualquier navegador,
# en WeasyPrint (placas) y respetan la política de seguridad (no son estilos en línea).
ATRIBUTOS = {
    "il-fondo": 'fill="currentColor"',
    "il-blanco": 'fill="#ffffff"', "il-papel": 'fill="#f3f0e8"', "il-lima": 'fill="#c6ff3d"',
    "il-tinta": 'fill="#0e0e10"',
    "il-linea": 'stroke="#0e0e10" stroke-width="5" stroke-linejoin="round"',
    "il-trazo": 'fill="none" stroke="#0e0e10" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"',
    "il-fino": 'fill="none" stroke="#0e0e10" stroke-width="4" stroke-linecap="round"',
}


def _con_atributos(cuerpo):
    import re
    def cambiar(m):
        return " ".join(ATRIBUTOS[c] for c in m.group(1).split() if c in ATRIBUTOS)
    return re.sub(r'class="([^"]+)"', cambiar, cuerpo)


COLORES_REGION = {"sanjuan": "#ff5a36", "cuyo": "#8b7bff", "pais": "#2fb8ff"}


LLUVIA = ("lluvia", "tormenta", "crecida", "inundac", "granizo", "nieve")


def svg(categoria, region=None, clase="il", titulo=""):
    """Devuelve el SVG del tema con el fondo del color de la región; si el tema no tiene dibujo, usa el genérico.
    En clima, si el título habla de lluvia o tormenta, usa la nube en vez del sol."""
    cat = (categoria or "").lower()
    if cat == "clima" and any(p in (titulo or "").lower() for p in LLUVIA):
        cat = "lluvia"
    cuerpo = DIBUJOS.get(cat, DIBUJOS["otros"])
    nombre = categoria if categoria in DIBUJOS else "noticia"
    return (f'<svg class="{clase}" viewBox="0 0 320 160" role="img" '
            f'aria-label="Ilustración: {nombre}" xmlns="http://www.w3.org/2000/svg">'
            f'{_con_atributos(FONDO + cuerpo).replace("currentColor", COLORES_REGION.get(region, "#c6ff3d"))}</svg>')
