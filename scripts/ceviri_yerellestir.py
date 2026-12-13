#!/usr/bin/env python3
"""Çevrilmiş (İngilizceden) oltalama/meşru e-postayı işlenmiş şemaya çevirir (kaynak=ceviri).

Adımlar: (1) marka/kurum adlarını [KURUM]'a yerelleştir, (2) normalize ile maskele
([LINK]/[EPOSTA]/[TELEFON]/[SAYI]/[KOD]/[TARIH]/[SAAT]), (3) tam şema kaydı üret.

Çeviri Colab'da (transformers) yapılır; bu modül yalnızca yerelleştirme+maskeleme+şema
içindir, HF/GPU gerektirmez. Simetri: oltalama da meşru da aynı model karışımıyla çevrilir.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalize import normalize
from schema import kayit_olustur, uzunluk_hesapla

# Yabancı marka/kurum adları -> [KURUM] (gerçek kuruma işaret etmeyelim; maskeleme ilkesi)
_MARKALAR = re.compile(
    r"\b(paypal|netflix|metamask|apple|icloud|itunes|microsoft|outlook|hotmail|office\s?365|"
    r"amazon|ebay|aliexpress|google|gmail|facebook|instagram|whatsapp|linkedin|twitter|"
    r"binance|coinbase|blockchain|bitcoin|dropbox|docusign|adobe|spotify|"
    r"irs|hmrc|dhl|fedex|ups|usps|royal\s?mail|western\s?union|moneygram|"
    r"bank\s?of\s?america|wells\s?fargo|chase|citibank|citi|hsbc|barclays|santander|lloyds|"
    r"visa|mastercard|american\s?express|amex|walmart|wal-mart|costco|"
    r"global\s?(security|delivery)\s?comp\w*|security\s?company|courier\s?company)\b", re.I)

# Yabancı para/sembol -> yerelleştir (sonra [SAYI] maskeler)
def _para(metin):
    metin = re.sub(r"\$\s?(\d)", r"\1 USD ", metin)
    metin = re.sub(r"£\s?(\d)", r"\1 GBP ", metin)
    metin = re.sub(r"€\s?(\d)", r"\1 EUR ", metin)
    return metin


def kayit_uret(metin, etiket, model, konu=None, kanal="email", i=0):
    """Çevrilmiş metinden tam şema kaydı (kaynak=ceviri). model: üslup kaynağı (opus/nllb/m2m)."""
    etiket = int(etiket)
    ham = _MARKALAR.sub("[KURUM]", _para(metin or ""))
    _, temiz, _sorun = normalize(None, ham, sentetik=False, izinli=None)
    if not temiz:
        return None
    taktik = "bilgilendirme" if etiket == 0 else "aciliyet"
    return kayit_olustur(
        id=f"CEV-{model.upper()}-{i:04d}",
        konu=(konu or None), metin=temiz, etiket=etiket,
        kanal=kanal, kurum="diger", taktik=taktik, mesaj_turu=None,
        kaynak="ceviri", ureten_model="ceviri", senaryo_id=None,
        uzunluk=uzunluk_hesapla(temiz, kanal),
        dil_kalitesi="hafif_hatali", ton="resmi",
        link_var=("[LINK]" in temiz), elle_kontrol=None, olusturma_tarihi=None,
        **{"not": f"İngilizceden makine çevirisi (model={model}); marka->[KURUM]"})


if __name__ == "__main__":  # küçük kendini-test
    ornek = ("Verify your MetaMask Wallet. Unverified accounts will be suspended on "
             "Wednesday. Update now via http://bit.ly/abc or call +1 202 555 0147. Only $49.")
    k = kayit_uret(ornek, 1, "opus", konu="MetaMask suspended", i=1)
    import json
    print(json.dumps(k, ensure_ascii=False, indent=1))
