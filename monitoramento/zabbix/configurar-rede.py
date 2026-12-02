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


template_snmp = buscar_template(
    "Network Generic Device by SNMP"
)

template_icmp = buscar_template("ICMP Ping")

equipamentos = [
    ("r-matriz", "172.20.99.1", True),
    ("r-filial", "172.20.20.1", True),
    ("cliente-carga", "172.20.20.20", False),
    ("sonda", "172.20.20.30", False)
]

for nome, ip, snmp in equipamentos:

    existentes = api("host.get", {
        "filter": {"host": [nome]}
    })

    if existentes:
        print(f"{nome}: ja cadastrado.")
        continue

    interface = {
        "type": 2 if snmp else 1,
        "main": 1,
        "useip": 1,
        "ip": ip,
        "dns": "",
        "port": "161" if snmp else "10050"
    }

    if snmp:
        interface["details"] = {
            "version": 2,
            "bulk": 1,
            "community": "cafeplanalto"
        }

    dados = {
        "host": nome,
        "interfaces": [interface],
        "groups": [{"groupid": grupo_id}],
        "templates": [{
            "templateid": template_snmp if snmp
            else template_icmp
        }]
    }

    api("host.create", dados)

    print(f"{nome}: cadastrado com sucesso!")

print("\nConfiguracao da rede concluida!")
