#!/usr/bin/env python3
"""UCI Turkish Spam V01 (id 530) spam e-postalarından OLTALAMA ADAYLARINI ayıklar.

Bu veri kümesi 'spam vs normal' ayrımı yapar, phishing etiketi YOKTUR. Spam'in bir
kısmı oltalamadır (sahte link + hesap/şifre doğrulama + aciliyet + ödül tuzağı), çoğu
ise sadece reklam/toplu postadır. Bu script spam kayıtlarını oltalama sinyaline göre
puanlar ve İNCELENECEK bir aday listesi üretir — otomatik etiketlemez.

Çıktı: her satır bir aday; `oltalama_mi` alanı null. Levent true/false yapar, onaylılar
sonra toplanan formatına çevrilir. Bahis/kumar spam'i tamamen elenir (kontrat v2.0).

Kullanım:
    python scripts/uci_oltalama_ayikla.py --csv trspam.csv \
        --out data/raw/real/uci_oltalama_adaylari.jsonl [--esik 2]
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalize import normalize  # köşeli/link/kişisel maskeleme için

BAHIS = re.compile(r"bahis|kumar|casino|iddaa|\bbet\b|betting|slot|rulet|poker|freebet|deneme bonus", re.I)

# Oltalama sinyalleri (ham metinde, küçük harfe çevrilmiş halde aranır)
SINYALLER = {
    "link": re.compile(r"https?://|www\.|tıkla|bağlant|linke|url", re.I),
    "kimlik": re.compile(r"hesab|şifre|parola|doğrula|güncelle|oturum|giriş yap|kimlik|"
                         r"\btc\b|iban|kart numar|kredi kart|cvv|\bpin\b|güvenlik kod", re.I),
    "aciliyet": re.compile(r"acil|hemen|son (gün|süre|tarih)|askıya|kapat|kilitlen|bloke|"
                           r"iptal|ceza|uyarı|dikkat|24 saat|derhal|ivedi", re.I),
    "odul": re.compile(r"kazand|ödül|hediye|çekiliş|bedava|ücretsiz|tebrik|iade|"
                       r"para iade|fatura|puan|indirim kodu", re.I),
}


def csv_oku(yol):
    """Türkçe CSV'yi dener (utf-8 → cp1254 → iso-8859-9), başlık ve sütunları sezer."""
    ham = None
    for kod in ("utf-8-sig", "utf-8", "cp1254", "iso-8859-9"):
        try:
            ham = Path(yol).read_text(encoding=kod)
            break
        except (UnicodeDecodeError, LookupError):
            continue
    if ham is None:
        raise SystemExit(f"CSV okunamadı (kodlama): {yol}")
    try:
        lehce = csv.Sniffer().sniff(ham[:4096], delimiters=",;\t")
    except csv.Error:
        lehce = csv.excel
    satirlar = list(csv.reader(io.StringIO(ham), lehce))
    if not satirlar:
        raise SystemExit("CSV boş")
    bas = [h.strip().lower() for h in satirlar[0]]
    # metin ve etiket sütunlarını adıyla ya da konumla bul
    def idx(adlar, varsayilan):
        for a in adlar:
            if a in bas:
                return bas.index(a)
        return varsayilan
    basliklı = any(h in bas for h in ("text", "metin", "classification", "etiket", "class", "label"))
    govde = satirlar[1:] if basliklı else satirlar
    t_i = idx(("text", "metin", "mesaj", "icerik"), 0)
    e_i = idx(("classification", "class", "label", "etiket"), len(bas) - 1 if len(bas) > 1 else 1)
    return [(s[t_i], s[e_i] if len(s) > e_i else "") for s in govde if s and s[t_i].strip()]


def spam_mi(etiket, dagilim):
    """Etiket değerinden spam olup olmadığını çıkarır."""
    e = etiket.strip().lower()
    if "spam" in e:
        return True
    if e in ("1", "oltalama", "junk"):
        return True
    if e in ("0", "normal", "ham", "legit", "meşru", "mesru"):
        return False
    # bilinmeyen: azınlık sınıfı spam kabul (UCI'de 330 spam / 496 normal)
    return dagilim.get(e, 0) <= dagilim.get("_max", 1e9) / 2


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True, help="UCI trspam.csv yolu")
    p.add_argument("--out", default="data/raw/real/uci_oltalama_adaylari.jsonl")
    p.add_argument("--esik", type=int, default=2, help="aday için en az kaç sinyal (vars. 2)")
    a = p.parse_args()

    kayitlar = csv_oku(a.csv)
    dagilim = {}
    for _, e in kayitlar:
        dagilim[e.strip().lower()] = dagilim.get(e.strip().lower(), 0) + 1
    dagilim["_max"] = max((v for k, v in dagilim.items() if k != "_max"), default=0)

    adaylar, spam_say, bahis_say = [], 0, 0
    for ham, etiket in kayitlar:
        if not spam_mi(etiket, dagilim):
            continue
        spam_say += 1
        if BAHIS.search(ham):
            bahis_say += 1
            continue
        _, metin, _ = normalize(None, ham, sentetik=False, izinli=None)
        if not metin:
            continue
        vurdu = [ad for ad, rx in SINYALLER.items() if rx.search(ham)]
        skor = len(vurdu)
        # link ya da kimlik sinyali olmadan oltalama olması pek olası değil
        if skor < a.esik or not ({"link", "kimlik"} & set(vurdu)):
            continue
        adaylar.append({"uci_etiket": etiket.strip(), "skor": skor, "sinyaller": vurdu,
                        "metin": metin[:1500], "oltalama_mi": None})

    adaylar.sort(key=lambda k: k["skor"], reverse=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for k in adaylar:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")

    print(f"spam toplam: {spam_say} | bahis/kumar elenen: {bahis_say} | "
          f"oltalama adayı: {len(adaylar)} (eşik ≥{a.esik} sinyal, link|kimlik şart)")
    if adaylar:
        d = {}
        for k in adaylar:
            d[k["skor"]] = d.get(k["skor"], 0) + 1
        print("skor dağılımı:", {s: d[s] for s in sorted(d, reverse=True)})
    print(f"→ {out}  (oltalama_mi alanını true/false yap; onaylıları toplanan formatına çevireceğiz)")


if __name__ == "__main__":
    main()
