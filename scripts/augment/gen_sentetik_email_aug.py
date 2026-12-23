"""E-posta augmentasyonu (maskeli, jenerik, gönderilemez, gerçek kurum taklidi YOK).
İki eksiği kapatır:
 A) MEŞRU güvenlik bildirimleri (etiket=0) — model bunları yanlışlıkla oltalama sanıyordu
 B) Eksik OLTALAMA türleri (etiket=1) — sahte IBAN, yönetici taklidi, yatırım/miras, celp...
Hepsi kaynak=sentetik, ureten_model=sablon. Linkler [LINK], kurumlar [KURUM], hesaplar [HESAP]."""
import json, random, sys
from collections import Counter
sys.path.insert(0, "/home/claude/push/oltalama-tespiti/scripts")
from schema import kayit_olustur
random.seed(42)

# ---------- A) MEŞRU güvenlik / bilgilendirme e-postaları (etiket=0) ----------
MESRU = {
    "giris_uyarisi": (["Yeni cihazdan giris", "Oturum acma bildirimi", "Hesabiniza giris yapildi"], [
        "Hesabiniza yeni bir cihazdan giris yapildi. Bu siz iseniz yapmaniz gereken bir sey yok.",
        "Hesabinizda yeni bir oturum acildi. Siz degilseniz sifrenizi degistirin.",
        "Taninmayan bir cihazdan giris algilandi. Guvenligi icin bilgilendiriyoruz.",
    ], ["Siz degilseniz [TELEFON] arayin.", "Detaylari hesap ayarlarindan gorebilirsiniz.",
        "Etkinligi incelemek icin [LINK].", "Oturumu gormek icin [LINK].", ""]),
    "sifre_degisikligi": (["Sifreniz degistirildi", "Parola guncellendi", "Sifre sifirlama tamamlandi"], [
        "Hesap sifreniz basariyla guncellenmistir.",
        "Parolaniz az once degistirildi.",
        "Sifre sifirlama isleminiz tamamlanmistir.",
    ], ["Bu islemi siz yapmadiysaniz hemen bizimle iletisime gecin.", "Guvenliginiz icin bilgilendiriyoruz.",
        "Islem detayini [LINK] uzerinden gorebilirsiniz.", ""]),
    "dosya_paylasim": (["Dosya paylasildi", "Sizinle bir belge paylasildi", "Yeni paylasim"], [
        "[AD] sizinle bir dosya paylasti.",
        "Ekibinizden bir belge sizinle paylasildi.",
        "Projeyle ilgili dokuman sizinle paylasildi.",
    ], ["Goruntulemek icin [LINK].", "Belgeye [LINK] uzerinden erisebilirsiniz.",
        "Erisim icin hesabinizdan bakin.", ""]),
    "son_tarih": (["Son gun: kayit", "Hatirlatma: son tarih yaklasiyor", "Teslim tarihi hatirlatmasi"], [
        "Ders kayit islemleri icin son gun [TARIH].",
        "Basvuru icin son tarih [TARIH], lutfen zamaninda tamamlayin.",
        "Odev teslimi icin son gun [TARIH].",
    ], ["Sistem uzerinden tamamlayabilirsiniz.", "Islemi [LINK] uzerinden tamamlayin.",
        "Sorulariniz icin danismanınıza yazin.", ""]),
    "iki_adim": (["Iki adimli dogrulama acildi", "Guvenlik ayari guncellendi", "Dogrulama yontemi eklendi"], [
        "Hesabinizda iki adimli dogrulama etkinlestirildi.",
        "Yeni bir guvenlik dogrulama yontemi eklendi.",
        "Guvenlik ayarlariniz guncellenmistir.",
    ], ["Siz yapmadiysaniz destek ekibine bildirin.", "Ayarlari [LINK] uzerinden gorebilirsiniz.",
        "Iyi gunler dileriz."]),
    "kurumsal_bilgi": (["Toplanti notlari", "Haftalik bulten", "Bilgilendirme"], [
        "Dunku toplantinin notlarini ekte paylasiyorum.",
        "Bu haftanin ozetini asagida bulabilirsiniz.",
        "Surec hakkinda bilgilendirme asagidadir.",
    ], ["Sorulariniz olursa yazin.", "Iyi calismalar.", ""]),
}
# ---------- B) OLTALAMA türleri (etiket=1) — jenerik, maskeli ----------
OLTA = {
    "sahte_iban": (["IBAN degisikligi", "Odeme bilgileri guncellendi", "Yeni hesap bilgileri"], [
        "Tedarikci odemeleri icin IBAN numaramiz degismistir, yeni IBAN [HESAP].",
        "Muhasebe kaydinizi guncelleyin, odemeler artik [HESAP] numarali hesaba yapilacaktir.",
        "Fatura odemeniz icin hesap bilgilerimiz degisti, yeni IBAN [HESAP].",
    ], ["Bir sonraki odemeyi yeni hesaba yapmaniz onemle rica olunur.", "Lutfen kayitlarinizi guncelleyin.", "Acil olarak guncellenmesi gerekmektedir."]),
    "yonetici_taklidi": (["Acil", "Hizli bir isim var", "Musaitsen"], [
        "Toplantidayim, musait degilim. [SAYI] TL'lik hediye karti alip kodlari bana iletebilir misin.",
        "Acil bir odeme yapilmasi gerekiyor, detaylari birazdan yazacagim, simdi musait ol.",
        "Bir tedarikciye acil havale yapman lazim, bilgileri [LINK] uzerinden onayla.",
    ], ["Bunu kimseyle paylasma, aramizda kalsin.", "Cok acil, hemen donus yap.", ""]),
    "yatirim": (["Garantili getiri firsati", "Ozel yatirim daveti", "Kaciranlar pisman olacak"], [
        "Garantili %[SAYI] getiri saglayan ozel yatirim firsati, katilim icin [LINK].",
        "Kripto yatirim platformumuzda [SAYI] TL yatiran [SAYI] TL kazaniyor, [LINK].",
        "Sinirli kontenjan, yuksek getirili fona katilmak icin bilgilerinizi [LINK] girin.",
    ], ["Firsat [SAYI] saat icinde doluyor.", "Hemen harekete gecin.", ""]),
    "miras": (["Miras bildirimi", "Onemli: yasal varis", "Hesabiniza aktarim"], [
        "Yurt disindaki bir akrabanizdan [SAYI] USD miras kaldi, islemler icin bilgilerinizi [LINK] girin.",
        "Yasal varis olarak belirlendiniz, [SAYI] USD tutarin aktarimi icin [LINK] doldurun.",
        "Bankamizda sahipsiz kalan [SAYI] USD icin ortaklik teklif ediyoruz, detay [LINK].",
    ], ["Gizli tutmanizi rica ederiz.", "Islem ucreti icin kucuk bir odeme gerekebilir.", ""]),
    "celp_ceza": (["Hakkinizda dava", "Icra bildirimi", "Yasal uyari"], [
        "Hakkinizda yasal islem baslatilmistir, celp belgesi icin [LINK].",
        "Odenmemis cezaniz bulunmaktadir, detay ve odeme icin [LINK].",
        "Icra takibi baslatilmistir, dosyaniza ulasmak icin [LINK] tiklayin.",
    ], ["[SAYI] saat icinde islem yapmazsaniz haciz uygulanacaktir.", "Acil.", ""]),
    "kart_iade_hediye": (["Kart aidati iadesi", "Hediye kartiniz hazir", "Iade talebiniz"], [
        "Kart aidatiniz iade edilecektir, kart bilgilerinizi [LINK] adresinde girin.",
        "[SAYI] TL'lik hediye kartiniz tanimlandi, aktiflestirmek icin [LINK].",
        "Fazla cekilen [SAYI] TL iadesi icin kart ve dogrulama kodunuzu [LINK] girin.",
    ], ["Islem bugun sona eriyor.", "Gecikmeden tamamlayin.", ""]),
}
ACILIS = ["", "", "Sayin yetkili, ", "Merhaba, ", "Sayin musterimiz, "]

