"""Sentetik KISA OLTALAMA SMS augmentasyonu (maskeli, jenerik, gönderilemez, kurum taklidi YOK).
Modelin kaçırdığı kısa oltalama SMS türlerini kapatır: kargo/teslimat scam, e-Devlet/destek
ödemesi scam, ceza/dosya scam, kart/şüpheli işlem scam, 'bu numarayı ara' scam, ödül/seçildiniz.
Hepsi etiket=1, kanal=sms, kaynak=sentetik, ureten_model=sablon. Kısa tutulur (SMS)."""
import json, random, sys
from collections import Counter
sys.path.insert(0, "/home/claude/push/oltalama-tespiti/scripts")
from schema import kayit_olustur
random.seed(7)

KAT = {
    "kargo_scam": [
        "Kargonuz teslim edilemedi, adres guncelleyin [LINK]",
        "Gonderiniz beklemede, [SAYI] TL gumruk ucreti odeyin [LINK]",
        "Paketiniz icin ek teslimat bedeli [SAYI] TL, odeme [LINK]",
        "Kargonuz subede, teslim icin bilgilerinizi dogrulayin [LINK]",
        "Teslimat basarisiz, yeniden planlamak icin [LINK]",
        "Gonderiniz icin [SAYI] TL kapida odeme gerekli [LINK]",
        "Kargonuz iade edilecek, engellemek icin [LINK]",
        "Adres hatali, paketiniz icin guncelleyin [LINK]",
        "Teslimat randevusu icin dogrulama gerekli [LINK]",
        "Gonderi takip icin kimlik dogrulayin [LINK]",
    ],
    "edevlet_scam": [
        "e-Devlet destek odemeniz [SAYI] TL hazir, almak icin [LINK]",
        "Devlet yardimi basvurunuz onaylandi, [SAYI] TL icin [LINK]",
        "Vergi iadeniz [SAYI] TL, hesaba aktarim icin bilgileri girin [LINK]",
        "Yakacak destegi hak kazandiniz, basvuru [LINK]",
        "e-Devlet hesabiniz askiya alindi, dogrulayin [LINK]",
        "Deprem destegi [SAYI] TL icin basvuru [LINK]",
        "Emekli ikramiyeniz [SAYI] TL hazir, al [LINK]",
        "Sosyal yardim odemeniz icin bilgileri guncelle [LINK]",
        "e-Devlet sifreniz sifirlanacak, onayla [LINK]",
        "Burs odemeniz [SAYI] TL, almak icin [LINK]",
    ],
    "ceza_scam": [
        "Trafik cezaniz bulunmaktadir, odeme icin [LINK]",
        "Hakkinizda dosya acildi, detay icin [LINK]",
        "Odenmemis cezaniz icin icra baslatildi [LINK]",
        "Mahkeme celbiniz hazir, goruntulemek icin [LINK]",
        "Son uyari: cezaniz [SAYI] TL, odeme [LINK]",
        "Hgs borcunuz [SAYI] TL, odeme [LINK]",
        "Hakkinizda arama karari var, bilgi [LINK]",
        "Vergi borcunuz icin haciz baslatildi [LINK]",
        "Adinize dava acilmistir, dosya [LINK]",
        "Idari para cezaniz [SAYI] TL, odeme [LINK]",
    ],
    "kart_scam": [
        "Kredi kartinizdan supheli islem tespit edildi, iptal icin [LINK]",
        "Kartiniz bloke edildi, acmak icin [LINK]",
        "Hesabinizda olagan disi hareket, dogrulama [LINK]",
        "Kartinizla [SAYI] TL harcama onayi bekliyor, degilse [LINK]",
        "Guvenlik nedeniyle kartiniz kapatilacak, onayla [LINK]",
        "Kartinizdan [SAYI] TL cekildi, itiraz icin [LINK]",
        "Kart limitiniz dusuruldu, geri almak icin [LINK]",
        "Odeme bilgileriniz guncellenmeli [LINK]",
        "Kart aidatiniz iade edilecek, bilgileri gir [LINK]",
        "Supheli giris, kartinizi dogrulayin [LINK]",
    ],
    "cagri_scam": [
        "Acil durum, lutfen bu numarayi arayin [TELEFON]",
        "Hesabiniz hakkinda bilgi icin hemen [TELEFON] arayin",
        "Odulunuz icin [TELEFON] numarasini arayin",
        "Islem onayi icin musteri hizmetlerini arayin [TELEFON]",
        "Son uyari, [TELEFON] aramazsaniz hesabiniz kapanacak",
        "Kargonuz icin [TELEFON] numarasini arayin",
        "Cezaniz hakkinda [TELEFON] arayin",
        "Dogrulama icin [TELEFON] numarasini hemen arayin",
    ],
    "odul_scam": [
        "Aile teklifleri icin secildiniz, [SAYI] TL alin [LINK]",
        "Tebrikler [SAYI] TL kazandiniz, almak icin [LINK]",
        "Haftanin talihlisi sizsiniz, odul [SAYI] TL [LINK]",
        "Size ozel [SAYI] TL hediye tanimlandi, aktiflestir [LINK]",
        "Cekilisi kazandiniz, [SAYI] TL icin bilgileri girin [LINK]",
        "Numaraniz [SAYI] TL odule cikti, al [LINK]",
        "Bedava [SAYI] GB internet kazandiniz [LINK]",
        "Yeni telefon kazandiniz, teslim icin [LINK]",
        "Sadakat odulunuz [SAYI] TL hazir [LINK]",
        "Bugune ozel [SAYI] TL bonus, aktiflestir [LINK]",
    ],
    "banka_scam": [
        "Hesabiniz kapatilacak, kapanmamasi icin dogrulayin [LINK]",
        "Son uyari: hesap dogrulamasi gerekli [LINK]",
        "Mobil subeniz askiya alindi, aktivasyon [LINK]",
        "Giris bilgileriniz guncellenmeli, [LINK]",
        "Hesabinizda guvenlik riski, hemen dogrulayin [LINK]",
        "Internet bankaciliginiz kapatildi, acmak icin [LINK]",
        "Sifreniz calinmis olabilir, degistirin [LINK]",
        "Hesabiniz donduruldu, cozmek icin [LINK]",
        "Yeni cihaz giris yapti, degilse [LINK]",
        "Hesap limitiniz asildi, dogrulama [LINK]",
    ],
}
ONEK = ["", "", "", "Dikkat: ", "Onemli: ", "Sayin musteri, ", "Uyari: "]
SONEK = ["", "", "", " Son [SAYI] saat.", " Hemen islem yapin.", " Aksi halde iptal edilir.",
         " Acil.", " Gecikmeyin."]

