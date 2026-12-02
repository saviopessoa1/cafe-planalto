FROM alpine:3.22
RUN apk add --no-cache iproute2 iputils bind-tools curl traceroute net-snmp net-snmp-tools
COPY snmpd.conf /etc/snmp/snmpd.conf
CMD ["sleep","infinity"]
