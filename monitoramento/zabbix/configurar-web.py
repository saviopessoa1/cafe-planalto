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



host = api("host.get", {
    "filter": {"host": ["web"]}
})[0]

nome = "Loja Cafe Planalto"
dominio = "http://loja.cafeplanalto.lab"

existentes = api("httptest.get", {
    "hostids": [host["hostid"]],
    "filter": {"name": [nome]}
})

if existentes:
    print("Cenario web ja cadastrado.")
else:
    resultado = api("httptest.create", {
        "name": nome,
        "hostid": host["hostid"],
        "delay": "30s",
        "steps": [
            {
                "name": "Consultar catalogo",
                "no": 1,
                "url": dominio + "/produtos",
                "status_codes": "200",
                "required": "nome",
                "timeout": "10s"
            },
            {
                "name": "Criar pedido",
                "no": 2,
                "url": dominio + "/pedidos",
                "posts": '{"produto_id":1,"quantidade":1}',
                "headers": [
                    {
                        "name": "Content-Type",
                        "value": "application/json"
                    }
                ],
                "status_codes": "201",
                "required": "produto_id",
                "timeout": "10s"
            }
        ]
    })

    print("Cenario web criado com sucesso!")
    print(resultado)

print("Configuracao concluida!")
