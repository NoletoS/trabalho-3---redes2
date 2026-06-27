#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOCKER_DIR="$ROOT/docker"
TEST_SCRIPT="$ROOT/scripts/run_http_tests.sh"

function usage() {
  cat <<EOF
Uso: bash scripts/run_all_cenarios.sh [tcp|rudp|all]

Executa os cenários A, B e C para HTTP/DNS usando o script de testes existente.
Se nenhum protocolo for informado, usa "all".

Exemplos:
  bash scripts/run_all_cenarios.sh
  bash scripts/run_all_cenarios.sh tcp
  bash scripts/run_all_cenarios.sh rudp
EOF
}

PROTO="${1:-all}"
if [[ "$PROTO" != "tcp" && "$PROTO" != "rudp" && "$PROTO" != "all" ]]; then
  echo "Protocolo inválido: $PROTO"
  echo
  usage
  exit 1
fi

if [[ ! -f "$TEST_SCRIPT" ]]; then
  echo "Arquivo de teste não encontrado: $TEST_SCRIPT"
  exit 1
fi

if command -v docker-compose >/dev/null 2>&1; then
  DC_CMD="docker-compose"
elif command -v docker >/dev/null 2>&1; then
  DC_CMD="docker compose"
else
  echo "docker-compose ou docker não encontrado no PATH. Se você estiver no Windows, use o PowerShell:"
  echo "  .\scripts\run_all_cenarios.ps1"
  exit 1
fi

echo "[1/3] Iniciando containers Docker..."
pushd "$DOCKER_DIR" >/dev/null
$DC_CMD up -d
popd >/dev/null

echo "[2/3] Rodando cenários A, B e C (protocolo: $PROTO)..."
bash "$TEST_SCRIPT" all "$PROTO"

echo "[3/3] Concluído."
echo "Resultados salvos em logs/resultados_http.csv"
echo "Capturas geradas em pcaps/"
