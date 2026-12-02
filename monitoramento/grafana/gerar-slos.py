import json
from pathlib import Path

pasta = Path("monitoramento/grafana/dashboards")

fonte = {"type": "prometheus", "uid": "prometheus"}

alvo = 'probe_success{job="blackbox_http",instance="http://172.20.10.20/produtos"}'

def disponibilidade(periodo):
    return f"100 * avg_over_time({alvo}[{periodo}])"

def orcamento(periodo):
    return f"100 * (1 - (1 - avg_over_time({alvo}[{periodo}])) / 0.005)"

def latencia(periodo):
    return (
        '1000 * histogram_quantile(0.95, '
        'sum by (le) (rate('
        'http_request_duration_seconds_bucket'
        '{rota=~"/produtos|/pedidos"}'
        f'[{periodo}])))'
    )

def painel(titulo, consulta, unidade, x, y,
           largura, altura, tipo, limites, descricao):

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
            "instant": tipo == "stat",
            "range": tipo != "stat",
            "legendFormat": titulo
        }],
        "fieldConfig": {
            "defaults": {
                "unit": unidade,
                "decimals": 2,
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"color": cor, "value": valor}
                        for cor, valor in limites
                    ]
                },
                "custom": {
                    "thresholdsStyle": {
                        "mode": "line"
                    }
                }
            },
            "overrides": []
        },
        "options": {
            "reduceOptions": {
                "calcs": ["lastNotNull"]
            },
            "colorMode": "value",
            "graphMode": "area",
            "legend": {
                "displayMode": "list",
                "placement": "bottom"
            }
        }
    }

disp = [
    ("red", None),
    ("orange", 99),
    ("green", 99.5)
]

lat = [
    ("green", None),
    ("orange", 200),
    ("red", 300)
]

budget = [
    ("red", None),
    ("orange", 0),
    ("green", 25)
]

paineis = [
    painel(
        "Disponibilidade - 1h",
        disponibilidade("1h"),
        "percent", 0, 0, 6, 5, "stat",
        disp, "Meta de disponibilidade: 99,5%"
    ),
    painel(
        "Disponibilidade - 24h",
        disponibilidade("24h"),
        "percent", 6, 0, 6, 5, "stat",
        disp, "Disponibilidade no periodo observado"
    ),
    painel(
        "Latencia P95 - 2min",
        latencia("2m"),
        "ms", 12, 0, 6, 5, "stat",
        lat, "Meta: P95 ate 300ms"
    ),
    painel(
        "Orcamento de erro restante - 1h",
        orcamento("1h"),
        "percent", 18, 0, 6, 5, "stat",
        budget, "Valores negativos indicam estouro do orcamento"
    ),
    painel(
        "Historico de disponibilidade",
        disponibilidade("1h"),
        "percent", 0, 5, 12, 9, "timeseries",
        disp, "Disponibilidade por janela movel"
    ),
    painel(
        "Historico da latencia P95",
        latencia("2m"),
        "ms", 12, 5, 12, 9, "timeseries",
        lat, "Acompanhamento do limite de 300ms"
    ),
    painel(
        "Orcamento de erro restante - 24h",
        orcamento("24h"),
        "percent", 0, 14, 12, 8, "timeseries",
        budget, "Percentual do orcamento ainda disponivel"
    ),
    painel(
        "Sucesso das sondagens HTTP",
        f"100 * {alvo}",
        "percent", 12, 14, 12, 8, "timeseries",
        disp, "Resultado individual da sondagem"
    )
]

for i, p in enumerate(paineis, 1):
    p["id"] = i

dashboard = {
    "uid": "cafe-slo",
    "title": "04 - SLO | Niveis de Servico",
    "tags": ["Cafe Planalto", "SLO", "SLI"],
    "schemaVersion": 41,
    "version": 1,
    "editable": True,
    "refresh": "15s",
    "timezone": "browser",
    "time": {
        "from": "now-1h",
        "to": "now"
    },
    "panels": paineis
}

(pasta / "cafe-slo.json").write_text(
    json.dumps(dashboard, indent=2, ensure_ascii=False)
)

print("Dashboard SLO criado com sucesso!")
