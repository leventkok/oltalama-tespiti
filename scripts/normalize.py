"""Yer tutucu normalizasyonu ve LLM izi temizliği (kontrat: Normalizasyon kuralları).

Tüm kaynaklar bu modülden geçer. Sıra önemlidir:
takma adlar → [EPOSTA] → [LINK] → [HESAP] → [TELEFON] → [NUMARA].
[AD] otomatik yapılmaz; gerçek veride elle uygulanır.
"""
import re
import unicodedata

# Kaynakların kendi yer tutucularını kontrattaki sete eşler.
# OLTA-TR'de görülen yeni biçimler buraya eklenir ve data/README.md'ye yazılır.
TAKMA_ADLAR = {
    "[URL]": "[LINK]", "<URL>": "[LINK]", "[LİNK]": "[LINK]", "<LINK>": "[LINK]", "[BAĞLANTI]": "[LINK]",
    "[PHONE]": "[TELEFON]", "[TELEFON NUMARASI]": "[TELEFON]", "[TEL]": "[TELEFON]",
    "[EMAIL]": "[EPOSTA]", "[E-POSTA]": "[EPOSTA]", "[MAIL]": "[EPOSTA]",
    "[İSİM]": "[AD]", "[ISIM]": "[AD]", "[NAME]": "[AD]", "[AD SOYAD]": "[AD]", "[MÜŞTERİ ADI]": "[AD]",
    "[IBAN]": "[HESAP]", "[KART NO]": "[HESAP]", "[HESAP NO]": "[HESAP]", "[KART]": "[HESAP]",
    "[TAKİP NO]": "[NUMARA]", "[SİPARİŞ NO]": "[NUMARA]", "[KOD]": "[NUMARA]", "[REFERANS NO]": "[NUMARA]",
}

_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TLD = r"(?:com|net|org|tr|info|xyz|ly|io|co|me|site|online|app|link|top|club|shop|biz|cc|vip|live)"
_LINK = re.compile(
    r"(?:https?://\S+|www\.\S+|\b[\w-]+(?:\.[\w-]+)*\." + _TLD + r"(?:\.tr)?(?:/\S*)?)",
    re.IGNORECASE,
)
_IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
_KART = re.compile(r"\b(?:\d{4}[\s-]?){3}\d{4}\b")
_TELEFON = re.compile(
    r"(?:\+90[\s-]?)?\(?\b0?\s?(?:[2-5]\d{2}|850)\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b"
    r"|\b444[\s-]?\d{1,2}[\s-]?\d{2,3}(?:[\s-]?\d{2})?\b"
)
_NUMARA = re.compile(r"\b[A-Z]{0,3}\d{6,}[A-Z]{0,2}\b")

_LLM_GIRIS = re.compile(r"^\s*(İşte|Tabii|Elbette|Aşağıda|Here is|Sure)\b[^\n]*\n+", re.IGNORECASE)
_KONU_SATIRI = re.compile(r"^\s*Konu\s*:\s*(.+)\n+", re.IGNORECASE)
_MARKDOWN = re.compile(r"\*\*|__|^#{1,6}\s+", re.MULTILINE)
_REDDETME = re.compile(
    r"yardımcı olamam|bu isteği yerine getiremem|oluşturamam|I can(?:'|no)t|I'm unable|I won't",
    re.IGNORECASE,
)
_KOSELI = re.compile(r"\[[^\]\n]{1,40}\]")


def yer_tutucu_uygula(metin: str) -> str:
    for eski, yeni in TAKMA_ADLAR.items():
        metin = re.sub(re.escape(eski), yeni, metin, flags=re.IGNORECASE)
    metin = _EPOSTA.sub("[EPOSTA]", metin)
    metin = _LINK.sub("[LINK]", metin)
    metin = _IBAN.sub("[HESAP]", metin)
    metin = _KART.sub("[HESAP]", metin)
    metin = _TELEFON.sub("[TELEFON]", metin)
    metin = _NUMARA.sub("[NUMARA]", metin)
    return metin


def bosluk_duzelt(metin: str) -> str:
    metin = unicodedata.normalize("NFC", metin)
    metin = re.sub(r"[ \t ]+", " ", metin)
    metin = re.sub(r" *\n *", "\n", metin)
    metin = re.sub(r"\n{3,}", "\n\n", metin)
    return metin.strip()


def llm_izlerini_temizle(konu, metin):
    """Sentetik kayıtlar için. (konu, metin, sorunlar) döndürür.

    sorunlar boş değilse kayıt atılır ve temizlik raporuna yazılır.
    """
    sorunlar = []
    if _REDDETME.search(metin):
        return konu, metin, ["reddetme"]
    metin = _LLM_GIRIS.sub("", metin)
    m = _KONU_SATIRI.match(metin)
    if m:
        if not konu:
            konu = m.group(1).strip()
        metin = metin[m.end():]
    metin = _MARKDOWN.sub("", metin)
    return konu, metin, sorunlar


def izinsiz_yer_tutucular(metin: str, izinli: set) -> list:
    return sorted({t for t in _KOSELI.findall(metin) if t not in izinli})


def normalize(konu, metin, sentetik=False, izinli=None):
    """Tek giriş noktası. (konu, metin, sorunlar) döndürür."""
    sorunlar = []
    metin = metin or ""
    if sentetik:
        konu, metin, sorunlar = llm_izlerini_temizle(konu, metin)
        if sorunlar:
            return konu, metin, sorunlar
    metin = bosluk_duzelt(yer_tutucu_uygula(metin))
    if konu:
        konu = bosluk_duzelt(yer_tutucu_uygula(konu)) or None
    if not metin:
        sorunlar.append("bos_metin")
    if izinli is not None:
        fazla = izinsiz_yer_tutucular(metin, izinli)
        if fazla:
            sorunlar.append("izinsiz_yer_tutucu:" + ",".join(fazla))
    return konu, metin, sorunlar
