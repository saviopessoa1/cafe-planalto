#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."
source monitoramento/funcoes.sh

IP_PROMETHEUS=$(sudo docker inspect \
    -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' \
    clab-cafeplanalto-teste-gerencia)

test -n "$IP_PROMETHEUS"

cat > monitoramento/grafana/provisioning/datasources/prometheus.yml <<YAML
apiVersion: 1

datasources:
  - name: Prometheus
    uid: prometheus
    type: prometheus
    access: proxy
    url: http://$IP_PROMETHEUS:9090
    isDefault: true
    editable: true
YAML

python3 monitoramento/grafana/gerar-dashboards.py
python3 monitoramento/grafana/integrar-logs.py
python3 monitoramento/grafana/gerar-slos.py

sudo docker volume create cafeplanalto-grafana-dados

iniciar_container -d \
  --name cafeplanalto-grafana \
  --restart unless-stopped \
  -p 127.0.0.1:3000:3000 \
  --network clab-mgmt \
  -e GF_SECURITY_ADMIN_USER=admin \
  -e GF_SECURITY_ADMIN_PASSWORD=admin \
  -e GF_USERS_ALLOW_SIGN_UP=false \
  -v cafeplanalto-grafana-dados:/var/lib/grafana \
  -v "$(pwd)/monitoramento/grafana/provisioning:/etc/grafana/provisioning:ro" \
  -v "$(pwd)/monitoramento/grafana/dashboards:/var/lib/grafana/dashboards:ro" \
  grafana/grafana:12.1.0

echo "Grafana iniciado!"
