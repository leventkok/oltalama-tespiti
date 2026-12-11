"""Veri yükleme ve altın test koruması."""
import hashlib
import json
from pathlib import Path

OZET_DOSYASI = Path("configs/golden_sha256.txt")


def oku_jsonl(yol):
    with open(yol, encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def yaz_jsonl(kayitlar, yol):
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        for k in kayitlar:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")


def girdi_metni(k: dict) -> str:
    """Modele verilen metin: e-postada konu + gövde, SMS'te yalnızca gövde."""
    return f"{k['konu']}\n{k['metin']}" if k.get("konu") else k["metin"]


def altin_test_yukle(yol="data/processed/golden_test.jsonl"):
    """Altın testi yükler; SHA-256 özeti kilitli özetle uyuşmazsa durur.
    Çapraz doğrulama katı gibi başka bir test dosyası verilirse özet denetlenmez."""
    yol = Path(yol)
    if yol.name != "golden_test.jsonl":
        return oku_jsonl(yol)
    if OZET_DOSYASI.exists():
        beklenen = OZET_DOSYASI.read_text().strip()
        gercek = hashlib.sha256(yol.read_bytes()).hexdigest()
        if gercek != beklenen:
            raise SystemExit(f"ALTIN TEST DEĞİŞMİŞ!\n beklenen {beklenen}\n bulunan  {gercek}\n"
                             "Bircan'la konuşmadan devam etmeyin.")
    else:
        print("uyarı: configs/golden_sha256.txt yok, altın test özeti kontrol edilmedi")
    return oku_jsonl(yol)


def xy(kayitlar):
    return [girdi_metni(k) for k in kayitlar], [int(k["etiket"]) for k in kayitlar]
