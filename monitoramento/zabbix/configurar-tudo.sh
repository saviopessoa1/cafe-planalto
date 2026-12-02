#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

if [ -z "${ZABBIX_SENHA:-}" ]; then
    read -rsp "Senha do Zabbix [padrao: zabbix]: " ZABBIX_SENHA
    echo
    ZABBIX_SENHA="${ZABBIX_SENHA:-zabbix}"
fi

export ZABBIX_SENHA

echo "Aguardando disponibilidade do Zabbix..."

pronto=0

for tentativa in $(seq 1 90); do
    if curl -fsS --max-time 5 \
        http://localhost:8081/api_jsonrpc.php \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","method":"apiinfo.version","params":[],"id":1}' \
        | grep -q '"result"'; then
        pronto=1
        break
    fi

    sleep 2
done

if [ "$pronto" != 1 ]; then
    echo "A API do Zabbix nao ficou disponivel."
    exit 1
fi

echo "Configurando Zabbix..."

for script in \
    configurar-rede.py \
    configurar-agentes.py \
    configurar-servicos.py \
    configurar-web.py \
    configurar-alertas.py \
    corrigir-dependencias.py \
    configurar-mapa.py \
    atualizar-mapa.py \
    configurar-dashboard.py
do
    echo ""
    echo "Executando: $script"

    python3 "monitoramento/zabbix/$script"
done

unset ZABBIX_SENHA

echo "Configuracao do Zabbix concluida!"
