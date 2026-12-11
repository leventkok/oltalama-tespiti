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
    "[KURUM ADI]": "[KURUM]", "[ŞİRKET]": "[KURUM]", "[ŞİRKET ADI]": "[KURUM]", "[BANKA]": "[KURUM]", "[INSTITUTION]": "[KURUM]",
    "[KURULUŞ]": "[KURUM]", "[KURULUŞ ADI]": "[KURUM]", "[COMPANY]": "[KURUM]", "[BANK NAME]": "[KURUM]", "[FİRMA]": "[KURUM]",
    "[FİRMA ADI]": "[KURUM]", "[ŞİRKET/ORGANİZASYON ADI]": "[KURUM]", "[BANKANIZIN ADI]": "[KURUM]", "[PERAKENDE ŞİRKETİ]": "[KURUM]",
    "[ÜNİVERSİTE ADI]": "[KURUM]", "[ÜRÜN ADI]": "[KURUM]", "[PROJE ADI]": "[KURUM]",
    "[UNVAN]": "[AD]", "[ÜNVAN]": "[AD]", "[POZİSYON]": "[AD]", "[GÖREV]": "[AD]", "[İMZA]": "[AD]",
    "[İLETİŞİM]": "[TELEFON]", "[İLETİŞİM BİLGİLERİ]": "[TELEFON]",
}

_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TLD = r"(?:com|net|org|tr|info|xyz|ly|io|co|me|site|online|app|link|top|club|shop|biz|cc|vip|live|gov|edu|internal|local|test|example|web|support|security|secure|login|account)"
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
_SAAT = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
_AYLAR = (r"ocak|şubat|subat|mart|nisan|mayıs|mayis|haziran|temmuz|"
          r"ağustos|agustos|eylül|eylul|ekim|kasım|kasim|aralık|aralik")
_TARIH = re.compile(
    r"\b\d{4}-\d{1,2}-\d{1,2}\b"
    r"|\b\d{1,2}[./-]\d{1,2}(?:[./-]\d{2,4})?\b"
    r"|\b(?:" + _AYLAR + r")[\s-]?\d{1,2}\b"
    r"|\b\d{1,2}[\s-]?(?:" + _AYLAR + r")\b", re.IGNORECASE)
# Alfanümerik kod (harf+rakam karışımı, ör. b002, abc123) — veri kaynağı parmak izi
_KOD = re.compile(r"\b[a-zçğıöşü]+\d[a-zçğıöşü\d]*\b", re.IGNORECASE)
# Çıplak sayı (tutar/ondalık/binlik dahil) — özgül değer genellenmez
_SAYI = re.compile(r"\b\d+(?:[.,]\d+)*\b")

_LLM_GIRIS = re.compile(r"^\s*(İşte|Tabii|Elbette|Aşağıda|Here is|Sure)\b[^\n]*\n+", re.IGNORECASE)
_KONU_SATIRI = re.compile(r"^\s*(?:\*\*)?\s*Konu\s*:\s*(?:\*\*)?\s*(.+?)\s*(?:\n+|$)", re.IGNORECASE)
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
    metin = _SAAT.sub("[SAAT]", metin)
    metin = _TARIH.sub("[TARIH]", metin)
    metin = _NUMARA.sub("[NUMARA]", metin)
    metin = _KOD.sub("[KOD]", metin)
    metin = _SAYI.sub("[SAYI]", metin)
    return metin


def bosluk_duzelt(metin: str) -> str:
    metin = unicodedata.normalize("NFC", metin)
    metin = re.sub(r"[ \t ]+", " ", metin)
    metin = re.sub(r" *\n *", "\n", metin)
    metin = re.sub(r"\n{3,}", "\n\n", metin)
    return metin.strip()


