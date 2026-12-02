#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

for nome in dns web api db zabbix-server; do
    container="clab-cafeplanalto-$nome"

    echo "Configurando agente: $nome"

    if ! sudo docker exec -u 0 "$container" \
        sh -c 'command -v zabbix_agent2 >/dev/null'; then

        sudo docker exec -u 0 "$container" \
            apk add --no-cache zabbix-agent2
    fi

    sudo docker cp \
        "monitoramento/zabbix/agentes/$nome.conf" \
        "$container:/etc/zabbix/zabbix_agent2.conf"

    if [ "$nome" = "zabbix-server" ]; then
        sudo docker exec -u 0 "$container" sh -c \
            'printf "nameserver 172.20.10.10\nnameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:1 attempts:2\n" > /etc/resolv.conf'
    fi

    if ! sudo docker exec "$container" \
        sh -c 'pidof zabbix_agent2 >/dev/null'; then

        sudo docker exec -u 0 -d "$container" \
            zabbix_agent2 -f -c /etc/zabbix/zabbix_agent2.conf
    fi

    echo "Agente configurado: $nome"
done

echo "Inicializacao dos agentes concluida!"
