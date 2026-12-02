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



for nome in ["r-matriz", "r-filial", "cliente-carga", "sonda"]:
    host = api("host.get", {
        "filter": {"host": [nome]}
    })[0]

    triggers = api("trigger.get", {
        "hostids": [host["hostid"]],
        "output": [
            "triggerid", "description", "status",
            "priority", "templateid", "expression"
        ],
        "selectDependencies": [
            "triggerid", "description"
        ],
        "expandExpression": True
    })

    print("\n" + "=" * 60)
    print("EQUIPAMENTO:", nome)
    print("=" * 60)

    for t in triggers:
        if t["status"] != "0":
            continue

        print("\nID:", t["triggerid"])
        print("Nome:", t["description"])
        print("Expressao:", t["expression"])
        print("Herdada:", "Sim" if t["templateid"] != "0" else "Nao")

        dependencias = t["dependencies"]

        if dependencias:
            for d in dependencias:
                print("Depende de:", d["description"])
        else:
            print("Dependencias: Nenhuma")

print("\nDiagnostico concluido!")
