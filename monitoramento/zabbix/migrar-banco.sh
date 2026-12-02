#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

mkdir -p dados/zabbix-db
mkdir -p "$HOME/backups-cafeplanalto"

BACKUP="$HOME/backups-cafeplanalto/zabbix-migracao.dump"

if sudo test -f dados/zabbix-db/PG_VERSION; then
    echo "Banco persistente ja existe. Migracao cancelada por seguranca."
    exit 1
fi

echo "Gerando backup atualizado..."

umask 077

sudo docker exec clab-cafeplanalto-zabbix-db \
    pg_dump -U zabbix -d zabbix -Fc > "$BACKUP"

test -s "$BACKUP"

echo "Criando banco temporario..."

sudo docker run -d \
    --name cafeplanalto-zabbix-migracao \
    --network none \
    -e POSTGRES_DB=zabbix \
    -e POSTGRES_USER=zabbix \
    -e POSTGRES_PASSWORD=zabbix_lab_local \
    -v "$(pwd)/dados/zabbix-db:/var/lib/postgresql/data" \
    postgres:16-alpine

echo "Verificando inicializacao do PostgreSQL..."

pronto=0

for tentativa in $(seq 1 60); do
    if sudo docker exec cafeplanalto-zabbix-migracao \
        pg_isready -h 127.0.0.1 -U zabbix -d zabbix >/dev/null 2>&1; then
        pronto=1
        break
    fi
    sleep 2
done

test "$pronto" = 1

echo "Restaurando banco de dados..."

sudo docker exec -i cafeplanalto-zabbix-migracao \
    pg_restore \
    --exit-on-error \
    -U zabbix \
    -d zabbix < "$BACKUP"

echo "Validando dados restaurados..."

sudo docker exec cafeplanalto-zabbix-migracao \
    psql -U zabbix -d zabbix -c "
        SELECT count(*) AS hosts FROM hosts;
        SELECT count(*) AS triggers FROM triggers;
        SELECT count(*) AS dashboards FROM dashboard;
        SELECT count(*) AS mapas FROM sysmaps;
    "

sudo docker stop cafeplanalto-zabbix-migracao
sudo docker rm cafeplanalto-zabbix-migracao

echo "Migracao concluida com sucesso!"
echo "O banco original continua funcionando."
