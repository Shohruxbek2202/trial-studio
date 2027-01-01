# Navbat: tasdiqlangan variantlarni har N soatda bittadan joylaydi (data/navbat.json). Xato bo'lsa navbat to'xtaydi, o'zi qayta urinmaydi
import json, threading, time

from sozlama import DATA

F = DATA / "navbat.json"
QULF = threading.RLock()


def oqi():
    with QULF:
        return json.loads(F.read_text()) if F.exists() else []


def yoz(q):
    tmp = F.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, ensure_ascii=False))
    tmp.replace(F)


def qosh(ids, soat, hozir=None, avto=False):
    with QULF:
        q = oqi()
        bor = {x["id"] for x in q}
        t = max([hozir or time.time()] + [x["vaqt"] + soat * 3600 for x in q if x["holat"] == "kutmoqda"])
        for i in ids:
            if i not in bor:
                q.append({"id": i, "vaqt": t, "holat": "kutmoqda", "xabar": "", "avto": avto})
                t += soat * 3600
        yoz(q)
        return q


def ochir(vid):
    with QULF:
        yoz([x for x in oqi() if x["id"] != vid or x["holat"] == "joylanmoqda"])


def avto_ochir():
    with QULF:
        yoz([x for x in oqi() if not (x.get("avto") and x["holat"] == "kutmoqda")])


def belgila(vid, holat, xabar=""):
    with QULF:
        q = oqi()
        for x in q:
            if x["id"] == vid:
                x.update(holat=holat, xabar=xabar[:300])
        yoz([x for x in q if x["holat"] != "tayyor"])


def qayta_yondi():
    """ilova joylash o'rtasida o'chgan bo'lsa: chiqqan-chiqmagani noma'lum, takror joylamaslik uchun odam tekshiradi"""
    for x in oqi():
        if x["holat"] == "joylanmoqda":
            belgila(x["id"], "xato", "Ilova joylash paytida o'chgan. Instagram'da chiqqanini tekshiring, keyin navbatdan o'chiring")


def navbatdagi(hozir=None):
    q = oqi()
    if any(x["holat"] != "kutmoqda" for x in q):
        return None
    return next((x["id"] for x in q if x["vaqt"] <= (hozir or time.time())), None)
