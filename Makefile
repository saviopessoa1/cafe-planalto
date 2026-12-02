LOJA ?= cafe
TOPO := cafeplanalto.clab.yml

.PHONY: up build bridges down test status
.PHONY: monitoramento zabbix-up restaurar ajuda

up:
	@case "$(LOJA)" in cafe|skull) ;; *) echo "Loja invalida"; exit 1 ;; esac
	@if sudo docker inspect clab-cafeplanalto-r-matriz >/dev/null 2>&1; then \
		echo "Laboratorio existente. Utilize make monitoramento."; \
		exit 1; \
	fi
	$(MAKE) build LOJA=$(LOJA)
	$(MAKE) bridges
	mkdir -p dados/zabbix-db
	sudo containerlab deploy -t $(TOPO)
	bash monitoramento/iniciar.sh

build:
	@test "$(LOJA)" = cafe || test "$(LOJA)" = skull
	sudo docker build -t cafeplanalto/rede:local rede
	sudo docker build -t cafeplanalto/dns:local dns
	sudo docker build -t cafeplanalto/api:local api
	sudo docker build --build-arg LOJA=$(LOJA) -t cafeplanalto/web:local web
	sudo docker build --build-arg LOJA=$(LOJA) -t cafeplanalto/banco:local banco
	sudo docker build -t cafeplanalto/carga:local carga
	sudo docker build -t cafeplanalto/sonda:local sonda

bridges:
	@for br in sw-servicos sw-gerencia sw-filial; do \
		sudo ip link show $$br >/dev/null 2>&1 || sudo ip link add name $$br type bridge || exit 1; \
		sudo ip link set $$br up || exit 1; \
	done

monitoramento:
	bash monitoramento/iniciar.sh

zabbix-up:
	bash monitoramento/zabbix/rede.sh
	bash monitoramento/zabbix/iniciar-agentes.sh

status:
	sudo containerlab inspect -t $(TOPO)
	sudo docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Image}}"
	free -h

test:
	@echo "========== DNS =========="
	sudo docker exec clab-cafeplanalto-cliente-carga dig +short @172.20.10.10 loja.cafeplanalto.lab
	@echo "========== ROTEAMENTO =========="
	sudo docker exec clab-cafeplanalto-cliente-carga traceroute -n -w 1 172.20.10.20
	@echo "========== API =========="
	sudo docker exec clab-cafeplanalto-cliente-carga curl -fsS --max-time 10 http://loja.cafeplanalto.lab/health
	sudo docker exec clab-cafeplanalto-cliente-carga curl -fsS --max-time 10 http://loja.cafeplanalto.lab/produtos
	@echo "========== ICMP =========="
	sudo docker exec clab-cafeplanalto-teste-gerencia ping -c 3 172.20.20.30
	@echo "========== SNMP =========="
	sudo docker exec clab-cafeplanalto-teste-gerencia snmpwalk -v2c -c cafeplanalto 172.20.20.1 1.3.6.1.2.1.2.2.1.2
	@echo "========== BLACKBOX FILIAL =========="
	sudo docker exec clab-cafeplanalto-teste-gerencia curl -fsS --max-time 10 'http://172.20.20.30:9115/probe?module=http_2xx&target=http://loja.cafeplanalto.lab/health'
	@echo "========== PROMETHEUS =========="
	sudo docker exec cafeplanalto-prometheus wget -qO- http://localhost:9090/-/ready
	@echo "========== POSTGRESQL EXPORTER =========="
	sudo docker exec cafeplanalto-prometheus sh -c 'wget -qO- http://localhost:9187/metrics | grep "^pg_up 1$$"'
	@echo "========== NGINX EXPORTER =========="
	sudo docker exec cafeplanalto-prometheus sh -c 'wget -qO- http://localhost:9113/metrics | grep "^nginx_up 1$$"'
	@echo "========== GRAFANA =========="
	curl -fsS http://localhost:3000/api/health
	@echo ""
	@echo "Testes basicos concluidos!"

restaurar:
	bash scripts/falhas.sh restaurar

down:
	bash monitoramento/parar.sh
	sudo containerlab destroy -t $(TOPO)
	@for br in sw-servicos sw-gerencia sw-filial; do \
		if sudo ip link show $$br >/dev/null 2>&1; then sudo ip link del $$br; fi; \
	done

ajuda:
	@echo "CAFE PLANALTO - LABORATORIO"
	@echo "make up              - Inicia a loja Cafe"
	@echo "make up LOJA=skull   - Inicia a loja Skull"
	@echo "make build           - Constroi as imagens"
	@echo "make monitoramento   - Inicia o monitoramento"
	@echo "make status          - Exibe os servicos"
	@echo "make test            - Executa testes basicos"
	@echo "make restaurar      - Restaura WAN e API"
	@echo "make down           - Encerra o laboratorio"

.PHONY: falhas falha-wan falha-rota falha-rede
.PHONY: falha-banco falha-latencia falha-http falha-dns

falhas:
	bash scripts/falhas.sh ajuda

falha-wan:
	bash scripts/falhas.sh wan

falha-rota:
	bash scripts/falhas.sh rota

falha-rede:
	bash scripts/falhas.sh rede

falha-banco:
	bash scripts/falhas.sh banco

falha-latencia:
	bash scripts/falhas.sh latencia

falha-http:
	bash scripts/falhas.sh http

falha-dns:
	bash scripts/falhas.sh dns

.PHONY: configurar-zabbix

configurar-zabbix:
	bash monitoramento/zabbix/configurar-tudo.sh

.PHONY: conectar-windows

conectar-windows:
	bash scripts/conectar-windows.sh
