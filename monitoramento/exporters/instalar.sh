#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/../.."
source monitoramento/funcoes.sh

REDE="container:clab-cafeplanalto-teste-gerencia"

echo "Instalando Node Exporter..."

iniciar_container -d \
  --name cafeplanalto-node-exporter \
  --restart unless-stopped \
  --network host \
  --pid host \
  -v /:/host:ro \
  prom/node-exporter:v1.9.1 \
  --path.rootfs=/host \
  --web.listen-address=172.30.0.1:9100

echo "Instalando cAdvisor..."

iniciar_container -d \
  --name cafeplanalto-cadvisor \
  -e CADVISOR_HEALTHCHECK_URL=http://127.0.0.1:8082/healthz \
  --restart unless-stopped \
  --network "$REDE" \
  --privileged \
  -v /:/rootfs:ro \
  -v /var/run:/var/run:ro \
  -v /sys:/sys:ro \
  -v /var/lib/docker:/var/lib/docker:ro \
  ghcr.io/google/cadvisor:0.55.1 \
  --port=8082 \
  --docker_only=true \
  --housekeeping_interval=15s

echo "Instalando PostgreSQL Exporter..."

iniciar_container -d \
  --name cafeplanalto-postgres-exporter \
  --restart unless-stopped \
  --network "$REDE" \
  -e DATA_SOURCE_NAME="postgresql://cafeplanalto:laboratorio_local@172.20.10.22:5432/cafeplanalto?sslmode=disable" \
  prometheuscommunity/postgres-exporter:v0.17.1

echo "Instalando Nginx Exporter..."

iniciar_container -d \
  --name cafeplanalto-nginx-exporter \
  --restart unless-stopped \
  --network "$REDE" \
  nginx/nginx-prometheus-exporter:1.4.2 \
  --nginx.scrape-uri=http://172.20.10.20/stub_status

echo "Instalando Blackbox Exporter..."

iniciar_container -d \
  --name cafeplanalto-blackbox-exporter \
  --restart unless-stopped \
  --network "$REDE" \
  --cap-add NET_RAW \
  -v "$(pwd)/monitoramento/exporters/blackbox.yml:/etc/blackbox_exporter/config.yml:ro" \
  prom/blackbox-exporter:v0.26.0 \
  --config.file=/etc/blackbox_exporter/config.yml

echo "Instalacao dos exporters concluida!"
