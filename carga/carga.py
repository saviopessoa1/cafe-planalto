import time, urllib.request, json, concurrent.futures
URL='http://loja.cafeplanalto.lab'
def requisicao(i):
    try:
        if i % 5 == 0:
            req=urllib.request.Request(URL+'/pedidos',data=b'{"produto_id":1,"quantidade":1}',headers={'Content-Type':'application/json'})
        else:
            req=URL+'/produtos'
        with urllib.request.urlopen(req,timeout=5) as r: r.read()
    except Exception as e:
        print(str(e),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
    i=0
    pendentes=set()
    while True:
        pendentes={f for f in pendentes if not f.done()}
        if len(pendentes)<10:
            pendentes.add(pool.submit(requisicao,i)); i+=1
        time.sleep(.2)
