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



def trigger(nome, expressao, prioridade, dependencias=None):
    dados = {
        "description": nome,
        "expression": expressao,
        "priority": prioridade,
        "dependencies": [
            {"triggerid": tid}
            for tid in (dependencias or [])
        ]
    }

    existentes = api("trigger.get", {
        "filter": {"description": [nome]}
    })

    if existentes:
        tid = existentes[0]["triggerid"]
        dados["triggerid"] = tid
        api("trigger.update", dados)
        print(nome + ": atualizado")
    else:
        tid = api("trigger.create", dados)["triggerids"][0]
        print(nome + ": criado")

    return tid



# Intervalos personalizados para a filial.
filial = api("host.get", {
    "filter": {"host": ["r-filial"]}
})[0]

for chave in ["icmpping", "icmppingloss", "icmppingsec"]:
    itens = api("item.get", {
        "hostids": [filial["hostid"]],
        "filter": {"key_": [chave]}
    })

    if not itens:
        raise RuntimeError("Item nao encontrado: " + chave)

    api("item.update", {
        "itemid": itens[0]["itemid"],
        "delay": "5s"
    })

    print(chave + ": intervalo de 5s configurado")


# Monitoramento independente da porta TCP do PostgreSQL.
banco = api("host.get", {
    "filter": {"host": ["db"]}
})[0]

chave_tcp = "net.tcp.service[tcp,172.20.10.22,5432]"

itens = api("item.get", {
    "hostids": [banco["hostid"]],
    "filter": {"key_": [chave_tcp]}
})

if itens:
    api("item.update", {
        "itemid": itens[0]["itemid"],
        "delay": "5s",
        "status": 0
    })
else:
    interfaces = api("hostinterface.get", {
        "hostids": [banco["hostid"]],
        "filter": {"type": 1, "main": 1}
    })

    api("item.create", {
        "name": "PostgreSQL - Disponibilidade TCP",
        "key_": chave_tcp,
        "hostid": banco["hostid"],
        "interfaceid": interfaces[0]["interfaceid"],
        "type": 3,
        "value_type": 3,
        "delay": "5s",
        "history": "7d",
        "trends": "365d"
    })

print("Monitoramento TCP do PostgreSQL configurado")

trigger(
    "CP - PostgreSQL inacessivel via TCP",
    "last(/db/net.tcp.service[tcp,172.20.10.22,5432])=0",
    5
)


matriz = trigger(
    "CP - Roteador matriz indisponivel",
    "max(/r-matriz/icmpping,#3)=0",
    4
)

wan = trigger(
    "CP - Filial inacessivel pela WAN",
    "last(/r-filial/icmpping)=0",
    5,
    [matriz]
)

trigger(
    "CP - Cliente da filial indisponivel",
    "max(/cliente-carga/icmpping,#3)=0",
    4,
    [wan]
)

trigger(
    "CP - Sonda indisponivel",
    "max(/sonda/icmpping,#3)=0",
    4,
    [wan]
)

trigger(
    "CP - Latencia elevada na WAN",
    "avg(/r-filial/icmppingsec,#3)>0.1",
    3,
    [wan]
)

trigger(
    "CP - Perda de pacotes na WAN",
    "avg(/r-filial/icmppingloss,#3)>5",
    3,
    [wan]
)

loja = trigger(
    "CP - Falha no cenario web",
    "last(/web/web.test.fail[Loja Cafe Planalto])>0",
    4
)

trigger(
    "CP - API com resposta lenta",
    "last(/web/web.test.time[Loja Cafe Planalto,Consultar catalogo,resp])>0.3",
    3,
    [loja]
)

print("Configuracao dos alertas concluida!")
