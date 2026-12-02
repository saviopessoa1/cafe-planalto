FROM coredns/coredns:1.12.0 AS bin
FROM alpine:3.22
RUN apk add --no-cache iproute2 bind-tools zabbix-agent2
COPY --from=bin /coredns /coredns
COPY Corefile /Corefile
CMD ["/coredns","-conf","/Corefile"]
