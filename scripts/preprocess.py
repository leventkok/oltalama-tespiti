"""Tüm kaynakları kontrat şemasına çevirir ve normalize eder.

Alt komutlar:
  synth  — data/raw/synth/** ham JSONL + scenarios.csv → sentetik kayıtlar
           (gerçek tohumlu varyantlar: --raw-dir data/raw/synth_tohum --senaryolar data/tohum_scenarios.csv
            --id-onek TOH --out data/processed/synth_tohum.jsonl)
  table  — dış CSV/TSV/JSONL veri setleri (OLTA-TR, UCI, TurkishSMSCollection)
  real   — Bircan'ın elle etiketlediği gerçek veri tablosu (CSV)

Atılan / sorunlu kayıtlar data/reports/temizlik_raporu.jsonl dosyasına yazılır.

Örnekler:
  python scripts/preprocess.py synth --out data/interim/synth_clean.jsonl
  python scripts/preprocess.py table --input data/raw/olta_tr/olta_tr.csv --kaynak olta_tr \
      --metin-sutun body --etiket-sutun label --pozitif phishing --konu-sutun subject --kanal email \
      --out data/processed/olta_tr.jsonl
  python scripts/preprocess.py table --input data/raw/uci/trspam.csv --kaynak uci_spam \
      --metin-sutun text --etiket-sutun classification --pozitif spam --kanal email \
      --spam-incelemeye --out data/interim/uci_ham.jsonl
  python scripts/preprocess.py real --input data/raw/real/etiketleme.csv --out data/interim/real.jsonl
"""
import argparse
import csv
import datetime as dt
import json
from pathlib import Path

import pandas as pd

from normalize import normalize
from schema import (ID_ONEK, IZINLI, YER_TUTUCULAR, kayit_olustur, uzunluk_hesapla,
                    yaz_jsonl)

RAPOR = Path("data/reports/temizlik_raporu.jsonl")
BUGUN = dt.date.today().isoformat()


def raporla(kaynak, kimlik, sebep, metin):
    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    with open(RAPOR, "a", encoding="utf-8") as f:
        f.write(json.dumps({"kaynak": kaynak, "kimlik": kimlik, "sebep": sebep,
                            "metin": (metin or "")[:300]}, ensure_ascii=False) + "\n")


def tablo_oku(yol):
    yol = str(yol)
    if yol.endswith(".jsonl"):
        return pd.read_json(yol, lines=True)
    if yol.endswith(".json"):
        return pd.read_json(yol)
    sep = "\t" if yol.endswith(".tsv") else None
    return pd.read_csv(yol, sep=sep, engine="python", encoding="utf-8-sig")


# ---------- sentetik ----------
def synth(a):
    with open(a.senaryolar, encoding="utf-8") as f:
        senaryo = {s["senaryo_id"]: s for s in csv.DictReader(f)}
    cikti, atilan, sayac = [], 0, 0
    for dosya in sorted(Path(a.raw_dir).rglob("*.jsonl")):
        for no, satir in enumerate(open(dosya, encoding="utf-8"), 1):
            ham = json.loads(satir)
            s = senaryo.get(ham["senaryo_id"])
            kimlik = f"{dosya.name}:{no}"
            if s is None:
                raporla("sentetik", kimlik, "bilinmeyen_senaryo", ham.get("metin")); atilan += 1; continue
            konu, metin, sorunlar = normalize(ham.get("konu"), ham.get("metin"), sentetik=True,
                                              izinli=YER_TUTUCULAR)
            if s["kanal"] == "sms":
                konu = None
                if len(metin) > 320:
                    sorunlar.append("sms_cok_uzun")
            if sorunlar:
                raporla("sentetik", kimlik, ";".join(sorunlar), metin); atilan += 1; continue
            etiket = int(ham["etiket"])
            sayac += 1
            cikti.append(kayit_olustur(
                id=f"{a.id_onek}-{sayac:06d}", konu=konu, metin=metin, etiket=etiket, kanal=s["kanal"],
                kurum=s["kurum"], taktik=s["taktik"] if etiket == 1 else "bilgilendirme",
                mesaj_turu=ham.get("mesaj_turu") if etiket == 0 else None,
                kaynak="sentetik", ureten_model=ham["ureten_model"], senaryo_id=s["senaryo_id"],
                uzunluk=uzunluk_hesapla(metin, s["kanal"]), dil_kalitesi=s["dil_kalitesi"],
                ton=s["ton"], link_var="[LINK]" in metin, elle_kontrol=False,
                olusturma_tarihi=ham.get("olusturma_tarihi") or BUGUN, **{"not": None}))
    yaz_jsonl(cikti, a.out)
    print(f"sentetik: {len(cikti)} kayıt yazıldı, {atilan} kayıt atıldı → {a.out}")