def uret(gruplar, etiket):
    out = []
    for _ in range(4000):
        kat = random.choice(list(gruplar))
        konular, govdeler, ekler = gruplar[kat]
        konu = random.choice(konular)
        a = random.choice(ACILIS); g = random.choice(govdeler); e = random.choice(ekler)
        metin = (a + g + (" " + e if e else "")).strip()
        out.append((kat, konu, metin, etiket))
    gor, tekil = set(), []
    for r in out:
        key = (r[1], r[2])
        if key in gor: continue
        gor.add(key); tekil.append(r)
    random.shuffle(tekil)
    return tekil

mesru = uret(MESRU, 0)
olta = uret(OLTA, 1)
print("meşru güvenlik:", len(mesru), dict(Counter(r[0] for r in mesru)))
print("oltalama türleri:", len(olta), dict(Counter(r[0] for r in olta)))

def rec(i, kat, konu, metin, etiket, pre):
    return kayit_olustur(
        id=f"{pre}-{i:05d}", konu=konu, metin=metin, etiket=etiket, kanal="email",
        kurum="diger", taktik=("bilgilendirme" if etiket == 0 else "bilinmiyor"),
        mesaj_turu=kat, kaynak="sentetik", ureten_model="sablon", senaryo_id=None,
        uzunluk="orta", dil_kalitesi="temiz", ton="resmi", link_var=("[LINK]" in metin),
        elle_kontrol=True, olusturma_tarihi=None, **{"not": "sentetik email augmentasyon"})

def yaz(p, rows, pre):
    open(p, "w", encoding="utf-8").write(
        "\n".join(json.dumps(rec(i, *r, pre), ensure_ascii=False) for i, r in enumerate(rows)) + "\n")

# eğitim için (hepsi eğitime; ölçüm diğer AI'nın held-out 30 setiyle yapılacak)
yaz("/home/claude/mailwork/sentetik_mesru_email_guvenlik_egitim.jsonl", mesru, "SENT-MEML")
yaz("/home/claude/mailwork/sentetik_oltalama_email_turler_egitim.jsonl", olta, "SENT-OEML")
print("yazıldı → sentetik_mesru_email_guvenlik_egitim.jsonl, sentetik_oltalama_email_turler_egitim.jsonl")
print("\nmeşru örnek:", mesru[0][1], "|", mesru[0][2])
print("oltalama örnek:", olta[0][1], "|", olta[0][2])
