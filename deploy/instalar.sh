#!/usr/bin/env bash
# Sobe o Prumo na VPS. Uso: bash deploy/instalar.sh prumo.vanguardsiste.tech
set -euo pipefail
cd "$(dirname "$0")/.."
DOMINIO="${1:-}"

command -v docker >/dev/null || { echo "Instale o Docker primeiro."; exit 1; }
if [ ! -f prumo-bot/.env ]; then
  cp prumo-bot/.env.example prumo-bot/.env
  echo "Criei prumo-bot/.env. Preencha (chave da IA, WAHA, segredo) e rode de novo."
  exit 1
fi

docker compose up -d --build

echo -n "Esperando o servidor"
for _ in $(seq 1 60); do
  if curl -fs http://127.0.0.1:8000/saude >/dev/null; then echo " ok"; break; fi
  echo -n "."; sleep 2
done

if [ -n "$DOMINIO" ]; then
  # Cria (ou atualiza) só a sessão do Prumo no WAHA, apontando o webhook para cá.
  docker compose exec -T prumo python -m prumo.waha_sessao "https://$DOMINIO/waha/webhook"
  echo "Agora abra o painel do WAHA, sessão 'prumo', e leia o QR code com o celular do número do Prumo."
fi
