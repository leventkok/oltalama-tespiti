"""D2–D5 eğitim/doğrulama dosyalarını üretir (kontrat v1.3: Bölme kuralları).

Gerçek oltalamaların tamamı altın testte olduğu için real_pool yalnızca artan gerçek meşrulardan oluşur;
tek başına bir deney (eski D1) olamaz. Yalnız-gerçek karşılaştırması D1cv olarak
scripts/kfold_hazirla.py ile çapraz doğrulamada yapılır.

real_train / real_val: real_pool'un %85/%15'i (yalnızca D3 ve D5'e eklenen parça)
D2: yalnızca sentetik (synth_all, senaryo_id'ye göre grup bazında %85/%15)
D3: D2 + real_pool (train ve val ayrı ayrı birleşir)
D4: OLTA-TR (etikete göre tabakalı %85/%15)
D5: real_train + D2_train'in senaryo_id bazında %25 / %50 / %100'ü (val: D3_val)
Gerçek tohumlu varyantlar (synth_tohum.jsonl) burada KULLANILMAZ: kaynakları altın testte olduğu için
D2–D5'e girerlerse test sızar. Yalnızca D6 ve FINAL'de kullanılırlar.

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
    tabaka = y if len(set(y)) > 1 and min(Counter(y).values()) >= 2 else None
    return train_test_split(kayitlar, test_size=val_orani, stratify=tabaka, random_state=SEED)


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
    gercek = oku_jsonl(a.real) if Path(a.real).exists() else []
    if gercek and any(k["etiket"] == 1 for k in gercek):
        print("uyarı: real_pool'da gerçek oltalama var; v1.3'te hepsi altın testte olmalıydı")
    d["real_train"], d["real_val"] = tabakali(gercek) if len(gercek) >= 2 else (gercek, [])
    d["D2_train"], d["D2_val"] = gruplu(oku_jsonl(a.synth))
    d["D3_train"] = d["real_train"] + d["D2_train"]
    d["D3_val"] = d["real_val"] + d["D2_val"]
    if Path(a.olta).exists():
        d["D4_train"], d["D4_val"] = tabakali(oku_jsonl(a.olta))
    else:
        print(f"uyarı: {a.olta} yok, D4 atlandı")

    senaryolar = sorted({k["senaryo_id"] for k in d["D2_train"]})
    rnd = random.Random(SEED)
    rnd.shuffle(senaryolar)
    for yuzde in (25, 50, 100):
        secili = set(senaryolar[: round(len(senaryolar) * yuzde / 100)])
        d[f"D5_train_{yuzde}"] = d["real_train"] + [k for k in d["D2_train"] if k["senaryo_id"] in secili]

    for ad, kayitlar in d.items():
        rnd.shuffle(kayitlar)
        yaz_jsonl(kayitlar, out / f"{ad}.jsonl")

    # Sızıntı kontrolü: D2'de aynı senaryo hem train hem val'de olmamalı
    ortak = {k["senaryo_id"] for k in d["D2_train"]} & {k["senaryo_id"] for k in d["D2_val"]}
    assert not ortak, f"senaryo sızıntısı: {sorted(ortak)[:5]}"

    print("| Dosya | Kayıt | Oltalama | Meşru | Oltalama payı |")
    print("| --- | --- | --- | --- | --- |")
    for ad, kayitlar in d.items():
        if not ad.startswith("real_"):
            print(oran_satiri(ad, kayitlar))
    print("\nBu tabloyu data/README.md'ye yapıştırın.")


if __name__ == "__main__":
    main()