# ---------- dış veri setleri ----------
def table(a):
    df = tablo_oku(a.input)
    pozitif = {p.strip().lower() for p in a.pozitif.split(",")}
    onek = ID_ONEK[a.kaynak]
    cikti, inceleme, atilan = [], [], 0
    for i, r in df.iterrows():
        etiket = 1 if str(r[a.etiket_sutun]).strip().lower() in pozitif else 0
        konu_ham = r[a.konu_sutun] if a.konu_sutun and pd.notna(r[a.konu_sutun]) else None
        metin_ham = str(r[a.metin_sutun]) if pd.notna(r[a.metin_sutun]) else ""
        llm = a.kaynak == "olta_tr"
        konu, metin, sorunlar = normalize(konu_ham, metin_ham, sentetik=llm,
                                          izinli=YER_TUTUCULAR if llm else None)
        if sorunlar:
            raporla(a.kaynak, f"satir{i}", ";".join(sorunlar), metin); atilan += 1; continue
        kayit = kayit_olustur(
            id=f"{onek}-{len(cikti) + len(inceleme) + 1:06d}", konu=konu if a.kanal == "email" else None,
            metin=metin, etiket=etiket, kanal=a.kanal, kurum="diger",
            taktik="bilgilendirme" if etiket == 0 else "bilinmiyor", mesaj_turu=None,
            kaynak=a.kaynak, ureten_model="olta_tr" if a.kaynak == "olta_tr" else "insan",
            senaryo_id=None, uzunluk=uzunluk_hesapla(metin, a.kanal), dil_kalitesi="bilinmiyor",
            ton="bilinmiyor", link_var="[LINK]" in metin, elle_kontrol=False,
            olusturma_tarihi=BUGUN, **{"not": None})
        # UCI/SMS'deki "spam" çoğunlukla reklamdır, oltalama değildir:
        # bu satırlar elle incelemeye gider; oltalama olanlar real tablosuna taşınır.
        if etiket == 1 and a.spam_incelemeye:
            inceleme.append(kayit)
        else:
            cikti.append(kayit)
    yaz_jsonl(cikti, a.out)
    print(f"{a.kaynak}: {len(cikti)} kayıt yazıldı, {atilan} kayıt atıldı → {a.out}")
    if inceleme:
        yol = Path("data/interim") / f"{a.kaynak}_spam_inceleme.csv"
        yol.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(inceleme)[["id", "konu", "metin"]].assign(oltalama_mi="").to_csv(
            yol, index=False, encoding="utf-8")
        print(f"{len(inceleme)} spam satırı elle incelemeye → {yol}")


# ---------- OLTA-TR ----------
# Zenodo 19472163: phishing.csv + legitimate.csv, etiket dosya adından gelir.
OLTA_KURUM = {"Finance": "banka", "Education": "egitim", "Retail": "eticaret",
              "Public Institutions": "edevlet", "Technology": "diger", "Defense Industry": "diger"}
OLTA_TAKTIK = {"Authority": "otorite", "Scarcity": "aciliyet", "Reciprocity": "odul"}
# Consistency, Liking, Unity, Social Proof → karşılığı yok: "bilinmiyor" (asıl değer not alanında)
OLTA_DIL = {"Very Good": "temiz", "Minor Errors": "hafif_hatali", "Major Errors": "bozuk"}
OLTA_TON = {"Formal": "resmi"}  # Urgent / Informational → "bilinmiyor" (asıl değer not alanında)


def olta(a):
    from collections import Counter
    from normalize import izinsiz_yer_tutucular
    cikti, atilan, koseli = [], 0, Counter()
    for dosya, etiket in ((a.phishing, 1), (a.legitimate, 0)):
        df = tablo_oku(dosya)
        for i, r in df.iterrows():
            ham = str(r[a.metin_sutun]) if pd.notna(r[a.metin_sutun]) else ""
            konu, metin, sorunlar = normalize(None, ham, sentetik=True, izinli=YER_TUTUCULAR)
            if sorunlar:
                for s in sorunlar:
                    if s.startswith("izinsiz_yer_tutucu:"):
                        koseli.update(izinsiz_yer_tutucular(metin, YER_TUTUCULAR))
                raporla("olta_tr", f"{Path(dosya).name}:{i + 2}", ";".join(sorunlar), metin)
                atilan += 1
                continue
            deger = lambda c: r[c] if c in df.columns and pd.notna(r[c]) else None
            notlar = [f"{c}={deger(c)}" for c in ("category", "tone", "cialdini", "credibility")
                      if deger(c) is not None]
            cikti.append(kayit_olustur(
                id=f"OLTA-{len(cikti) + 1:06d}", konu=konu, metin=metin, etiket=etiket, kanal="email",
                kurum=OLTA_KURUM.get(deger("sector"), "diger"),
                taktik=OLTA_TAKTIK.get(deger("cialdini"), "bilinmiyor") if etiket == 1 else "bilgilendirme",
                mesaj_turu=None, kaynak="olta_tr", ureten_model="olta_tr", senaryo_id=None,
                uzunluk=uzunluk_hesapla(metin, "email"),
                dil_kalitesi=OLTA_DIL.get(deger("grammar_level"), "bilinmiyor"),
                ton=OLTA_TON.get(deger("tone"), "bilinmiyor"), link_var="[LINK]" in metin,
                elle_kontrol=False, olusturma_tarihi=BUGUN, **{"not": "; ".join(notlar) or None}))
    yaz_jsonl(cikti, a.out)
    n1 = sum(k["etiket"] for k in cikti)
    print(f"olta_tr: {len(cikti)} kayıt ({n1} oltalama / {len(cikti) - n1} meşru), "
          f"{atilan} kayıt atıldı → {a.out}")
    if koseli:
        print("En sık izinsiz köşeli ifadeler (normalize.py TAKMA_ADLAR'a eklenmeli):")
        for t, n in koseli.most_common(20):
            print(f"  {n:5d}  {t}")


