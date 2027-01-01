# Trial Studio: FastAPI. Instagram ulash, reels ro'yxati, manba, STT, variantlar, trial joylash, navbat, natija.
import base64, contextlib, json, os, re, secrets, shutil, subprocess, sys, threading, time, uuid
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

import engine, ig, navbat, sozlama

ROOT = Path(__file__).parent
DATA = ig.DATA
for d in ("src", "stt", "out", "pub"):
    (DATA / d).mkdir(parents=True, exist_ok=True)


@contextlib.asynccontextmanager
async def hayot(_):
    navbat.qayta_yondi()
    threading.Thread(target=soat, daemon=True).start()
    yield


app = FastAPI(lifespan=hayot, docs_url=None, redoc_url=None, openapi_url=None)
POOL = ThreadPoolExecutor(1)  # bir vaqtda bitta og'ir ish (STT ~1 GB / ffmpeg), kichik server ham ko'taradi
VAZIFA: dict = {}
ID = re.compile(r"^[A-Za-z0-9_\-]+$")


@app.middleware("http")
async def qorovul(req: Request, davom):
    """parol bo'lsa: Basic auth. Parolsiz: faqat shu kompyuterdan. /pub ochiq (Instagram videoni shu yerdan oladi)"""
    if req.url.path.startswith("/pub/"):
        return await davom(req)
    host = req.headers.get("host", "")
    if sozlama.PAROL:
        try:
            berilgan = base64.b64decode(req.headers.get("authorization", "").removeprefix("Basic ")).split(b":", 1)[1]
        except (ValueError, IndexError):
            berilgan = b""
        if not secrets.compare_digest(berilgan, sozlama.PAROL.encode()):
            return Response("Parol kerak", 401, headers={"WWW-Authenticate": 'Basic realm="Trial Studio"'})
    elif urlparse("//" + host).hostname not in ("127.0.0.1", "localhost", "::1"):
        return Response("Tashqaridan kirish uchun .env ga PAROL yozing", 403)
    kelgan = req.headers.get("origin")
    if req.method != "GET" and kelgan and urlparse(kelgan).netloc not in (host, urlparse(sozlama.PUBLIC_URL).netloc or host):
        return Response("Begona saytdan so'rov", 403)
    return await davom(req)


@app.get("/api/holat")
def holat():
    h = ig.hisob()
    return {"username": h and h["username"], "lokal": not sozlama.PAROL}


@app.post("/api/ulash")
def ulash(body: dict):
    try:
        u = ig.ula(str(body.get("token", "")))
    except (ig.IGXato, KeyError) as e:
        raise HTTPException(400, f"Token ishlamadi: {e}")
    (DATA / "reels.json").unlink(missing_ok=True)
    return {"username": u}


def rid(x):
    if not ID.match(x):
        raise HTTPException(400, "noto'g'ri id")
    return x


