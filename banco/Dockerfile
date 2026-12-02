FROM postgres:16-alpine
RUN apk add --no-cache iproute2 zabbix-agent2 zabbix-agent2-plugin-postgresql
ARG LOJA=cafe
COPY ${LOJA}.sql /docker-entrypoint-initdb.d/01-loja.sql
