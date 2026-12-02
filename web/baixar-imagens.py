#!/usr/bin/env python3
"""Baixa uma vez as imagens do export do Stitch. Sem acesso externo em runtime."""
from pathlib import Path
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor

pasta = Path(__file__).resolve().parent
manifesto = json.loads((pasta / 'imagens-stitch.json').read_text())
destino = pasta / 'imagens'
destino.mkdir(exist_ok=True)

def baixar(item):
    nome, url = item
    arquivo = destino / nome
    if arquivo.is_file() and arquivo.stat().st_size > 0:
        return nome + ': já existe'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'image/jpeg,image/png,image/webp,image/*'})
    with urllib.request.urlopen(req, timeout=25) as resposta:
        if not resposta.headers.get_content_type().startswith('image/'):
            raise RuntimeError('Resposta não é imagem: ' + nome)
        dados = resposta.read(20 * 1024 * 1024 + 1)
    if not dados or len(dados) > 20 * 1024 * 1024:
        raise RuntimeError('Imagem inválida: ' + nome)
    # A extensão deve corresponder ao conteúdo servido pelo Nginx.
    if dados.startswith(b'\xff\xd8\xff'):
        arquivo.write_bytes(dados)
    else:
        try:
            from PIL import Image
            from io import BytesIO
            with Image.open(BytesIO(dados)) as imagem:
                imagem.convert('RGB').save(arquivo, 'JPEG', quality=88)
        except ImportError as exc:
            raise RuntimeError('Instale python3-pil para converter a imagem: ' + nome) from exc
    return nome + ': OK'

falhas = []
with ThreadPoolExecutor(max_workers=4) as pool:
    tarefas = {pool.submit(baixar, item): item[0] for item in manifesto.items()}
    for tarefa, nome in tarefas.items():
        try:
            print(tarefa.result())
        except Exception as erro:
            print(f'{nome}: {erro}')
            falhas.append(nome)
if falhas:
    raise SystemExit('Imagens pendentes: ' + ', '.join(falhas) + '. Exporte esses arquivos do Stitch ou tente novamente.')
print('16 imagens disponíveis localmente.')
