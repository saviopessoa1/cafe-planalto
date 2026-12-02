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



def configurar_servico(nome, template_nome, macros):
    host = api("host.get", {
        "filter": {"host": [nome]}
    })[0]

    template_id = buscar_template(template_nome)

    api("host.massadd", {
        "hosts": [{"hostid": host["hostid"]}],
        "templates": [{"templateid": template_id}]
    })

    api("host.update", {
        "hostid": host["hostid"],
        "macros": [
            {"macro": chave, "value": valor}
            for chave, valor in macros.items()
        ]
    })

    print(f"{nome}: template configurado!")

configurar_servico("web", "Nginx by HTTP", {
    "{$NGINX.STUB_STATUS.PATH}": "stub_status",
    "{$NGINX.STUB_STATUS.HOST}": "172.20.10.20",
    "{$NGINX.STUB_STATUS.PORT}": "80"
})

configurar_servico("db", "PostgreSQL by Zabbix agent 2", {
    "{$PG.CONNSTRING.AGENT2}": "tcp://127.0.0.1:5432",
    "{$PG.USER}": "cafeplanalto",
    "{$PG.PASSWORD}": "laboratorio_local",
    "{$PG.DATABASE}": "cafeplanalto"
})

print("Configuracao dos servicos concluida!")
