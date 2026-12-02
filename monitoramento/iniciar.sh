#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "======================================"
echo " CAFE PLANALTO - MONITORAMENTO"
echo "======================================"

bash monitoramento/zabbix/rede.sh
bash monitoramento/zabbix/iniciar-agentes.sh
bash monitoramento/zabbix/verificar-configuracao.sh

bash monitoramento/alertmanager/instalar.sh
bash monitoramento/prometheus/instalar.sh
bash monitoramento/exporters/instalar.sh
bash monitoramento/loki/instalar.sh
bash monitoramento/grafana/instalar.sh

echo ""
echo "Monitoramento iniciado!"
echo "Loja:   http://localhost:8080"
echo "Zabbix: http://localhost:8081"
echo "Grafana: http://localhost:3000"
