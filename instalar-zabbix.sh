#!/usr/bin/env bash
set -euo pipefail
cd "$HOME/cafe-planalto"
test -f cafeplanalto.clab.yml && test -f Makefile
mkdir -p monitoramento/zabbix
python3 - <<'PY'
from pathlib import Path
p=Path('cafeplanalto.clab.yml'); s=p.read_text()
if '    zabbix-db:' not in s:
    p.with_suffix('.yml.antes-zabbix').write_text(s)
    nodes='''    zabbix-db:
      kind: linux
      image: postgres:16-alpine
      env:
        POSTGRES_DB: zabbix
        POSTGRES_USER: zabbix
        POSTGRES_PASSWORD: zabbix_lab_local
    zabbix-server:
      kind: linux
      image: zabbix/zabbix-server-pgsql:alpine-8.0-latest
      env:
        DB_SERVER_HOST: 172.20.99.12
        POSTGRES_DB: zabbix
        POSTGRES_USER: zabbix
        POSTGRES_PASSWORD: zabbix_lab_local
        ZBX_CACHESIZE: 32M
        ZBX_HISTORYCACHESIZE: 16M
        ZBX_TRENDCACHESIZE: 8M
    zabbix-web:
      kind: linux
      image: zabbix/zabbix-web-nginx-pgsql:alpine-8.0-latest
      env:
        DB_SERVER_HOST: 172.20.99.12
        POSTGRES_DB: zabbix
        POSTGRES_USER: zabbix
        POSTGRES_PASSWORD: zabbix_lab_local
        ZBX_SERVER_HOST: 172.20.99.10
        PHP_TZ: America/Bahia
      ports:
      - 127.0.0.1:8081:8080
'''
    s=s.replace('  links:\n',nodes+'  links:\n',1)
    for n,i in [('zabbix-db',11),('zabbix-server',12),('zabbix-web',13)]:
        s+=f'\n  - endpoints:\n    - {n}:eth1\n    - sw-gerencia:cp-g{i}\n'
    p.write_text(s)
p=Path('Makefile'); s=p.read_text()
if 'zabbix-up:' not in s:
    s=s.replace('\tsudo containerlab deploy -t $(TOPO)\n','\tsudo containerlab deploy -t $(TOPO)\n\tbash monitoramento/zabbix/rede.sh\n',1)
    s+='\n.PHONY: zabbix-up\nzabbix-up: bridges\n\tsudo containerlab deploy -t $(TOPO)\n\tbash monitoramento/zabbix/rede.sh\n'
    p.write_text(s)
p=Path('dns/Corefile'); s=p.read_text(); marker='        172.20.99.50 teste-gerencia.cafeplanalto.lab'
if 'zabbix-server.cafeplanalto.lab' not in s:
    s=s.replace(marker,'        172.20.99.10 zabbix-server.cafeplanalto.lab\n        172.20.99.11 zabbix-web.cafeplanalto.lab\n        172.20.99.12 zabbix-db.cafeplanalto.lab\n'+marker); p.write_text(s)
PY
cat > monitoramento/zabbix/rede.sh <<'NET'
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
NET
make zabbix-up
