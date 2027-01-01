# Dvigatel va joylash testlari: 6 s sinov video (lavfi), har tur render; Instagram mock.
import json, re, subprocess, sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import engine, ig, navbat, sozlama, stt

WORDS = [{"w": w, "s": s, "e": s + 0.4} for w, s in
         [("Salom", 0.5), ("dunyo.", 1.0), ("Bu", 2.0), ("sinov", 2.5), ("gap", 3.0), ("Oxirgi", 4.5), ("gap.", 5.0)]]


@pytest.fixture(scope="module")
def src(tmp_path_factory):
    p = tmp_path_factory.mktemp("s") / "t.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=540x960:rate=30:duration=6",
                    "-f", "lavfi", "-i", "sine=frequency=300:duration=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(p)], check=True)
    return p


def lufs(f):
    r = subprocess.run(["ffmpeg", "-i", str(f), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


def test_gaplar():
    g = engine.gaplar(WORDS)
    assert [x["matn"] for x in g] == ["Salom dunyo.", "Bu sinov gap", "Oxirgi gap."]  # 3.4→4.5 pauza >0.6


CASES = [("cold_open", {"gap_i": 1}), ("qisqa", {"gaplar": [0]}), ("hook_matn", {"matn": "Bu juda muhim hook matni"}),
         ("bosh_kes", {}), ("tezlik", {"k": 1.1}), (["cold_open", "hook_matn"], {"gap_i": 0, "matn": "Salom"})]


@pytest.mark.parametrize("tur,param", CASES)
def test_render(src, tmp_path, tur, param):
    info, gp = engine.probe(src), engine.gaplar(WORDS)
    out = tmp_path / "o.mp4"
    m = engine.render(src, out, tur, param, gp, info)
    o = engine.probe(out)
    assert (o["w"], o["h"]) == (info["w"], info["h"])
    assert abs(o["davomiylik"] - m["kutilgan"]) <= 0.3
    assert abs(lufs(out) + 14) <= 1.5


def test_joyla_mock(tmp_path, monkeypatch):
    monkeypatch.setattr(ig, "DATA", tmp_path); monkeypatch.setattr(ig, "PUB", tmp_path / "pub")
    mp4 = tmp_path / "a.mp4"; mp4.write_bytes(b"x")
    calls = []

    class C:
        def post(self, path, **kw):
            calls.append((path, kw)); return {"id": "cr1" if path.endswith("/media") else "m1"}

        def get(self, path, **kw): return {"status_code": "FINISHED"}
    monkeypatch.setattr(sozlama, "PUBLIC_URL", "https://men.uz")
    res = ig.joyla([("v1", mp4, "izoh")], C(), "U1", head=lambda u: True, sleep=lambda s: None)
    assert res[0]["media_id"] == "m1" and not list((tmp_path / "pub").iterdir())
    kw = calls[0][1]
    assert kw["media_type"] == "REELS" and "graduation_strategy" in kw["trial_params"]
    assert kw["video_url"].startswith("https://men.uz/pub/")
    assert (tmp_path / "joylangan.jsonl").exists()


def test_joyla_tasdiqsiz():
    from fastapi.testclient import TestClient
    import app
    r = TestClient(app.app, base_url="http://localhost").post("/api/joyla", json={"variantlar": ["x"]})
    assert r.status_code == 400


def test_host_ok():
    assert ig.host_ok("https://scontent.cdninstagram.com/a.jpg") and not ig.host_ok("https://evil.com/a.jpg")
    assert not ig.host_ok("http://x.fbcdn.net/a")


def test_avto_reja():
    gp = [{"i": i, "s": i * 3.0, "e": i * 3.0 + 2.5, "matn": m} for i, m in enumerate([
        "Salom bugun gaplashamiz.", "Bu oddiy gap edi xolos.", "Aslida 15 ming, sizga 12 ga beraman.",
        "Nega mijoz qaytib kelmaydi?", "Yana bir gap bor bu yerda.", "Obuna bo'ling."])]
    plan = engine.avto(gp, 40.0, "izoh")
    turlar = [t for t, _, _ in plan]
    assert turlar[0] == ["cold_open", "bosh_kes"] and plan[0][1]["gap_i"] in (2, 3)
    assert ["qisqa"] in turlar and any("hook_matn" in t for t in turlar)
    assert plan[[i for i, t in enumerate(turlar) if "hook_matn" in t][0]][1]["matn"].endswith("?")
    assert engine.avto([], 10.0) == [(["tezlik"], {"k": 1.1}, "")]


def test_kirish(monkeypatch):
    from fastapi.testclient import TestClient
    import app
    lok, tash = TestClient(app.app, base_url="http://localhost"), TestClient(app.app, base_url="http://men.uz")
    assert lok.get("/api/holat").status_code == 200 and tash.get("/api/holat").status_code == 403
    assert lok.post("/api/joyla", json={}, headers={"origin": "https://evil.com"}).status_code == 403
    monkeypatch.setattr(sozlama, "PAROL", "sir")
    assert lok.get("/api/holat").status_code == 401 and tash.get("/api/holat", auth=("x", "yolgon")).status_code == 401
    assert tash.get("/api/holat", auth=("x", "sir")).status_code == 200
    assert tash.get("/pub/yoq.mp4").status_code == 404  # parolsiz ochiq, lekin ro'yxat ham, fayl ham yo'q
    assert tash.post("/api/source/a", json={"local_path": "/etc/passwd"}, auth=("x", "sir")).status_code == 400


def test_navbat(tmp_path, monkeypatch):
    monkeypatch.setattr(navbat, "F", tmp_path / "n.json")
    navbat.qosh(["a", "b"], 4, hozir=1000)
    navbat.qosh(["b", "c"], 4, hozir=1000)
    assert [(x["id"], x["vaqt"]) for x in navbat.oqi()] == [("a", 1000), ("b", 15400), ("c", 29800)]
    assert navbat.navbatdagi(1000) == "a"
    navbat.belgila("a", "joylanmoqda")
    assert navbat.navbatdagi(99999) is None  # biri ketayotganda ikkinchisi boshlanmaydi
    navbat.qayta_yondi()
    assert navbat.oqi()[0]["holat"] == "xato" and navbat.navbatdagi(99999) is None
    navbat.ochir("a")
    assert navbat.navbatdagi(15400) == "b"


def test_sozlar():
    w = stt.sozlar(["▁Sal", "om", ".", "▁bu", "gun"], [0.0, 0.2, 0.4, 0.45, 0.6], 1.0, 3.0)
    assert [x["w"] for x in w] == ["Salom.", "bugun"] and w[0]["s"] == 1.0 and w[0]["e"] <= w[1]["s"]


def test_token(tmp_path, monkeypatch):
    monkeypatch.setattr(ig, "TOKEN", tmp_path / "t.json"); monkeypatch.setattr(ig, "DATA", tmp_path)
    monkeypatch.setattr(ig.Client, "_so", lambda self, u, p, q: {"user_id": 7, "username": "men"} if p == "me" else {"access_token": "yangi"})
    assert ig.ula(" eski ") == "men" and ig.hisob()["token"] == "eski" and (tmp_path / "t.json").stat().st_mode & 0o77 == 0
    ig.token_yangila(); assert ig.hisob()["token"] == "eski"  # hali yangi, tegilmaydi
    ig._saqla({**ig.hisob(), "yangilangan": 0}); ig.token_yangila(); assert ig.hisob()["token"] == "yangi"


def test_avto_rejim(tmp_path, monkeypatch):
    import app
    from fastapi.testclient import TestClient
    (tmp_path / "out").mkdir()
    monkeypatch.setattr(app, "DATA", tmp_path); monkeypatch.setattr(navbat, "F", tmp_path / "n.json")
    u = "https://a.cdninstagram.com/v.mp4"
    monkeypatch.setattr(app, "get_reels", lambda y=0: [{"id": "a", "views": 5, "media_url": u}, {"id": "b", "views": 9, "media_url": u}, {"id": "c", "views": 99}, {"id": "x", "views": 50, "media_url": u}])
    monkeypatch.setattr(app, "source_sync", lambda s, b: None)
    c = TestClient(app.app, base_url="http://localhost")
    assert c.get("/api/avto-rejim").json() == {"soat": 0}  # standart o'chiq
    assert c.post("/api/avto-rejim", json={"soat": 8}).status_code == 400 and app.avto_oqi()["soat"] == 0
    assert c.post("/api/avto-rejim", json={"soat": 8, "tasdiq": True}).status_code == 200

    (tmp_path / "joylangan.jsonl").write_text(json.dumps({"vaqt": app.time.strftime("%Y-%m-%d %H:%M"), "media_id": "1", "variant": "v"}) + "\n")

    def job(s, p):
        if s == "x": raise RuntimeError("ovoz yo'q")
        return {"variantlar": [s + "1", s + "2"] + (["b3"] if s == "b" else [])}
    monkeypatch.setattr(app, "avto_job", job)
    app.avto_tola(None)
    assert app.avto_oqi()["otkazilgan"] == ["x"] and app.avto_oqi()["soat"] == 8  # buzug'i o'tkazildi, c ning videosi yo'q
    q = navbat.oqi()
    assert [x["id"] for x in q] == ["b1", "a1", "b2", "a2", "b3"]  # ko'p ko'rilgani oldin, variantlar aralash
    assert q[0]["vaqt"] > app.time.time() + 7.9 * 3600  # oxirgi joylashdan 8 soat keyin
    navbat.qosh(["qolda"], 4)
    c.post("/api/avto-rejim", json={"soat": 0})
    assert [x["id"] for x in navbat.oqi()] == ["qolda"]  # o'chirilganda faqat avto navbat ketadi
