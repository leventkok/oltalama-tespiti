"""Ekip üyelerinin yapay zekâ ile topladığı gerçek mesajları birleştirir.

Girdi : data/raw/real/toplanan/toplanan_<ad>_<tarih>.jsonl  (docs/veri_toplama_promptu.md formatı)
Çıktı : data/raw/real/etiketleme.jsonl     — "emin" kayıtlar; preprocess.py real'in girdisi
        data/raw/real/supheli_inceleme.jsonl — "supheli" kayıtlar; elle bakılır, uygunsa
                                               emin_mi=emin yapılıp yeniden birleştirilir
        data/reports/toplama_ozeti.md       — kişi / kurum / etiket sayıları

Yapılanlar: bozuk satır raporu, izinli değer kontrolü, küçük düzeltmeler (ör. "1" → 1),
kişiler arası birebir ve yakın kopya elemesi (aynı kampanya SMS'i birden fazla kişiye gelmiş olabilir).

Kullanım:
  python scripts/toplanan_birlestir.py                         # varsayılan klasör
  python scripts/toplanan_birlestir.py --esik 0.90 --girdi "data/raw/real/toplanan/*.jsonl"
  python scripts/preprocess.py real --input data/raw/real/etiketleme.jsonl
"""
import argparse
import glob
import json
import re
from collections import Counter
from pathlib import Path

from schema import IZINLI, KURUMLAR, yaz_jsonl

ALANLAR = ["toplayan", "kaynak_tipi", "alinma_tarihi", "kanal", "konu", "metin", "etiket",
           "kurum", "taktik", "mesaj_turu", "dil_kalitesi", "ton", "emin_mi", "not"]
KAYNAK_TIPLERI = {"gmail_spam", "gmail_gelen", "sms", "whatsapp", "diger"}
IZINLI_TOPLAMA = {
    "kanal": IZINLI["kanal"],
    "kurum": set(KURUMLAR) | {"diger"},
    "taktik": IZINLI["taktik"] - {"bilinmiyor"},
    "dil_kalitesi": IZINLI["dil_kalitesi"] - {"bilinmiyor"},
    "ton": IZINLI["ton"] - {"bilinmiyor"},
    "emin_mi": {"emin", "supheli"},
    "kaynak_tipi": KAYNAK_TIPLERI,
}


def satirlari_oku(yol):
    """Kod bloğu işaretlerini ve boş satırları atlayarak JSON satırlarını okur."""
    for no, satir in enumerate(open(yol, encoding="utf-8-sig"), 1):
        s = satir.strip().rstrip(",")
        if not s or s.startswith("```"):
            continue
        try:
            yield no, json.loads(s), None
        except json.JSONDecodeError as e:
            yield no, None, f"JSON okunamadı ({e.msg})"


def duzelt_ve_denetle(k):
    hatalar = []
    for a in ALANLAR:
        k.setdefault(a, None)
    if isinstance(k["etiket"], str) and k["etiket"].strip() in {"0", "1"}:
        k["etiket"] = int(k["etiket"].strip())
    for a in ("kanal", "kurum", "taktik", "dil_kalitesi", "ton", "emin_mi", "kaynak_tipi"):
        if isinstance(k[a], str):
            k[a] = k[a].strip().lower()
    if k["etiket"] == 0:
        k["taktik"] = "bilgilendirme"
    if k["kanal"] == "sms":
        k["konu"] = None
    if not (k["metin"] or "").strip():
        hatalar.append("boş metin")
    if k["etiket"] not in (0, 1):
        hatalar.append(f"etiket={k['etiket']!r}")
    for alan, izinli in IZINLI_TOPLAMA.items():
        if k[alan] not in izinli:
            hatalar.append(f"{alan}={k[alan]!r}")
    if k["etiket"] == 1 and k["taktik"] == "bilgilendirme":
        hatalar.append("oltalama kaydında taktik 'bilgilendirme' olamaz")
    if not k["toplayan"]:
        hatalar.append("toplayan boş")
    return hatalar


_KATLA = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosucgiosuaiu")
_URL = re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+(\.[\w-]+)+/\S*|\[[A-Z]+\])")


def benzerlik_metni(metin):
    """Kopya karşılaştırması için: link, yer tutucu ve sayılar atılır, Türkçe karakterler katlanır.
    Aynı kampanyanın farklı linkli / farklı yazılmış kopyaları böylece eşleşir."""
    m = _URL.sub(" ", metin)
    m = re.sub(r"\d+", " ", m).translate(_KATLA).lower()
    return re.sub(r"[\W_]+", " ", m).strip()


