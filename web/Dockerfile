FROM nginx:alpine
RUN apk add --no-cache iproute2 zabbix-agent2
ARG LOJA=cafe
COPY ${LOJA}.html /usr/share/nginx/html/index.html
COPY default.conf /etc/nginx/conf.d/default.conf
COPY imagens/ /usr/share/nginx/html/imagens/
