# Trial Studio

Instagram reelslaringizdan boshi (hook'i) har xil variantlar yasaydi va ularni trial reels qilib joylaydi. Trial faqat obunachi bo'lmaganlarga ko'rinadi, shuning uchun qaysi boshlanish yaxshi ishlashini xavfsiz sinaysiz.

Hammasi o'zingizniki: o'z kompyuteringiz yoki serveringiz, o'z Instagram tokeningiz. Oraliq xizmat yo'q.

> **Birinchi versiya.** Variant yasash va video uchun ochiq havola sinalgan. Shu nusxada haqiqiy akkauntga trial joylash va Docker bilan serverga o'rnatish hali sinalmagan. Xato chiqsa, [Issues](https://github.com/Shohruxbek2202/trial-studio/issues) ga yozing (tokenni qo'ymang).

## Eng oson yo'l: Claude Code'ga bering

Claude Code'ni ochib yozing:

> https://github.com/Shohruxbek2202/trial-studio ni yuklab ol va menga o'rnatib ber. CLAUDE.md dagi tartib bo'yicha qil.

Claude o'rnatadi va ishga tushiradi. Siz faqat Instagram tokenini olib, paneldagi oynaga qo'yasiz (3-qadam).

## 1. Nima kerak

- Instagram professional akkaunt (Business yoki Creator) va unda trial reels ochiq bo'lishi. Tekshirish: Instagram ilovasida reels joylash oynasida «Trial» (Sinov) tugmasi bormi.
- Mac yoki Linux (Windows'da WSL). Bo'sh xotira 2 GB, disk 3 GB.
- Doim ishlab tursin desangiz: server (VPS, kamida 2 GB RAM) va unga ulangan domen. Vercel, Netlify va oddiy PHP hosting to'g'ri kelmaydi: video render uchun doim yoniq kompyuter kerak.

## 2. O'rnatish

```
git clone https://github.com/Shohruxbek2202/trial-studio
cd trial-studio
```

**Kompyuterda (sinab ko'rish uchun):**

```
brew install ffmpeg uv cloudflared
./run.sh
```

Brauzerda http://127.0.0.1:8787 ochiladi. Navbat faqat kompyuter yoniq va dastur ochiq paytda ishlaydi.

**Serverda (doim ishlaydi):** domen A yozuvi server IP'siga qaratilgan, 80 va 443-portlar ochiq, Docker o'rnatilgan bo'lsin.

```
cp .env.example .env      # DOMEN va PAROL ni yozing, PUBLIC_URL bo'sh qolsin
docker compose up -d --build
```

Panel `https://domeningiz` da ochiladi. Login maydoniga istalgan so'z, parolga .env dagi PAROL yoziladi.

## 3. Instagram tokenini olish

1. https://developers.facebook.com/apps ga kiring, **Create app** bosing, Instagram uchun ruxsat beradigan turini (Business) tanlang.
2. Ilova ichida: **Instagram → API setup with Instagram business login**.
3. Instagram akkauntingizni qo'shing. Ilova sizniki, akkaunt ham sizniki bo'lsa, odatda App Review kerak bo'lmaydi.
4. Akkaunt yonidagi **Generate token** ni bosing. Ruxsatlar: `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`.
5. Tokenni nusxalab, paneldagi **Instagram ulash** oynasiga qo'ying.

Token parol kabi maxfiy: chatga, Telegram'ga yoki Claude'ga yubormang. U 60 kun ishlaydi, dastur yoniq tursa haftada bir o'zi uzaytiradi.

Meta menyusi o'zgargan bo'lsa, rasmiy yo'riqnoma: https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/get-started

## 4. Ishlatish

1. Reels tanlang yoki «+ video yuklash». Asl fayl yaxshiroq: Instagram nusxasining sifati past.
2. Bir necha daqiqada 1–5 ta variant chiqadi: kuchli gapni boshiga qo'yish, qisqa variant, hook matni, jim boshini kesish, 1.1x tezlik.
3. Ko'rib chiqing, izohini to'g'rilang, yoqqanini belgilang.
4. «Trial'ga joylash»: navbatga (har 4, 8 yoki 24 soatda bittadan) yoki hammasini hozir.
5. «Natija» jadvalida ko'rishlarni solishtiring.

**Avto rejim.** Tepadagi «Avto» tugmasidan oraliqni tanlab, bir marta yoqasiz. Keyin dastur reelslaringizni ko'p ko'rilganidan boshlab o'zi oladi, variant yasaydi va har 4, 8 yoki 24 soatda bittadan o'zi trial qilib joylaydi. Bitta reelsning variantlari ketma-ket chiqmaydi, 3 tagacha reels navbatlashadi: bizning sinovda bir necha daqiqa oralab qo'yilgan variantlardan odatda faqat birinchisi ko'rilgan (sababi aniq emas). Har birini tasdiqlash so'ralmaydi. Standart holatda o'chiq, istalgan payt o'chirsa bo'ladi.

Birinchi videoda ovoz tanish modeli yuklanadi (taxminan 800 MB, bir marta).

## Bilib qo'ying

- Avto rejim o'chiq bo'lsa, faqat siz tasdiqlagan variantlar joylanadi.
- Ovoz o'zbek va rus tilida yaxshi yoziladi. Inglizcha videoda matn xato chiqadi va izohga tushadi: bunday reelslar bo'lsa, avto rejimni yoqmang.
- Xato chiqsa, navbat to'xtaydi va sababini yozadi. Xatoli qatorni o'chirsangiz, davom etadi.
- Standart holatda yaxshi ketgan trial'ni obunachilarga o'zingiz ochasiz. Instagram o'zi ochsin desangiz, .env da `GRADUATION=SS_PERFORMANCE`.
- Meta API orqali 24 soatda ko'pi bilan 50–100 ta post chegarasi bor (hujjatida ikkala raqam ham uchraydi). Yangi akkauntda kuniga 2–3 tadan boshlang.
- Boshiga qo'yiladigan gapni dastur raqam, savol va kuchli so'zlarga qarab tanlaydi. So'zlarni sohangizga moslash: `engine.py` dagi `KUCHLI`.
- Zaxira: `data/` papkasi. Unda token ham bor, hech kimga bermang.

Ovoz tanish: [GigaAM Multilingual](https://huggingface.co/istupakov/gigaam-multilingual-v2-onnx) (MIT), [onnx-asr](https://github.com/istupakov/onnx-asr). Shrift: Geologica (OFL).

Kod litsenziyasi: MIT.
