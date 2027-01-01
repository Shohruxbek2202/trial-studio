#!/bin/sh
# Trial Studio'ni ishga tushirish: birinchi marta muhitni o'zi o'rnatadi, keyin brauzer manzilini chiqaradi
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "ffmpeg yo'q. Mac: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg"; exit 1; }
command -v uv >/dev/null || { echo "uv yo'q. O'rnatish: https://docs.astral.sh/uv/"; exit 1; }
[ -d .venv ] || uv venv --python 3.12
uv pip install -q -r requirements.txt
exec .venv/bin/python app.py