_MD_LINK = re.compile(r"\[([^\]\n]+)\]\(\s*<?((?:https?://|www\.)[^)\s>]+)>?\s*\)")
_KOSELI_URL = re.compile(r"[\[<]((?:https?://|www\.)[^\]>\s]+)[\]>]")
_ACIK_LINK = re.compile(r"\[([^\[\]\n]{1,160}?)\s*\[LINK\]\]?")
_MD_LINK_KALINTI = re.compile(r"\[([^\[\]\n]{1,160})\]\(\[LINK\]\)")
_AD_BENZERI = re.compile(r"(ad|adı|adınız|isim|isminiz|soyisim|ad soyad|adı soyadı|ad soyadı|isim soyisim|"
                         r"alıcı adı|müşteri adı|çalışan adı|öğrenci adı|name|full name)", re.I)
_BUTON_BENZERI = re.compile(r"tıkla|görüntüle|eriş|detay|bağlantı|link|buraya|rehber|form|incele|"
                            r"başvur|giriş|doğrula|güncelle|indir|katıl|onayla|click", re.I)


def markdown_linkleri_coz(metin: str) -> str:
    """[metin](url) → 'metin url', [url] ve <url> → 'url'. URL'ler sonra [LINK] olur."""
    def f(m):
        yazi, url = m.group(1).strip(), m.group(2)
        return url if yazi.startswith(("http", "www")) else f"{yazi} {url}"
    metin = _MD_LINK.sub(f, metin)
    return _KOSELI_URL.sub(r"\1", metin)


def koseli_ifadeleri_duzelt(metin: str) -> str:
    """LLM şablon kalıntıları: isim alanı → [AD], buton metni → köşeli parantezsiz metin.
    Karşılığı olmayanlar (ör. [Şirket Adı]) olduğu gibi kalır ve kayıt raporlanıp atılır."""
    metin = metin.replace("[[LINK]]", "[LINK]").replace("[[LINK]", "[LINK]")
    metin = _MD_LINK_KALINTI.sub(r"\1 [LINK]", metin)
    metin = _ACIK_LINK.sub(lambda m: f"{m.group(1).strip()} [LINK]", metin)

    def f(m):
        tam, ic = m.group(0), m.group(1).strip()
        if tam in {"[LINK]", "[TELEFON]", "[EPOSTA]", "[AD]", "[HESAP]", "[NUMARA]", "[KURUM]",
                   "[SAAT]", "[TARIH]", "[KOD]", "[SAYI]"}:
            return tam
        if _AD_BENZERI.fullmatch(ic):
            return "[AD]"
        if _BUTON_BENZERI.search(ic):
            return ic
        # Bilinmeyen betimsel köşeli ifade (ör. [şirket içi portalınızdan...]): parantezi at, metni koru.
        # Böylece validate.py'nin köşeli parantez denetimiyle tutarlı olur.
        return ic
    return re.sub(r"\[([^\[\]\n]{1,160})\]", f, metin)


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
            konu = m.group(1).strip(" *")
        metin = metin[m.end():]
    metin = markdown_linkleri_coz(metin)
    metin = _MARKDOWN.sub("", metin)
    return konu, metin, sorunlar


def izinsiz_yer_tutucular(metin: str, izinli: set) -> list:
    return sorted({t for t in _KOSELI.findall(metin) if t not in izinli})


def normalize(konu, metin, sentetik=False, izinli=None):
    """Tek giriş noktası. (konu, metin, sorunlar) döndürür."""
    sorunlar = []
    metin = (metin or "").replace("\r\n", "\n").replace("\r", "\n")
    if sentetik:
        konu, metin, sorunlar = llm_izlerini_temizle(konu, metin)
        if sorunlar:
            return konu, metin, sorunlar
    else:
        # Gerçek veride de markdown kalıntısını temizle ([metin](url)→'metin [LINK]', **, #).
        metin = markdown_linkleri_coz(metin)
        metin = _MARKDOWN.sub("", metin)
    metin = yer_tutucu_uygula(metin)
    if sentetik:
        metin = koseli_ifadeleri_duzelt(metin)
    metin = bosluk_duzelt(metin)
    if konu:
        konu = bosluk_duzelt(yer_tutucu_uygula(konu)) or None
    if not metin:
        sorunlar.append("bos_metin")
    if izinli is not None:
        fazla = izinsiz_yer_tutucular(metin, izinli)
        if fazla:
            sorunlar.append("izinsiz_yer_tutucu:" + ",".join(fazla))
    return konu, metin, sorunlar
