# Gerçek model API'si CANLI — Mete için (frontend bağlama)

Model artık gerçek, canlı bir API'de çalışıyor (Render, ücretsiz). **Sen hiçbir şey
kurmuyorsun** — sadece frontend'i bu adrese yönelt.

## Nasıl çalışıyor (anlaman gerekenler)
- **Akış: Arayüz → Render'daki API → model.** Kullanıcı mesajı yazar, arayüz API'ye yollar,
  API cevabı döner. Model Render'da çalışır; HF Hub yalnızca modelin durduğu depo.
- **API bir mesajı şöyle işler (hepsi sunucuda, senin derdin değil):** ham metni *maskeler*
  (link/telefon/e-posta → `[LINK]`/`[TELEFON]`/`[EPOSTA]`) → *modele* verir → *P(oltalama)*
  olasılığını üretir → *kalibre eşikle* 0/1 karara çevirir. Sen ham mesajı yollarsın;
  maskeleme + model + eşik işini API yapar.
- **İki kanal var: `sms` ve `email`** (e-postada ayrıca `konu` yollayabilirsin). Model ikisini de bilir.
- **Yanıtta işine yarayan iki alan:** `tahmin` (1=oltalama, 0=meşru) ve `olasilik`
  (oltalama olma olasılığı, 0–1). Gerisi ek/bağlam bilgisi.
- **Sunulan model `tfidf_lr`** (hızlı, kararları kalibreli). `berturk_lora` sıralama
  metriklerinde daha yüksek ve **raporun manşet modeli**, ama olasılıkları doymuş olduğu
  için canlı tek-mesaj kararına uygun değil — o yüzden servis tfidf_lr ile.
- **Senin dünyan sadece frontend:** backend, model, eşik, deploy, token — hepsi hazır ve
  çalışıyor. Sen yalnızca arayüzü bu API'ye bağlarsın.

## Canlı API
```
https://oltalama-tespiti-api.onrender.com
```
Uçlar senin sözleşmenle birebir aynı:
- `GET  /health`  → `{"durum":"hazır","mod":"real","model":"tfidf_lr"}`
- `GET  /models`
- `POST /predict` → gövde: `{"kanal":"sms"|"email","konu":"..."?,"metin":"..."}`
- `POST /compare`
- `GET  /docs`    → Swagger (tarayıcıda deneyebilirsin)

## /predict yanıtı (senin PredictionResponse'unla aynı)
```json
{"model":"tfidf_lr","tahmin":1,"olasilik":0.87,"karar_skoru":0.87,
 "normalize_metin":"...[LINK]...","en_etkili_tokenlar":[],"aciklama_yontemi":null,
 "sure_ms":12,"mod":"real","uyari":"Karar eşiği=0.66 (kalibre). ..."}
```
`olasilik` = P(oltalama). `tahmin` = 1 (oltalama) eğer `olasilik >= eşik`. Eşik sunucuda.

## Senin tek işin
Frontend'de API tabanını bu adres yap (ör. `apps/web/.env`):
```
NEXT_PUBLIC_API_BASE=https://oltalama-tespiti-api.onrender.com
```
CORS açık (`*`), doğrudan çağırabilirsin. Mevcut demo akışın aynen çalışmalı.

## Bilinmesi gerekenler
- **Ücretsiz katman uyur:** ~15 dk istek gelmezse servis uykuya geçer; uykudan ilk
  istek ~30-60 sn (soğuk başlatma), sonrası hızlı. Sunum/jüri öncesi bir istek atıp "ısıt".
- **Model:** demo'da `tfidf_lr` (kalibreli kararlar, hızlı). `berturk_lora` sıralama
  metriklerinde daha yüksek ve **raporun manşet modeli**; ama olasılıkları doymuş olduğu
  için canlı tek-mesaj kararına uygun değil. Servis tfidf_lr ile, rapor berturk_lora ile.
- **XAI (v2):** `en_etkili_tokenlar` şimdilik boş gelebilir; boş durumu UI zaten karşılıyor.
- Yeniden eğitimde model aynı HF repo'ya push edilir; API otomatik aynı adreste kalır,
  sen bir şey değiştirmezsin.
