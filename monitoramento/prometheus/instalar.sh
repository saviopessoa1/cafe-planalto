#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/../.."
source monitoramento/funcoes.sh

sudo docker volume create cafeplanalto-prometheus-dados

iniciar_container -d \
  --name cafeplanalto-prometheus \
  --restart unless-stopped \
  --network container:clab-cafeplanalto-teste-gerencia \
  -v "$(pwd)/monitoramento/prometheus:/etc/prometheus:ro" \
  -v cafeplanalto-prometheus-dados:/prometheus \
  prom/prometheus:v3.5.0 \
  --config.file=/etc/prometheus/prometheus.yml \
  --storage.tsdb.path=/prometheus \
  --storage.tsdb.retention.time=7d \
  --web.enable-lifecycle

echo "Prometheus instalado!"
