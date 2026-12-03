"""Relatório semanal do Instagram @esco_lhaeletro (últimos 7 dias).

Uso: python3 relatorio.py   (precisa de publicar.py na mesma pasta)
Usa o mesmo acesso ao Composio do publicador (chave injetada pelo proxy).
Só lê dados; não publica nada.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from publicar import MCP, IG_USER_ID, BRT  # noqa: E402


def lista(d):
    d = d.get("data", d) if isinstance(d, dict) else d
    if isinstance(d, dict):
        d = d.get("data", [])
    return d or []


def main():
    agora = datetime.now(timezone.utc)
    inicio = agora - timedelta(days=7)
    mcp = MCP()
    rel = {"periodo": f"{inicio.astimezone(BRT):%d/%m} a {agora.astimezone(BRT):%d/%m/%Y}"}

    info = mcp.tool("INSTAGRAM_GET_USER_INFO", {"ig_user_id": "me", "fields": "username,followers_count,follows_count,media_count"})
    rel["seguidores"] = info.get("followers_count")
    rel["seguindo"] = info.get("follows_count")
    rel["publicacoes_total"] = info.get("media_count")

    conta = {}
    for metrica in ["reach", "views", "accounts_engaged", "total_interactions", "profile_views",
                    "profile_links_taps", "follows_and_unfollows"]:
        try:
            r = mcp.tool("INSTAGRAM_GET_USER_INSIGHTS", {
                "ig_user_id": IG_USER_ID, "metric": [metrica], "period": "day", "metric_type": "total_value",
                "since": int(inicio.timestamp()), "until": int(agora.timestamp())})
            for linha in lista(r):
                tv = linha.get("total_value") or {}
                valor = tv.get("value")
                if tv.get("breakdowns"):
                    valor = {b.get("dimension_values", ["?"])[0]: b.get("value")
                             for br in tv["breakdowns"] for b in br.get("results", [])} or valor
                conta[linha.get("name", metrica)] = valor
        except RuntimeError as e:
            conta[metrica] = f"indisponível ({str(e)[:80]})"
    rel["conta_7_dias"] = conta

    midias = lista(mcp.tool("INSTAGRAM_GET_IG_USER_MEDIA", {
        "ig_user_id": IG_USER_ID, "limit": 50, "since": int(inicio.timestamp()),
        "fields": "id,caption,permalink,timestamp,media_product_type,like_count,comments_count"}))
    posts = []
    for m in midias:
        p = {"quando": datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(BRT).strftime("%d/%m %Hh%M"),
             "tipo": m.get("media_product_type"), "titulo": (m.get("caption") or "").splitlines()[0][:80],
             "link": m.get("permalink"), "curtidas": m.get("like_count"), "comentarios": m.get("comments_count")}
        try:
            r = mcp.tool("INSTAGRAM_GET_IG_MEDIA_INSIGHTS", {"ig_media_id": m["id"], "metric": ["reach", "views", "saved", "shares"]})
            for linha in lista(r):
                v = (linha.get("values") or [{}])[0].get("value", linha.get("value"))
                p[linha.get("name")] = v
        except RuntimeError:
            pass
        posts.append(p)
    posts.sort(key=lambda p: (p.get("reach") or 0), reverse=True)
    rel["posts_7_dias"] = posts
    print(json.dumps(rel, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
