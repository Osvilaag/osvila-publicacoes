"""Publica no Instagram (@osvila.agency) as peças aprovadas em fila.json.
Só publica o que está na fila; não lê nem envia mensagens nem comentários."""
import json, os, sys, time, datetime, subprocess
from ig import call, drive_download, git, wait_ready, RAW

def main():
    fila = json.load(open("fila.json", encoding="utf-8"))
    estado = json.load(open("publicado.json", encoding="utf-8")) if os.path.exists("publicado.json") else {}
    agora = datetime.datetime.now(datetime.timezone.utc)
    me = call("GET", "me", fields="user_id,username")
    uid = me["user_id"]
    if me.get("username") != "osvila.agency":
        sys.exit(f"Conta inesperada: {me.get('username')}")
    pendentes = [p for p in fila.get("publicacoes", [])
                 if p["id"] not in estado
                 and datetime.datetime.fromisoformat(p["quando"]) <= agora]
    if not pendentes:
        print("Nada para publicar."); return
    # 1) descarregar media do Drive e pôr no repositório (URL pública para a Meta)
    os.makedirs("media", exist_ok=True)
    for p in pendentes:
        p["_urls"] = []
        for i, fid in enumerate(p["drive"]):
            ext = ".mp4" if p["tipo"] == "REELS" else ".jpg"
            dest = f"media/{p['id']}_{i}{ext}"
            if not os.path.exists(dest):
                drive_download(fid, dest)
            p["_urls"].append(RAW + dest)
    git("add", "media")
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode:
        git("commit", "-m", "media para publicação"); git("push")
        time.sleep(20)
    # 2) publicar
    for p in pendentes:
        t, urls, leg = p["tipo"], p["_urls"], p.get("legenda", "")
        try:
            if t == "STORY":
                cid = call("POST", f"{uid}/media", media_type="STORIES", image_url=urls[0])["id"]
            elif t == "FEED":
                cid = call("POST", f"{uid}/media", image_url=urls[0], caption=leg)["id"]
            elif t == "CAROUSEL":
                kids = [call("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
                for k in kids: wait_ready(k)
                cid = call("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(kids), caption=leg)["id"]
            elif t == "REELS":
                cid = call("POST", f"{uid}/media", media_type="REELS", video_url=urls[0], caption=leg)["id"]
            else:
                raise RuntimeError(f"tipo desconhecido {t}")
            wait_ready(cid)
            mid = call("POST", f"{uid}/media_publish", creation_id=cid)["id"]
            estado[p["id"]] = {"media_id": mid, "publicado_em": datetime.datetime.now(datetime.timezone.utc).isoformat()}
            print(f"Publicado {p['id']} -> {mid}")
        except Exception as e:
            estado[p["id"]] = {"erro": str(e)[:500], "em": agora.isoformat()}
            print(f"ERRO {p['id']}: {e}")
    json.dump(estado, open("publicado.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    git("add", "publicado.json"); git("commit", "-m", "registo de publicações"); git("push")
    if any("erro" in estado[p["id"]] for p in pendentes):
        sys.exit(1)

if __name__ == "__main__":
    main()
