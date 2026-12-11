#!/usr/bin/env python3
"""Açıklama dosyalarını (SHAP/LIME) test geneli için özetler — hangi Türkçe kelimeler
kararı sürüklüyor. CPU işi, GPU gerekmez.

Girdi: results/explanations/<deney>_<model>_{shap,lime}.jsonl  (örnek başına (kelime, ağırlık))
Çıktı: her yöntem için "oltalama"ya iten ve "meşru"ya iten ilk N kelime + iki yöntemin
       ilk-N kelime kesişimi (yöntemlerin hemfikir olduğu sürükleyiciler).

Kullanım:
  python src/xai_ozet.py --deney E_birlesik --model berturk_full [--n 15]
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

KLASOR = Path("results/explanations")


def yukle(yol):
    """(kelime -> [toplam ağırlık, örnek sayısı]) döndürür."""
    birikim = defaultdict(lambda: [0.0, 0])
    if not Path(yol).exists():
        return None
    for satir in open(yol, encoding="utf-8"):
        s = satir.strip()
        if not s:
            continue
        kayit = json.loads(s)
        for ikili in kayit.get("tokenlar", []):
            kelime, agirlik = ikili[0], float(ikili[1])
            birikim[kelime][0] += agirlik
            birikim[kelime][1] += 1
    return birikim


def siralama(birikim, n, isaret):
    ogeler = [(k, v[0], v[1]) for k, v in birikim.items() if (v[0] > 0) == (isaret > 0) and v[0] != 0]
    ogeler.sort(key=lambda x: abs(x[1]), reverse=True)
    return ogeler[:n]


def tablo(baslik, ogeler):
    print(f"\n{baslik}")
    print("| kelime | toplam katkı | örnek |")
    print("| --- | ---: | ---: |")
    for k, a, s in ogeler:
        print(f"| {k} | {a:+.3f} | {s} |")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deney", default="E_birlesik")
    p.add_argument("--model", default="berturk_full")
    p.add_argument("--n", type=int, default=15)
    a = p.parse_args()
    ad = f"{a.deney}_{a.model}"

    sonuc = {}
    for yontem in ("shap", "lime"):
        b = yukle(KLASOR / f"{ad}_{yontem}.jsonl")
        if b is None:
            print(f"(yok: {ad}_{yontem}.jsonl)")
            continue
        sonuc[yontem] = b
        olta = siralama(b, a.n, +1)
        mesru = siralama(b, a.n, -1)
        tablo(f"[{yontem.upper()}] 'OLTALAMA'ya iten ilk {a.n} kelime", olta)
        tablo(f"[{yontem.upper()}] 'MEŞRU'ya iten ilk {a.n} kelime", mesru)

    if {"shap", "lime"} <= set(sonuc):
        def ust(b):
            return {k for k, _, _ in siralama(b, a.n, +1)}
        ortak = ust(sonuc["shap"]) & ust(sonuc["lime"])
        print(f"\nSHAP ∩ LIME — ikisinin de ilk {a.n} 'oltalama' sürükleyicisi arasında olan "
              f"({len(ortak)} kelime):")
        print("  " + ", ".join(sorted(ortak)) if ortak else "  (kesişim yok)")
        print("\nNot: pozitif katkı = modeli 'oltalama'ya, negatif = 'meşru'ya iter. "
              "Toplam, test örnekleri boyunca birikmiştir; 'örnek' kaç farklı mesajda görüldüğüdür.")


if __name__ == "__main__":
    main()
