"""Açık veri setlerinden eğitim/doğrulama dosyaları üretir (kontrat v2.0).

Proje tezi: "sentetik/açık veriyle eğit, gerçek veriyle test et". Bu yüzden eğitim yalnızca açık
veri setlerinden (OLTA-TR, TurkPhish v2) gelir; gerçek veri (toplanan) yalnızca altın testtedir.
Her kaynak etikete göre tabakalı %85 eğitim / %15 doğrulama bölünür.

Deneyler (hepsi aynı kilitli altın testte ölçülür):
  E_olta      : yalnızca OLTA-TR
  E_turkphish : yalnızca TurkPhish v2
  E_birlesik  : OLTA-TR + TurkPhish v2

Ayrıca kaynaklar arası genelleme (Colab defterinde): bir sette eğit, diğerinin doğrulamasında test et.

Kullanım: python scripts/split.py
"""
import argparse
from collections import Counter
from pathlib import Path

from sklearn.model_selection import train_test_split

from dedupe import anahtar
from schema import kayit_olustur, oku_jsonl, uzunluk_hesapla, yaz_jsonl

SEED = 42


def gercek_egitim_normalize(k, i):
    """Dışarıdan gelen gerçek eğitim kaydını tam işlenmiş şemaya tamamlar (kaynak=gercek).
    Böylece birlesik'e karışınca ve ayrı dosyada validate'ten temiz geçer; yarın eklenecek
    gerçek mailler de aynı asgari alanlarla (metin, etiket, kanal...) uyumlu olur."""
    metin = k["metin"]
    kanal = k.get("kanal") or "sms"
    taktik = k.get("taktik") or ("bilgilendirme" if int(k["etiket"]) == 0 else "aciliyet")
    # Sentetik (şablonla üretilmiş) kayıtları dürüstçe "sentetik" etiketle; gerisi "gercek".
    sentetik = k.get("kaynak") == "sentetik"
    return kayit_olustur(
        id=k.get("id") or f"REAL-EGT-{i:04d}",
        konu=k.get("konu"), metin=metin, etiket=int(k["etiket"]),
        kanal=kanal, kurum=k.get("kurum") or "diger", taktik=taktik,
        mesaj_turu=k.get("mesaj_turu"),
        kaynak="sentetik" if sentetik else "gercek",
        ureten_model="sablon" if sentetik else "insan",
        senaryo_id=None, uzunluk=uzunluk_hesapla(metin, kanal),
        dil_kalitesi=k.get("dil_kalitesi") or "hafif_hatali", ton=k.get("ton") or "resmi",
        link_var=("[LINK]" in metin), elle_kontrol=None, olusturma_tarihi=None,
        **{"not": k.get("not") or ("sentetik odul-oltalama augmentasyonu" if sentetik else "gercek egitim (dis derleme)")})


def tabakali(kayitlar, val_orani=0.15):
    y = [k["etiket"] for k in kayitlar]
    tabaka = y if len(set(y)) > 1 and min(Counter(y).values()) >= 2 else None
    return train_test_split(kayitlar, test_size=val_orani, stratify=tabaka, random_state=SEED)


