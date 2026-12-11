"""Altın test kilidi (kontrat: Dosya yapısı, altın test kilidi ve bölme).

Kontrat v1.3: gerçek oltalama mesajlarının TAMAMI altın teste girer (eğitim sentetik veri ve
OLTA-TR ile yapılır; gerçek mesajlar yalnızca D6 çapraz doğrulamasında ve final modelde eğitimde kullanılır).
Altın teste oltalama sayısının en fazla 1,5 katı kadar meşru mesaj girer, kalan meşrular real_pool'a gider.
--olta-test-orani 1'den küçük verilirse eski davranış (tabakalı bölme) kullanılır.
SHA-256 özetini configs/golden_sha256.txt dosyasına yazar.
golden_test.jsonl zaten varsa ÇALIŞMAZ: altın test bir kez kilitlenir.

Kullanım:
  python scripts/lock_golden.py --input data/interim/real.jsonl
"""
import argparse
import hashlib
from pathlib import Path

from sklearn.model_selection import train_test_split

from dedupe import anahtar
from schema import oku_jsonl, yaz_jsonl

ALTIN = Path("data/processed/golden_test.jsonl")
HAVUZ = Path("data/processed/real_pool.jsonl")
OZET = Path("configs/golden_sha256.txt")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", nargs="+", required=True, help="gerçek kayıt dosyaları")
    p.add_argument("--olta-test-orani", type=float, default=1.0,
                   help="gerçek oltalamaların altın teste giden payı (v1.3 varsayılanı: hepsi)")
    p.add_argument("--mesru-kat", type=float, default=1.5,
                   help="altın teste girecek meşru sayısı en fazla oltalama × bu kat")
    a = p.parse_args()

    if ALTIN.exists():
        raise SystemExit(f"{ALTIN} zaten var. Altın test yeniden üretilmez; "
                         "yeni gerçek veri golden_test_v2.jsonl olarak ayrı tutulur.")

    kayitlar = [k for yol in a.input for k in oku_jsonl(yol)]
    gorulen, tekil = set(), []
    for k in kayitlar:  # birebir kopyalar iki tarafa düşmesin
        h = anahtar(k["metin"])
        if h not in gorulen:
            gorulen.add(h); tekil.append(k)

    # Meşru gerçek veri (UCI/SMS ham) oltalamadan çok fazlaysa altın test dengesizleşir:
    # fazla meşrular doğrudan real_pool'a gider.
    import random
    rnd = random.Random(42)
    olta = [k for k in tekil if k["etiket"] == 1]
    mesru = [k for k in tekil if k["etiket"] == 0]
    rnd.shuffle(mesru)
    sinir = int(len(olta) * a.mesru_kat)
    fazla = mesru[sinir:] if len(mesru) > sinir else []
    secili = olta + mesru[:sinir]

    if a.olta_test_orani >= 1.0:
        test, havuz = secili, []
    else:
        tabaka = [f"{k['etiket']}_{k['kanal']}" for k in secili]
        test, havuz = train_test_split(secili, train_size=a.olta_test_orani, stratify=tabaka,
                                       random_state=42)
    rnd.shuffle(test)
    havuz = havuz + fazla

    yaz_jsonl(test, ALTIN)
    yaz_jsonl(havuz, HAVUZ)
    ozet = hashlib.sha256(ALTIN.read_bytes()).hexdigest()
    OZET.parent.mkdir(parents=True, exist_ok=True)
    OZET.write_text(ozet + "\n")
    n_olta = sum(k["etiket"] for k in test)
    print(f"altın test: {len(test)} kayıt ({n_olta} oltalama / {len(test) - n_olta} meşru) | "
          f"real_pool: {len(havuz)} kayıt | atılan kopya: {len(kayitlar) - len(tekil)}")
    print(f"SHA-256: {ozet}  → {OZET} (README'ye ve kontrat belgesine yazın)")


if __name__ == "__main__":
    main()
