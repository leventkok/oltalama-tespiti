"""Sentetik ödül/promo-tarzı OLTALAMA augmentasyonu (maskeli, jenerik, gönderilemez).
Amaç: sınıflandırıcıya 'ödül + kart/bilgi doğrula + aciliyet + şüpheli link = oltalama'
dedirtmek. Gerçek kurum taklidi YOK (hepsi [KURUM]), çalışan link YOK (hepsi [LINK])."""
import json, random, sys
sys.path.insert(0, "/home/claude/push/oltalama-tespiti/scripts")
from schema import uzunluk_hesapla
random.seed(42)

ACAR = ["Tebrikler", "Müjde", "Sayın müşterimiz", "Değerli üyemiz", "Sayın kullanıcımız",
        "Harika haber", "Sevgili müşterimiz", "Dikkat"]
ODUL = ["[SAYI] TL değerinde hediye çeki", "[SAYI] TL ödül", "[SAYI] TL alışveriş kuponu",
        "[SAYI] bonus puan", "yeni nesil akıllı telefon", "[SAYI] TL nakit ödül",
        "[SAYI] TL'lik hediye kartı", "[SAYI] TL indirim çeki", "özel üyelik ödülü",
        "[SAYI] TL'lik sürpriz hediye", "[SAYI] GB internet paketi"]
NASIL = ["yıl sonu çekilişinde", "sadakat programımız kapsamında", "[KURUM] kampanyasında",
         "üyelere özel çekilişte", "bu ayki şanslı müşteri seçiminde", "[KURUM] ödül programında",
         "doğum günü sürprizi olarak", "özel kampanyamızda", "haftanın talihlisi olarak"]
CAGRI = ["ödülünüzü almak için kart bilgilerinizi [LINK] adresinde doğrulayın",
         "hediyenizi teslim almak için [LINK] bağlantısından hesap bilgilerinizi onaylayın",
         "ödülü hesabınıza aktarmak için [LINK] üzerinden kimlik ve kart bilgilerinizi girin",
         "kazancınızı çekmek için [LINK] adresinde doğrulama kodunuzu ([KOD]) ve kart bilgilerinizi girin",
         "teslimat için [LINK] bağlantısından adres ve ödeme bilgilerinizi güncelleyin",
         "hediyenizi aktifleştirmek için [LINK] üzerinden hesabınızı doğrulayın",
         "ödülünüzü onaylamak için [LINK] adresine girip kart son kullanma tarihinizi girin",
         "kuponunuzu kullanmak için [LINK] bağlantısından üyelik bilgilerinizi teyit edin",
         "ödülü serbest bırakmak için [LINK] üzerinden küçük bir [SAYI] TL doğrulama ücreti ödeyin"]
ACELE = ["İşlem [SAYI] saat içinde tamamlanmazsa ödül iptal edilir.",
         "Son [SAYI] saat! Hakkınız bugün sona eriyor.",
         "Bu fırsat yalnızca [SAYI] kişiyle sınırlıdır, acele edin.",
         "Doğrulama yapılmazsa ödülünüz başka üyeye devredilecektir.",
         "Süre dolmak üzere; hemen işlem yapın.",
         "Ödülünüz [SAYI] saat içinde hesabınızdan silinecektir.",
         "Gecikme durumunda kazanç geçersiz sayılır."]
KAPANIS = ["Sorularınız için [TELEFON] numaramızı arayabilirsiniz.", "[KURUM] Ödül Ekibi",
           "İyi günler dileriz.", "Teşekkür ederiz. -[KURUM]-", "Saygılarımızla, [KURUM]", ""]
KONU = ["Ödülünüz hazır", "[SAYI] TL ödül kazandınız", "Tebrikler, kazandınız!",
        "Hediyeniz sizi bekliyor", "Son adım: ödülünüzü alın", "Çekiliş sonucu: Kazandınız",
        "Hediye çekiniz tanımlandı", "Ödül doğrulaması gerekli", "Kazancınızı teslim alın",
        "[KURUM] ödül bildirimi"]

def uret(n, kanal):
    out = []
    for i in range(n):
        g = random.choice
        cumleler = [f"{g(ACAR)}! {(lambda s: s[:1].upper()+s[1:])(g(NASIL))} {g(ODUL)} kazandınız."]
        cumleler.append((lambda s: s[:1].upper()+s[1:])(g(CAGRI)) + ".")
        if random.random() < 0.85:
            cumleler.append(g(ACELE))
        kap = g(KAPANIS)
        if kap:
            cumleler.append(kap)
        metin = " ".join(cumleler)
        konu = g(KONU) if kanal == "email" else None
        out.append({"konu": konu, "metin": metin, "etiket": 1, "kanal": kanal,
                    "kaynak": "sentetik", "taktik": "odul"})
    return out

# çeşitlilik için email ağırlıklı + bir miktar sms; sonra tekilleştir
ham = uret(380, "email") + uret(110, "sms")
gor, tekil = set(), []
for r in ham:
    key = (r["konu"] or "") + "|" + r["metin"]
    if key in gor:
        continue
    gor.add(key); tekil.append(r)
random.shuffle(tekil)
test = tekil[:70]
egitim = tekil[70:]

def yaz(path, rows):
    open(path, "w", encoding="utf-8").write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
yaz("/home/claude/mailwork/sentetik_odul_egitim.jsonl", egitim)
yaz("/home/claude/mailwork/sentetik_odul_test.jsonl", test)
print(f"benzersiz: {len(tekil)} | eğitim: {len(egitim)} | test: {len(test)}")
print("\n--- 5 örnek ---")
for r in tekil[:5]:
    print(f"  [{r['kanal']}] {r['metin'][:110]}")
