"""Veri kontratı v2.0 — tüm betiklerin ortak tanımları.

Bu dosyadaki değerler Veri Kontratı belgesiyle birebir aynıdır.
Değişiklik önce belgede onaylanır, sonra burada güncellenir.
"""
import json
from pathlib import Path

ALANLAR = [
    "id", "konu", "metin", "etiket", "kanal", "kurum", "taktik", "mesaj_turu",
    "kaynak", "ureten_model", "senaryo_id", "uzunluk", "dil_kalitesi", "ton",
    "link_var", "elle_kontrol", "olusturma_tarihi", "not",
]

KURUMLAR = ["banka", "kargo", "edevlet", "gib", "ptt", "gsm", "eticaret",
            "sosyal_medya", "kripto", "egitim", "fatura"]

IZINLI = {
    "etiket": {0, 1},
    "kanal": {"email", "sms"},
    "kurum": set(KURUMLAR) | {"diger"},
    "taktik": {"aciliyet", "odul", "korku_ceza", "otorite", "merak", "bilgilendirme", "bilinmiyor"},
    "kaynak": {"gercek", "olta_tr", "turkphish_v2", "uci_spam", "turkish_sms", "ceviri", "sentetik"},
    "ureten_model": {"insan", "olta_tr", "turkphish_v2", "ceviri", "sablon"},
    "uzunluk": {"kisa", "orta", "uzun"},
    "dil_kalitesi": {"temiz", "hafif_hatali", "bozuk", "bilinmiyor"},
    "ton": {"resmi", "yari_resmi", "samimi", "bilinmiyor"},
}

# "bilinmiyor" yalnızca dış kaynaklarda (olta_tr, uci_spam, turkish_sms) kullanılabilir.
BILINMIYOR_IZINLI_KAYNAKLAR = {"olta_tr", "turkphish_v2", "uci_spam", "turkish_sms", "ceviri", "sentetik"}

YER_TUTUCULAR = {"[LINK]", "[TELEFON]", "[EPOSTA]", "[AD]", "[HESAP]", "[NUMARA]", "[KURUM]",
                 "[SAAT]", "[TARIH]", "[KOD]", "[SAYI]"}

ID_ONEK = {"gercek": "REAL", "olta_tr": "OLTA", "turkphish_v2": "TPH",
           "uci_spam": "UCI", "turkish_sms": "SMS", "ceviri": "CEV", "sentetik": "SENT"}


def uzunluk_hesapla(metin: str, kanal: str) -> str:
    if kanal == "sms":
        return "kisa"
    n = len(metin.split())
    if n < 80:
        return "kisa"
    if n <= 200:
        return "orta"
    return "uzun"


def kayit_olustur(**alanlar) -> dict:
    """Alanları kontrattaki sırayla dizer; eksik alanları None yapar."""
    return {a: alanlar.get(a) for a in ALANLAR}


def oku_jsonl(yol):
    with open(yol, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def yaz_jsonl(kayitlar, yol):
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        for k in kayitlar:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
