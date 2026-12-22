# Noticias Pie de Palo: prototipo de gaceta automática (antes "Cuyo en Claro")

Junta noticias de San Juan, Cuyo y el país desde RSS, elige las más importantes,
las resume corto y con la fuente citada, y deja todo listo para revisar y publicar.
**No publica nada solo.** Publicar es un paso tuyo, después de revisar.

## Qué necesitás

- Python 3.9 o más nuevo (en Linux ya viene).
- Opcional, para las placas (imágenes): `pip install pillow`
- Opcional, para resumir con IA: Ollama (gratis, local) o la API de Claude (paga).

## Probalo sin internet

```
python3 gaceta.py --demo
```

Usa noticias inventadas de `ejemplo/` (dicen [EJEMPLO]). Te deja una carpeta en
`salida/<fecha_hora>/` con:

- `revision.html`: abrila en el navegador. Muestra cada nota, sus fuentes y las alertas.
- `whatsapp.txt`: el resumen del día para pegar en el canal.
- `instagram.txt`: el texto del carrusel.
- `facebook.txt`: un post por nota, con link a la nota original.
- `tiktok.txt`: un guion de unos 45 segundos.
- `placas/`: imágenes 1080x1350 (Instagram y Facebook) y 1080x1920 (TikTok, historias, estados).
- `notas.json`: todo junto, por si después querés automatizar la publicación.

## Corrida real

```
python3 gaceta.py --probar     # muestra qué feeds responden
python3 gaceta.py              # junta las últimas 24 horas
```

Algunas fuentes de `fuentes.json` dicen `"verificado": false`: no las pude probar
desde mi lado. Corré `--probar` y poné `"activo": false` en las que fallen.

## Resumir con IA (recomendado antes de publicar)

Sin IA, el "resumen" es el extracto que publica el medio. Sirve para revisar,
pero para publicar conviene reescribirlo con tus palabras o usar IA:

**Opción gratis, en tu notebook (Ollama):**
```
ollama pull qwen2.5:3b
python3 gaceta.py --ia ollama
```
Con la RTX 3050 andan bien modelos de 3 o 4 mil millones de parámetros.
Revisá más de cerca: los modelos chicos se equivocan más con cifras y nombres.

**Opción paga (API de Claude):**
```
pip install anthropic
ant auth login            # o exportá ANTHROPIC_API_KEY
python3 gaceta.py --ia claude                           # usa claude-opus-5-5
python3 gaceta.py --ia claude --modelo claude-haiku-5-5 # mucho más barato
```
La API se paga aparte de tu suscripción Claude Pro.

## Qué revisa solo

Cada nota sale con alertas cuando:
- usa palabras que meten opinión (escandaloso, brutal, polémico...),
- el título es gancho o pregunta,
- es un tema sensible (menores, víctimas, detenidos, muertes),
- la cuenta un solo medio.

Las notas con alertas no se deberían publicar sin mirarlas.

## Correrlo solo dos veces por día (cuando quieras)

En Linux, con `crontab -e`:
```
0 7,18 * * * cd /ruta/a/gaceta && python3 gaceta.py --ia ollama
```
Eso solo prepara el material. La publicación sigue siendo tuya.

## Archivos

- `gaceta.py`: el programa.
- `ilustraciones.py`: dibujos propios por tema (salud, política, economía, sociedad, educación, clima, lluvia, minería, cultura, deportes y uno genérico). Se usan en la web y en las placas. No son fotos ni imágenes de otros medios, y a propósito no son realistas, para que nadie los confunda con una foto del hecho.
- Placas para redes: con `pip install weasyprint pypdfium2` salen con el diseño de la web y su ilustración; sin esas librerías salen placas simples de texto.
- `fuentes.json`: las fuentes. Podés sumar o sacar medios ahí.
  Si un medio tiene un solo feed general, `"solo_links_con": ["/mendoza/"]` se queda solo con las notas de esa sección. Las fuentes con `"activo": false` fallaban el 15/12/2026 y quedan anotadas con su motivo por si vuelven.
- `ejemplo/`: noticias inventadas para probar.

## Página web (web.py)

Arma una página estática y segura con las notas del día (sin JavaScript, sin formularios, sin claves).

