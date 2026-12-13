# Gerçek modeli bağlama — Mete için kurulum (tek sayfa)

Senin demo API'n (`apps/api`) aynen dursun — bu `serving/` klasörü, gerçek modeli
**HF Hub + ücretsiz CPU Space** üzerinden sunan, senin frontend'inin sözleşmesiyle
**birebir aynı** ayrı bir servis. Frontend sadece Space adresini çağıracak.

## Akış
```
Frontend  ─►  HF Space (serving/app.py, ücretsiz CPU)  ─►  model (HF Hub'dan)
```
- `olasilik` = P(oltalama), sınıf 1. `tahmin` = 1 eğer `olasilik >= eşik`.
- **Karar eşiği sunucuda** (meta.json, kalibre). Sen eşikle uğraşmazsın.
- Metin işleme (maskeleme) modelle birlikte repoda (`normalize.py`) — eğitimle birebir aynı.

## Levent'in adımı (model yükleme — zaten yapıldı/yapılacak)
Colab'da modeli HF Hub'a push eder → sana repo adını verir, ör. `leventkok/oltalama-tespiti-model`.
Yeniden eğitimde **aynı repoya** push edilir; **token ve adres değişmez**, sen hiçbir şey yapmazsın
(en fazla Space'i "Restart" edersin).

## Senin adımların (bir kez, ~10 dk)
1. huggingface.co → **New Space** → SDK: **Docker** → ücretsiz **CPU basic**.
2. `serving/` içindeki dosyaları Space repo'suna koy: `app.py`, `adapter.py`, `Dockerfile`,
   `requirements.txt`, `README.md`. (README'deki `---` başlık bloğu Space ayarı; kalsın.)
3. Space → **Settings**:
   - **Variables**: `MODEL_REPO_ID = leventkok/oltalama-tespiti-model`
   - **Secrets**: `HF_TOKEN = hf_...` (modeli okuyabilen token; repo özelse zorunlu)
4. Space otomatik derlenir. `GET /health` → `{"durum":"hazır"}` görünce hazır.
   İlk açılış/uykudan sonra ilk istek ~30-60 sn (model yükleniyor), sonrası hızlı.
5. Frontend'de API tabanını Space adresi yap: `https://<kullanıcı>-<space>.hf.space`
   Uçlar aynı: `POST /predict`, `GET /models`, `GET /health`, `GET /docs`.

## Yerelde deneme (istersen)
```bash
pip install -r serving/requirements.txt
export MODEL_REPO_ID=leventkok/oltalama-tespiti-model
export HF_TOKEN=hf_...
uvicorn app:app --app-dir serving --port 8000
# curl -X POST localhost:8000/predict -H "content-type: application/json" \
#   -d '{"kanal":"sms","metin":"Hesabınız kapanmak üzere hemen doğrulayın https://x.tr"}'
```

## Notlar
- **Varsayılan model: `berturk_lora` (E_birlesik)** — yerli gerçek testte en yüksek performans
  (PR-AUC 0.66 / ROC-AUC 0.77, e-postada 0.97). `requirements.txt` + `Dockerfile` zaten
  CPU torch + transformers kuruyor; ekstra bir şey yapmana gerek yok.
- CPU'da tek mesaj ~1-2 sn; uykudan sonra ilk istek ~30-60 sn (440MB model yükleniyor).
  Jüri/sunum öncesi bir istek atıp "ısıt". Anlık yanıt şartsa `tfidf_lr`'ye dönülebilir (torch'suz).
- **XAI (v2):** Şimdilik `en_etkili_tokenlar` boş gelebilir; UI boş durumu zaten karşılıyor.
  İleride `meta.json`'a SHAP∩LIME kelime→skor eklenince otomatik dolar.
- **Ücret:** CPU basic ücretsiz, kart yok. "Donanım yükselt"e basmadıkça ücret çıkmaz.
