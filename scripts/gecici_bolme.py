"""GEÇİCİ bölme — yalnızca Gün 1–4 için, altın test kilitlenene kadar.

OLTA-TR'yi etikete göre tabakalı %70 train / %15 val / %15 test olarak böler.
Amaç eğitim hattını uçtan uca denemek. Buradaki test skoru proje sonucu DEĞİLDİR:
OLTA-TR sentetik veridir, asıl ölçüm gerçek veriden oluşan golden_test.jsonl ile yapılır.

Kullanım:
  python scripts/gecici_bolme.py
  python src/train_tfidf.py --deney OLTA_gecici --train data/splits/gecici_train.jsonl \
      --val data/splits/gecici_val.jsonl --test data/splits/gecici_test.jsonl
"""
from collections import Counter

from sklearn.model_selection import train_test_split

from schema import oku_jsonl, yaz_jsonl


def main(girdi="data/processed/olta_tr.jsonl"):
    k = oku_jsonl(girdi)
    y = [x["etiket"] for x in k]
    tr, gecici = train_test_split(k, test_size=0.30, stratify=y, random_state=42)
    va, te = train_test_split(gecici, test_size=0.50, stratify=[x["etiket"] for x in gecici],
                              random_state=42)
    for ad, parca in (("train", tr), ("val", va), ("test", te)):
        yaz_jsonl(parca, f"data/splits/gecici_{ad}.jsonl")
        c = Counter(x["etiket"] for x in parca)
        print(f"gecici_{ad}: {len(parca)} kayıt ({c[1]} oltalama / {c[0]} meşru)")


if __name__ == "__main__":
    main()