def jl(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def vazifa(fn, *a):
    vid = uuid.uuid4().hex[:10]
    VAZIFA[vid] = {"holat": "kutmoqda", "xabar": ""}

    def w():
        VAZIFA[vid]["holat"] = "ishlamoqda"
        try:
            VAZIFA[vid]["natija"] = fn(*a, lambda m: VAZIFA[vid].__setitem__("xabar", m))
            VAZIFA[vid]["holat"] = "tayyor"
        except Exception as e:
            VAZIFA[vid].update(holat="xato", xabar=str(e)[:300])
    POOL.submit(w)
    return {"vazifa": vid}


@app.get("/api/vazifa/{vid}")
def get_vazifa(vid: str):
    if vid not in VAZIFA:
        raise HTTPException(404)
    return VAZIFA[vid]


# 2. reels
@app.get("/api/reels")
def get_reels(yangila: int = 0):
    f = DATA / "reels.json"
    if f.exists() and not yangila:
        return [m for m in jl(f, []) if m["id"] not in trial_ids()]
    try:
        c, uid = ig.client()
        r = ig.reels(c, uid)
    except Exception as e:
        raise HTTPException(502, str(e)[:200])
    f.write_text(json.dumps(r, ensure_ascii=False))
    return [m for m in r if m["id"] not in trial_ids()]


def trial_ids():  # o'zimiz joylagan trial reels — manba ro'yxatida ko'rinmaydi
    p = DATA / "joylangan.jsonl"
    return {json.loads(l).get("media_id") for l in p.read_text().splitlines() if l.strip()} if p.exists() else set()


@app.get("/api/thumb/{rid_}")
def thumb(rid_: str):
    m = next((x for x in jl(DATA / "reels.json", []) if x["id"] == rid(rid_)), None)
    url = m and (m.get("thumbnail_url") or "")
    if not url or not ig.host_ok(url):
        raise HTTPException(404)
    r = httpx.get(url, timeout=30)
    return Response(r.content, media_type=r.headers.get("content-type", "image/jpeg"), headers={"Cache-Control": "max-age=3600"})


# 3. manba
def src_path(i):
    return DATA / "src" / f"{rid(i)}.mp4"


@app.post("/api/source/{sid}")
async def source(sid: str, request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    return await run_in_threadpool(source_sync, sid, body)  # yuklab olish event loop'ni bloklamasin


def source_sync(sid, body):
    p = src_path(sid)
    lp = (body or {}).get("local_path")
    if lp:
        if sozlama.PAROL:
            raise HTTPException(400, "serverda fayl yo'li ishlamaydi, «video yuklash» dan foydalaning")
        lp = Path(os.path.expanduser(lp))
        if not lp.is_file():
            raise HTTPException(400, "fayl topilmadi")
        shutil.copy(lp, p)
    elif not p.exists():
        m = next((x for x in jl(DATA / "reels.json", []) if x["id"] == sid), None)
        if not m or not ig.host_ok(m.get("media_url", "")):
            raise HTTPException(404, "Instagram bu videoni bermadi (ko'pincha musiqa huquqi sabab). Asl faylni «video yuklash» orqali qo'shing")
        tmp = p.with_suffix(".tmp")
        with httpx.stream("GET", m["media_url"], timeout=120, follow_redirects=True) as r, open(tmp, "wb") as f:
            if r.status_code != 200:
                raise HTTPException(502, "video havolasi eskirgan, ↻ tugmasi bilan ro'yxatni yangilang")
            for ch in r.iter_bytes():
                f.write(ch)
        tmp.replace(p)
    return {"id": sid, **engine.probe(p)}


@app.post("/api/upload")
def upload(file: UploadFile = File(...)):
    sid = "up_" + time.strftime("%Y%m%d_%H%M%S")
    p = src_path(sid)
    with open(p, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"id": sid, **engine.probe(p)}


# 4. transkript
def stt_job(sid, prog):
    prog("matnga aylantirilmoqda (birinchi marta model yuklanadi, ~800 MB)")
    r = subprocess.run([sys.executable, str(ROOT / "stt.py"), str(src_path(sid))], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("matnga aylantirish: " + r.stderr.strip()[-250:])
    words = json.loads(r.stdout)
    out = {"words": words, "gaplar": engine.gaplar(words)}
    (DATA / "stt" / f"{sid}.json").write_text(json.dumps(out, ensure_ascii=False))
    return out


@app.post("/api/stt/{sid}")
def stt_start(sid: str):
    if not src_path(sid).exists():
        raise HTTPException(404, "avval manbani yuklang")
    return vazifa(stt_job, sid)


@app.get("/api/stt/{sid}")
def stt_get(sid: str):
    return jl(DATA / "stt" / f"{rid(sid)}.json", {"words": [], "gaplar": []})


# 5-6. variantlar
def variant_job(vid, body, prog):
    sid = body["src"]
    p, info = src_path(sid), engine.probe(src_path(sid))
    gp = engine.gaplar(jl(DATA / "stt" / f"{sid}.json", {}).get("words", []))
    prog("render")
    meta = engine.render(p, DATA / "out" / f"{vid}.mp4", body["tur"], body.get("param") or {}, gp, info)
    meta.update(id=vid, src=sid, izoh=body.get("izoh", ""), vaqt=time.strftime("%Y-%m-%d %H:%M"))
    (DATA / "out" / f"{vid}.json").write_text(json.dumps(meta, ensure_ascii=False))
    return meta


@app.post("/api/variant")
def variant(body: dict):
    rid(body.get("src", ""))
    t = body.get("tur")
    t = [t] if isinstance(t, str) else t
    if not t or not set(t) <= engine.TURLAR:
        raise HTTPException(400, "noto'g'ri tur")
    if not src_path(body["src"]).exists():
        raise HTTPException(404, "manba yo'q")
    vid = "v" + time.strftime("%m%d%H%M%S") + uuid.uuid4().hex[:3]
    return vazifa(lambda b, prog: variant_job(vid, b, prog), body)


@app.get("/api/variantlar")
def variantlar():
    return sorted((json.loads(f.read_text()) for f in (DATA / "out").glob("*.json")), key=lambda m: m.get("vaqt", ""), reverse=True)


@app.delete("/api/variant/{vid}")
def variant_del(vid: str):
    if any(x["id"] == vid for x in navbat.oqi()):
        raise HTTPException(400, "variant navbatda turibdi, avval navbatdan oling")
    for e in ("mp4", "json"):
        (DATA / "out" / f"{rid(vid)}.{e}").unlink(missing_ok=True)
    return {"ok": True}


@app.patch("/api/variant/{vid}")
def variant_patch(vid: str, body: dict):
    f = DATA / "out" / f"{rid(vid)}.json"
    if not f.exists():
        raise HTTPException(404)
    m = json.loads(f.read_text()); m["izoh"] = str(body.get("izoh", ""))
    f.write_text(json.dumps(m, ensure_ascii=False))
    return m


@app.get("/media/src/{sid}.mp4")
def media_src(sid: str):
    return FileResponse(src_path(sid), media_type="video/mp4")


@app.get("/media/out/{vid}.mp4")
def media_out(vid: str):
    return FileResponse(DATA / "out" / f"{rid(vid)}.mp4", media_type="video/mp4")


# 7. joylash (faqat tasdiq bilan)
# avto: reels tanlandi → manba + matn + 4–5 variant, foydalanuvchidan boshqa narsa so'ralmaydi
def avto_job(sid, prog):
    if not (DATA / "stt" / f"{sid}.json").exists():
        stt_job(sid, prog)
    gp = engine.gaplar(jl(DATA / "stt" / f"{sid}.json", {}).get("words", []))
    m = next((x for x in jl(DATA / "reels.json", []) if x["id"] == sid), {})
    plan = engine.avto(gp, engine.probe(src_path(sid))["davomiylik"], (m.get("caption") or "").strip())
    ids = []
    for k, (tur, param, izoh) in enumerate(plan, 1):
        prog(f"variant {k}/{len(plan)}")
        vid = "v" + time.strftime("%m%d%H%M%S") + uuid.uuid4().hex[:3]
        variant_job(vid, {"src": sid, "tur": tur, "param": param, "izoh": izoh}, lambda _: None)
        ids.append(vid)
    return {"variantlar": ids}


@app.post("/api/avto/{sid}")
def avto(sid: str):
    if not src_path(sid).exists():
        raise HTTPException(404, "avval manbani yuklang")
    return vazifa(avto_job, sid)


# to'liq avto (standart o'chiq): reelsni o'zi tanlaydi, variant yasaydi, navbatga qo'yadi
def avto_oqi():
    return {"soat": 0, "otkazilgan": [], **jl(DATA / "avto.json", {})}


def avto_yoz(**k):
    (DATA / "avto.json").write_text(json.dumps({**avto_oqi(), **k}))


def avto_nomzod(reels, otkazilgan, ishlatilgan):
    """eng ko'p ko'rilgan, hali ishlatilmagan va Instagram videosini beradigan reels"""
    bor = [m for m in reels if m["id"] not in otkazilgan and m["id"] not in ishlatilgan and ig.host_ok(m.get("media_url") or "")]
    return max(bor, key=lambda m: m.get("views") or 0, default=None)


def oxirgi_joylash():
    p = DATA / "joylangan.jsonl"
    q = p.read_text().splitlines() if p.exists() else []
    return time.mktime(time.strptime(json.loads(q[-1])["vaqt"], "%Y-%m-%d %H:%M")) if q else 0


def avto_tola(prog):
    """3 tagacha reels variantlarini aralashtirib navbatga qo'yadi (a1 b1 c1 a2 ...): bir videoning variantlari ketma-ket chiqmasin"""
    reels, guruh = get_reels(1), []
    while len(guruh) < 3 and avto_oqi()["soat"]:
        m = avto_nomzod(reels, avto_oqi()["otkazilgan"], {v.get("src") for v in variantlar()} | {g[0] for g in guruh})
        if not m:
            break
        sid = m["id"]
        try:
            source_sync(sid, {})
            guruh.append((sid, avto_job(sid, prog)["variantlar"]))
        except Exception as e:  # ovozsiz yoki buzuq video: qayta urinmaydi, keyingisiga o'tadi
            print("avto:", sid, e, flush=True)
            avto_yoz(otkazilgan=[*avto_oqi()["otkazilgan"], sid])
    ids = [v for qator in zip_longest(*(g[1] for g in guruh)) for v in qator if v]
    n = avto_oqi()["soat"]
    if ids and n:  # variant yasalayotganda o'chirilgan bo'lsa, joylanmaydi
        navbat.qosh(ids, n, max(time.time(), oxirgi_joylash() + n * 3600), avto=True)
    return {"variantlar": ids}


@app.get("/api/avto-rejim")
def avto_get():
    return {"soat": avto_oqi()["soat"]}


@app.post("/api/avto-rejim")
def avto_set(body: dict):
    n = body.get("soat")
    if n not in (0, 4, 8, 24):
        raise HTTPException(400, "noto'g'ri oraliq")
    if n and body.get("tasdiq") is not True:
        raise HTTPException(400, "tasdiq kerak")
    avto_yoz(soat=n)
    navbat.avto_ochir()  # o'chirilganda ham, oraliq o'zgarganda ham eski avto navbat bekor
    return {"soat": n}


def joyla_job(ids, prog):
    c, uid = ig.client()
    items = []
    for v in ids:
        m = json.loads((DATA / "out" / f"{v}.json").read_text())
        items.append((v, DATA / "out" / f"{v}.mp4", m.get("izoh", "")))
    return ig.joyla(items, c, uid, progress=prog)


@app.post("/api/joyla")
def joyla(body: dict):
    if body.get("tasdiq") is not True:
        raise HTTPException(400, "tasdiq kerak")
    ids = [rid(v) for v in body.get("variantlar", [])]
    if not ids or not all((DATA / "out" / f"{v}.mp4").exists() for v in ids):
        raise HTTPException(400, "variantlar topilmadi")
    if body.get("soat"):
        return navbat.qosh(ids, min(max(float(body["soat"]), 1), 168))
    return vazifa(joyla_job, ids)


@app.get("/api/navbat")
def navbat_get():
    return navbat.oqi()


@app.delete("/api/navbat/{vid}")
def navbat_del(vid: str):
    navbat.ochir(rid(vid))
    return navbat.oqi()


def navbat_job(vid, prog):
    try:
        r = joyla_job([vid], prog)
    except Exception as e:
        navbat.belgila(vid, "xato", str(e))
        raise
    navbat.belgila(vid, "tayyor")
    return r


def soat():
    """har daqiqada: vaqti kelgan variantni joylash, haftada bir tokenni uzaytirish"""
    keyin = avto_keyin = 0
    while True:
        try:
            if time.time() > keyin:
                keyin = time.time() + 6 * 3600
                ig.token_yangila()
            vid = navbat.navbatdagi()
            if vid:
                navbat.belgila(vid, "joylanmoqda")
                vazifa(navbat_job, vid)
            elif avto_oqi()["soat"] and ig.hisob() and not navbat.oqi() and time.time() > avto_keyin:
                avto_keyin = time.time() + 3600  # xato yoki yangi reels yo'q bo'lsa, soatiga bir urinadi
                vazifa(avto_tola)
        except Exception as e:
            print("navbat:", e, flush=True)
        time.sleep(60)


# 8. natija
@app.get("/api/natija")
def natija():
    M = "views,reach,saved,shares,comments,likes,ig_reels_avg_watch_time"
    recs = [json.loads(l) for l in (DATA / "joylangan.jsonl").read_text().splitlines()] if (DATA / "joylangan.jsonl").exists() else []
    if not recs:
        return []
    c, _ = ig.client()
    rl = {m["id"]: m for m in jl(DATA / "reels.json", [])}
    out = []
    for r in recs:
        meta = jl(DATA / "out" / f"{r['variant']}.json", {})
        asl = (rl.get(meta.get("src")) or {}).get("views")
        out.append({**r, "tur": meta.get("tur"), "asl_views": asl, "insights": ig.insights(c, r["media_id"], M)})
    return out


@app.get("/")
def index():
    return FileResponse(ROOT / "static/index.html")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.mount("/pub", StaticFiles(directory=ig.PUB), name="pub")

if __name__ == "__main__":
    import uvicorn
    if sozlama.PUBLIC_URL and not sozlama.PAROL:
        sys.exit("PUBLIC_URL bor, PAROL yo'q: .env ga PAROL yozing")
    print(f"Trial Studio: {sozlama.PUBLIC_URL or f'http://127.0.0.1:{sozlama.PORT}'}", flush=True)
    uvicorn.run(app, host=sozlama.HOST, port=sozlama.PORT, log_level="warning")

