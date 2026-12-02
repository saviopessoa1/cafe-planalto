#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
CLIENTE=clab-cafeplanalto-cliente-carga
DOMINIO=loja.cafeplanalto.lab
consulta() { sudo docker exec "$CLIENTE" dig +time=2 +tries=1 @172.20.10.10 "$DOMINIO" A; }
acesso() { sudo docker exec "$CLIENTE" curl --noproxy '*' -fsS --connect-timeout 4 --max-time 10 -o /dev/null -w 'HTTP %{http_code}\n' "$1"; }
echo '=== ANTES: DNS e página pelo domínio ==='
consulta
acesso "http://$DOMINIO/"
trap 'make restaurar' EXIT
make falha-dns
echo '=== DURANTE: resolução DNS ==='
consulta || true
echo '=== DURANTE: acesso pelo domínio ==='
if acesso "http://$DOMINIO/"; then
  echo 'Domínio ainda acessível: investigar cache, hosts ou DNS alternativo.'
  exit 1
else
  echo 'Acesso pelo domínio falhou. Confira se o curl indicou falha de resolução.'
fi
echo '=== DURANTE: acesso direto por IP (controle) ==='
acesso 'http://172.20.10.20/'
echo '=== RECUPERAÇÃO ==='
make restaurar
trap - EXIT
consulta
acesso "http://$DOMINIO/"
