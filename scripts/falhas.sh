#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

MATRIZ="clab-cafeplanalto-r-matriz"
FILIAL="clab-cafeplanalto-r-filial"
BANCO="clab-cafeplanalto-db"
DNS="clab-cafeplanalto-dns"
API="http://localhost:8080/admin/caos"

configurar_api() {
    curl -fsS --max-time 15 -X POST "$API" \
        -H 'Content-Type: application/json' \
        -d "{\"latencia_ms\":$1,\"taxa_erro\":$2}"
    echo
}

case "${1:-ajuda}" in

    wan)
        echo "F1 - Derrubando enlace WAN..."
        sudo docker exec "$MATRIZ" ip link set eth1 down
        ;;

    rota)
        echo "F2 - Simulando falha de roteamento..."

        sudo docker exec "$MATRIZ" \
            ip route replace unreachable 172.20.20.0/24

        IP_WINDOWS=$(ip route show default dev eth0 | awk 'NR==1 {print $3}')

        if [ -n "$IP_WINDOWS" ] && \
           ip -4 addr show sw-filial | grep -q "172.20.20.254"; then

            sudo docker exec "$MATRIZ" \
                ip route replace unreachable "$IP_WINDOWS/32"
        fi
        ;;

    rede)
        echo "F3 - Simulando latencia de 300ms e perda de 5%..."

        sudo docker exec "$FILIAL" \
            tc qdisc replace dev eth1 root netem delay 300ms loss 5%
        ;;

    banco)
        echo "F4 - Simulando indisponibilidade do PostgreSQL..."
        sudo docker pause "$BANCO"
        ;;

    latencia)
        echo "F5 - Aplicando latencia de 800ms na API..."
        configurar_api 800 0
        ;;

    http)
        echo "F6 - Simulando 20% de erros HTTP 500..."
        configurar_api 0 0.20
        ;;

    dns)
        echo "F7 - Simulando indisponibilidade do DNS..."
        sudo docker pause "$DNS"
        echo "Limpe o cache DNS do Windows e do Edge se necessario."
        ;;

    restaurar)
        echo "Restaurando todos os servicos..."

        for container in "$BANCO" "$DNS"; do
            if [ "$(sudo docker inspect -f '{{.State.Paused}}' "$container")" = "true" ]; then
                sudo docker unpause "$container"
            fi
        done

        sudo docker exec "$MATRIZ" ip link set eth1 up
        sudo docker exec "$FILIAL" ip link set eth1 up

        sudo docker exec "$MATRIZ" \
            ip route replace 172.20.20.0/24 via 10.0.0.2 dev eth1

        sudo docker exec "$FILIAL" \
            ip route replace 172.20.10.0/24 via 10.0.0.1 dev eth1

        sudo docker exec "$FILIAL" \
            ip route replace 172.20.99.0/24 via 10.0.0.1 dev eth1

        sudo docker exec "$MATRIZ" \
            tc qdisc del dev eth1 root 2>/dev/null || true

        sudo docker exec "$FILIAL" \
            tc qdisc del dev eth1 root 2>/dev/null || true

        if ip -4 addr show sw-filial | grep -q "172.20.20.254"; then
            bash scripts/conectar-windows.sh
        fi

        configurar_api 0 0

        echo "Restauracao concluida!"
        ;;

    ajuda)
        echo "CAFE PLANALTO - CENARIOS DE FALHAS"
        echo ""
        echo "wan       - Queda do enlace WAN"
        echo "rota      - Falha de roteamento"
        echo "rede      - Latencia 300ms e perda de 5%"
        echo "banco     - PostgreSQL indisponivel"
        echo "latencia  - API com latencia de 800ms"
        echo "http      - API com 20% de erros HTTP 500"
        echo "dns       - DNS indisponivel"
        echo "restaurar - Recuperacao dos servicos"
        ;;

    *)
        echo "Cenario invalido."
        exit 1
        ;;

esac
