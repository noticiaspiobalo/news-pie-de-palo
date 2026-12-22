#!/usr/bin/env bash
# Actualiza Noticias Pie de Palo desde tu notebook, con un modelo propio (Ollama). Sin costo de API.
# Necesita: Ollama con el modelo bajado, y este repositorio clonado con permiso para hacer push a GitHub.
# Vercel publica solo cuando llegan los cambios de la carpeta sitio/.
set -euo pipefail
cd "$(dirname "$0")"
MODELO="${MODELO:-qwen3.5:4b}"
git pull --ff-only --quiet
python3 gaceta.py --ia ollama --modelo "$MODELO" --web --automatico --salida salida
git add sitio datos
if ! git diff --cached --quiet; then
  git commit --quiet -m "Actualización automática ($MODELO)"
  git push --quiet
fi
