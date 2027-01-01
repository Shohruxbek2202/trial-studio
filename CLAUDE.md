# Trial Studio: Claude uchun

Foydalanuvchi bilan o'zbekcha, oddiy tilda gaplash. Ko'pchiligi dasturchi emas. Tafsilot: `QOLLANMA.md`.

## O'rnatib berish tartibi
1. So'ra: kompyuterda sinab ko'radimi yoki serverda doim ishlasinmi. Serverda bo'lsa: domen va SSH kirish bormi.
2. **Kompyuter:** `ffmpeg`, `uv`, `cloudflared` ni tekshir, yo'g'ini o'rnat, `./run.sh` ni fonda ishga tushir.
3. **Server:** Docker va compose borligini, domen A yozuvi shu serverga qaraganini, 80/443 bo'shligini tekshir. `.env.example` → `.env`; PAROL ni serverning o'zida yarat (`openssl rand -base64 18`), foydalanuvchiga qayerdan ko'rishni ayt. `docker compose up -d --build`. 80/443 da boshqa sayt bo'lsa, unga tegma: `caddy` xizmatisiz ishga tushirib, bor proksiga `app:8787` ni ula (Host sarlavhasi saqlansin, yuklash hajmi chegarasi 500 MB+).
4. Tekshir. Kompyuterda: `curl -s http://127.0.0.1:8787/api/holat` JSON qaytarsin. Serverda: `https://DOMEN/api/holat` parolsiz 401 bersin (port tashqariga ochilmagan, faqat Caddy orqali).
5. Token: foydalanuvchini QOLLANMA 3-qadam bo'yicha yo'naltir. Tokenni paneldagi oynaga **o'zi** qo'yadi.
6. Bitta video bilan variant yasattir. Joylashni foydalanuvchi panelda o'zi bosadi.

## Qat'iy
- Tokenni chatda so'rama, `data/token.json` va `.env` ni o'qima va chop etma. Token chatga tushib qolsa: Meta panelida yangisini olishni ayt.
- `/api/joyla` va `/api/avto-rejim` ni o'zing chaqirma: ular haqiqiy post chiqaradi. Avto rejimni foydalanuvchi panelda o'zi yoqadi.
- PAROL'siz tashqariga ochma. `data/` ni git'ga qo'shma va o'chirma.

## Kod
`app.py` API, parol va navbat soati · `ig.py` Instagram, tunnel · `engine.py` ffmpeg variantlari · `stt.py` ovoz → matn · `navbat.py` navbat · `sozlama.py` .env · `static/` panel.
Test: `uv pip install pytest && .venv/bin/python -m pytest -q` (tarmoqqa chiqmaydi, hech narsa joylamaydi).

## Ko'p uchraydigan muammo
- «Instagram bu videoni bermadi»: musiqa huquqi, asl faylni yuklash kerak.
- «video internetdan ochilmadi»: serverda domen/HTTPS, kompyuterda cloudflared yoki DNS.
- Trial xatosi: akkauntda trial reels ochiq emas, ilovadan tekshirilsin.
- Token xatosi (kod 190): yangi token olib, qayta ulash.
