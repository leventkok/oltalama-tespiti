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
    """Eksik türetilmiş alanları (link_var, uzunluk) ham metinden hesaplar."""
    metin = kayit.get("metin") or ""
    if alan == "link_var" and "link_var" not in kayit:
        return "[LINK]" in metin
    if alan == "uzunluk" and not kayit.get("uzunluk"):
        if kayit.get("kanal") == "sms":
            return "kisa"
        n = len(metin.split())
        if n < 80:
            return "kisa"
        if n <= 200:
            return "orta"
        return "uzun"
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


def sinif_karsilastirma_tablosu(baslik, alan, olta, mesru):
    c1 = Counter(deger_metni(alan, alan_degeri(k, alan)) for k in olta)
    c0 = Counter(deger_metni(alan, alan_degeri(k, alan)) for k in mesru)
    degerler = sorted(set(c1) | set(c0), key=lambda d: (-(c1[d] + c0[d]), d))
    n1, n0 = len(olta), len(mesru)
    satirlar = [
        f"### {baslik}", "",
        f"| Değer | Oltalama (n={n1}) | Oltalama % | Meşru (n={n0}) | Meşru % |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for d in degerler:
        o1 = f"%{c1[d] / n1 * 100:.1f}" if n1 else "-"
        o0 = f"%{c0[d] / n0 * 100:.1f}" if n0 else "-"
        satirlar.append(f"| {d} | {c1[d]} | {o1} | {c0[d]} | {o0} |")
    satirlar.append("")
    return satirlar


def uzunluk_ozet_tablosu(olta, mesru):
    satirlar = [
        "### Metin uzunluğu (karakter ve kelime)", "",
        "| Sınıf | Kayıt | Ort. karakter | Min–Maks karakter | Ort. kelime | Min–Maks kelime |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ad, grup in (("Oltalama (1)", olta), ("Meşru (0)", mesru)):
        if not grup:
            satirlar.append(f"| {ad} | 0 | - | - | - | - |")
            continue
        karakter = [len(k.get("metin") or "") for k in grup]
        kelime = [len((k.get("metin") or "").split()) for k in grup]
        satirlar.append(
            f"| {ad} | {len(grup)} | {sum(karakter) / len(grup):.1f} | "
            f"{min(karakter)}–{max(karakter)} | {sum(kelime) / len(grup):.1f} | "
            f"{min(kelime)}–{max(kelime)} |"
        )
    satirlar.append("")
    return satirlar


def sinif_bazli_denetim(kayitlar):
    olta = [k for k in kayitlar if k.get("etiket") == 1]
    mesru = [k for k in kayitlar if k.get("etiket") == 0]
    satirlar = [
        "## Sınıf Bazlı Kısayol Denetimi (Oltalama vs Meşru)", "",
        f"- Oltalama (`etiket == 1`): {len(olta)} kayıt",
        f"- Meşru (`etiket == 0`): {len(mesru)} kayıt", "",
    ]
    for alan, baslik in (
        ("link_var", "Link var mı"),
        ("kurum", "Kurum"),
        ("dil_kalitesi", "Dil kalitesi"),
        ("uzunluk", "Uzunluk dağılımı"),
    ):
        satirlar += sinif_karsilastirma_tablosu(baslik, alan, olta, mesru)
    satirlar += uzunluk_ozet_tablosu(olta, mesru)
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

    satirlar += sinif_bazli_denetim(kayitlar)

    metin = "\n".join(satirlar) + "\n"
    print(metin)
    cikti = Path(a.cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(metin, encoding="utf-8")
    print(f"→ {cikti}")


if __name__ == "__main__":
    main()
