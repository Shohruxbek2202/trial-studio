# Trial Studio dvigateli: ffprobe, gaplarga bo'lish, variant (cold_open/qisqa/hook_matn/bosh_kes/tezlik) renderi.
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
FONT = ROOT / "static/fonts/Geologica-Bold.ttf"
TURLAR = {"cold_open", "qisqa", "hook_matn", "bosh_kes", "tezlik"}


def run(cmd):
    if cmd[0] == "ffmpeg":  # past ustuvorlik + 4 oqim: render paytida kompyuter qotmasin
        cmd = [*(["nice", "-n", "15"] if shutil.which("nice") else []), "ffmpeg", "-threads", "4", *cmd[1:]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg xato: " + r.stderr.strip()[-400:])
    return r.stderr


def probe(f):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(f)], text=True))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    n, m = v["r_frame_rate"].split("/")
    fps = float(n) / float(m or 1)
    dur = float(d["format"]["duration"])
    br = int(d["format"].get("bit_rate") or 0)
    o = {"w": v["width"], "h": v["height"], "fps": round(fps, 2), "davomiylik": round(dur, 2), "bitrate": br,
         "audio": any(s["codec_type"] == "audio" for s in d["streams"])}
    if min(o["w"], o["h"]) < 1080:
        o["ogohlantirish"] = "Video 1080p dan past: asl faylni yuklasangiz, sifat yaxshi chiqadi"
    return o


def gaplar(words):
    """so'zlar [{w,s,e}] → gaplar [{i,s,e,matn}]: .?! yoki >0.6 s pauzada bo'linadi"""
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        end = re.search(r"[.?!…]$", w["w"].strip()) or (k + 1 < len(words) and words[k + 1]["s"] - w["e"] > 0.6) or k + 1 == len(words)
        if end:
            out.append({"i": len(out), "s": cur[0]["s"], "e": cur[-1]["e"], "matn": " ".join(x["w"] for x in cur),
                        "ss": [x["s"] for x in cur]})
            cur = []
    return out


def hook_png(matn, W, H, yol):
    """laym fonli ikki qatorgacha matn, shaffof PNG"""
    dummy = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    for fs in range(int(W * 0.075), int(W * 0.035), -2):
        font = ImageFont.truetype(str(FONT), fs)
        lines, cur = [], ""
        for w in matn.split():
            t = (cur + " " + w).strip()
            if dummy.textlength(t, font=font) <= W * 0.8 or not cur:
                cur = t
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= 2 and max(dummy.textlength(l, font=font) for l in lines) <= W * 0.8:
            break
    pad = int(fs * 0.4)
    lw = [dummy.textlength(l, font=font) for l in lines]
    bw, lh = int(max(lw) + pad * 2), int(fs * 1.25)
    img = Image.new("RGBA", (bw, lh * len(lines) + pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, bw, img.height], radius=int(fs * 0.3), fill=(200, 255, 61, 255))
    for k, l in enumerate(lines):
        d.text((bw / 2, pad / 2 + lh * k + lh / 2), l, font=font, fill=(28, 28, 28, 255), anchor="mm")
    img.save(yol)


# kesimdagi «vush» tovushi: ffmpeg o'zi yasaydi (tayyor fayl yo'q, mualliflik huquqi masalasi ham yo'q)
WHOOSH = ["-f", "lavfi", "-t", "0.45", "-i",
          "anoisesrc=color=pink:amplitude=0.9:sample_rate=48000,highpass=f=500,lowpass=f=6000,afade=t=in:d=0.08:curve=exp,afade=t=out:st=0.08:d=0.37:curve=exp"]

# cold open uchun «kuchli» so'zlar: o'z sohangizga moslang
KUCHLI = ("nega", "qanday", "eng", "hech", "xato", "sir", "pul", "ming", "foiz", "mijoz", "sotuv", "bepul", "yo'q", "aslida")


def ball(g, i, n):
    """gapning cold open bo'lishga yaroqliligi: raqam, iqtibos, savol, kuchli so'z; 3–14 so'z, 1.2–6 s"""
    m, w, d = g["matn"].lower(), len(g["matn"].split()), g["e"] - g["s"]
    if not (3 <= w <= 14 and 1.2 <= d <= 6) or i in (0, n - 1):
        return -1
    return (3 * bool(re.search(r"\d", m)) + 2 * bool(re.search(r"[«»\"“”]", m)) + 2 * m.rstrip().endswith("?")
            + sum(k in m for k in KUCHLI) + (1 if 0.2 < i / n < 0.8 else 0))


