"""Publica no Instagram @esco_lhaeletro o item da fila do horário atual.

Uso: python3 publicar.py [--simular] [--data AAAA-MM-DD] [--horario HH]

Lê fila/AAAA-MM-DD.json deste repositório (via raw.githubusercontent.com) e
publica o post do feed e o story pelo servidor MCP do Composio. A chave do
Composio é injetada pelo proxy do ambiente (cabeçalho x-consumer-api-key);
o script nunca vê a chave.
"""
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

MCP_URL = "https://connect.composio.dev/mcp"
RAW = "https://raw.githubusercontent.com/canalpaulao-eng/escolhaeletro-imagens/main"
IG_USER_ID = "29015911341413320"
USERNAME = "esco_lhaeletro"
CONTA = "escolhaeletro"
HORARIOS = ["08", "12", "18", "21"]
BRT = timezone(timedelta(hours=-3))


class MCP:
    def __init__(self):
        self.sid = None
        self.n = 0
        self._req("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "publicador-escolhaeletro", "version": "1"}})
        self._req("notifications/initialized", notify=True)

    def _req(self, method, params=None, notify=False):
        body = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            self.n += 1
            body["id"] = self.n
        h = {"content-type": "application/json", "accept": "application/json, text/event-stream",
             "x-consumer-api-key": "proxy-injected"}
        if self.sid:
            h["mcp-session-id"] = self.sid
        r = urllib.request.urlopen(urllib.request.Request(MCP_URL, json.dumps(body).encode(), h), timeout=300)
        self.sid = r.headers.get("mcp-session-id") or self.sid
        raw = r.read().decode()
        if notify:
            return None
        for line in raw.splitlines():
            if line.startswith("data:"):
                raw = line[5:]
        return json.loads(raw)

    def tool(self, slug, args):
        """Executa uma ferramenta do Composio e devolve o 'data' da resposta (ou levanta erro)."""
        for tentativa in (1, 2):
            res = self._req("tools/call", {"name": "COMPOSIO_MULTI_EXECUTE_TOOL", "arguments": {
                "tools": [{"tool_slug": slug, "arguments": args, "account": CONTA}],
                "sync_response_to_workbench": False, "thought": f"publicador: {slug}"}})
            try:
                texto = res["result"]["content"][0]["text"]
                item = json.loads(texto)["data"]["results"][0]["response"]
                if item.get("successful"):
                    return item.get("data") or {}
                erro = item.get("error") or item
            except Exception as e:  # resposta inesperada
                erro = f"{e}: {json.dumps(res)[:500]}"
            if tentativa == 2:
                raise RuntimeError(f"{slug} falhou: {erro}")


def baixar(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def main():
    a = sys.argv[1:]
    simular = "--simular" in a
    agora = datetime.now(BRT)
    data = a[a.index("--data") + 1] if "--data" in a else agora.strftime("%Y-%m-%d")
    if "--horario" in a:
        horario = a[a.index("--horario") + 1]
    else:
        minutos = agora.hour * 60 + agora.minute
        horario = min(HORARIOS, key=lambda h: abs(int(h) * 60 - minutos))
    print(f"Data {data}, horário-alvo {horario}h{' (SIMULAÇÃO)' if simular else ''}")

    status, conteudo = baixar(f"{RAW}/fila/{data}.json")
    if status == 404:
        print(f"Nada na fila para {horario}h (não há fila para {data}).")
        return
    if status != 200:
        raise RuntimeError(f"Não consegui baixar a fila: HTTP {status}")
    itens = [i for i in json.loads(conteudo) if str(i.get("horario")).zfill(2) == horario]
    if not itens:
        print(f"Nada na fila para {horario}h.")
        return
    item = itens[0]
    print(f"Produto: {item['produto']}")

    for campo in ("feed_url", "story_url"):
        s, _ = baixar(item[campo])
        if s != 200:
            raise RuntimeError(f"{campo} não está acessível (HTTP {s}): {item[campo]}")

    mcp = MCP()
    info = mcp.tool("INSTAGRAM_GET_USER_INFO", {"ig_user_id": "me"})
    if info.get("username") not in (USERNAME, None) or str(info.get("id")) != IG_USER_ID:
        raise RuntimeError(f"Conta conectada inesperada: {info.get('username')} / {info.get('id')}. Nada publicado.")

    primeira = item["legenda"].strip().splitlines()[0]
    recentes = mcp.tool("INSTAGRAM_GET_IG_USER_MEDIA", {"ig_user_id": IG_USER_ID, "fields": "id,caption,timestamp", "limit": 10})
    lista = recentes.get("data", recentes if isinstance(recentes, list) else [])
    if isinstance(lista, dict):
        lista = lista.get("data", [])
    def dia_brt(ts):
        try:
            return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").astimezone(BRT).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            return None
    hoje = [m for m in lista if dia_brt(m.get("timestamp")) == data]
    repetido = any((m.get("caption") or "").strip().startswith(primeira) for m in hoje)

    if simular:
        print(f"Conta OK ({USERNAME}). " + ("Item já publicado hoje; nada seria repetido." if repetido else "Feed e story seriam publicados."))
        return

    permalink = None
    if repetido:
        # Feed e story saem juntos: se o feed deste item já foi publicado hoje,
        # o story também já foi. Não publica nada de novo.
        print("Este item já foi publicado hoje (feed e story). Nada foi repetido.")
        return
    else:
        c = mcp.tool("INSTAGRAM_POST_IG_USER_MEDIA", {"ig_user_id": IG_USER_ID, "image_url": item["feed_url"], "caption": item["legenda"]})
        p = mcp.tool("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {"ig_user_id": IG_USER_ID, "creation_id": str(c["id"])})
        m = mcp.tool("INSTAGRAM_GET_IG_MEDIA", {"ig_media_id": str(p["id"]), "fields": "id,permalink"})
        permalink = m.get("permalink")
        print(f"Feed publicado: {permalink}")

    c = mcp.tool("INSTAGRAM_POST_IG_USER_MEDIA", {"ig_user_id": IG_USER_ID, "image_url": item["story_url"], "media_type": "STORIES"})
    mcp.tool("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {"ig_user_id": IG_USER_ID, "creation_id": str(c["id"])})
    print("Story publicado.")


if __name__ == "__main__":
    main()
