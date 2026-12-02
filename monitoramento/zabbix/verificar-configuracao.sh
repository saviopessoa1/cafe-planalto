#!/usr/bin/env bash
set -euo pipefail

BANCO="clab-cafeplanalto-zabbix-db"

echo "Verificando configuracao do Zabbix..."

for tentativa in $(seq 1 90); do
    RESULTADO=$(sudo docker exec "$BANCO" \
        psql -U zabbix -d zabbix -Atc \
        "SELECT COUNT(*) FROM dashboard
         WHERE name = 'Cafe Planalto - Central de Monitoramento';" \
        2>/dev/null) || RESULTADO=""

    if [ "$RESULTADO" = "1" ]; then
        echo "Configuracao existente preservada."
        exit 0
    fi

    if [ "$RESULTADO" = "0" ]; then
        echo "Configuracao inicial necessaria."

        ZABBIX_SENHA="${ZABBIX_SENHA:-zabbix}" \
            bash monitoramento/zabbix/configurar-tudo.sh

        exit 0
    fi

    sleep 3
done

echo "Nao foi possivel verificar o banco do Zabbix."
exit 1
