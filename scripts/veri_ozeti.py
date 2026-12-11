"""Veri kümesi dağılım ve kalite özeti.

Girdi : bir veya daha fazla .jsonl dosyası (Veri Kontratı şeması)
Çıktı : terminale basılır ve data/reports/veri_ozeti.md dosyasına Markdown olarak yazılır.
        Dağılımlar: etiket, kanal, kurum, taktik, dil_kalitesi, link_var.

Kullanım:
  python scripts/veri_ozeti.py data/interim/real.jsonl
  python scripts/veri_ozeti.py data/processed/*.jsonl --cikti data/reports/ozet_processed.md
"""
import argparse
import json
from collections import Counter
from pathlib import Path

DAGILIM_ALANLARI = [
    ("etiket", "Etiket (1 = oltalama, 0 = meşru)"),
    ("kanal", "Kanal"),
    ("kurum", "Kurum"),
    ("taktik", "Taktik"),
    ("dil_kalitesi", "Dil kalitesi"),
    ("link_var", "Link var mı"),
]


def oku(yol):
    kayitlar = []
    with open(yol, encoding="utf-8-sig") as f:
        for no, satir in enumerate(f, 1):
            s = satir.strip()
            if not s:
                continue
            try:
                kayitlar.append(json.loads(s))
            except json.JSONDecodeError:
                raise SystemExit(f"{yol}:{no}: JSON okunamadı")
    return kayitlar


def alan_degeri(kayit, alan):
    """link_var yoksa (ham toplama formatı) metindeki [LINK] yer tutucusundan türetilir."""
    if alan == "link_var" and "link_var" not in kayit:
        return "[LINK]" in (kayit.get("metin") or "")
    return kayit.get(alan)


def deger_metni(alan, deger):
    if deger is None or deger == "":
        return "(boş)"
    if alan == "link_var":
        return "evet" if deger else "hayır"
    return str(deger)


def tablo(baslik, sayac, toplam):
    satirlar = [f"### {baslik}", "", "| Değer | Sayı | Oran |", "| --- | ---: | ---: |"]
    for deger, n in sorted(sayac.items(), key=lambda x: (-x[1], x[0])):
        oran = n / toplam * 100 if toplam else 0.0
        satirlar.append(f"| {deger} | {n} | %{oran:.1f} |")
    satirlar.append("")
    return satirlar


def main():
    p = argparse.ArgumentParser(description="JSONL veri kümesi dağılım ve kalite özeti")
    p.add_argument("girdi", nargs="+", help=".jsonl dosyaları")
    p.add_argument("--cikti", default="data/reports/veri_ozeti.md")
    a = p.parse_args()

    kayitlar, dosya_sayac = [], Counter()
    for yol in a.girdi:
        k = oku(yol)
        dosya_sayac[Path(yol).name] = len(k)
        kayitlar.extend(k)

    toplam = len(kayitlar)
    if toplam == 0:
        raise SystemExit("Hiç kayıt okunmadı.")

    satirlar = [
        "# Veri özeti", "",
        f"- Dosya sayısı: {len(a.girdi)}",
        f"- Toplam kayıt: {toplam}", "",
        *tablo("Dosyalar", dosya_sayac, toplam),
    ]
    for alan, baslik in DAGILIM_ALANLARI:
        sayac = Counter(deger_metni(alan, alan_degeri(k, alan)) for k in kayitlar)
        satirlar += tablo(baslik, sayac, toplam)

    metin = "\n".join(satirlar) + "\n"
    print(metin)
    cikti = Path(a.cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(metin, encoding="utf-8")
    print(f"→ {cikti}")


if __name__ == "__main__":
    main()