def oran_satiri(ad, kayitlar):
    c = Counter(k["etiket"] for k in kayitlar)
    n = len(kayitlar) or 1
    return f"| {ad} | {len(kayitlar)} | {c[1]} | {c[0]} | {c[1] / n:.0%} |"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--olta", default="data/processed/olta_tr.jsonl")
    p.add_argument("--turkphish", default="data/processed/turkphish_v2.jsonl")
    p.add_argument("--gercek-egitim", nargs="*", default=[],
                   help="eğitim/doğrulama tarafına katılacak GERÇEK kayıt dosyaları (ör. haber "
                        "derlemesi). Yalnızca E_birlesik'e girer; altın testle çakışanlar atılır.")
    p.add_argument("--golden", default="data/processed/golden_test.jsonl",
                   help="sızıntı denetimi için kilitli altın test (gercek-egitim bununla çakışamaz)")
    p.add_argument("--ceviri", nargs="*", default=[],
                   help="çeviri e-posta kayıtları (kaynak=ceviri); %70 eğitime, %30 simetrik ikincil teste")
    p.add_argument("--out-dir", default="data/splits")
    a = p.parse_args()
    out = Path(a.out_dir)

    d = {}
    kaynaklar = {}
    for ad, yol in (("olta", a.olta), ("turkphish", a.turkphish)):
        if Path(yol).exists():
            kaynaklar[ad] = oku_jsonl(yol)
            d[f"{ad}_train"], d[f"{ad}_val"] = tabakali(kaynaklar[ad])
        else:
            print(f"uyarı: {yol} yok, {ad} atlandı")

    if {"olta", "turkphish"} <= set(kaynaklar):
        d["birlesik_train"] = d["olta_train"] + d["turkphish_train"]
        d["birlesik_val"] = d["olta_val"] + d["turkphish_val"]

    # Gerçek eğitim verisi (haber derlemesi vb.): YALNIZCA E_birlesik'e, altın testten ayrık.
    ham_ge = [k for yol in a.gercek_egitim if Path(yol).exists() for k in oku_jsonl(yol)]
    ge = [gercek_egitim_normalize(k, i) for i, k in enumerate(ham_ge)]
    if ge:
        altin_anahtar = {anahtar(k["metin"]) for k in oku_jsonl(a.golden)} if Path(a.golden).exists() else set()
        gorulen, tekil = set(altin_anahtar), []
        for k in ge:  # altın testle VE kendi içinde çakışanları at (sızıntı önlenir)
            h = anahtar(k["metin"])
            if h not in gorulen:
                gorulen.add(h); tekil.append(k)
        atilan = len(ge) - len(tekil)
        ge_tr, ge_val = tabakali(tekil) if len(tekil) >= 4 else (tekil, [])
        d["gercek_egitim_train"], d["gercek_egitim_val"] = ge_tr, ge_val
        if "birlesik_train" in d:
            d["birlesik_train"] = d["birlesik_train"] + ge_tr
            d["birlesik_val"] = d["birlesik_val"] + ge_val
        print(f"gerçek eğitim: {len(tekil)} kayıt E_birlesik'e eklendi "
              f"(altın test/çift kopya atılan: {atilan})")

    # Çeviri e-posta: %70 eğitim (E_birlesik'e) + %30 simetrik ikincil test (data/processed/ceviri_test.jsonl)
    ce = [k for yol in a.ceviri if Path(yol).exists() for k in oku_jsonl(yol)]
    # oltalama/meşru dosyaları ayrı numaralandığı için id'ler çakışabilir → global tekil yap
    for _i, _k in enumerate(ce):
        _orig = _k.get("id", "")
        _k["id"] = f"CEV-{_i:05d}-{_orig[4:]}" if _orig.startswith("CEV-") else f"CEV-{_i:05d}"
    if ce:
        altin_k = {anahtar(k["metin"]) for k in oku_jsonl(a.golden)} if Path(a.golden).exists() else set()
        gor, ctek = set(altin_k), []
        for k in ce:
            h = anahtar(k["metin"])
            if h not in gor:
                gor.add(h); ctek.append(k)
        ce_train, ce_test = tabakali(ctek, val_orani=0.30)
        Path("data/processed").mkdir(parents=True, exist_ok=True)
        yaz_jsonl(ce_test, Path("data/processed/ceviri_test.jsonl"))
        d["ceviri_train"] = ce_train
        if "birlesik_train" in d:
            d["birlesik_train"] = d["birlesik_train"] + ce_train
        from collections import Counter as _C
        ct = _C(k["etiket"] for k in ce_test)
        print(f"çeviri: {len(ce_train)} eğitim (E_birlesik'e), {len(ce_test)} ikincil test "
              f"[{ct[1]} oltalama / {ct[0]} meşru] → data/processed/ceviri_test.jsonl; atılan {len(ce)-len(ctek)}")

    import random
    rnd = random.Random(SEED)
    for ad, kayitlar in d.items():
        rnd.shuffle(kayitlar)
        yaz_jsonl(kayitlar, out / f"{ad}.jsonl")

    print("| Dosya | Kayıt | Oltalama | Meşru | Oltalama payı |")
    print("| --- | --- | ---: | ---: | ---: |")
    for ad, kayitlar in d.items():
        print(oran_satiri(ad, kayitlar))
    print("\nEğitim açık veridir; gerçek veri yalnızca altın testtedir (lock_golden.py).")


if __name__ == "__main__":
    main()
