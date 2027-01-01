# Instagram: token (data/token.json), reels ro'yxati, insights, trial joylash. Token brauzerga va logga chiqmaydi
import contextlib, json, os, re, secrets, shutil, subprocess, threading, time
from urllib.parse import urlparse

import httpx

import sozlama
from sozlama import DATA

API = "https://graph.instagram.com"
VER = "v27.0"
RUHSAT = (".fbcdn.net", ".cdninstagram.com")
PUB = DATA / "pub"
TOKEN = DATA / "token.json"


class IGXato(RuntimeError):
    pass


class Client:
    def __init__(self, token):
        self._t = token

    def _so(self, usul, path, params):
        url = f"{API}/{path}" if path == "refresh_access_token" else f"{API}/{VER}/{path}"
        try:
            r = httpx.request(usul, url, params=params if usul == "GET" else None, data=params if usul == "POST" else None,
                              headers={"Authorization": f"Bearer {self._t}"}, timeout=60)
            d = r.json()
        except (httpx.HTTPError, ValueError) as e:
            raise IGXato(f"Instagram javob bermadi ({type(e).__name__})") from None
        if "error" in d:
            raise IGXato(f"{d['error'].get('error_user_msg') or d['error'].get('message')} (kod {d['error'].get('code')})")
        return d

    def get(self, path, **p):
        return self._so("GET", path, p)

    def post(self, path, **p):
        return self._so("POST", path, p)


def _saqla(d):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = TOKEN.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(d, f)
    tmp.replace(TOKEN)


def ula(token):
    """tokenni tekshirib saqlaydi → username"""
    token = token.strip()
    d = Client(token).get("me", fields="user_id,username")
    d = (d.get("data") or [d])[0]
    _saqla({"token": token, "uid": str(d["user_id"]), "username": d["username"], "yangilangan": time.time()})
    return d["username"]


def hisob():
    return json.loads(TOKEN.read_text()) if TOKEN.exists() else None


def client():
    h = hisob()
    if not h:
        raise IGXato("Instagram ulanmagan: tepadagi «Instagram ulash» ni bosing")
    return Client(h["token"]), h["uid"]


def token_yangila():
    """60 kunlik token haftada bir uzaytiriladi, shunda muddati tugamaydi"""
    h = hisob()
    if h and time.time() - h["yangilangan"] > 7 * 86400:
        d = Client(h["token"]).get("refresh_access_token", grant_type="ig_refresh_token")
        _saqla({**h, "token": d["access_token"], "yangilangan": time.time()})


def host_ok(url):
    u = urlparse(url)
    return u.scheme == "https" and any((u.hostname or "").endswith(s) for s in RUHSAT)


def insights(c, mid, metrics):
    try:
        data = c.get(f"{mid}/insights", metric=metrics).get("data", [])
        return {d["name"]: (d.get("values") or [{}])[0].get("value", (d.get("total_value") or {}).get("value")) for d in data}
    except IGXato:
        return None


def reels(c, uid):
    r = c.get(f"{uid}/media", fields="id,caption,media_type,media_product_type,media_url,thumbnail_url,permalink,timestamp", limit=50)
    out = []
    for m in r.get("data", []):
        if m.get("media_product_type") != "REELS" and m.get("media_type") != "VIDEO":
            continue
        i = insights(c, m["id"], "views,reach") or {}
        m["views"], m["reach"] = i.get("views"), i.get("reach")
        out.append(m)
    return out


@contextlib.contextmanager
def ochiq_manzil():
    """Instagram videoni internetdan oladi. Serverda PUBLIC_URL; kompyuterda vaqtincha Cloudflare tunnel (faqat pub/ papkasi ochiladi)"""
    if sozlama.PUBLIC_URL:
        yield sozlama.PUBLIC_URL + "/pub"
        return
    if not shutil.which("cloudflared"):
        raise RuntimeError("cloudflared yo'q. Mac: brew install cloudflared (yoki .env da PUBLIC_URL)")
    import socket
    import uvicorn
    from starlette.staticfiles import StaticFiles
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    srv = uvicorn.Server(uvicorn.Config(StaticFiles(directory=PUB), log_level="error", lifespan="off"))
    threading.Thread(target=srv.run, kwargs={"sockets": [s]}, daemon=True).start()
    p = subprocess.Popen(["cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{s.getsockname()[1]}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    topildi, manzil = threading.Event(), []

    def oqi():  # stderr oxirigacha o'qiladi, aks holda quvur to'lib tunnel qotadi
        for q in p.stderr:
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", q)
            if m and not manzil:
                manzil.append(m[0])
            if manzil and "Registered tunnel connection" in q:
                topildi.set()
    threading.Thread(target=oqi, daemon=True).start()
    try:
        if not topildi.wait(45):
            raise RuntimeError("Cloudflare tunnel ochilmadi, internetni tekshiring")
        time.sleep(5)  # DNS tarqalsin: erta so'rov «topilmadi» javobini keshlab qo'yadi
        yield manzil[0]
    finally:
        p.terminate()
        srv.should_exit = True


def head_ok(url):
    for _ in range(12):
        try:
            if httpx.head(url, follow_redirects=True, timeout=15).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(5)
    return False


def joyla(items, c, uid, manzil=ochiq_manzil, head=head_ok, sleep=time.sleep, progress=lambda *a: None):
    """items [(variant_id, mp4_path, caption)] → trial reels"""
    key = secrets.token_hex(12)
    d = PUB / key
    d.mkdir(parents=True)
    res = []
    try:
        for vid, p, _ in items:
            shutil.copy(p, d / f"{vid}.mp4")
        progress("video manzili tayyorlanmoqda")
        with manzil() as baza:
            for n, (vid, _, cap) in enumerate(items):
                url = f"{baza}/{key}/{vid}.mp4"
                if not head(url):
                    raise RuntimeError(f"{vid}: video internetdan ochilmadi")
                progress(f"joylanmoqda {n + 1}/{len(items)}")
                cr = c.post(f"{uid}/media", media_type="REELS", video_url=url, caption=cap or "",
                            trial_params=json.dumps({"graduation_strategy": sozlama.GRADUATION}))
                for _ in range(120):
                    st = c.get(cr["id"], fields="status_code,status")
                    if st.get("status_code") == "FINISHED":
                        break
                    if st.get("status_code") in ("ERROR", "EXPIRED"):
                        raise RuntimeError(f"{vid}: {st.get('status') or st['status_code']}")
                    sleep(5)
                else:
                    raise RuntimeError(f"{vid}: Instagram 10 daqiqada qayta ishlamadi")
                pub = c.post(f"{uid}/media_publish", creation_id=cr["id"])
                rec = {"variant": vid, "media_id": pub.get("id"), "vaqt": time.strftime("%Y-%m-%d %H:%M")}
                with (DATA / "joylangan.jsonl").open("a") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                res.append(rec)
                if n + 1 < len(items):
                    sleep(60)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return res
