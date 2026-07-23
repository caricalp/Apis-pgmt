#!/bin/bash
# ──────────────────────────────────────────────────────────────
#  Inicia o Simulador de Transações Bancárias — CARICA
# ──────────────────────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Instala dependência se necessário
pip install psycopg2-binary --quiet 2>/dev/null || true

echo "========================================"
echo "  SIMULADOR DE TRANSAÇÕES — CARICA"
echo "========================================"
echo "  Bancos: Maze Bank | Fleeca Bank | Union Depository"
echo "  Ciclo 4xx : a cada 35 min  (1-12 min de duração)"
echo "  Ciclo 5xx : a cada 2h      (1-7 min de duração)"
echo "  5xx extra : 2x/dia         (exatos 4 min)"
echo "  Taxa normal: 6-27 tx/min por banco"
echo "========================================"
echo ""

cd "$SCRIPT_DIR"
python3 simulador_transacoes.py