# ---------- gerçek veri ----------
GERCEK_SUTUNLAR = ["konu", "metin", "etiket", "kanal", "kurum", "taktik",
                   "dil_kalitesi", "ton", "mesaj_turu", "not"]


def real(a):
    df = tablo_oku(a.input)
    eksik = [c for c in ["metin", "etiket", "kanal", "kurum", "taktik", "dil_kalitesi", "ton"]
             if c not in df.columns]
    if eksik:
        raise SystemExit(f"Etiketleme tablosunda eksik sütun: {eksik}")
    cikti, atilan = [], 0
    for i, r in df.iterrows():
        g = {c: (r[c] if c in df.columns and pd.notna(r[c]) else None) for c in GERCEK_SUTUNLAR}
        # Gerçek mesajdaki köşeli parantezler ([Sistem Bildirimi] gibi) dolandırıcının kendi içeriğidir;
        # izinsiz yer tutucu denetimi yalnızca LLM üretimi veride (sentetik, OLTA-TR) yapılır.
        konu, metin, sorunlar = normalize(g["konu"], str(g["metin"] or ""), izinli=None)
        degerler = {"kanal": g["kanal"], "kurum": g["kurum"], "taktik": g["taktik"],
                    "dil_kalitesi": g["dil_kalitesi"], "ton": g["ton"]}
        for alan, deger in degerler.items():
            if deger not in IZINLI[alan] or deger == "bilinmiyor":
                sorunlar.append(f"{alan}={deger}")
        if sorunlar:
            raporla("gercek", f"satir{i + 2}", ";".join(sorunlar), metin); atilan += 1; continue
        etiket = int(g["etiket"])
        cikti.append(kayit_olustur(
            id=f"REAL-{len(cikti) + 1:06d}", konu=konu if g["kanal"] == "email" else None,
            metin=metin, etiket=etiket, kanal=g["kanal"], kurum=g["kurum"],
            taktik=g["taktik"] if etiket == 1 else "bilgilendirme", mesaj_turu=g["mesaj_turu"],
            kaynak="gercek", ureten_model="insan", senaryo_id=None,
            uzunluk=uzunluk_hesapla(metin, g["kanal"]), dil_kalitesi=g["dil_kalitesi"],
            ton=g["ton"], link_var="[LINK]" in metin, elle_kontrol=True,
            olusturma_tarihi=BUGUN, **{"not": g["not"]}))
    yaz_jsonl(cikti, a.out)
    print(f"gerçek: {len(cikti)} kayıt yazıldı, {atilan} satır hatalı (rapora bakın) → {a.out}")


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)

    s = alt.add_parser("synth")
    s.add_argument("--raw-dir", default="data/raw/synth")
    s.add_argument("--senaryolar", default="data/scenarios.csv")
    s.add_argument("--out", default="data/interim/synth_clean.jsonl")
    s.add_argument("--id-onek", default="SYN", help="gerçek tohumlu varyantlar için TOH")

    t = alt.add_parser("table")
    t.add_argument("--input", required=True)
    t.add_argument("--kaynak", required=True, choices=["olta_tr", "uci_spam", "turkish_sms"])
    t.add_argument("--metin-sutun", required=True)
    t.add_argument("--etiket-sutun", required=True)
    t.add_argument("--pozitif", required=True, help="pozitif etiket değerleri, virgülle")
    t.add_argument("--konu-sutun", default=None)
    t.add_argument("--kanal", required=True, choices=["email", "sms"])
    t.add_argument("--spam-incelemeye", action="store_true")
    t.add_argument("--out", required=True)

    o = alt.add_parser("olta")
    o.add_argument("--phishing", default="data/raw/olta_tr/phishing.csv")
    o.add_argument("--legitimate", default="data/raw/olta_tr/legitimate.csv")
    o.add_argument("--metin-sutun", default="email_with_url")
    o.add_argument("--out", default="data/processed/olta_tr.jsonl")

    r = alt.add_parser("real")
    r.add_argument("--input", required=True)
    r.add_argument("--out", default="data/interim/real.jsonl")

    a = p.parse_args()
    {"synth": synth, "table": table, "olta": olta, "real": real}[a.komut](a)


if __name__ == "__main__":
    main()
