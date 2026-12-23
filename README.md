# Türkçe Oltalama Tespiti — Açıklanabilir Yapay Zekâ

Bitirme projesi ve TÜBİTAK 2209-A. Ekip: Levent (model + XAI), Bircan (veri), Metehan (arayüz).
İkili sınıflandırma: **oltalama vs meşru** (Türkçe e-posta ve SMS). Tüm kurallar **Veri Kontratı ve Ortak
Çalışma Belgesi (v2.0)**'ndedir; bu README komutları listeler.

**Yöntem:** Eğitim; açık ve lisanslı veri setleri, maskelenmiş gerçek mesaj örnekleri (e-posta + telefon
SMS'leri) ve az temsil edilen türleri kapatan **jenerik maskeli sentetik takviye** ile oluşturulur — gerçek
kurum taklidi ve çalışan link YOK (markalar `[KURUM]`, linkler `[LINK]`). Değerlendirme, eğitimden tamamen
ayrık test kümelerinde yapılır. Güncel sentetik üreticiler `scripts/augment/` altındadır; erken dönemdeki
tamamen-sentetik üretim yöntemi `arsiv/` altındadır.

## Kurulum

```bash
git clone <depo> && cd oltalama-tespiti
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Ham ve işlenmiş veri depoda değil, ortak Drive klasöründe durur.

## Açık veri setleri (hepsi açık lisanslı — raporda atıf zorunlu)

| Set | İçerik | Rol | Lisans |
| --- | --- | --- | --- |
| OLTA-TR (Zenodo 19472163) | ~18.300 Türkçe e-posta (oltalama + meşru) | Eğitim | CC BY 4.0 |
| TurkPhish v2 (HF: OsmanCan/turkphish-v2) | 2.653 Türkçe e-posta, marka-maskeli, tema-dışı test bölmeli | Eğitim | CC BY 4.0 |
| UCI Turkish Spam V01 (id 530) | 826 Türkçe e-posta | Meşru/spam kaynağı | CC BY 4.0 |
| Toplanan gerçek veri | Web + ekip derlemesi, gerçek oltalama/meşru | **Altın test** | kaynak başına atıf |
| Bulwark (HF: SavienWalker/bulwark-bench-tr) | Gerçek gelen kutusu, Türkçe (bahis/spam hariç) | **Altın test** | CC BY 4.0 |
| smishing-tr (GitHub: esadozkan/smishing-tr) | ~1.600 gerçek Türkçe smishing (Şikayetvar'dan, maskeli) + normal SMS | Eğitim + benchmark | **CC BY-NC 4.0** (akademik/ticari-olmayan) |
| Gerçek telefon SMS | Ekip telefonlarından, maskeli (OCR) | Eğitim | kişisel — **depoya konmaz** |
| Sentetik takviye | Jenerik maskeli (`scripts/augment/`) | Eğitim | üretilen |

TurkishSMSCollection lisansı belirsiz olduğu için isteğe bağlı; kullanılırsa atıfla ve yalnızca meşru/spam
tarafı için.

## Veri hattı

```bash
# 1) Açık setleri kontrat şemasına çevir
python scripts/preprocess.py olta  --out data/processed/olta_tr.jsonl
python scripts/preprocess.py table --input data/raw/turkphish/turkphish_v2.csv --kaynak turkphish_v2 \
    --metin-sutun icerik --etiket-sutun kategori --pozitif Oltalama --konu-sutun konu --kanal email \
    --out data/processed/turkphish_v2.jsonl
python scripts/preprocess.py table --input data/raw/uci/trspam.csv --kaynak uci_spam \
    --metin-sutun text --etiket-sutun classification --pozitif spam --kanal email \
    --spam-incelemeye --out data/interim/uci_ham.jsonl

# 2) Gerçek veri → birleştir → kontrat şeması
python scripts/toplanan_birlestir.py
python scripts/preprocess.py real --input data/raw/real/etiketleme.jsonl

# 3) Altın test kilidi (tüm gerçek oltalama + sınırlı gerçek meşru) + bölme
python scripts/lock_golden.py --input data/interim/real.jsonl
python scripts/split.py
python scripts/leak_test.py --gercek data/processed/golden_test.jsonl \
    --sentetik data/processed/olta_tr.jsonl data/processed/turkphish_v2.jsonl
python scripts/validate.py data/processed/*.jsonl data/splits/*.jsonl

# 4) Kısayol denetimi (sınıf bazlı link/kurum/uzunluk dağılımı)
python scripts/veri_ozeti.py data/splits/birlesik_train.jsonl
```

## Eğitim ve XAI

```bash
python src/run_experiments.py --modeller tfidf                               # klasik, tüm deneyler
python src/run_experiments.py --deneyler E_olta,E_turkphish,E_birlesik --modeller berturk_full   # Colab T4
python src/run_experiments.py                                                # matrisin kalanı
python src/explain.py --deney E_birlesik --model berturk_full --n 0          # SHAP + LIME, altın test
python src/run_experiments.py --ozet                                         # results/ozet.csv
```

Deneyler: **E_olta** (yalnız OLTA-TR), **E_turkphish** (yalnız TurkPhish v2), **E_birlesik** (ikisi).
Hepsi aynı kilitli altın testte ölçülür. Kaynaklar arası genelleme Colab defterinde `--test` ile ayrıca
ölçülür. Tüm eğitim betikleri altın testi `configs/golden_sha256.txt` ile doğrular; özet tutmazsa durur.

Colab: `notebooks/colab_egitim.ipynb` baştan sona bu hattı çalıştırır (açık setleri indirir).

## Demo uygulaması (Metehan)

`apps/api/` ve `apps/web/` altında, araştırma kodundan izole. Ayrıntı: `docs/` altındaki demo belgeleri.

## arsiv/

Bırakılan sentetik-üretim yöntemi (API ve sohbet paketleriyle kendi oltalama verimizi üretme). Aktif
hatta kullanılmaz; yalnızca geçmişe referans. Bkz. `arsiv/README.md`.
