# Sozlamalar: .env faylidan yoki muhit o'zgaruvchisidan (muhit ustun)
import os
from pathlib import Path

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
_f = ROOT / ".env"
for _l in _f.read_text().splitlines() if _f.exists() else []:
    if "=" in _l and not _l.lstrip().startswith("#"):
        _k, _v = _l.split("=", 1)
        if _v.strip():
            os.environ.setdefault(_k.strip(), _v.strip().strip("\"'"))

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8787"))
PAROL = os.environ.get("PAROL", "")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")
GRADUATION = os.environ.get("GRADUATION", "MANUAL")
