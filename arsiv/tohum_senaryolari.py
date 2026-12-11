"""Gerçek mesajlardan tohum senaryo dosyası üretir → data/tohum_scenarios.csv (kontrat v1.3).

Her gerçek oltalama mesajı bir tohum olur; sınıf dengesi için aynı sayıda gerçek meşru mesaj da
rastgele seçilir (yalnızca oltalama tohumlansaydı "gerçek üslup = oltalama" kısayolu oluşurdu).
senaryo_id = TOHUM-<gerçek kayıt id'si>. Böylece her varyant kaynağına bağlı kalır ve
D6 çapraz doğrulamasında kaynağıyla aynı katta tutulur.

Bu varyantlar D2–D5'te KULLANILMAZ (kaynakları altın testte). Yalnızca D6 ve FINAL.

Kullanım:
  python scripts/tohum_senaryolari.py --input data/processed/golden_test.jsonl data/processed/real_pool.jsonl
  python scripts/generate.py --tohum --varyant 5
  python scripts/preprocess.py synth --raw-dir data/raw/synth_tohum --senaryolar data/tohum_scenarios.csv \
      --id-onek TOH --out data/processed/synth_tohum.jsonl
"""
import argparse
import csv
import random
import re
from pathlib import Path

from make_scenarios import KURUM_ADLARI, MESRU_TURLER
from schema import oku_jsonl

_TURKCE = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
_GUVENLIK = re.compile(r"güvenli|guvenli|şifre|sifre|doğrula|dogrula", re.I)


def satir(k, rnd):
    kurum = k["kurum"]
    adlar = KURUM_ADLARI.get(kurum, [])
    metin = k["metin"]
    return {
        "senaryo_id": f"TOHUM-{k['id']}",
        "etiket": int(k["etiket"]),
        "kurum": kurum,
        "kurum_adi": rnd.choice(adlar) if adlar else "",
        "taktik": k["taktik"],
        "kanal": k["kanal"],
        "uzunluk": k.get("uzunluk") or "kisa",
        "dil_kalitesi": k["dil_kalitesi"] if k.get("dil_kalitesi") != "bilinmiyor" else "temiz",
        "ton": k["ton"] if k.get("ton") != "bilinmiyor" else "resmi",
        "mesaj_turu": k.get("mesaj_turu") or (MESRU_TURLER.get(kurum, ["bilgilendirme"])[0]),
        "link_var_mi": "evet" if "[LINK]" in metin else "hayır",
        "zaman_ifadesi_var_mi": "hayır",
        "guvenlik_dili_var_mi": "evet" if _GUVENLIK.search(metin) else "hayır",
        "turkce_karaktersiz": "hayır" if _TURKCE.search(metin) else "evet",
        "tohum_konu": k.get("konu") or "",
        "tohum_metin": metin,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", nargs="+", required=True, help="işlenmiş gerçek kayıt dosyaları")
    p.add_argument("--out", default="data/tohum_scenarios.csv")
    p.add_argument("--mesru-kat", type=float, default=1.0,
                   help="tohumlanacak meşru sayısı = oltalama sayısı × bu kat")
    a = p.parse_args()

    rnd = random.Random(42)
    kayitlar = {k["id"]: k for yol in a.input for k in oku_jsonl(yol) if k.get("kaynak") == "gercek"}
    olta = [k for k in kayitlar.values() if k["etiket"] == 1]
    mesru = [k for k in kayitlar.values() if k["etiket"] == 0]
    rnd.shuffle(mesru)
    secili = olta + mesru[: round(len(olta) * a.mesru_kat)]
    satirlar = [satir(k, rnd) for k in secili]

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    print(f"{len(satirlar)} tohum ({len(olta)} oltalama / {len(satirlar) - len(olta)} meşru) → {a.out}")


if __name__ == "__main__":
    main()
