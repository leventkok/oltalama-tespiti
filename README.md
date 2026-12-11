# Türkçe Oltalama Tespiti — Açıklanabilir Yapay Zekâ

Bitirme projesi ve TÜBİTAK 2209-A. Ekip: Levent (model + XAI), Bircan (veri), Metehan (arayüz).
Tüm kurallar **Veri Kontratı ve Ortak Çalışma Belgesi**'ndedir; bu README yalnızca komutları listeler.
Takvim: 9–22 Aralık 2026 (14 gün).

## Kurulum

```bash
git clone <depo> && cd oltalama-tespiti
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # API anahtarlarını doldurun
```

Ham ve işlenmiş veri depoda değil, ortak Drive klasöründe durur. `data/` altındaki klasörleri
Drive'dan eşitleyin.

## Klasörler

```text
scripts/   Bircan — veri hattı        src/      Levent — eğitim ve XAI
configs/   deney matrisi, altın test özeti
data/      raw · interim · processed · splits · reports  (depoya girmez)
results/   metrik JSON'ları, ozet.csv     predictions/  tahmin dosyaları     models/  ağırlıklar
```

## Sentetik üretim yolu (v1.3)

API faturalandırması yerine sentetik veri sohbet ekranlarında, hazır paketlerle üretilir:
[docs/sohbet_uretim_talimati.md](docs/sohbet_uretim_talimati.md). Paketler `sohbet/paketler/<kişi>/` altında;
cevaplar Drive'da toplanır ve `python scripts/sohbet_paketi.py kontrol --cevaplar <klasör>` ile denetlenir.
`generate.py` (API yolu) ileride faturalandırma açılırsa aynı veriyi otomatik üretmek için duruyor.

## Bircan — veri hattı (gün sırasıyla)

| Gün | Komut |
| --- | --- |
| 2 | `python scripts/preprocess.py table --input data/raw/olta_tr/<dosya> --kaynak olta_tr --metin-sutun <..> --etiket-sutun <..> --pozitif <..> --konu-sutun <..> --kanal email --out data/processed/olta_tr.jsonl` |
| 2 | `python scripts/preprocess.py table --input data/raw/uci/trspam.csv --kaynak uci_spam ... --kanal email --spam-incelemeye --out data/interim/uci_ham.jsonl` (aynısı `turkish_sms`, `--kanal sms`) |
| 3 | `python scripts/make_scenarios.py` → `python scripts/generate.py --limit 10` (pilot) |
| 4 | `python scripts/generate.py` (tamamı; yarıda kalırsa aynı komut kaldığı yerden devam eder) |
| 5 | `python scripts/preprocess.py real --input data/raw/real/etiketleme.csv` → `python scripts/lock_golden.py --input data/interim/real.jsonl data/interim/uci_ham.jsonl data/interim/turkish_sms_ham.jsonl` |
| 6 | `python scripts/preprocess.py synth` → `python scripts/dedupe.py --input data/interim/synth_clean.jsonl --karsi data/processed/golden_test.jsonl --out data/processed/synth_all.jsonl` → `python scripts/leak_test.py --gercek data/processed/real_pool.jsonl --sentetik data/processed/synth_all.jsonl` |
| 7 | `python scripts/split.py` → `python scripts/validate.py data/processed/*.jsonl data/splits/*.jsonl` |
| 8 | Gerçek tohumlu varyantlar (kontrat v1.3): `python scripts/tohum_senaryolari.py --input data/processed/golden_test.jsonl data/processed/real_pool.jsonl` → `python scripts/generate.py --tohum --varyant 5` → `python scripts/preprocess.py synth --raw-dir data/raw/synth_tohum --senaryolar data/tohum_scenarios.csv --id-onek TOH --out data/processed/synth_tohum.jsonl` |
| 9 | `python scripts/kfold_hazirla.py` → D1cv / D6 katları (`data/splits/cv/`) ve `FINAL_train/val` |

Kontrat v1.3 bölme kuralı: gerçek oltalama mesajlarının **tamamı** altın teste girer (`lock_golden.py` varsayılanı).
Tohumlu varyantların kaynağı altın testte olduğu için `synth_tohum.jsonl` **yalnızca** D6 ve FINAL'de kullanılır;
D2–D5'e, `synth_all.jsonl`'a veya `dedupe.py` girdisine karıştırılmaz.

Notlar:
- Dış setlerin sütun adlarını önce `pandas.read_csv(...).head()` ile kontrol edin. OLTA-TR'de görülen
  yeni yer tutucuları `scripts/normalize.py` içindeki `TAKMA_ADLAR`'a ve `data/README.md`'ye ekleyin.
- UCI ve TurkishSMSCollection'daki "spam" satırları çoğunlukla reklamdır. `--spam-incelemeye` bunları
  `data/interim/<kaynak>_spam_inceleme.csv` dosyasına ayırır. Gerçekten oltalama olanlar elle
  etiketleme tablosuna (`data/raw/real/etiketleme.csv`) taşınır; meşru (ham) satırlar gerçek meşru veri olur.
- Gerçek veri etiketleme tablosunun sütunları: `konu, metin, etiket, kanal, kurum, taktik, dil_kalitesi, ton, mesaj_turu, not`.
  Kişi adlarını `[AD]` ile elle değiştirin; diğer yer tutucuları betik uygular.
- Atılan her kayıt sebebiyle `data/reports/temizlik_raporu.jsonl`'a yazılır.

## Levent — eğitim ve XAI

```bash
python src/run_experiments.py --modeller tfidf                  # klasik modeller, tüm deneyler (yerel)
python src/run_experiments.py --deneyler D2,D3,D4 --modeller berturk_full      # Colab T4
python src/run_experiments.py --deneyler D2,D3,D4 --modeller berturk_lora,xlmr_full
python src/run_experiments.py                                   # matrisin kalanı (D5 dahil)
python src/explain.py --deney D3 --model berturk_full --n 0     # SHAP + LIME, altın testin tamamı
python src/run_experiments.py --ozet                            # results/ozet.csv
# Çapraz doğrulama (D1cv, D6) ve final model: Colab defterindeki ilgili hücreler
python src/cv_ozet.py                                           # results/cv_ozet.csv
```

FINAL modeli (`models/FINAL_berturk_full`) altın test dahil tüm gerçek verilerle eğitilir; demo uygulamasında
bu model kullanılır. Altın test skoru geçersizdir; raporda bu modelin beklenen başarısı olarak D6 sonucu verilir.

Colab'da: depoyu klonlayın, Drive'ı bağlayıp `data/` klasörünü kopyalayın, çalışma zamanını T4 GPU yapın.
`run_experiments.py` sonucu olan kombinasyonları atladığı için oturum koparsa aynı komutu tekrar çalıştırın.

Tüm eğitim betikleri altın testi `configs/golden_sha256.txt` ile karşılaştırır; özet tutmazsa durur.

## Demo uygulaması (Metehan)

Araştırma koduna dokunmadan izole edilen demo katmanı `apps/api/` ve `apps/web/` altındadır. Kurulum ve durum için [demo mimarisi](docs/demo-architecture.md), [API sözleşmesi](docs/demo-api.md) ve [geliştirme durumu](docs/demo-development-status.md) belgelerine bakın.