def yakin_kopyalari_isaretle(kayitlar, esik):
    """Karakter 3-5 gram TF-IDF kosinüs benzerliği; ilk gelen kalır."""
    if len(kayitlar) < 2:
        return [False] * len(kayitlar)
    from sklearn.feature_extraction.text import TfidfVectorizer
    X = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(
        [benzerlik_metni(k["metin"]) for k in kayitlar])
    sil = [False] * len(kayitlar)
    for bas in range(0, len(kayitlar), 1000):
        S = (X[bas:bas + 1000] @ X.T).toarray()
        for i in range(S.shape[0]):
            gi = bas + i
            if sil[gi]:
                continue
            for j in (S[i] > esik).nonzero()[0]:
                if j > gi:
                    sil[j] = True
    return sil


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--girdi", default="data/raw/real/toplanan/*.jsonl")
    p.add_argument("--esik", type=float, default=0.90)
    p.add_argument("--cikti", default="data/raw/real/etiketleme.jsonl")
    p.add_argument("--supheli", default="data/raw/real/supheli_inceleme.jsonl")
    p.add_argument("--ozet", default="data/reports/toplama_ozeti.md")
    a = p.parse_args()

    dosyalar = sorted(glob.glob(a.girdi))
    if not dosyalar:
        raise SystemExit(f"Dosya bulunamadı: {a.girdi}")

    gecerli, hatali = [], 0
    for yol in dosyalar:
        for no, k, hata in satirlari_oku(yol):
            hatalar = [hata] if hata else duzelt_ve_denetle(k)
            if hatalar:
                hatali += 1
                print(f"HATA {Path(yol).name}:{no}: {'; '.join(hatalar)}")
                continue
            k["_dosya"] = Path(yol).name
            gecerli.append(k)

    # birebir kopyalar (aynı mesaj iki kişiden gelmiş olabilir)
    gorulen, tekil = set(), []
    for k in gecerli:
        h = benzerlik_metni(k["metin"])
        if h not in gorulen:
            gorulen.add(h)
            tekil.append(k)
    sil = yakin_kopyalari_isaretle(tekil, a.esik)
    kalan = [k for k, s in zip(tekil, sil) if not s]

    def preprocess_bicimi(k):
        notlar = [f"toplayan={k['toplayan']}", f"kaynak={k['kaynak_tipi']}"]
        if k["alinma_tarihi"]:
            notlar.append(f"tarih={k['alinma_tarihi']}")
        if k["not"]:
            notlar.append(str(k["not"]))
        return {"konu": k["konu"], "metin": k["metin"], "etiket": k["etiket"], "kanal": k["kanal"],
                "kurum": k["kurum"], "taktik": k["taktik"], "dil_kalitesi": k["dil_kalitesi"],
                "ton": k["ton"], "mesaj_turu": k["mesaj_turu"], "not": "; ".join(notlar)}

    emin = [k for k in kalan if k["emin_mi"] == "emin"]
    supheli = [k for k in kalan if k["emin_mi"] == "supheli"]
    yaz_jsonl([preprocess_bicimi(k) for k in emin], a.cikti)
    yaz_jsonl([{**preprocess_bicimi(k), "emin_mi": "supheli", "toplayan": k["toplayan"]} for k in supheli],
              a.supheli)

    # özet
    kisi = Counter((k["toplayan"], k["etiket"]) for k in emin)
    kurum = Counter((k["kurum"], k["etiket"]) for k in emin)
    kanal = Counter((k["kanal"], k["etiket"]) for k in emin)
    n1 = sum(k["etiket"] for k in emin)
    satirlar = [
        "# Toplama özeti", "",
        f"- Dosya: {len(dosyalar)} | geçerli satır: {len(gecerli)} | hatalı satır: {hatali}",
        f"- Birebir kopya: {len(gecerli) - len(tekil)} | yakın kopya (>{a.esik}): {sum(sil)}",
        f"- **Kullanılabilir (emin): {len(emin)} — {n1} oltalama / {len(emin) - n1} meşru**",
        f"- İncelenecek (şüpheli): {len(supheli)}", "",
        "| Toplayan | Oltalama | Meşru |", "| --- | --- | --- |",
        *[f"| {t} | {kisi[(t, 1)]} | {kisi[(t, 0)]} |" for t in sorted({t for t, _ in kisi})],
        "", "| Kurum | Oltalama | Meşru |", "| --- | --- | --- |",
        *[f"| {u} | {kurum[(u, 1)]} | {kurum[(u, 0)]} |" for u in sorted({u for u, _ in kurum})],
        "", "| Kanal | Oltalama | Meşru |", "| --- | --- | --- |",
        *[f"| {c} | {kanal[(c, 1)]} | {kanal[(c, 0)]} |" for c in sorted({c for c, _ in kanal})],
        "", f"Hedef: en az 150 oltalama (kontrat eşiği). Şu an: {n1}.",
    ]
    Path(a.ozet).parent.mkdir(parents=True, exist_ok=True)
    Path(a.ozet).write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print("\n".join(satirlar))
    print(f"\n→ {a.cikti}\n→ {a.supheli}\n→ {a.ozet}")


if __name__ == "__main__":
    main()
