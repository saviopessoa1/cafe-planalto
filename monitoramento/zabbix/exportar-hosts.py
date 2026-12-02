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




from pathlib import Path

nomes = [
    "api", "cliente-carga", "db", "dns",
    "r-filial", "r-matriz", "sonda", "web"
]

hosts = api("host.get", {
    "output": ["hostid", "host"],
    "filter": {"host": nomes}
})

if len(hosts) != 8:
    raise RuntimeError("Nem todos os oito hosts foram encontrados.")

conteudo = api("configuration.export", {
    "format": "yaml",
    "options": {
        "hosts": [host["hostid"] for host in hosts]
    }
})

destino = Path(__file__).parent / "exportacoes"
destino.mkdir(exist_ok=True)

arquivo = destino / "hosts-cafeplanalto.yaml"
arquivo.write_text(conteudo, encoding="utf-8")

print("Oito hosts exportados com sucesso!")
print(arquivo)
