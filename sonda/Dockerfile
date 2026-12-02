FROM prom/blackbox-exporter:v0.26.0 AS bin
FROM alpine:3.22
RUN apk add --no-cache iproute2 iputils bind-tools curl
COPY --from=bin /bin/blackbox_exporter /bin/blackbox_exporter
COPY blackbox.yml /blackbox.yml
CMD ["/bin/blackbox_exporter","--config.file=/blackbox.yml"]
