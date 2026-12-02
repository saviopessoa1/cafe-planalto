#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
LOJA="${1:-}"
case "$LOJA" in cafe|skull) ;; *) echo 'Uso: bash web/aplicar-interface.sh cafe|skull'; exit 1;; esac
python3 baixar-imagens.py
# Preserva as demais instruções do Dockerfile, inclusive o agente Zabbix.
python3 - <<'PY'
from pathlib import Path
p=Path('Dockerfile')
s=p.read_text()
linha='COPY imagens/ /usr/share/nginx/html/imagens/'
if linha not in s.splitlines():
    p.write_text(s.rstrip()+'\n'+linha+'\n')
PY
# Confere se a loja escolhida corresponde ao catálogo ativo antes de alterar a página.
curl -fsS --max-time 20 http://localhost:8080/produtos | python3 -c 'import json,sys,unicodedata; data=json.load(sys.stdin); cats={unicodedata.normalize("NFD",p["categoria"].lower()).encode("ascii","ignore").decode() for p in data}; expected={"tatico","running","outdoor"} if sys.argv[1]=="skull" else {"torra media","torra clara","torra escura"}; assert cats and cats <= expected, "A loja escolhida não corresponde ao banco ativo"' "$LOJA"
sudo docker exec clab-cafeplanalto-web mkdir -p /usr/share/nginx/html/imagens
sudo docker cp imagens/. clab-cafeplanalto-web:/usr/share/nginx/html/imagens/
sudo docker cp "$LOJA.html" clab-cafeplanalto-web:/usr/share/nginx/html/index.html
echo 'Interface aplicada. Atualize a página com Ctrl+F5.'