def avto(gp, D, izoh=""):
    """faqat gaplardan → yasaladigan variantlar [(tur, param, izoh)]; foydalanuvchi hech narsa tanlamaydi"""
    n = len(gp)
    top = sorted((i for i in range(n) if ball(gp[i], i, n) >= 0), key=lambda i: -ball(gp[i], i, n))
    out = [(["cold_open", "bosh_kes"], {"gap_i": i}, f"«{gp[i]['matn']}»\n\n{izoh}".strip()) for i in top[:2]]
    if D > 30 and len(top) >= 2:
        out.append((["qisqa"], {"gaplar": sorted({0, *top[:3]}), "cta_oxirgi": True}, izoh))
    if n:
        sav = next((gp[i]["matn"] for i in top if gp[i]["matn"].rstrip().endswith("?")), gp[0]["matn"])
        out.append((["hook_matn", "bosh_kes"], {"matn": " ".join(sav.split()[:7])}, izoh))
    out.append((["bosh_kes", "tezlik"] if n else ["tezlik"], {"k": 1.1}, izoh))
    return out


def reja(tur, param, gp, info):
    """→ (segmentlar [(s,e)], kesimlar [t]) manba soniyalarida"""
    D, p = info["davomiylik"], param
    if "qisqa" in tur:
        idx = sorted(set(p.get("gaplar", [])) | ({len(gp) - 1} if p.get("cta_oxirgi", True) and gp else set()))
        raw = [(max(0, gp[i]["s"] - 0.08), min(D, gp[i]["e"] + 0.25)) for i in idx]
        segs = []
        for s, e in raw:
            if segs and s - segs[-1][1] < 0.3:
                segs[-1] = (segs[-1][0], max(e, segs[-1][1]))
            else:
                segs.append((s, e))
    else:
        start = 0.0
        if "bosh_kes" in tur and gp:
            start = max(0.0, gp[0]["s"] - 0.1)
        segs = [(start, D)]
        if "cold_open" in tur:
            g = gp[p["gap_i"]]
            s0, e0 = max(0, g["s"] - 0.08), min(D, g["e"] + 0.25)
            ss = g.get("ss") or [g["s"]]
            # kuydirilgan subtitr qo'shni gapni ko'rsatmasin: video 2-so'zdan boshlanadi, oxirgi so'zda to'xtaydi (ovoz to'liq)
            vs, ve = min(ss[min(1, len(ss) - 1)] + 0.05, e0), min(ss[-1] + 0.05, e0)
            segs.insert(0, (s0, e0, max(s0, vs), max(vs, ve) if ve > vs else min(vs + 0.04, e0)))
    cuts, t = [], 0.0
    for sg in segs[:-1]:
        t += sg[1] - sg[0]
        cuts.append(t)
    return segs, cuts