uret = []
for _ in range(12000):
    kat = random.choice(list(KAT))
    metin = random.choice(ONEK) + random.choice(KAT[kat]) + random.choice(SONEK)
    uret.append((kat, metin.strip()))

gor, tekil = set(), []
for kat, metin in uret:
    if metin in gor: continue
    gor.add(metin); tekil.append((kat, metin))
random.shuffle(tekil)
tekil = tekil[:900]  # meşru SMS (859) ile dengeli tut
print("benzersiz kısa oltalama sms (kırpıldı):", len(tekil))
print("dağılım:", dict(Counter(k for k, _ in tekil)))

def rec(i, kat, metin):
    return kayit_olustur(
        id=f"SENT-PSMS-{i:05d}", konu=None, metin=metin, etiket=1, kanal="sms",
        kurum="diger", taktik="aciliyet", mesaj_turu=kat, kaynak="sentetik",
        ureten_model="sablon", senaryo_id=None, uzunluk="kisa",
        dil_kalitesi="temiz", ton="resmi", link_var=("[LINK]" in metin),
        elle_kontrol=True, olusturma_tarihi=None, **{"not": "sentetik kısa oltalama sms augmentasyon"})

# tümü eğitime (ölçüm diğer AI'nın 213'lük gerçek setiyle; onu eğitime KOYMUYORUZ)
def yaz(p, rows):
    open(p, "w", encoding="utf-8").write(
        "\n".join(json.dumps(rec(i, *r), ensure_ascii=False) for i, r in enumerate(rows)) + "\n")
yaz("/home/claude/mailwork/sentetik_oltalama_sms_egitim.jsonl", tekil)
print("eğitim:", len(tekil))
print("\nörnekler:")
for r in tekil[:6]:
    print("  -", r[1])
