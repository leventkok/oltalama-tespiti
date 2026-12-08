"""D1–D5 eğitim/doğrulama dosyalarını üretir (kontrat: Bölme kuralları).

D1: yalnızca gerçek (real_pool, etikete göre tabakalı %85/%15)
D2: yalnızca sentetik (synth_all, senaryo_id'ye göre grup bazında %85/%15)
D3: D1 + D2 (train ve val ayrı ayrı birleşir)
D4: OLTA-TR (etikete göre tabakalı %85/%15)
D5: D1_train + D2_train'in senaryo_id bazında %25 / %50 / %100'ü (val: D3_val)

Kullanım: python scripts/split.py
"""
import argparse
import random
from collections import Counter
from pathlib import Path

from sklearn.model_selection import GroupShuffleSplit, train_test_split

from schema import oku_jsonl, yaz_jsonl

SEED = 42


def tabakali(kayitlar, val_orani=0.15):
    y = [k["etiket"] for k in kayitlar]
    return train_test_split(kayitlar, test_size=val_orani, stratify=y, random_state=SEED)


def gruplu(kayitlar, val_orani=0.15):
    gruplar = [k["senaryo_id"] for k in kayitlar]
    gss = GroupShuffleSplit(n_splits=1, test_size=val_orani, random_state=SEED)
    tr, va = next(gss.split(kayitlar, groups=gruplar))
    return [kayitlar[i] for i in tr], [kayitlar[i] for i in va]


def oran_satiri(ad, kayitlar):
    c = Counter(k["etiket"] for k in kayitlar)
    n = len(kayitlar) or 1
    pay = c[1] / n
    uyari = "  ⚠ 60:40 sınırı aşıldı, Levent'e bildir" if not 0.4 <= pay <= 0.6 else ""
    return f"| {ad} | {len(kayitlar)} | {c[1]} | {c[0]} | {pay:.0%}{uyari} |"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--real", default="data/processed/real_pool.jsonl")
    p.add_argument("--synth", default="data/processed/synth_all.jsonl")
    p.add_argument("--olta", default="data/processed/olta_tr.jsonl")
    p.add_argument("--out-dir", default="data/splits")
    a = p.parse_args()
    out = Path(a.out_dir)

    d = {}
    d["D1_train"], d["D1_val"] = tabakali(oku_jsonl(a.real))
    d["D2_train"], d["D2_val"] = gruplu(oku_jsonl(a.synth))
    d["D3_train"] = d["D1_train"] + d["D2_train"]
    d["D3_val"] = d["D1_val"] + d["D2_val"]
    if Path(a.olta).exists():
        d["D4_train"], d["D4_val"] = tabakali(oku_jsonl(a.olta))
    else:
        print(f"uyarı: {a.olta} yok, D4 atlandı")

    senaryolar = sorted({k["senaryo_id"] for k in d["D2_train"]})
    rnd = random.Random(SEED)
    rnd.shuffle(senaryolar)
    for yuzde in (25, 50, 100):
        secili = set(senaryolar[: round(len(senaryolar) * yuzde / 100)])
        d[f"D5_train_{yuzde}"] = d["D1_train"] + [k for k in d["D2_train"] if k["senaryo_id"] in secili]

    for ad, kayitlar in d.items():
        rnd.shuffle(kayitlar)
        yaz_jsonl(kayitlar, out / f"{ad}.jsonl")

    # Sızıntı kontrolü: D2'de aynı senaryo hem train hem val'de olmamalı
    ortak = {k["senaryo_id"] for k in d["D2_train"]} & {k["senaryo_id"] for k in d["D2_val"]}
    assert not ortak, f"senaryo sızıntısı: {sorted(ortak)[:5]}"

    print("| Dosya | Kayıt | Oltalama | Meşru | Oltalama payı |")
    print("| --- | --- | --- | --- | --- |")
    for ad, kayitlar in d.items():
        print(oran_satiri(ad, kayitlar))
    print("\nBu tabloyu data/README.md'ye yapıştırın.")


if __name__ == "__main__":
    main()
