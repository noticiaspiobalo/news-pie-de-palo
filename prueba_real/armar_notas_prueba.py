"""Arma prueba_real/notas.json con noticias reales del 21/12/2026, resumidas con palabras propias y tono sanjuanino
siguiendo INSTRUCCIONES de gaceta.py (como lo haría la API de Claude). Solo datos de los medios citados."""
import json, sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import gaceta
DC = 'Diario de Cuyo'; TS = 'Tiempo de San Juan'; ES = 'El Sol (Mendoza)'; LN = 'La Nación'; PE = 'Perfil'
N = [
("sanjuan", "Asueto el 24 y el 31 de diciembre para la administración pública",
 "Si trabajás en la administración provincial, el 24 y el 31 no vas: Marcelo Orrego lo firmó por decreto, con guardias mínimas donde no se puede parar. Nación hizo lo mismo con el Decreto 1512/2026, pero no alcanza a bancos ni a privados.",
 "sociedad", [(DC, "https://www.diariodecuyo.com.ar/san-juan/san-juan-la-administracion-publica-tendra-asueto-el-24-y-31-diciembre-n6591708"),
              (LN, "https://www.lanacion.com.ar/sociedad/navidad-2026-en-vivo-clima-en-nochebuena-frases-y-recetas-en-la-cuenta-regresiva-para-nochebuena-nid21122026/")]),
("sanjuan", "Inscripción digital a primer grado: el plazo vence este martes 22",
 "Ojo que el trámite para conseguir lugar en una primaria estatal es por la plataforma EDUGE y vence este martes. Se pueden elegir hasta tres escuelas, según contó Tiempo de San Juan.",
 "educación", [(TS, "https://www.tiempodesanjuan.com/san-juan/para-despejar-dudas-como-son-las-inscripciones-para-primer-grado-en-san-juan-de-forma-digital_1797884990")]),
("sanjuan", "Ya se puede pasar otra vez por el puente entre Chimbas y San Martín",
 "Vialidad Provincial reabrió el lunes la Ruta 99, que había cortado por precaución por un hundimiento cerca del río San Juan. Piden ir con cuidado por la zona, según Tiempo de San Juan.",
 "sociedad", [(TS, "https://www.tiempodesanjuan.com/san-juan/habilitaron-el-transito-en-el-puente-que-une-a-chimbas-con-san-martin_1797872018")]),
("sanjuan", "San Juan anunció más de $3.700 millones en obras para Cuesta del Viento",
 "Marcelo Orrego anunció ocho obras para mejorar la parte turística del dique de Iglesia, pagadas con plata que viene de la minería, según Diario de Cuyo.",
 "economía", [(DC, "https://www.diariodecuyo.com.ar/san-juan/orrego-anuncio-una-inversion-mas-3700-millones-transformar-cuesta-del-viento-n6591697")]),
("sanjuan", "El Gobierno entregó 109 viviendas en el barrio Solares del Sur, en Sarmiento",
 "Fue la última entrega de casas del año en la provincia, con el gobernador Marcelo Orrego. En el mismo acto quedó inaugurada la ampliación del CAPS Cruce del Sur, que también se refaccionó.",
 "sociedad", [(DC, "https://www.diariodecuyo.com.ar/san-juan/la-navidad-llega-techo-propio-orrego-entrego-109-viviendas-sarmiento-n6591728")]),
("sanjuan", "San Juan no afloja con el calor: 38° de máxima este martes",
 "Preparate para otro día de horno: el pronóstico que publicó Tiempo de San Juan da 25° de mínima, 38° de máxima y poca nube. Baja apenas respecto del lunes, así que la siesta, adentro.",
 "clima", [(TS, "https://www.tiempodesanjuan.com/san-juan/el-calor-no-da-tregua-en-san-juan-se-espera-otra-jornada-con-38-grados-este-martes_1797901820")]),
("cuyo", "El Hospital Italiano de Mendoza incorporó un robot quirúrgico",
 "Según El Sol, es el primer robot para operar de todo Cuyo. Se va a usar en cirugías de tórax, abdomen y pelvis, como próstata, mama y vesícula, y en algunas de laringe, y de a poco suman más.",
 "salud", [(ES, "https://www.elsol.com.ar/mendoza/mendoza-incorporo-el-primer-robot-quirurgico-de-cuyo-como-funciona-y-para-que-sirve/")]),
("cuyo", "Un corte dejó sin luz ni agua a zonas de San Martín y Junín",
 "Un transformador de Edeste en Los Barriales, Junín, se recalentó y explotó pasadas las 21 del lunes, según El Sol. La luz empezó a volver después de las 22:30 y los bomberos dijeron que no hubo incendio.",
 "sociedad", [(ES, "https://www.elsol.com.ar/mendoza/un-corte-dejo-sin-luz-ni-agua-a-varias-zonas-del-este/")]),
("pais", "La CGT hizo un paro de cuatro horas y ATE uno de 24",
 "La CGT paró de 10 a 14 el lunes y ATE hizo un paro nacional de 24 horas, según La Nación. La central sindical dice que se perdieron más de 386.000 empleos registrados, contó Perfil.",
 "política", [(LN, "https://www.lanacion.com.ar/politica/javier-milei-y-sus-medidas-en-vivo-hay-que-tener-una-personalidad-de-titanio-para-hacer-las-cosas-nid21122026/"),
              (PE, "https://www.perfil.com/politica/la-cgt-muestra-musculo-contra-milei-en-su-nueva-medida-de-fuerza-acYa64H7XbmU")]),
("pais", "El Gobierno reestructuró la ANMAT, que ahora evaluará tecnologías sanitarias",
 "Con el Decreto 1497/2026, la ANMAT sigue con la misma sigla en el Ministerio de Salud y ahora también evalúa tecnologías sanitarias. Va a dar recomendaciones, que no son obligatorias, sobre cubrir remedios de alto costo.",
 "salud", [(PE, "https://www.perfil.com/sociedad/el-gobierno-renombro-la-anmat-que-cambia-con-su-nuevo-nombre-y-como-evaluara-los-remedios-de-alto-costo-aKREZ6W4pFJa"),
           (LN, "https://www.lanacion.com.ar/politica/javier-milei-y-sus-medidas-en-vivo-hay-que-tener-una-personalidad-de-titanio-para-hacer-las-cosas-nid21122026/")]),
("pais", "Dólar: el oficial se vendía a $1650 y el blue a $1690 el lunes",
 "El lunes a la mañana, el oficial se vendía a $1650 y se compraba a $1600, según Perfil y La Nación. El blue andaba en $1690 para la venta.",
 "economía", [(LN, "https://www.lanacion.com.ar/economia/dolar/dolar-hoy-y-dolar-blue-en-vivo-a-cuanto-cotiza-el-oficial-y-cual-es-el-precio-del-paralelo-este-nid21122026/"),
              (PE, "https://www.perfil.com/cordoba/el-dolar-en-cordoba-a-cuanto-cotiza-este-lunes-21-de-diciembre-a7Bju1O4u4CR")]),
("pais", "Alerta en el río Uruguay por lluvias de hasta 300 milímetros",
 "Con el vertedero de Salto Grande abierto, en Paso de los Libres y en Concordia siguen de cerca el riesgo de evacuaciones antes de Navidad, según Perfil.",
 "clima", [(PE, "https://www.perfil.com/clima/crecida-del-rio-uruguay-alerta-por-lluvias-extraordinarias-hasta-navidad-aDFt08K1STBe")]),
]
notas = []
for i, (reg, t, r, c, fs) in enumerate(N, 1):
    assert len(t) <= 90, (len(t), t); assert len(r) <= 280, (len(r), r)
    f = [{"nombre": a, "link": b} for a, b in fs]
    notas.append({"n": i, "region": reg, "titulo": t, "resumen": r, "categoria": c, "fuentes": f,
                  "resumen_con_ia": True, "copia_extracto_del_medio": False, "revisar": gaceta.marcas(t, r, f)})
(AQUI / "notas.json").write_text(json.dumps(notas, ensure_ascii=False, indent=2), encoding="utf-8")
for n in notas: print(n["n"], n["categoria"], n["revisar"])
