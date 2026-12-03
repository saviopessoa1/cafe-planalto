# Café Planalto — Monitoramento e Observabilidade

Laboratório acadêmico de Projeto e Administração de Redes, BSI, IFBA — Vitória da Conquista. Loja fictícia com matriz e filial conectadas por WAN. Variante Skull Tático \& Running disponível com a mesma infraestrutura.

## Pré-requisitos

Ubuntu 24.04 (Linux ou WSL2), Docker Engine em execução, Containerlab, GNU Make, Python 3, curl, sudo e acesso à internet para obter imagens e dependências. Ambiente ensaiado em WSL2 com limite de 5 GiB de RAM e 4 GiB de swap; recomenda-se seguir o dimensionamento do enunciado (8 GB disponíveis para a VM). Portas locais 8080, 8081 e 3000 livres. Não exponha este laboratório à internet.

## Instalação

Clone o repositório, entre na pasta e execute:

```bash
make up LOJA=skull
make test
```

A configuração inicial do Zabbix é executada por `make up` quando o banco ainda não contém o dashboard do projeto. A senha inicial é `zabbix`; altere-a após configurar. Se houver timeout durante a primeira configuração, aguarde a inicialização do banco e execute `make monitoramento`, seguido de `make test`. Os scripts usam timeout HTTP de 120 s após a correção observada no ensaio limpo. Não execute `make configurar-zabbix` indiscriminadamente sobre uma configuração existente.

Para a demonstração da loja alternativa, use `make up LOJA=skull` em vez do comando de instalação acima. Ambas usam o domínio `loja.cafeplanalto.lab`.

No WSL2, para acessar o domínio pelo Windows, execute `make conectar-windows` e, em PowerShell elevado, execute:

```powershell
$arquivo = (wsl.exe -- bash -lc "wslpath -w \~/cafe-planalto/scripts/conectar-windows.ps1").Trim()
powershell.exe -ExecutionPolicy Bypass -File "$arquivo"
```

Adapte o caminho caso o repositório esteja em outro diretório. O acesso por localhost não comprova a travessia da WAN.

|Interface|URL|
|-|-|
|Loja|http://localhost:8080|
|Zabbix|http://localhost:8081|
|Grafana|http://localhost:3000|

Zabbix: usuário inicial "Admin". Grafana: usuário inicial "admin", senha inicial "admin", salvo alteração prévia. Os acessos publicados no host são conveniência administrativa; a prova da WAN é feita a partir da filial.

## Arquitetura

```mermaid
flowchart LR
  F\[LAN Filial: carga e sonda] --- RF\[r-filial]
  RF ---|10.0.0.0/30| RM\[r-matriz]
  RM --- S\[LAN Serviços: DNS, Nginx, API, PostgreSQL]
  RM --- G\[LAN Gerência: Zabbix e coleta Prometheus]
  G --- M\[Grafana, Alertmanager, Loki e Alloy]
```

|Segmento|Rede|Endereços principais|
|-|-|-|
|WAN|10.0.0.0/30|matriz .1, filial .2|
|Serviços|172.20.10.0/24|gateway .1, DNS .10, web .20, API .21, DB .22|
|Gerência|172.20.99.0/24|gateway .1, Zabbix .10/.11/.12, teste-gerencia .50|
|Filial|172.20.20.0/24|gateway .1, carga .20, sonda .30|
|Fora de banda|172.30.0.0/24|administração Docker/Containerlab|

Prometheus, Alertmanager e exporters centrais compartilham o namespace de rede do nó teste-gerencia na implementação atual. Grafana e Loki usam a rede Docker para integração interna; node\_exporter coleta o host WSL2. Essa disposição difere dos endereços individuais sugeridos pelo enunciado. As sondagens de rede devem utilizar endereços de dados.

|Origem|Destino|Próximo salto|
|-|-|-|
|r-matriz|172.20.20.0/24|10.0.0.2|
|r-filial|172.20.10.0/24|10.0.0.1|
|r-filial|172.20.99.0/24|10.0.0.1|
|Hosts|172.20.0.0/16 e 10.0.0.0/30|gateway da LAN|

## Aplicação e monitoramento

Nginx, API Express e PostgreSQL. Endpoints: GET /produtos, POST /pedidos, GET /health, GET /metrics e POST /admin/caos. Dados e pedidos são simulados. Zabbix coleta por Agent2, SNMP e ICMP, com cenário web de catálogo e pedido, mapa, dependências e dashboard. Prometheus coleta API, node\_exporter, cAdvisor, PostgreSQL, Nginx e Blackbox. Grafana provisiona USE, RED, Negócio e SLO. Alloy coleta logs Docker para Loki.

No Grafana, Explore → Loki → Code:

```logql
{container="clab-cafeplanalto-api"} | json | status = 500
```

SLOs: disponibilidade 99,5% e p95 inferior a 300 ms. O orçamento de erro de disponibilidade é 0,5% da janela observada; o painel usa sondagens e histórico disponível, não um mês completo de produção.

## Alertas opcionais via Telegram

Sem credenciais, Alertmanager usa `monitoramento/alertmanager/alertmanager.example.yml` (receptor local). Para habilitar Telegram, crie localmente `monitoramento/segredos/telegram.token` com o token do bot e `monitoramento/alertmanager/alertmanager.yml` com receptor telegram\_configs, bot\_token\_file `/segredos/telegram.token`, chat\_id do destinatário e send\_resolved true. Proteja a pasta e não versione os arquivos privados. A configuração do canal Zabbix é independente: configure o tipo de mídia Telegram, mídia do usuário e ação de problema/recuperação na interface. Não publique tokens ou exportações contendo credenciais.

