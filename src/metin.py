"""Türkçe metin yardımcıları. Kaydedilen modeller bu modüle başvurur; adını değiştirmeyin."""
import re

_YT = re.compile(r"\[(?:LINK|TELEFON|EPOSTA|AD|HESAP|NUMARA)\]")


def turkce_kucuk(metin: str) -> str:
    """Python'un lower()'ı 'İ'yi 'i̇' (noktalı birleşik karakter) yapar ve kelimeyi böler.
    Türkçe kurala göre önce İ→i, I→ı dönüştürülür. Yer tutucular [link] gibi korunur."""
    metin = _YT.sub(lambda m: m.group(0).lower(), metin)
    return metin.replace("İ", "i").replace("I", "ı").lower()
