"""D1cv / D6 çapraz doğrulama katlarını ve FINAL eğitim dosyalarını üretir (kontrat v1.3).

Gerçek mesajlar (altın test + real_pool) etikete göre tabakalı K kata bölünür. Her k katı için:
  test  : gerçek mesajların k. katı
  D1cv  : eğitim = diğer katlardaki gerçek mesajlar (yalnız gerçek; eski D1'in yerine)
  D6    : eğitim = D2_train (sentetik) + diğer katlardaki gerçek mesajlar
                   + kaynağı diğer katların eğitim kısmında olan gerçek tohumlu varyantlar
Doğrulama (val): diğer katlardaki gerçek mesajların %15'i (+ D6'da D2_val). Kaynağı val'de ya da
testte olan tohum varyantı eğitime girmez; böylece tohum sızıntısı olmaz.

FINAL: D2_train + tüm gerçek mesajlar + tüm tohum varyantları (val: D2_val). Uygulamada çalışacak
modeldir; altın test eğitimde olduğu için FINAL'in test skoru RAPORLANMAZ. Raporlanacak tahmin D6'dır.

Kullanım:
  python scripts/kfold_hazirla.py
  python scripts/kfold_hazirla.py --k 5 --olta     # D6 ve FINAL eğitimine OLTA-TR de eklenir
"""
import argparse
import random
from collections import Counter
from pathlib import Path

from sklearn.model_selection import StratifiedKFold, train_test_split

from schema import oku_jsonl, yaz_jsonl

SEED = 42


def kaynak_id(k):
    s = k.get("senaryo_id") or ""
    return s[len("TOHUM-"):] if s.startswith("TOHUM-") else None


def satir(ad, kayitlar):
    c = Counter(k["etiket"] for k in kayitlar)
    return f"| {ad} | {len(kayitlar)} | {c[1]} | {c[0]} |"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--altin", default="data/processed/golden_test.jsonl")
    p.add_argument("--real-pool", default="data/processed/real_pool.jsonl")
    p.add_argument("--d2-train", default="data/splits/D2_train.jsonl")
    p.add_argument("--d2-val", default="data/splits/D2_val.jsonl")
    p.add_argument("--tohum", default="data/processed/synth_tohum.jsonl")
    p.add_argument("--olta", action="store_true", help="OLTA-TR'yi (D4_train) D6 ve FINAL'e ekle")
    p.add_argument("--d4-train", default="data/splits/D4_train.jsonl")
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--out-dir", default="data/splits")
    a = p.parse_args()

    oku = lambda y: oku_jsonl(y) if Path(y).exists() else []
    gercek = {k["id"]: k for k in oku(a.altin) + oku(a.real_pool)}
    gercek = list(gercek.values())
    d2_tr, d2_va = oku(a.d2_train), oku(a.d2_val)
    tohum = oku(a.tohum)
    olta = oku(a.d4_train) if a.olta else []
    if not tohum:
        print(f"uyarı: {a.tohum} yok, D6 ve FINAL tohum varyantsız hazırlanıyor")

    y = [k["etiket"] for k in gercek]
    k_sayisi = min(a.k, min(Counter(y).values()))
    if k_sayisi < a.k:
        print(f"uyarı: en küçük sınıfta {min(Counter(y).values())} kayıt var, K={k_sayisi} kullanılıyor")
    skf = StratifiedKFold(n_splits=k_sayisi, shuffle=True, random_state=SEED)
    out = Path(a.out_dir)
    rnd = random.Random(SEED)

    print("| Dosya | Kayıt | Oltalama | Meşru |")
    print("| --- | --- | --- | --- |")
    for i, (tr_i, te_i) in enumerate(skf.split(gercek, y), 1):
        test = [gercek[j] for j in te_i]
        diger = [gercek[j] for j in tr_i]
        g_tr, g_va = train_test_split(diger, test_size=0.15, random_state=SEED,
                                      stratify=[k["etiket"] for k in diger])
        egitim_kaynak = {k["id"] for k in g_tr}
        t_tr = [k for k in tohum if kaynak_id(k) in egitim_kaynak]
        dosyalar = {
            f"D1cv_k{i}_train": g_tr, f"D1cv_k{i}_val": g_va,
            f"D6_k{i}_train": d2_tr + g_tr + t_tr + olta, f"D6_k{i}_val": d2_va + g_va,
            f"cv_k{i}_test": test,
        }
        sizinti = {k["id"] for k in test} & ({kaynak_id(k) for k in t_tr} | egitim_kaynak)
        assert not sizinti, f"k{i}: test kaynağı eğitimde: {sorted(sizinti)[:5]}"
        for ad, kayitlar in dosyalar.items():
            kayitlar = list(kayitlar)
            rnd.shuffle(kayitlar)
            yaz_jsonl(kayitlar, out / "cv" / f"{ad}.jsonl")
            print(satir(ad, kayitlar))

    final_tr = d2_tr + gercek + tohum + olta
    rnd.shuffle(final_tr)
    yaz_jsonl(final_tr, out / "FINAL_train.jsonl")
    yaz_jsonl(d2_va, out / "FINAL_val.jsonl")
    print(satir("FINAL_train", final_tr))
    print(satir("FINAL_val", d2_va))
    print(f"\n{k_sayisi} kat → {out / 'cv'}/. FINAL'in altın test skoru geçersizdir (altın test eğitimde).")


if __name__ == "__main__":
    main()
