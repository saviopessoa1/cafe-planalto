#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/../.."
source monitoramento/funcoes.sh

sudo docker volume create cafeplanalto-loki-dados
sudo docker volume create cafeplanalto-alloy-dados

echo "Instalando Loki..."

iniciar_container -d \
  --name cafeplanalto-loki \
  --restart unless-stopped \
  --network clab-mgmt \
  -v "$(pwd)/monitoramento/loki/loki.yml:/etc/loki/config.yml:ro" \
  -v cafeplanalto-loki-dados:/loki \
  grafana/loki:3.5.0 \
  -config.file=/etc/loki/config.yml

echo "Instalando Grafana Alloy..."

iniciar_container -d \
  --name cafeplanalto-alloy \
  --restart unless-stopped \
  --network clab-mgmt \
  --user 0:0 \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v "$(pwd)/monitoramento/alloy/config.alloy:/etc/alloy/config.alloy:ro" \
  -v cafeplanalto-alloy-dados:/var/lib/alloy/data \
  grafana/alloy:v1.9.2 \
  run \
  --storage.path=/var/lib/alloy/data \
  /etc/alloy/config.alloy

echo "Loki e Alloy instalados!"