## Ensaios

Execute uma falha por vez e registre problema, diagnóstico e recuperação nas ferramentas. Entre cenários execute `make restaurar` e confirme o retorno ao normal.

|Falha|Comando|Sinal esperado|
|-|-|-|
|WAN|make falha-wan|ICMP filial falha e alerta WAN|
|Rota|make falha-rota|Interface permanece up; filial inacessível|
|Rede|make falha-rede|Latência 300 ms e perda 5% na eth1 da filial|
|Banco|make falha-banco|pg\_up=0, health falha; pausa preserva veth|
|Latência|make falha-latencia|p95 acima de 300 ms (atraso 800 ms)|
|HTTP|make falha-http|erros 500 com probabilidade de 20%|
|DNS|make falha-dns|falha de resolução; pausa preserva veth|

F2 utiliza rota `unreachable` para impedir o desvio pela rota padrão observado durante o ensaio. Isso mantém o enlace ativo, mas não é literalmente a remoção simples solicitada pelo professor. Para o teste estrito, isole o encaminhamento pela rede OOB. F4 e F7 usam pausa em vez de stop para preservar as interfaces virtuais. Em F7, caches DNS e conexões persistentes do navegador podem mascarar temporariamente a falha.

Os intervalos ICMP da filial e do item TCP do PostgreSQL são 5 s. O item TCP é uma indicação de conectividade, não uma prova de resposta SQL. A API é coletada a cada 5 s; o RED usa janela de 30 s e refresh de 5 s. As janelas de SLO permanecem 1 h e 24 h.

## Operação e persistência

`make status`, `make test`, `make restaurar`, `make down`. Para mudar de identidade: `make down` e `make up LOJA=skull`. As duas identidades não executam simultaneamente. O banco Zabbix usa `dados/zabbix-db` e o monitoramento usa volumes Docker nomeados. O banco da loja é descartável; faça pg\_dump antes de recriar se quiser preservar pedidos. Não execute prune de volumes. Não publique dados persistentes, dumps, tokens ou configurações privadas.

## Resultados registrados em 02/12/2026

* 22 contêineres ativos; amostragem anterior com 15/15 alvos Prometheus UP e 13 regras com saúde ok.
* Ambiente original recuperado: traceroute da filial passando por 172.20.20.1 e 10.0.0.1; DNS 172.20.10.20; ICMP 0% de perda e RTT médio 0,459 ms; sonda HTTP 200 em 10,07 ms; pg\_up=1, nginx\_up=1 e Grafana database ok.
* Instalação com banco novo e volumes separados: 22 contêineres ativos, `make test` aprovado e falha DNS ensaiada. A primeira execução precisou de retomada após timeout da API Zabbix; timeout corrigido nos scripts. A execução integral em um único comando após a correção não está inequivocamente demonstrada pelos registros disponíveis.
* Sete falhas ensaiadas, com 15 capturas principais de falha/recuperação no relatório. F5: P95 855,58 ms durante falha e 9,58 ms após recuperação. F6: 15,58% de erros observados e 0% após recuperação.
* Consumo pontual no WSL: 1,8 GiB de 4,8 GiB, 3 GiB disponíveis e 8,9 MiB de swap; não é teste de capacidade máxima.

## Estrutura e configuração versionada

* `cafeplanalto.clab.yml`, `Makefile`, Dockerfiles e código da loja em `api/`, `web/`, `banco/`, `dns/`, `rede/`, `carga/` e `sonda/`.
* `monitoramento/zabbix/`: scripts de configuração inicial, agentes, dependências, mapas e dashboard; exportação dos oito hosts em `exportacoes/hosts-cafeplanalto.yaml`.
* `monitoramento/prometheus/`: configuração e regras; `monitoramento/alertmanager/`: exemplo de configuração sem segredo.
* `monitoramento/grafana/`: provisionamento, geradores e JSON dos dashboards; `monitoramento/loki/` e `monitoramento/alloy/`: logs.
* `scripts/falhas.sh`: injeção e recuperação; scripts de integração opcional com Windows.

Antes da publicação, confirme a presença dos JSON dos dashboards e dos templates Zabbix exigidos pelo enunciado. A exportação dos hosts não substitui necessariamente a exportação dos templates vinculados. Revise `git status` e os arquivos staged; nunca publique credenciais reais. Os valores locais de laboratório não são apropriados para produção.

## Limitações e melhorias

A instalação limpa não inclui notificações Telegram sem configuração privada. A coleta de rede usa IPs de dados, mas o desvio OOB encontrado no F2 exige isolamento adicional para garantir que a remoção simples da rota produza a falha. O indicador RED baseado em `up` mede disponibilidade da coleta, não sucesso de operações. Links RED–Loki provisionados precisam de confirmação de clique ponta a ponta. Traces não implementados. Não há garantia de cobertura integral de todos os subitens do barema apenas pelos testes básicos.

## Referência

Enunciado da disciplina: Trabalho Prático: Monitoramento e Observabilidade com Zabbix e Prometheus + Grafana, 12/11/2026, IFBA – Vitória da Conquista.

