FROM python:3.12-alpine
RUN apk add --no-cache iproute2 iputils bind-tools curl traceroute
COPY carga.py /carga.py
CMD ["python","-u","/carga.py"]
