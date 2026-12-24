"""Sentetik MEŞRU SMS augmentasyonu (maskeli, jenerik, gerçek kurum taklidi YOK).
Parçalı kompozisyon (açılış + gövde + ek + kapanış) ile bol varyasyon.
Hepsi etiket=0 (meşru), kanal=sms, kaynak=sentetik, ureten_model=sablon."""
import json, random, sys
from collections import Counter
sys.path.insert(0, "/home/claude/push/oltalama-tespiti/scripts")
from schema import kayit_olustur
random.seed(42)

# kategori -> (kurum, govdeler, ekler)
KAT = {
    "banka_bildirim": ("banka", [
        "Hesabiniza [SAYI] TL havale gelmistir",
        "Hesabinizdan [SAYI] TL havale cikmistir",
        "Kartiniz ile [KURUM] uyesi is yerinde [SAYI] TL harcama yapilmistir",
        "[SAYI] TL tutarindaki FAST isleminiz gerceklesmistir",
        "Kredi karti ekstreniz olusturulmustur, son odeme tarihi [TARIH]",
        "Hesabinizdan [SAYI] TL otomatik fatura odemesi alinmistir",
        "Maas odemeniz hesabiniza yatmistir",
        "ATM'den [SAYI] TL nakit cekimi gerceklestirilmistir",
        "Kart borcunuzun asgari tutari [SAYI] TL, son odeme gunu [TARIH]",
        "Vadeli hesabiniza [SAYI] TL faiz tahakkuk etmistir",
    ], ["Bakiyeniz [SAYI] TL.", "Itiraz icin [TELEFON] arayin.", "Islem saati [SAAT].",
        "Detay icin mobil uygulamanizi kullanin.", ""]),
    "dogrulama_kodu": ("banka", [
        "Giris dogrulama kodunuz: [KOD]",
        "Islem onay kodunuz [KOD]",
        "Tek kullanimlik sifreniz: [KOD]",
        "Uygulama giris kodunuz [KOD]",
        "Odeme onay kodunuz: [KOD]",
        "Hesap dogrulama kodunuz [KOD]",
    ], ["Kimseyle paylasmayin.", "Bu kodu kimseyle paylasmayin, musteri temsilcisi istemez.",
        "[SAYI] dakika gecerlidir.", "Siz istemediyseniz dikkate almayin.", ""]),
    "kargo": ("kargo", [
        "Kargonuz [TARIH] tarihinde teslim edilecektir",
        "Gonderiniz dagitim subesine ulasmistir",
        "Paketiniz dagitima cikmistir",
        "Kargonuz teslim edilmistir",
        "Gonderiniz icin teslimat randevunuz [TARIH] [SAAT]",
        "Kargonuz subede teslim alinmayi bekliyor",
        "Gonderiniz yola cikmistir, tahmini teslim [TARIH]",
    ], ["Takip no: [NUMARA].", "Takip icin [NUMARA].", "Son teslim tarihi [TARIH].",
        "Bizi tercih ettiginiz icin tesekkurler.", ""]),
    "operator": ("gsm", [
        "Kalan internet kullaniminiz [SAYI] GB",
        "[SAYI] TL tutarindaki faturaniz olusmustur",
        "Paketiniz yenilenmistir, [SAYI] dakika ve [SAYI] GB tanimlandi",
        "Faturaniz odenmistir",
        "Numara tasima talebiniz alinmistir",
        "Kalan dakikaniz [SAYI], son kullanim [TARIH]",
        "Ek paketiniz tanimlanmistir",
    ], ["Son odeme [TARIH].", "Detay icin [TELEFON].", "Tesekkur ederiz.",
        "Kullanim detayi uygulamada.", ""]),
    "randevu": ("diger", [
        "Randevunuz [TARIH] [SAAT] olarak olusturulmustur",
        "Yarin [SAAT] randevunuz oldugunu hatirlatiriz",
        "Muayene randevunuz [TARIH] [SAAT]",
        "Servis randevunuz [TARIH] tarihine alinmistir",
        "Randevunuz onaylanmistir",
        "Toplanti hatirlatmasi: [TARIH] [SAAT]",
    ], ["Iptal icin [TELEFON].", "Degisiklik icin [TELEFON] arayin.",
        "Lutfen [SAAT] once hazir olun.", ""]),
    "edevlet": ("edevlet", [
        "e-Devlet sifreniz guncellenmistir",
        "Basvurunuz alinmistir, sonuc [TARIH] aciklanacaktir",
        "Vergi odemeniz basariyla alinmistir",
        "Belgeniz hazirdir, e-Devlet uzerinden erisebilirsiniz",
        "SGK hizmet dokumunuz guncellenmistir",
        "Randevu talebiniz onaylanmistir: [TARIH] [SAAT]",
    ], ["Siz yapmadiysaniz [TELEFON] arayin.", "Detay e-Devlette.", "Iyi gunler.", ""]),
    "eticaret": ("eticaret", [
        "Siparisiniz alinmistir, siparis no [NUMARA]",
        "Siparisiniz kargoya verilmistir",
        "Iade talebiniz onaylanmistir, [SAYI] TL iade edilecektir",
        "Siparisiniz teslim edilmistir",
        "Degerlendirmeniz icin [SAYI] TL puan tanimlandi",
        "Siparis durumunuz guncellenmistir",
    ], ["Takip: [NUMARA].", "Toplam [SAYI] TL.", "Afiyet olsun.",
        "Bizi tercih ettiginiz icin tesekkurler.", ""]),
    "kampanya_mesru": ("eticaret", [
        "Bu hafta sonu magazalarimizda %[SAYI] indirim sizi bekliyor",
        "Yaz indirimi basladi, secili urunlerde %[SAYI]'ye varan firsat",
        "Uyelere ozel [SAYI] TL ve uzeri alisverise kargo bedava",
        "Yeni sezon urunleri magazalarda",
        "Dogum gununuze ozel %[SAYI] indirim tanimlandi",
        "Sadakat puaniniz [SAYI] oldu",
    ], ["Detaylar [LINK].", "Magazalarda ve internette.", "Iyi alisverisler.", ""]),
}
ACILIS = ["", "", "", "Sayin musterimiz, ", "Degerli uyemiz, ", "Bilgilendirme: "]

