#!/usr/bin/env bash
set -euo pipefail

echo "CAFE PLANALTO - INTEGRACAO WINDOWS"

IP_WINDOWS=$(ip route show default dev eth0 | awk 'NR==1 {print $3}')
IP_WSL=$(ip -4 -o addr show eth0 | awk 'NR==1 {split($4,a,"/"); print a[1]}')

test -n "$IP_WINDOWS"
test -n "$IP_WSL"

sudo ip link show sw-filial >/dev/null

sudo docker inspect clab-cafeplanalto-r-filial >/dev/null

echo "Windows: $IP_WINDOWS"
echo "WSL: $IP_WSL"

sudo sysctl -w net.ipv4.ip_forward=1

sudo ip addr replace 172.20.20.254/24 dev sw-filial

sudo ip link set sw-filial up

sudo ip route replace 172.20.10.0/24 \
    via 172.20.20.1 dev sw-filial

# Rota de retorno na filial
sudo docker exec clab-cafeplanalto-r-filial \
    ip route replace "$IP_WINDOWS/32" \
    via 172.20.20.254 dev eth2

# Rota de retorno na matriz
sudo docker exec clab-cafeplanalto-r-matriz \
    ip route replace "$IP_WINDOWS/32" \
    via 10.0.0.2 dev eth1

# Permitir encaminhamento sem duplicar regras
permitir() {
    sudo iptables -C FORWARD "$@" 2>/dev/null ||
    sudo iptables -I FORWARD 1 "$@"
}

permitir \
    -i eth0 -o sw-filial \
    -s "$IP_WINDOWS/32" \
    -d 172.20.10.0/24 \
    -j ACCEPT

permitir \
    -i sw-filial -o eth0 \
    -s 172.20.10.0/24 \
    -d "$IP_WINDOWS/32" \
    -m conntrack --ctstate ESTABLISHED,RELATED \
    -j ACCEPT

echo ""
echo "Integracao Ubuntu concluida!"
echo "IP do WSL: $IP_WSL"
echo "Dominio: loja.cafeplanalto.lab"
