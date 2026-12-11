"""Açık veri setlerinden eğitim/doğrulama dosyaları üretir (kontrat v2.0).

Proje tezi: "sentetik/açık veriyle eğit, gerçek veriyle test et". Bu yüzden eğitim yalnızca açık
veri setlerinden (OLTA-TR, TurkPhish v2) gelir; gerçek veri (toplanan) yalnızca altın testtedir.
Her kaynak etikete göre tabakalı %85 eğitim / %15 doğrulama bölünür.

Deneyler (hepsi aynı kilitli altın testte ölçülür):
  E_olta      : yalnızca OLTA-TR
  E_turkphish : yalnızca TurkPhish v2
  E_birlesik  : OLTA-TR + TurkPhish v2

Ayrıca kaynaklar arası genelleme (Colab defterinde): bir sette eğit, diğerinin doğrulamasında test et.

Kullanım: python scripts/split.py
"""
import argparse
from collections import Counter
from pathlib import Path

from sklearn.model_selection import train_test_split

from schema import oku_jsonl, yaz_jsonl

SEED = 42


def tabakali(kayitlar, val_orani=0.15):
    y = [k["etiket"] for k in kayitlar]
    tabaka = y if len(set(y)) > 1 and min(Counter(y).values()) >= 2 else None
    return train_test_split(kayitlar, test_size=val_orani, stratify=tabaka, random_state=SEED)


def oran_satiri(ad, kayitlar):
    c = Counter(k["etiket"] for k in kayitlar)
    n = len(kayitlar) or 1
    return f"| {ad} | {len(kayitlar)} | {c[1]} | {c[0]} | {c[1] / n:.0%} |"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--olta", default="data/processed/olta_tr.jsonl")
    p.add_argument("--turkphish", default="data/processed/turkphish_v2.jsonl")
    p.add_argument("--out-dir", default="data/splits")
    a = p.parse_args()
    out = Path(a.out_dir)

    d = {}
    kaynaklar = {}
    for ad, yol in (("olta", a.olta), ("turkphish", a.turkphish)):
        if Path(yol).exists():
            kaynaklar[ad] = oku_jsonl(yol)
            d[f"{ad}_train"], d[f"{ad}_val"] = tabakali(kaynaklar[ad])
        else:
            print(f"uyarı: {yol} yok, {ad} atlandı")

    if {"olta", "turkphish"} <= set(kaynaklar):
        d["birlesik_train"] = d["olta_train"] + d["turkphish_train"]
        d["birlesik_val"] = d["olta_val"] + d["turkphish_val"]

    import random
    rnd = random.Random(SEED)
    for ad, kayitlar in d.items():
        rnd.shuffle(kayitlar)
        yaz_jsonl(kayitlar, out / f"{ad}.jsonl")

    print("| Dosya | Kayıt | Oltalama | Meşru | Oltalama payı |")
    print("| --- | --- | ---: | ---: | ---: |")
    for ad, kayitlar in d.items():
        print(oran_satiri(ad, kayitlar))
    print("\nEğitim açık veridir; gerçek veri yalnızca altın testtedir (lock_golden.py).")


if __name__ == "__main__":
    main()
