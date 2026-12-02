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

existentes = api("map.get", {
    "filter": {"name": [nome_mapa]}
})

if existentes:
    print("Mapa ja cadastrado.")
    raise SystemExit(0)

imagens = api("image.get", {
    "output": ["imageid", "name"],
    "filter": {"imagetype": 1}
})

def icone(tipo):
    for imagem in imagens:
        nome = imagem["name"].lower()
        if tipo in nome and "48" in nome:
            return imagem["imageid"]
    return imagens[0]["imageid"]

equipamentos = [
    ("1", "r-matriz", 480, 210, "router"),
    ("2", "r-filial", 480, 440, "router"),
    ("3", "dns", 80, 60, "server"),
    ("4", "web", 270, 60, "server"),
    ("5", "api", 480, 60, "server"),
    ("6", "db", 700, 60, "database"),
    ("7", "cliente-carga", 280, 610, "workstation"),
    ("8", "sonda", 680, 610, "server"),
    ("9", "Zabbix server", 850, 210, "server")
]

elementos = []

for eid, nome, x, y, tipo in equipamentos:
    host = api("host.get", {
        "filter": {"host": [nome]}
    })[0]

    elementos.append({
        "selementid": eid,
        "elementtype": 0,
        "elements": [{"hostid": host["hostid"]}],
        "iconid_off": icone(tipo),
        "label": nome,
        "x": x,
        "y": y
    })

conexoes = [
    ("1", "2", "WAN - 10.0.0.0/30"),
    ("1", "3", ""),
    ("1", "4", ""),
    ("1", "5", "LAN Servicos"),
    ("1", "6", ""),
    ("1", "9", "LAN Gerencia"),
    ("2", "7", "LAN Filial"),
    ("2", "8", "")
]

links = []

for origem, destino, legenda in conexoes:
    links.append({
        "selementid1": origem,
        "selementid2": destino,
        "label": legenda,
        "color": "2980B9"
    })

resultado = api("map.create", {
    "name": nome_mapa,
    "width": 1050,
    "height": 780,
    "highlight": 1,
    "selements": elementos,
    "links": links
})

print("Mapa criado com sucesso!")
print(resultado)
