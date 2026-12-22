# Prender la actualización automática (desde la web de GitHub)

Antes: el secreto `ANTHROPIC_API_KEY` tiene que estar cargado en el repositorio
(Settings > Secrets and variables > Actions) y Vercel tiene que tener importado el repositorio con la carpeta raíz `sitio`.
`gaceta.py` y la carpeta `sitio` tienen que estar en la raíz del repositorio, al lado de `.github`, no dentro de otra carpeta.

## Antes de prender: actualizar gaceta.py (una sola vez)
El 22/12 a la madrugada le agregué un freno: si la IA falla, la nota no sale sola con el texto copiado del medio.
1. En el repositorio, abrí `gaceta.py`, tocá el lápiz, borrá todo el contenido (Ctrl+A y Supr).
2. Pegá el contenido del `gaceta.py` nuevo (está en la carpeta gaceta-descarga) y tocá **Commit changes**.

## Prender
1. En el repositorio, entrá a `.github/workflows/actualizar.yml` y tocá el lápiz (Edit this file).
2. Borrá la línea entera que dice `if: false  # APAGADO: ...`. No toques las otras ni sus espacios.
3. Tocá **Commit changes** y otra vez **Commit changes**.
4. Para que corra ya, sin esperar media hora: pestaña **Actions** > **Actualizar Noticias Pie de Palo** > **Run workflow** > **Run workflow**.

## Ver que la primera vuelta salió bien
5. En **Actions**, la corrida tarda 2 o 3 minutos. Tilde verde = salió bien. Cruz roja = tocala, abrí el paso que falló y mandá captura de ese paso (sin la clave).
6. En la pestaña **Code** aparece un cambio nuevo que dice "Actualización automática" y una carpeta `datos`.
7. En Vercel, el proyecto muestra un despliegue nuevo a los pocos minutos.
8. En la página, la barra negra de arriba dice "Edición" con la hora nueva y las noticias son las del día.

## Apagar
Volvé a poner la línea `    if: false  # APAGADO` debajo de `actualizar:` (con 4 espacios delante), o en
**Actions** > **Actualizar Noticias Pie de Palo** > los tres puntos > **Disable workflow**.
