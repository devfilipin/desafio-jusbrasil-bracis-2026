#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Uso: bash run.sh <caminho_db> <pasta_txt> <arquivo_saida.csv>" >&2
  exit 2
fi

DB="$1"
TXT_DIR="$2"
OUT_FILE="$3"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -f "$DB" ]; then
  echo "Erro: banco não encontrado: $DB" >&2
  exit 2
fi

if [ ! -d "$TXT_DIR" ]; then
  echo "Erro: pasta de TXT não encontrada: $TXT_DIR" >&2
  exit 2
fi

DB_DIR="$(cd "$(dirname "$DB")" && pwd)"
DB_NAME="$(basename "$DB")"
DB_ABS="$DB_DIR/$DB_NAME"
TXT_ABS="$(cd "$TXT_DIR" && pwd)"

mkdir -p "$(dirname "$OUT_FILE")"
OUT_DIR="$(cd "$(dirname "$OUT_FILE")" && pwd)"
OUT_NAME="$(basename "$OUT_FILE")"

IMAGE="jusbrasil-bracis-final:latest"

echo "[1/2] Construindo imagem Docker..."
docker build -t "$IMAGE" "$ROOT_DIR"

echo "[2/2] Executando solução..."
docker run --rm \
  --network none \
  -v "$DB_ABS:/data/input.db:ro" \
  -v "$TXT_ABS:/data/txt:ro" \
  -v "$OUT_DIR:/output" \
  "$IMAGE" \
  --database /data/input.db \
  --input-dir /data/txt \
  --output-file "/output/$OUT_NAME"

echo "Concluído: $OUT_DIR/$OUT_NAME"
