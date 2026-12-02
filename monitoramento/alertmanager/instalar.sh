#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."
source monitoramento/funcoes.sh

TOKEN="monitoramento/segredos/telegram.token"
CONFIG="monitoramento/alertmanager/alertmanager.yml"

VOLUMES=()

if [ -s "$TOKEN" ] && [ -s "$CONFIG" ]; then
    echo "Alertmanager: Telegram habilitado."

    VOLUMES+=(
        -v "$(pwd)/$TOKEN:/segredos/telegram.token:ro"
    )
else
    echo "Alertmanager: modo local, sem Telegram."
    CONFIG="monitoramento/alertmanager/alertmanager.example.yml"
fi

sudo docker volume create cafeplanalto-alertmanager-dados

iniciar_container -d \
  --name cafeplanalto-alertmanager \
  --restart unless-stopped \
  --network container:clab-cafeplanalto-teste-gerencia \
  -v "$(pwd)/monitoramento/alertmanager:/etc/alertmanager:ro" \
  "${VOLUMES[@]}" \
  -v cafeplanalto-alertmanager-dados:/alertmanager \
  prom/alertmanager:v0.28.1 \
  --config.file="/etc/alertmanager/$(basename "$CONFIG")" \
  --storage.path=/alertmanager \
  --cluster.listen-address=""

echo "Alertmanager iniciado!"