```
python3 gaceta.py --web          # corre la gaceta y además arma la página en sitio/
python3 web.py salida/<fecha>/notas.json --salida sitio --config sitio.json
```

- `sitio.json`: nombre de la marca y los links a las redes. Mientras estén vacíos, la página dice "Pronto en…".
- `sitio/vercel.json` trae los encabezados de seguridad (CSP, HSTS, nosniff, sin iframes, Referrer-Policy, Permissions-Policy).
- Todo el texto de los feeds se escapa, y solo se aceptan links http/https.
- Ejemplo armado con noticias inventadas: `ejemplo/sitio_demo/`.
- Publicar en Vercel es un paso aparte, que se hace solo cuando el nombre esté decidido.
- La letra de los títulos es Big Shoulders (licencia libre OFL). Va recortada a letras latinas en `recursos/fuentes/` y se sirve desde el mismo sitio, sin pedir nada a terceros. La licencia viaja junto a la fuente.


## Actualización automática con Claude Haiku (elegida el 22/12, apagada hasta que la actives)

Costo estimado: cerca de USD 1 por mes (unas 60 noticias nuevas por día, precios de la API de diciembre de 2026).

La idea: que la gaceta se actualice sola cada 30 minutos, a medida que salen noticias nuevas.

Cómo funciona:
1. `.github/workflows/actualizar.yml` corre en GitHub cada 30 minutos.
2. `python gaceta.py --ia claude --modelo claude-haiku-5-5 --web --automatico` lee los medios, resume con Claude **solo las noticias nuevas**
   (lo ya resumido se guarda en `datos/resumenes.json` y no se vuelve a pagar) y arma la web en `sitio/`.
3. Con `--automatico`, las notas de temas sensibles o con palabras cargadas **no se publican**: quedan en
   `revision.html` para que una persona las revise.
4. Guarda los cambios en el repositorio y Vercel publica solo la carpeta `sitio/`.

Pasos que son tuyos (nadie más puede hacerlos):
- Tener una cuenta de GitHub y subir esta carpeta a un repositorio (público, así los minutos de GitHub son gratis).
- Crear tu clave de la API de Claude en https://platform.claude.com y cargarla como secreto `ANTHROPIC_API_KEY`
  del repositorio (Settings > Secrets and variables > Actions). La clave nunca va en el código ni se comparte.
- En Vercel, importar el repositorio con la carpeta raíz `sitio`.
- Activar: borrar la línea marcada con `APAGADO` en `actualizar.yml`.

Tono: los resúmenes salen cercanos, juveniles y bien sanjuaninos, sin groserías; en temas sensibles, sobrios.
El tono está en `INSTRUCCIONES` dentro de `gaceta.py`.

Fuentes de streaming (Gelatina, Carajo): van como `"tipo": "radar"` en `fuentes.json`. Sirven para saber de qué
se habla, pero nunca son la fuente de un dato. Falta cargar la dirección de su canal de YouTube.


## Con un modelo propio, sin pagar la API (Ollama en tu notebook)

`gaceta.py` ya sabe usar un modelo abierto con `--ia ollama`. Recomendado para la RTX 3050:
`qwen3.5:4b` (entra en una placa de 4 GB y escribe bien en español). Para comparar: `gemma4:e4b`.

Pasos que son tuyos:
1. Instalar Ollama en tu Linux (https://ollama.com) y bajar el modelo: `ollama pull qwen3.5:4b`.
2. Clonar el repositorio de GitHub en la notebook, con permiso para hacer push.
3. Probar una vez a mano: `./actualizar_local.sh` y mirar `salida/<fecha>/revision.html`.
4. Si te gusta, programarlo cada 30 minutos con cron (`crontab -e`):
   `*/30 * * * * /ruta/a/gaceta/actualizar_local.sh >> $HOME/gaceta.log 2>&1`

Ojo: solo actualiza mientras la notebook está prendida y con internet. Si está apagada, la web queda con la
última edición, no se rompe nada. En ese caso no uses también la actualización de GitHub con Claude, o elegí una sola.

Control de datos: con cualquier modelo, si el resumen trae una cifra que no está en lo que publicó el medio,
la nota no se publica sola y queda para revisar (los modelos chicos a veces inventan números).