def graf(segs, cuts, tur, param, info, png, audio_only=False, loud=None):
    k = float(param.get("k", 1.1)) if "tezlik" in tur else 1.0
    n, W, H, ch = len(segs), info["w"], info["h"], []
    for i, sg in enumerate(segs):
        s, e = sg[:2]
        if not audio_only:
            if len(sg) == 4:  # muzlatilgan bosh/oxir
                vs, ve = sg[2:]
                ch.append(f"[0:v]trim={vs:.3f}:{ve:.3f},setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration={vs - s:.3f}"
                          f":stop_mode=clone:stop_duration={e - ve:.3f},trim=0:{e - s:.3f}[v{i}]")
            else:
                ch.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}]")
        ch.append(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}]")
    ins = "".join(f"[v{i}][a{i}]" if not audio_only else f"[a{i}]" for i in range(n))
    ch.append(f"{ins}concat=n={n}:v={0 if audio_only else 1}:a=1{'' if audio_only else '[vc]'}[ac]")
    vl = "vc"
    if not audio_only:
        if "hook_matn" in tur:
            z = f"1+0.06*min(t\\,2)/2"
            ch.append(f"[{vl}]scale=w='trunc({W}*({z})/2)*2':h='trunc({H}*({z})/2)*2':eval=frame,crop={W}:{H},setsar=1[vz]")
            ch.append("[2:v]format=rgba,scale=w='trunc(iw*(0.9+0.1*min(t/0.25\\,1))/2)*2':h=-2:eval=frame[hk]")
            ch.append(f"[vz][hk]overlay=x='(W-w)/2':y='{H}*0.22-h/2':enable='lt(t,3)':eof_action=pass[vh]")
            vl = "vh"
        if k != 1.0:
            ch.append(f"[{vl}]setpts=PTS/{k}[vs]"); vl = "vs"
    al = "ac"
    if k != 1.0:
        ch.append(f"[{al}]atempo={k}[at]"); al = "at"
    if cuts:
        ch.append(f"[{al}]anull[main]")
        ws = "".join(f"[w{i}]" for i in range(len(cuts)))
        ch.append(f"[1:a]asplit={len(cuts)}{ws}" if len(cuts) > 1 else "[1:a]anull[w0]")
        for i, c in enumerate(cuts):
            ch.append(f"[w{i}]adelay={int(max(0, c / k - 0.07) * 1000)}:all=1,volume=-16dB[x{i}]")
        xs = "".join(f"[x{i}]" for i in range(len(cuts)))
        ch.append(f"[main]{xs}amix=inputs={1 + len(cuts)}:normalize=0:duration=first[mix]"); al = "mix"
    ln = "loudnorm=I=-14:LRA=11:TP=-2"
    if loud:
        ln += (f":measured_I={loud['input_i']}:measured_LRA={loud['input_lra']}:measured_TP={loud['input_tp']}"
               f":measured_thresh={loud['input_thresh']}:offset={loud['target_offset']}:linear=true")
    if audio_only:
        ln += ":print_format=json"
    ch.append(f"[{al}]{ln}[aout]")
    return ";".join(ch), vl, k


def render(src, out, tur, param, gp, info):
    """bitta variant: manba + tur(lar) → out.mp4; qaytaradi meta"""
    tur = [tur] if isinstance(tur, str) else list(tur)
    assert tur and set(tur) <= TURLAR, f"noma'lum tur: {tur}"
    if "cold_open" in tur:
        assert "gap_i" in param and 0 <= param["gap_i"] < len(gp), "gap_i kerak"
    if "qisqa" in tur:
        assert param.get("gaplar"), "gaplar kerak"
    if "hook_matn" in tur:
        assert param.get("matn", "").strip(), "matn kerak"
    if (set(tur) & {"cold_open", "bosh_kes", "qisqa"}) and not gp:
        raise AssertionError("avval «Matnga aylantir» kerak")
    if not info["audio"]:
        raise RuntimeError("videoda ovoz yo'q, variantlar gapga qarab kesiladi")
    segs, cuts = reja(tur, param, gp, info)
    fps = min(info["fps"], 30)
    with tempfile.TemporaryDirectory() as tmp:
        png = f"{tmp}/hook.png"
        if "hook_matn" in tur:
            hook_png(param["matn"], info["w"], info["h"], png)

        def inputs():
            c = ["-i", str(src), *WHOOSH]
            if "hook_matn" in tur:
                c += ["-loop", "1", "-t", "3.5", "-i", png]
            return c
        g, _, _ = graf(segs, cuts, tur, param, info, png, audio_only=True)
        log = run(["ffmpeg", "-hide_banner", "-y", *inputs(), "-filter_complex", g, "-map", "[aout]", "-f", "null", "-"])
        loud = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", log, re.S).group(0))
        g, vl, k = graf(segs, cuts, tur, param, info, png, loud=loud)

        def enc(vc):
            run(["ffmpeg", "-v", "error", "-y", *inputs(), "-filter_complex", g, "-map", f"[{vl}]", "-map", "[aout]",
                 *vc, "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", f"{fps:g}", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                 "-movflags", "+faststart", str(out)])
        try:
            if sys.platform != "darwin":
                raise RuntimeError
            # Mac apparat enkoderi: sifati x264 crf17 ga yaqin, ancha tez
            enc(["-c:v", "h264_videotoolbox", "-q:v", "70"])
            if os.path.getsize(out) > 95 * 1024 * 1024:
                enc(["-c:v", "h264_videotoolbox", "-q:v", "60"])
        except RuntimeError:  # server yoki VideoToolbox band
            enc(["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-maxrate", "20M", "-bufsize", "40M"])
    o = probe(out)
    return {"tur": tur, "param": param, "davomiylik": o["davomiylik"], "w": o["w"], "h": o["h"], "bitrate": o["bitrate"],
            "kutilgan": round(sum(sg[1] - sg[0] for sg in segs) / k, 2)}
