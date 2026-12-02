import os

import json
import urllib.request
import getpass

URL = "http://localhost:8081/api_jsonrpc.php"
TOKEN = None


def api(metodo, parametros):
    dados = {
        "jsonrpc": "2.0",
        "method": metodo,
        "params": parametros,
        "id": 1
    }

    cabecalhos = {"Content-Type": "application/json"}

    if TOKEN:
        cabecalhos["Authorization"] = f"Bearer {TOKEN}"

    requisicao = urllib.request.Request(
        URL,
        data=json.dumps(dados).encode(),
        headers=cabecalhos
    )

    with urllib.request.urlopen(requisicao, timeout=120) as resposta:
        resultado = json.load(resposta)

    if "error" in resultado:
        raise RuntimeError(resultado["error"])

    return resultado["result"]


TOKEN = api("user.login", {
    "username": "Admin",
    "password": (os.environ.get("ZABBIX_SENHA") or getpass.getpass("Senha do Zabbix: "))
})

print("Autenticacao realizada com sucesso!")

grupos = api("hostgroup.get", {
    "filter": {"name": ["Cafe Planalto"]}
})

if grupos:
    grupo_id = grupos[0]["groupid"]
else:
    grupo_id = api("hostgroup.create", {
        "name": "Cafe Planalto"
    })["groupids"][0]


def buscar_template(nome):
    templates = api("template.get", {
        "output": ["templateid", "name"],
        "filter": {"name": [nome]}
    })

    if not templates:
        raise RuntimeError(f"Template nao encontrado: {nome}")

    return templates[0]["templateid"]



nome = "Cafe Planalto - Central de Monitoramento"

existentes = api("dashboard.get", {
    "filter": {"name": [nome]}
})

mapa = api("map.get", {
    "filter": {
        "name": ["Cafe Planalto - Infraestrutura"]
    }
})[0]["sysmapid"]

def campo(tipo, nome, valor):
    return {"type": tipo, "name": nome, "value": valor}

def widget(tipo, nome, x, y, largura, altura, campos=None):
    return {
        "type": tipo,
        "name": nome,
        "x": x,
        "y": y,
        "width": largura,
        "height": altura,
        "view_mode": 0,
        "fields": campos or []
    }

grupo = campo(2, "groupids.0", grupo_id)

widgets = [
    widget("problemsbysv", "Problemas por severidade",
           0, 0, 36, 4, [grupo]),

    widget("hostavail", "Disponibilidade dos hosts",
           36, 0, 36, 4, [grupo]),

    widget("map", "Topologia da rede",
           0, 4, 44, 18,
           [campo(8, "sysmapid.0", mapa),
            campo(0, "rf_rate", 30),
            campo(1, "reference", "CPMAP")]),

    widget("problems", "Problemas ativos",
           44, 4, 28, 12, [grupo]),

    widget("web", "Monitoramento da loja",
           44, 16, 28, 6, [grupo])
]

for nome_host, chave, titulo, x in [
    ("r-filial", "icmppingsec", "Latencia da filial", 0),
    ("r-filial", "icmppingloss", "Perda de pacotes", 36)
]:
    host = api("host.get", {
        "filter": {"host": [nome_host]}
    })[0]

    itens = api("item.get", {
        "hostids": [host["hostid"]],
        "filter": {"key_": [chave]}
    })

    if itens:
        widgets.append(
            widget("graph", titulo, x, 22, 36, 6, [
                campo(0, "source_type", 1),
                campo(4, "itemid", itens[0]["itemid"])
            ])
        )

dados = {
    "name": nome,
    "pages": [{
        "name": "Visao geral",
        "widgets": widgets
    }]
}

if existentes:
    dados["dashboardid"] = existentes[0]["dashboardid"]
    resultado = api("dashboard.update", dados)
else:
    resultado = api("dashboard.create", dados)

print("Dashboard configurado com sucesso!")
print(resultado)
