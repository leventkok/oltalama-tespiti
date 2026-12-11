"""Kontrat doğrulayıcısı. Bir dosya ancak bu betikten hatasız geçerse teslim edilir.

Kullanım: python scripts/validate.py data/processed/synth_all.jsonl data/splits/D3_train.jsonl
Çıkış kodu: 0 = hepsi geçti, 1 = en az bir hata var.
"""
import hashlib
import json
import re
import sys
from collections import Counter

from schema import ALANLAR, BILINMIYOR_IZINLI_KAYNAKLAR, IZINLI, YER_TUTUCULAR

YASAK = [
    (r"https?://|www\.", "normalize edilmemiş URL"),
    (r"\b0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b", "normalize edilmemiş telefon"),
    (r"\bTR\d{2}[\s\d]{20,}", "normalize edilmemiş IBAN"),
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", "normalize edilmemiş e-posta"),
    (r"\*\*|^#+\s", "markdown kalıntısı"),
    (r"^(İşte|Tabii|Elbette)\b", "LLM giriş cümlesi"),
]


def kontrol(yol):
    hatalar, idler, sayac = [], set(), Counter()
    with open(yol, encoding="utf-8") as f:
        for no, satir in enumerate(f, 1):
            try:
                k = json.loads(satir)
            except json.JSONDecodeError:
                hatalar.append(f"{no}: JSON okunamadı"); continue
            if list(k.keys()) != ALANLAR:
                hatalar.append(f"{no}: alanlar/sıra uyumsuz")
            for alan, izinli in IZINLI.items():
                if k.get(alan) not in izinli:
                    hatalar.append(f"{no}: {alan}={k.get(alan)!r} izinli değil")
                elif k.get(alan) == "bilinmiyor" and k.get("kaynak") not in BILINMIYOR_IZINLI_KAYNAKLAR:
                    hatalar.append(f"{no}: {alan}='bilinmiyor' yalnızca dış kaynaklarda kullanılabilir")
            if k.get("id") in idler:
                hatalar.append(f"{no}: tekrar eden id {k.get('id')}")
            idler.add(k.get("id"))
            metin = k.get("metin") or ""
            if not metin.strip():
                hatalar.append(f"{no}: boş metin")
            for kalip, ad in YASAK:
                if re.search(kalip, metin, re.MULTILINE):
                    hatalar.append(f"{no}: {ad}")
            if k.get("kaynak") in {"sentetik", "olta_tr"}:  # gerçek mesajlarda köşeli parantez içeriktir
                for yt in set(re.findall(r"\[[^\]]+\]", metin)) - YER_TUTUCULAR:
                    hatalar.append(f"{no}: izinsiz yer tutucu {yt}")
            if k.get("link_var") != ("[LINK]" in metin):
                hatalar.append(f"{no}: link_var tutarsız")
            if k.get("etiket") == 0 and k.get("taktik") != "bilgilendirme":
                hatalar.append(f"{no}: meşru kayıtta taktik 'bilgilendirme' olmalı")
            if k.get("kaynak") == "sentetik" and not k.get("senaryo_id"):
                hatalar.append(f"{no}: sentetik kayıtta senaryo_id yok")
            if k.get("kanal") == "sms" and k.get("konu"):
                hatalar.append(f"{no}: SMS kaydında konu dolu")
            sayac[k.get("etiket")] += 1
    print(f"{yol}: {sum(sayac.values())} kayıt, etiket dağılımı {dict(sayac)}")
    print("sha256:", hashlib.sha256(open(yol, "rb").read()).hexdigest())
    for h in hatalar[:50]:
        print("HATA", h)
    if len(hatalar) > 50:
        print(f"... ve {len(hatalar) - 50} hata daha")
    return not hatalar


if __name__ == "__main__":
    sonuc = [kontrol(y) for y in sys.argv[1:]]
    sys.exit(0 if all(sonuc) else 1)
