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



equipamentos = {
    "r-matriz": "CP - Roteador matriz indisponivel",
    "r-filial": "CP - Filial inacessivel pela WAN",
    "cliente-carga": "CP - Cliente da filial indisponivel",
    "sonda": "CP - Sonda indisponivel"
}

personalizadas = {}
duplicadas = []

for nome, descricao in equipamentos.items():
    host = api("host.get", {
        "filter": {"host": [nome]}
    })[0]

    triggers = api("trigger.get", {
        "hostids": [host["hostid"]],
        "output": "extend"
    })

    personalizadas[nome] = next(
        t["triggerid"] for t in triggers
        if t["description"] == descricao
    )

    for t in triggers:
        if (
            t["templateid"] != "0"
            and t["description"].endswith("Unavailable by ICMP ping")
        ):
            duplicadas.append((nome, t))

for nome in ["cliente-carga", "sonda"]:
    api("trigger.update", {
        "triggerid": personalizadas[nome],
        "expression": (
            f"max(/{nome}/icmpping,#3)=0"
            " and last(/r-filial/icmpping)=1"
        ),
        "dependencies": [{
            "triggerid": personalizadas["r-filial"]
        }]
    })

    print("Dependencia reforcada:", nome)

for nome, t in duplicadas:
    api("trigger.update", {
        "triggerid": t["triggerid"],
        "status": 1
    })

    print("Trigger duplicada desabilitada:", nome)

print("\nCorrecao concluida!")
