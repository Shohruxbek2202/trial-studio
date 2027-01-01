# Ovoz → so'zlar JSON [{w,s,e}]. Model (GigaAM Multilingual, MIT) birinchi marta o'zi yuklanadi; alohida jarayon, tugagach xotira bo'shaydi
import json, subprocess, sys, tempfile

MODEL = "gigaam-multilingual-v2-e2e-rnnt"

LOTIN = str.maketrans({"ç": "ch", "ş": "sh", "ğ": "g'", "ö": "o'", "Ç": "Ch", "Ş": "Sh", "Ğ": "G'", "Ö": "O'"})  # o'zbek lotiniga


def sozlar(tokens, vaqt, boshi, oxiri):
    """model bo'laklari → so'zlar; yangi so'z bo'sh joy (yoki ▁) bilan boshlanadi"""
    out = []
    for t, v in zip(tokens, vaqt):
        toza = t.replace("▁", " ").translate(LOTIN)
        if not out or toza.startswith(" "):
            out.append({"w": "", "s": round(boshi + v, 2), "e": 0})
        out[-1]["w"] += toza.strip()
        out[-1]["e"] = round(boshi + v + 0.12, 2)
    out = [w for w in out if w["w"]]
    for a, b in zip(out, out[1:]):  # tugash vaqti taxminiy: keyingi so'zgacha, lekin 0.35 s dan ko'p emas
        a["e"] = round(max(a["s"], min(b["s"], a["e"] + 0.35)), 2)
    if out:
        out[-1]["e"] = round(max(out[-1]["e"], min(oxiri, out[-1]["e"] + 0.35)), 2)
    return out


def main(video):
    import onnx_asr
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav.name], check=True)
        m = onnx_asr.load_model(MODEL, quantization="int8").with_vad(onnx_asr.load_vad("silero")).with_timestamps()
        return [w for g in m.recognize(wav.name) for w in sozlar(g.tokens, g.timestamps, g.start, g.end)]


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), ensure_ascii=False))
