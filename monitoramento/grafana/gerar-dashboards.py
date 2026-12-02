import json
from pathlib import Path

pasta = Path("monitoramento/grafana/dashboards")
pasta.mkdir(parents=True, exist_ok=True)

fonte = {"type": "prometheus", "uid": "prometheus"}

def painel(titulo, consulta, unidade, x, y, largura=12,
           altura=8, tipo="timeseries", legenda="",
           descricao=""):

    return {
        "type": tipo,
        "title": titulo,
        "description": descricao,
        "datasource": fonte,
        "gridPos": {
            "x": x, "y": y,
            "w": largura, "h": altura
        },
        "targets": [{
            "refId": "A",
            "datasource": fonte,
            "expr": consulta,
            "legendFormat": legenda,
            "instant": tipo == "stat",
            "range": tipo != "stat"
        }],
        "fieldConfig": {
            "defaults": {
                "unit": unidade,
                "decimals": 2,
                "color": {"mode": "palette-classic"}
            },
            "overrides": []
        },
        "options": {
            "legend": {"displayMode": "list",
                       "placement": "bottom"},
            "reduceOptions": {"calcs": ["lastNotNull"]},
            "graphMode": "area",
            "colorMode": "value"
        }
    }

def salvar(uid, titulo, paineis, tags):
    for i, p in enumerate(paineis, 1):
        p["id"] = i

    dashboard = {
        "uid": uid,
        "title": titulo,
        "tags": ["Cafe Planalto"] + tags,
        "schemaVersion": 41,
        "version": 1,
        "editable": True,
        "refresh": "5s",
        "timezone": "browser",
        "time": {"from": "now-1h", "to": "now"},
        "panels": paineis
    }

    arquivo = pasta / (uid + ".json")

    arquivo.write_text(
        json.dumps(dashboard, indent=2, ensure_ascii=False)
    )

    print("Dashboard criado:", titulo)


# DASHBOARD USE
# Utilizacao, Saturacao e Erros

salvar("cafe-use", "01 - USE | Infraestrutura", [

    painel("Utilização de CPU",
        'clamp_max(clamp_min(100 * (1 - sum(rate(node_cpu_seconds_total{mode="idle"}[5m])) / sum(rate(node_cpu_seconds_total{mode!~"guest|guest_nice"}[5m]))), 0), 100)',
        "percent", 0, 0, 6, 5, "stat"),

    painel("Utilização de memória",
        '100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)',
        "percent", 6, 0, 6, 5, "stat"),

    painel("Memória disponível",
        'node_memory_MemAvailable_bytes',
        "bytes", 12, 0, 6, 5, "stat"),

    painel("Alvos disponíveis",
        '100 * avg(up)',
        "percent", 18, 0, 6, 5, "stat"),

    painel("CPU por contêiner",
        '100 * sum by (name) (rate(container_cpu_usage_seconds_total{name!=""}[2m]))',
        "percent", 0, 5, legenda="{{name}}"),

    painel("Memória por contêiner",
        'container_memory_working_set_bytes{name!=""}',
        "bytes", 12, 5, legenda="{{name}}"),

    painel("Utilização de disco",
        '100 * (1 - node_filesystem_avail_bytes{fstype="ext4",mountpoint="/"} / node_filesystem_size_bytes{fstype="ext4",mountpoint="/"})',
        "percent", 0, 13, legenda="{{mountpoint}}"),

    painel("Saturação - carga por CPU",
        'node_load1 / count without(cpu,mode) (node_cpu_seconds_total{mode="idle"})',
        "none", 12, 13),

    painel("Operações de disco",
        'rate(node_disk_reads_completed_total[2m]) + rate(node_disk_writes_completed_total[2m])',
        "iops", 0, 21, legenda="{{device}}"),

    painel("Erros nas interfaces de rede",
        'rate(node_network_receive_errs_total[2m]) + rate(node_network_transmit_errs_total[2m])',
        "ops", 12, 21, legenda="{{device}}"),

], ["USE", "Infraestrutura"])


