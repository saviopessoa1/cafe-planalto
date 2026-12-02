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



template_linux = buscar_template("Linux by Zabbix agent")

servidores = [
    ("dns", "172.20.10.10"),
    ("web", "172.20.10.20"),
    ("api", "172.20.10.21"),
    ("db", "172.20.10.22")
]

for nome, ip in servidores:
    existentes = api("host.get", {
        "filter": {"host": [nome]}
    })

    if existentes:
        print(f"{nome}: ja cadastrado.")
        continue

    api("host.create", {
        "host": nome,
        "interfaces": [{
            "type": 1,
            "main": 1,
            "useip": 1,
            "ip": ip,
            "dns": "",
            "port": "10050"
        }],
        "groups": [{"groupid": grupo_id}],
        "templates": [{"templateid": template_linux}]
    })

    print(f"{nome}: cadastrado com sucesso!")

print("Configuracao dos agentes concluida!")
