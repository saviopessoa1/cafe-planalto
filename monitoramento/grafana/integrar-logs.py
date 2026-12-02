import json
from pathlib import Path
from urllib.parse import quote

arquivo = Path("monitoramento/grafana/dashboards/cafe-red.json")
dashboard = json.loads(arquivo.read_text())

def criar_link(titulo, consulta):
    configuracao = {
        "datasource": "loki",
        "queries": [{
            "refId": "A",
            "expr": consulta,
            "queryType": "range",
            "datasource": {
                "type": "loki",
                "uid": "loki"
            }
        }],
        "range": {
            "from": "${__from}",
            "to": "${__to}"
        }
    }

    estado = quote(json.dumps(configuracao), safe="")
    estado = estado.replace(
        "%24%7B__from%7D", "${__from}"
    ).replace(
        "%24%7B__to%7D", "${__to}"
    )

    return {
        "title": titulo,
        "url": "/explore?orgId=1&left=" + estado,
        "targetBlank": True
    }

logs = '{container="clab-cafeplanalto-api"}'

links = [
    criar_link("Investigar logs da API", logs),
    criar_link(
        "Investigar erros HTTP 500",
        logs + " | json | status = 500"
    ),
    criar_link(
        "Investigar requisicoes lentas",
        logs + " | json | duracao_ms > 300"
    )
]

for painel in dashboard.get("panels", []):
    existentes = painel.get("links", [])
    titulos = {link["title"] for link in links}

    painel["links"] = [
        link for link in existentes
        if link.get("title") not in titulos
    ] + links

    print("Integrado:", painel.get("title"))

dashboard["version"] = dashboard.get("version", 0) + 1

arquivo.write_text(
    json.dumps(dashboard, ensure_ascii=False, indent=2)
)

print("Integracao Grafana + Loki concluida!")