# DASHBOARD RED
# Rate, Errors e Duration

rotas = '{rota=~"/produtos|/pedidos"}'

total = 'sum(rate(http_requests_total' + rotas + '[30s]))'

erros = (
    'sum(rate(http_requests_total'
    '{status=~"5..",rota=~"/produtos|/pedidos"}[30s]))'
    ' or vector(0)'
)

taxa_erros = (
    '100 * (' + erros + ') / clamp_min('
    + total + ', 0.000001)'
)

def latencia(percentil):
    return (
        '1000 * histogram_quantile('
        + str(percentil)
        + ', sum by (le) (rate('
        'http_request_duration_seconds_bucket'
        + rotas + '[30s])))'
    )

salvar("cafe-red", "02 - RED | Aplicação", [

    painel("Requisições por segundo",
        total, "reqps", 0, 0, 6, 5, "stat"),

    painel("Taxa de erros HTTP",
        taxa_erros, "percent", 6, 0, 6, 5, "stat"),

    painel("Latência P95",
        latencia(0.95), "ms", 12, 0, 6, 5, "stat"),

    painel("Disponibilidade da API",
        '100 * up{job="api"}',
        "percent", 18, 0, 6, 5, "stat"),

    painel("Requisições por rota",
        'sum by (rota) (rate(http_requests_total' + rotas + '[30s]))',
        "reqps", 0, 5, legenda="{{rota}}"),

    painel("Requisições por código HTTP",
        'sum by (status) (rate(http_requests_total' + rotas + '[30s]))',
        "reqps", 12, 5, legenda="HTTP {{status}}"),

    painel("Latência P50",
        latencia(0.50), "ms", 0, 13, 8),

    painel("Latência P95",
        latencia(0.95), "ms", 8, 13, 8),

    painel("Latência P99",
        latencia(0.99), "ms", 16, 13, 8),

    painel("Erros HTTP por segundo",
        erros, "reqps", 0, 21),

    painel("Tempo de resposta externo",
        '1000 * probe_duration_seconds{job="blackbox_http"}',
        "ms", 12, 21, legenda="{{instance}}"),

], ["RED", "Aplicacao"])


# DASHBOARD DE NEGOCIO

salvar("cafe-negocio", "03 - Café Planalto | Negócio", [

    painel("Pedidos registrados",
        'sum(pedidos_criados_total)',
        "short", 0, 0, 6, 5, "stat"),

    painel("Faturamento registrado",
        'sum(pedidos_valor_reais_total)',
        "currencyBRL", 6, 0, 6, 5, "stat"),

    painel("Ticket médio",
        'sum(pedidos_valor_reais_total) / clamp_min(sum(pedidos_criados_total), 1)',
        "currencyBRL", 12, 0, 6, 5, "stat"),

    painel("Disponibilidade HTTP na última hora",
        '100 * avg(avg_over_time(probe_success{job="blackbox_http"}[1h]))',
        "percent", 18, 0, 6, 5, "stat"),

    painel("Evolução dos pedidos",
        'sum(pedidos_criados_total)',
        "short", 0, 5),

    painel("Evolução do faturamento",
        'sum(pedidos_valor_reais_total)',
        "currencyBRL", 12, 5),

    painel("Pedidos por minuto",
        '60 * sum(rate(pedidos_criados_total[2m]))',
        "short", 0, 13),

    painel("Disponibilidade dos serviços HTTP",
        '100 * probe_success{job="blackbox_http"}',
        "percent", 12, 13, legenda="{{instance}}"),

    painel("Conexões utilizadas no banco",
        'db_pool_conexoes_em_uso',
        "short", 0, 21),

    painel("Disponibilidade do PostgreSQL",
        '100 * pg_up',
        "percent", 12, 21),

], ["Negocio", "Cafe Planalto"])

print("\nTodos os dashboards foram gerados!")
