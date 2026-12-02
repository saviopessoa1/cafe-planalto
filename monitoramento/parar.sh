#!/usr/bin/env bash
set -euo pipefail

for nome in \
    grafana \
    alloy \
    loki \
    prometheus \
    alertmanager \
    blackbox-exporter \
    nginx-exporter \
    postgres-exporter \
    cadvisor \
    node-exporter
do
    container="cafeplanalto-$nome"

    if sudo docker container inspect "$container" >/dev/null 2>&1; then
        sudo docker rm -f "$container"
    fi
done

echo "Monitoramento encerrado. Volumes preservados."
