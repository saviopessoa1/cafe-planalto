#!/usr/bin/env bash
set -euo pipefail
for par in zabbix-server:10 zabbix-web:11 zabbix-db:12; do
  nome="clab-cafeplanalto-${par%:*}"
  pid=$(sudo docker inspect -f '{{.State.Pid}}' "$nome")
  test "$pid" -gt 0
  sudo nsenter -t "$pid" -n ip link set eth1 up
  sudo nsenter -t "$pid" -n ip addr replace "172.20.99.${par#*:}/24" dev eth1
  sudo nsenter -t "$pid" -n ip route replace 172.20.0.0/16 via 172.20.99.1
  sudo nsenter -t "$pid" -n ip route replace 10.0.0.0/30 via 172.20.99.1
  sudo nsenter -t "$pid" -n ip -4 addr show dev eth1
 done
