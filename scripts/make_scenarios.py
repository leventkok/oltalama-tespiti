"""Senaryo matrisini üretir → data/scenarios.csv

Kurum × taktik × kanal kombinasyonlarının hepsi alınır (11 × 5 × 2 = 110),
uzunluk, dil kalitesi, ton, bağlantı, zaman ifadesi, güvenlik dili ve
Türkçe karaktersiz yazım rastgele atanır. Meşru eş aynı senaryo_id'yi taşır.

Kullanım: python scripts/make_scenarios.py
"""
import csv
import itertools
import random
from pathlib import Path

from schema import KURUMLAR

TAKTIKLER = ["aciliyet", "odul", "korku_ceza", "otorite", "merak"]
KANALLAR = ["email", "sms"]

# Meşru eş için kurum başına mesaj türleri (Sentetik Veri Üretim Kılavuzu).
MESRU_TURLER = {
    "banka": ["ekstre_bilgilendirmesi", "harcama_bildirimi", "kampanya_duyurusu", "sifre_degisikligi_onayi"],
    "kargo": ["teslimat_bildirimi", "dagitima_cikti", "subede_bekliyor"],
    "edevlet": ["randevu_hatirlatma", "basvuru_sonucu", "sistem_bakim_duyurusu"],
    "gib": ["beyanname_hatirlatma", "son_odeme_tarihi_duyurusu"],
    "ptt": ["gonderi_bildirimi", "havale_bildirimi", "subede_bekliyor"],
    "gsm": ["fatura_bildirimi", "paket_yenileme", "tarife_degisikligi"],
    "eticaret": ["siparis_onayi", "kargoya_verildi", "iade_onayi"],
    "sosyal_medya": ["yeni_cihaz_girisi", "dogrulama_kodu"],
    "kripto": ["yatirma_onayi", "cekme_onayi", "guvenlik_bildirimi"],
    "egitim": ["ders_kayit_duyurusu", "sinav_takvimi", "harc_hatirlatma"],
    "fatura": ["fatura_bildirimi", "planli_kesinti_duyurusu"],
}

# Taklit edilen / gönderen kurum adları. Prompt'a sırayla verilir.
KURUM_ADLARI = {
    "banka": ["Ziraat Bankası", "İş Bankası", "Garanti BBVA", "Akbank", "Yapı Kredi"],
    "kargo": ["Yurtiçi Kargo", "Aras Kargo", "MNG Kargo", "Sürat Kargo"],
    "edevlet": ["e-Devlet Kapısı", "SGK", "Nüfus ve Vatandaşlık İşleri"],
    "gib": ["Gelir İdaresi Başkanlığı", "Vergi Dairesi"],
    "ptt": ["PTT"],
    "gsm": ["Turkcell", "Vodafone", "Türk Telekom"],
    "eticaret": ["Trendyol", "Hepsiburada", "Amazon Türkiye", "n11"],
    "sosyal_medya": ["Instagram", "Facebook", "WhatsApp", "X (Twitter)"],
    "kripto": ["BtcTurk", "Paribu", "Binance TR"],
    "egitim": ["Üniversite Öğrenci İşleri", "e-Okul", "ÖSYM"],
    "fatura": ["Enerjisa", "İSKİ", "İGDAŞ", "AYEDAŞ"],
}


def main(cikti="data/scenarios.csv", seed=42):
    rnd = random.Random(seed)
    satirlar = []
    for i, (kurum, taktik, kanal) in enumerate(itertools.product(KURUMLAR, TAKTIKLER, KANALLAR)):
        satirlar.append({
            "senaryo_id": f"SC-{i:04d}",
            "kurum": kurum,
            "kurum_adi": rnd.choice(KURUM_ADLARI[kurum]),
            "taktik": taktik,
            "kanal": kanal,
            "uzunluk": "kisa" if kanal == "sms" else rnd.choice(["kisa", "orta", "uzun"]),
            "dil_kalitesi": rnd.choices(["temiz", "hafif_hatali", "bozuk"], [0.6, 0.25, 0.15])[0],
            "ton": rnd.choice(["resmi", "yari_resmi", "samimi"]),
            "mesaj_turu": rnd.choice(MESRU_TURLER[kurum]),
            "link_var_mi": rnd.choice(["evet", "hayır"]),
            "zaman_ifadesi_var_mi": rnd.choice(["evet", "hayır"]),
            # Kısayol önlemleri (SHAP bulgusu): bu alanlar oltalama ve meşru eşte aynıdır,
            # böylece "güvenlik" dili ve Türkçe karaktersiz yazım tek bir sınıfa ait bir işaret olmaz.
            "guvenlik_dili_var_mi": rnd.choices(["evet", "hayır"], [0.4, 0.6])[0],
            "turkce_karaktersiz": rnd.choices(["evet", "hayır"], [0.3, 0.7] if kanal == "sms" else [0.1, 0.9])[0],
        })
    Path(cikti).parent.mkdir(parents=True, exist_ok=True)
    with open(cikti, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    print(f"{len(satirlar)} senaryo → {cikti}")


if __name__ == "__main__":
    main()
