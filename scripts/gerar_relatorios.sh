#!/usr/bin/env bash
# Gera os relatórios de qualidade em docs/qualidade/:
#   cobertura.txt      - cobertura de linhas e ramos (pytest-cov)
#   ruff.txt           - code smells / violações de estilo (ruff)
#   radon_cc.txt       - complexidade ciclomática por função (radon)
#   radon_mi.txt       - índice de manutenibilidade por arquivo (radon)
#   radon_raw.txt      - métricas de tamanho: LOC, SLOC, comentários (radon)
#   openapi.json       - especificação OpenAPI exportada da aplicação
set -euo pipefail

cd "$(dirname "$0")/.."
PY="${PYTHON:-.venv/bin/python}"
SAIDA="docs/qualidade"
mkdir -p "$SAIDA"

echo ">> Testes e cobertura"
"$PY" -m pytest -q --cov --cov-report=term-missing | tee "$SAIDA/cobertura.txt"

echo ">> Ruff (lint)"
{ "$PY" -m ruff check app tests --statistics && echo "Nenhuma violação encontrada."; } \
  | tee "$SAIDA/ruff.txt" || true

echo ">> Radon"
"$PY" -m radon cc app -s -a --total-average > "$SAIDA/radon_cc.txt"
"$PY" -m radon mi app -s > "$SAIDA/radon_mi.txt"
"$PY" -m radon raw app -s > "$SAIDA/radon_raw.txt"
tail -n 3 "$SAIDA/radon_cc.txt"

echo ">> OpenAPI"
OPERADOR_USUARIO=x OPERADOR_SENHA=x DATABASE_URL=sqlite:// "$PY" - <<'EOF'
import json
from app.main import criar_app
with open("docs/openapi.json", "w", encoding="utf-8") as arquivo:
    json.dump(criar_app().openapi(), arquivo, ensure_ascii=False, indent=2)
EOF
echo "Relatórios gravados em $SAIDA/ e docs/openapi.json"
