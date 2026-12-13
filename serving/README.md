---
title: Türkçe Oltalama Tespiti API
emoji: 🎣
colorFrom: blue
colorTo: red
sdk: docker
app_port: 7860
pinned: false
---

# Türkçe Oltalama Tespiti — Servis API'si

Mete'nin arayüzünün çağırdığı FastAPI. Başlangıçta modeli HF Hub'dan indirir ve
eğitimdeki metin işlemeyle (normalize.py) birebir aynı şekilde tahmin üretir.

## Uçlar
- `GET /health` → `{durum, mod, model}`
- `GET /models` → sunulan model
- `POST /predict` → `{kanal, konu?, metin, model?}` gönder, tahmin al
- `POST /compare` → aynı mesaj, liste içinde tek sonuç
- `GET /demo/scenarios` → örnek mesajlar
- `GET /docs` → Swagger arayüzü

## Ortam değişkenleri (Space → Settings)
- `MODEL_REPO_ID` (variable): HF model reposu, ör. `leventkok/oltalama-tespiti-model`
- `HF_TOKEN` (secret): özel repo için okuma token'ı
- `CORS_ORIGINS` (variable): Vercel production/preview origin'leri virgülle ayırarak yazın; ör. `https://oltalama-tespiti.vercel.app,http://localhost:3000`

## /predict örnek yanıt
```json
{
  "model": "tfidf_lr", "tahmin": 1, "olasilik": 0.87, "karar_skoru": 0.87,
  "normalize_metin": "...[LINK]...", "en_etkili_tokenlar": [],
  "aciklama_yontemi": null, "sure_ms": 12, "mod": "real",
  "uyari": "Karar eşiği=0.66 (kalibre; gerçek değer meta.json'dan gelir). ..."
}
```
`olasilik` = P(oltalama), sınıf 1. `tahmin` = 1 (oltalama) eğer `olasilik >= eşik`.