def cumle(kat):
    kurum, govdeler, ekler = KAT[kat]
    g = random.choice(govdeler); e = random.choice(ekler); a = random.choice(ACILIS)
    s = a + g + ("." if not g.endswith((".", "!")) else "")
    if e: s = s + " " + e
    return kurum, s

uretilen = []
for _ in range(6000):
    kat = random.choice(list(KAT))
    kurum, metin = cumle(kat)
    uretilen.append((kat, kurum, metin))

gor, tekil = set(), []
for kat, kurum, metin in uretilen:
    if metin in gor: continue
    gor.add(metin); tekil.append((kat, kurum, metin))
random.shuffle(tekil)
print("benzersiz meşru sms:", len(tekil))
print("kategori dağılımı:", dict(Counter(k for k, _, _ in tekil)))

def rec(i, kat, kurum, metin):
    return kayit_olustur(
        id=f"SENT-MSMS-{i:05d}", konu=None, metin=metin, etiket=0, kanal="sms",
        kurum=kurum, taktik="bilgilendirme", mesaj_turu=kat, kaynak="sentetik",
        ureten_model="sablon", senaryo_id=None, uzunluk="kisa",
        dil_kalitesi="temiz", ton="resmi", link_var=("[LINK]" in metin),
        elle_kontrol=True, olusturma_tarihi=None, **{"not": "sentetik meşru sms augmentasyon"})

test = tekil[:120]; egitim = tekil[120:]
def yaz(p, rows):
    open(p, "w", encoding="utf-8").write(
        "\n".join(json.dumps(rec(i, *r), ensure_ascii=False) for i, r in enumerate(rows)) + "\n")
yaz("/home/claude/mailwork/sentetik_mesru_sms_egitim.jsonl", egitim)
yaz("/home/claude/mailwork/sentetik_mesru_sms_test.jsonl", test)
print(f"eğitim: {len(egitim)}  test: {len(test)}")
# test ile eğitim ayrık mı
te = set(json.loads(l)["metin"] for l in open("/home/claude/mailwork/sentetik_mesru_sms_test.jsonl"))
eg = set(json.loads(l)["metin"] for l in open("/home/claude/mailwork/sentetik_mesru_sms_egitim.jsonl"))
print("eğitim∩test:", len(te & eg))
print("\nörnekler:")
for r in tekil[:8]:
    print("  -", r[2])
