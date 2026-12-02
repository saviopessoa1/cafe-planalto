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



nome_mapa = "Cafe Planalto - Infraestrutura"

mapa = api("map.get", {
    "filter": {"name": [nome_mapa]}
})[0]

imagens = api("image.get", {
    "output": ["imageid", "name"],
    "filter": {"imagetype": 1}
})

def icone(tipo):
    for termo in [tipo, "server"]:
        for imagem in imagens:
            if termo in imagem["name"].lower() and "48" in imagem["name"]:
                return imagem["imageid"]

    return imagens[0]["imageid"]

equipamentos = [
    ("101", "dns", "DNS\n172.20.10.10", 60, 60, "server"),
    ("102", "web", "Nginx\n172.20.10.20", 250, 60, "server"),
    ("103", "api", "API\n172.20.10.21", 440, 60, "server"),
    ("104", "db", "PostgreSQL\n172.20.10.22", 630, 60, "database"),
    ("105", None, "SW-SERVICOS\n172.20.10.0/24", 350, 190, "switch"),
    ("106", "r-matriz", "R-MATRIZ\n10.0.0.1", 350, 340, "router"),
    ("107", None, "SW-GERENCIA\n172.20.99.0/24", 750, 340, "switch"),
    ("108", "Zabbix server", "Zabbix Server\n172.20.99.10", 950, 340, "server"),
    ("109", "r-filial", "R-FILIAL\n10.0.0.2", 350, 530, "router"),
    ("110", None, "SW-FILIAL\n172.20.20.0/24", 350, 650, "switch"),
    ("111", "cliente-carga", "Cliente-carga\n172.20.20.20", 120, 790, "workstation"),
    ("112", "sonda", "Sonda\n172.20.20.30", 580, 790, "server")
]

elementos = []

for eid, nome, legenda, x, y, tipo in equipamentos:
    elemento = {
        "selementid": eid,
        "elementtype": 0 if nome else 4,
        "iconid_off": icone(tipo),
        "label": legenda,
        "x": x,
        "y": y
    }

    if nome:
        host = api("host.get", {
            "filter": {"host": [nome]}
        })[0]

        elemento["elements"] = [
            {"hostid": host["hostid"]}
        ]

    elementos.append(elemento)

conexoes = [
    ("101", "105", ""),
    ("102", "105", ""),
    ("103", "105", ""),
    ("104", "105", ""),
    ("105", "106", "LAN Servicos"),
    ("106", "107", "LAN Gerencia"),
    ("107", "108", ""),
    ("106", "109", "WAN - 10.0.0.0/30"),
    ("109", "110", "LAN Filial"),
    ("110", "111", ""),
    ("110", "112", "")
]

triggers = api("trigger.get", {
    "filter": {
        "description": [
            "CP - Filial inacessivel pela WAN",
            "CP - Latencia elevada na WAN",
            "CP - Perda de pacotes na WAN"
        ]
    }
})

cores = {
    "CP - Filial inacessivel pela WAN": "DC2626",
    "CP - Latencia elevada na WAN": "F59E0B",
    "CP - Perda de pacotes na WAN": "F59E0B"
}

links = []

for origem, destino, legenda in conexoes:
    link = {
        "selementid1": origem,
        "selementid2": destino,
        "label": legenda,
        "color": "2980B9",
        "drawtype": 0
    }

    if origem == "106" and destino == "109":
        link["color"] = "16A34A"
        link["drawtype"] = 2
        link["indicator_type"] = 1
        link["linktriggers"] = [
            {
                "triggerid": t["triggerid"],
                "color": cores[t["description"]],
                "drawtype": 2
            }
            for t in triggers
        ]

    links.append(link)

resultado = api("map.update", {
    "sysmapid": mapa["sysmapid"],
    "width": 1150,
    "height": 950,
    "highlight": 1,
    "label_format": 0,
    "label_type": 0,
    "selements": elementos,
    "links": links
})

print("Mapa atualizado com sucesso!")
print(resultado)
