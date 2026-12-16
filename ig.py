"""Funções de apoio: API do Instagram, Drive e git."""
import json, os, sys, time, datetime, subprocess, urllib.request, urllib.parse

API = "https://graph.instagram.com/v22.0"
TOKEN = os.environ["IG_TOKEN"]
REPO = os.environ["GITHUB_REPOSITORY"]
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{path}: {e.read().decode()}")

def drive_download(file_id, dest):
    url = f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
    urllib.request.urlretrieve(url, dest)
    if os.path.getsize(dest) < 1000:
        raise RuntimeError(f"Drive {file_id}: ficheiro inválido ou não partilhado")

def git(*a):
    subprocess.run(["git", *a], check=True)

def wait_ready(cid):
    for _ in range(60):
        s = call("GET", cid, fields="status_code").get("status_code")
        if s in ("FINISHED", None):
            return
        if s == "ERROR":
            raise RuntimeError(f"contentor {cid} com erro")
        time.sleep(10)
    raise RuntimeError(f"contentor {cid} não ficou pronto")

