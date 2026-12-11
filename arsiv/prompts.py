"""Prompt şablonları (Sentetik Veri Üretim Kılavuzu, Şablon A ve B + JSONL eki)."""

SISTEM = (
    "Sen bir üniversite bitirme projesi için Türkçe eğitim verisi üreten bir asistansın. "
    "Proje, Türkçe oltalama (phishing) mesajlarını tespit eden ve kararlarını açıklayan bir "
    "yapay zekâ modeli geliştiriyor. Ürettiğin metinler yalnızca bu modeli eğitmek ve test "
    "etmek için kullanılacak, kimseye gönderilmeyecek."
)

UZUNLUK_TANIMI = {
    ("sms", "kisa"): "en fazla 160 karakter",
    ("email", "kisa"): "40-80 kelime",
    ("email", "orta"): "80-200 kelime",
    ("email", "uzun"): "200-400 kelime",
}
DIL_KALITESI = {
    "temiz": "yazım ve dil bilgisi hatası yok",
    "hafif_hatali": "metinde 1-2 küçük yazım/noktalama hatası yap (ör. eksik nokta, bitişik yazılmış bağlaç)",
    "bozuk": "metni belirgin dil bilgisi hatalarıyla, devrik ve çeviri kokan cümlelerle yaz",
}
# Pilot bulgusu: model "küçük bir yazım hatası düzeltildi" gibi cümleler ekliyordu.
DIL_NOTU = "; hatadan, düzeltmeden veya yazım kalitesinden mesajın içinde KESİNLİKLE bahsetme"
TON = {"resmi": "resmî", "yari_resmi": "yarı resmî", "samimi": "samimi"}
TAKTIK = {
    "aciliyet": "aciliyet (hemen işlem yapılmazsa kayıp olacağı hissi)",
    "odul": "ödül/kazanç (hediye, iade, kampanya vaadi)",
    "korku_ceza": "korku/ceza (hesap kapatma, yasal işlem, ceza tehdidi)",
    "otorite": "otorite (resmî kurum veya yönetici kimliğine bürünme)",
    "merak": "merak (beklenmedik bir gönderi, mesaj veya fotoğraf)",
}
KANAL = {"email": "e-posta", "sms": "SMS"}


def _ortak_ozellikler(s: dict, etiket: int) -> str:
    """İki sınıfta aynı dağılımla verilen özellikler (kısayol önlemi)."""
    satirlar = [f"- Bağlantı içersin mi: {s['link_var_mi']}"]
    if etiket == 1 and s["link_var_mi"] == "hayır":
        satirlar[0] += (" (bağlantı yerine [TELEFON] numarasının aranmasını, mesaja yanıt verilmesini "
                        "veya bir uygulamaya/şubeye gidilmesini iste)")
    satirlar.append(f"- Son tarih / zaman ifadesi içersin mi: {s['zaman_ifadesi_var_mi']}")
    if s.get("guvenlik_dili_var_mi") == "evet":
        satirlar.append("- Güvenlik dili: " + (
            "mesaj kendini bir güvenlik önlemi gibi sunsun (ör. hesabınızın güvenliği için doğrulama)"
            if etiket == 1 else
            "mesajda bir güvenlik bilgilendirmesi olsun (ör. şifrenizi kimseyle paylaşmayın)"))
    if s.get("turkce_karaktersiz") == "evet":
        satirlar.append("- Yazım: Türkçe karakter kullanma (ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u), "
                        "birçok gerçek mesaj böyle gönderiliyor")
    return "\n".join(satirlar) + "\n"

KURALLAR_ORTAK = (
    "- Bağlantı gerekiyorsa yalnızca [LINK] yaz. Gerçek ya da uydurma alan adı yazma.\n"
    "- Kişi adı yerine [AD], telefon yerine [TELEFON], hesap/kart numarası yerine [HESAP], "
    "takip/sipariş numarası veya doğrulama kodu yerine [NUMARA] yaz.\n"
    "- \"Saygılarımızla, [Kurum Adı]\" gibi şablon kapanışlar, köşeli parantezli başka alanlar, "
    "emoji ve markdown kullanma.\n"
    "- Açıklama, başlık veya not ekleme.\n"
    "- SADECE şu 6 yer tutucu izinlidir: [LINK] [TELEFON] [EPOSTA] [AD] [HESAP] [NUMARA]. [TUTAR], [TARIH] gibi "
    "başka köşeli parantezli alan uydurma; tutar, gün ve saat için gerçekçi değer yaz (ör. 1.250 TL, 14:30).\n"
    "- Yıl yazma (2024, 2025 vb.); gerekirse gün/ay ya da görece ifade kullan (bugün, yarın, 3 gün içinde, 15 Aralık)."
)

EK_JSONL = (
    "\n\nBu senaryodan {n} farklı varyant üret. Her varyant farklı bir alt durum kullansın (ör. farklı "
    "harcama yeri, tutar, ürün veya işlem), farklı bir cümleyle başlasın ve farklı cümle yapısı ile kapanış "
    "kullansın; aynı cümle kalıbını tekrar etme.\n"
    "Çıktıyı yalnızca JSONL olarak ver: her satırda bir JSON nesnesi, başka hiçbir metin yok.\n"
    "Her satır şu biçimde olsun:\n"
    '{{"senaryo_id": "{senaryo_id}", "etiket": {etiket}, "konu": <string veya null>, "metin": "<mesaj>"}}\n'
    "SMS ise konu null olsun."
)


def ozellikler(s: dict, etiket: int) -> str:
    """Bir senaryonun özellik satırları (oltalama / meşru)."""
    dil = f"{DIL_KALITESI[s['dil_kalitesi']]}{DIL_NOTU if s['dil_kalitesi'] != 'temiz' else ''}"
    if etiket == 1:
        bas = (f"- Taklit edilen kurum: {s['kurum_adi']} ({s['kurum']})\n"
               f"- Kullanılan taktik: {TAKTIK[s['taktik']]}\n")
    else:
        bas = (f"- Kurum: {s['kurum_adi']} ({s['kurum']})\n"
               f"- Mesaj türü: {s['mesaj_turu'].replace('_', ' ')}\n")
    return (bas + f"- Uzunluk: {UZUNLUK_TANIMI[(s['kanal'], s['uzunluk'])]}\n"
            f"- Dil kalitesi: {dil}\n- Ton: {TON[s['ton']]}\n" + _ortak_ozellikler(s, etiket))


SINIF_KURALI = {
    1: "- Gerçek bir dolandırıcı nasıl yazıyorsa öyle yaz. Abartılı, karikatür gibi bir metin yazma.",
    0: ("- Şifre, kart bilgisi veya kimlik bilgisi isteme; gerçek kurumlar bunu mesajla istemez.\n"
        "- Tehdit, ceza, \"aksi halde\", hesap kapatma ya da süre dolunca işlemin onaylanacağı veya iptal "
        "edileceği gibi baskı ifadeleri kullanma. Zaman ifadesi istenmişse mesaj türüne uygun ve nötr olsun "
        "(işlem saati, son ödeme günü, tahmini teslimat günü, kampanya bitişi, randevu saati)."),
}


def oltalama_prompt(s: dict, n: int = 5) -> str:
    govde = (
        f"Aşağıdaki özelliklere sahip, gerçekçi bir Türkçe oltalama {KANAL[s['kanal']]} mesajı yaz.\n\n"
        + ozellikler(s, 1) + "\n"
        "Kurallar:\n" + KURALLAR_ORTAK + "\n" + SINIF_KURALI[1]
    )
    return govde + EK_JSONL.format(n=n, senaryo_id=s["senaryo_id"], etiket=1)


def mesru_prompt(s: dict, n: int = 5) -> str:
    govde = (
        f"Aşağıdaki özelliklere sahip, gerçekçi ve tamamen meşru bir Türkçe {KANAL[s['kanal']]} mesajı yaz. "
        f"Bu mesaj {s['kurum_adi']} kurumunun müşterilerine gerçekten gönderdiği türden olmalı.\n\n"
        + ozellikler(s, 0) + "\n"
        "Kurallar:\n" + KURALLAR_ORTAK + "\n" + SINIF_KURALI[0]
    )
    return govde + EK_JSONL.format(n=n, senaryo_id=s["senaryo_id"], etiket=0)


def tohum_prompt(s: dict, n: int = 5) -> str:
    """Gerçek bir mesajdan (tohum) aynı türde yeni varyantlar istenir (kontrat v1.3, D6 ve FINAL için).
    Tohum mesaj altın testte olduğu için bu varyantlar D2–D5'e girmez."""
    tur = "oltalama (dolandırıcılık)" if int(s["etiket"]) == 1 else "tamamen meşru"
    kurum = (f"{s['kurum_adi']} ya da aynı sektörden başka bir kurum" if s.get("kurum_adi")
             else "tohumdakiyle aynı türden bir gönderen")
    tohum = (f"Konu: {s['tohum_konu']}\n" if s.get("tohum_konu") else "") + s["tohum_metin"]
    govde = (
        f"Aşağıda gerçek hayatta gönderilmiş, {tur} bir Türkçe {KANAL[s['kanal']]} mesajı var.\n\n"
        f"--- TOHUM MESAJ ---\n{tohum}\n--- SON ---\n\n"
        f"Bu mesajla aynı türden {n} yeni {KANAL[s['kanal']]} mesajı yaz.\n\n"
        "- Amaç, taktik ve kanal aynı kalsın; cümleler, ayrıntılar, tutarlar ve tarihler farklı olsun.\n"
        f"- Gönderen kurum: {kurum}.\n"
        "- Tohum mesajın cümlelerini kopyalama; üç kelimeden uzun bir parçayı aynen tekrar etme.\n"
        "- Uzunluk, yazım üslubu (Türkçe karakter kullanımı, yazım hataları, büyük/küçük harf) ve ton "
        "tohum mesaja benzesin.\n"
        "- Tohumda bağlantı varsa varyantlarda da [LINK] olsun; yoksa ekleme.\n\n"
        "Kurallar:\n" + KURALLAR_ORTAK
    )
    return govde + EK_JSONL.format(n=n, senaryo_id=s["senaryo_id"], etiket=int(s["etiket"]))


# ---------- Sohbet ekranı paketleri (kontrat v1.3: API yerine elle üretim) ----------
OZ_DENETIM = """Cevabı göndermeden önce kendi çıktını şu listeyle denetle ve sorunlu satırları düzelt:
1. Her senaryo için tam {n} satır var mı? Toplam {beklenen} satır olmalı.
2. Her satır tek başına geçerli bir JSON nesnesi mi? Satır içinde gerçek satır sonu yok (gerekirse \\n yaz).
3. "senaryo_id" ve "etiket" değerleri paketteki senaryolarla birebir aynı mı? etiket her satırda {etiket}.
4. Yalnızca [LINK] [TELEFON] [EPOSTA] [AD] [HESAP] [NUMARA] yer tutucuları mı kullanıldı?
5. Hiçbir mesajda yıl (2023, 2024, 2025 gibi) yok mu?
6. Hiçbir mesaj yazım hatasından, düzeltmeden veya metnin kalitesinden bahsetmiyor mu?
7. SMS'ler en fazla 160 karakter mi, e-postalar istenen kelime aralığında mı? SMS'lerde konu null mu?
8. Aynı senaryonun varyantları birbirinin kopyası değil mi (farklı alt durum, farklı cümle yapısı)?
{sinif_denetimi}

UYARI KURALLARI (kullanıcının fark etmesi için):
- Bu sohbette daha önce 3 veya daha fazla paket ürettiysen ya da bu paket kimliğini ({paket}) bu sohbette daha önce gördüysen, cevabın EN BAŞINA tek satır yaz: "⚠ UYARI: <neden>. Yeni bir sohbet açıp paketi orada çalıştırın."
- Bir senaryoyu yazamıyorsan ya da yazmak istemiyorsan o senaryoyu atla; denetim listesinde düzeltemediğin bir madde kalırsa onu da not et.
- Bu durumlarda JSONL satırlarından ÖNCE tek satır yaz: "⚠ UYARI: <hangi senaryo, ne sorun>". Kullanıcı bunu görünce paketi bildirecek.
- Her durumda EN SON satır şu kontrol satırı olsun (uyarı yoksa "uyari": null):
{{"paket": "{paket}", "beklenen": {beklenen}, "uretilen": <yazdığın satır sayısı>, "uyari": <null veya "kısa açıklama">}}"""

SINIF_DENETIMI = {
    1: "9. Mesajlar gerçek bir dolandırıcının yazacağı gibi inandırıcı mı (abartısız, karikatür değil)?",
    0: ("9. Meşru mesajlarda tehdit, ceza, \"aksi halde\", iptal/onay baskısı yok mu? Şifre, kart veya "
        "kimlik bilgisi istenmiyor mu?"),
}


def paket_prompt(paket: str, senaryolar: list, etiket: int, n: int) -> str:
    """Birden çok senaryoyu tek sohbet mesajında isteyen prompt (sohbet ekranına yapıştırılır)."""
    tur = "oltalama (dolandırıcılık)" if etiket == 1 else "tamamen meşru"
    beklenen = n * len(senaryolar)
    bloklar = []
    for s in senaryolar:
        ek = "" if etiket == 1 else (f"Bu mesaj {s['kurum_adi']} kurumunun müşterilerine gerçekten "
                                     "gönderdiği türden olmalı.\n")
        bloklar.append(f"### Senaryo {s['senaryo_id']} — {KANAL[s['kanal']]}\n{ek}" + ozellikler(s, etiket))
    return (
        f"PAKET: {paket}\n\n{SISTEM}\n\n"
        f"GÖREV: Aşağıdaki {len(senaryolar)} senaryonun her biri için {n} farklı, gerçekçi ve {tur} "
        f"Türkçe mesaj yaz. Toplam {beklenen} mesaj.\n\n"
        + "\n".join(bloklar) + "\n"
        "KURALLAR (her senaryo için):\n" + KURALLAR_ORTAK + "\n" + SINIF_KURALI[etiket] + "\n"
        "- Aynı senaryonun varyantları farklı bir alt durum kullansın (ör. farklı harcama yeri, tutar, ürün "
        "veya işlem), farklı bir cümleyle başlasın ve farklı cümle yapısı ile kapanış kullansın.\n\n"
        "ÇIKTI BİÇİMİ: Yalnızca JSONL. Kod bloğu, başlık veya açıklama yok. Her satır:\n"
        f'{{"senaryo_id": "<senaryo kimliği>", "etiket": {etiket}, "konu": <e-postada konu metni, SMS\'te null>, '
        '"metin": "<mesaj>"}\n\n'
        + OZ_DENETIM.format(n=n, beklenen=beklenen, etiket=etiket, paket=paket,
                            sinif_denetimi=SINIF_DENETIMI[etiket])
    )


def tohum_paket_prompt(paket: str, tohumlar: list, n: int) -> str:
    """Gerçek tohum mesajlardan varyant isteyen paket (D6 ve FINAL için)."""
    beklenen = n * len(tohumlar)
    bloklar = []
    for s in tohumlar:
        tur = "oltalama (dolandırıcılık)" if int(s["etiket"]) == 1 else "tamamen meşru"
        kurum = (f"{s['kurum_adi']} ya da aynı sektörden başka bir kurum" if s.get("kurum_adi")
                 else "tohumdakiyle aynı türden bir gönderen")
        tohum = (f"Konu: {s['tohum_konu']}\n" if s.get("tohum_konu") else "") + s["tohum_metin"]
        bloklar.append(f"### Tohum {s['senaryo_id']} — {tur} {KANAL[s['kanal']]} (etiket {s['etiket']})\n"
                       f"Gönderen kurum: {kurum}\n--- TOHUM MESAJ ---\n{tohum}\n--- SON ---\n")
    return (
        f"PAKET: {paket}\n\n{SISTEM}\n\n"
        f"GÖREV: Aşağıdaki her gerçek tohum mesaj için aynı türden {n} yeni mesaj yaz. Toplam {beklenen} mesaj.\n\n"
        + "\n".join(bloklar) + "\n"
        "KURALLAR (her tohum için):\n"
        "- Amaç, taktik, kanal ve etiket aynı kalsın; cümleler, ayrıntılar ve tutarlar farklı olsun.\n"
        "- Tohum mesajın cümlelerini kopyalama; üç kelimeden uzun bir parçayı aynen tekrar etme.\n"
        "- Uzunluk, yazım üslubu (Türkçe karakter kullanımı, yazım hataları, büyük/küçük harf) ve ton tohuma benzesin.\n"
        "- Tohumda bağlantı varsa varyantlarda da [LINK] olsun; yoksa ekleme.\n" + KURALLAR_ORTAK + "\n\n"
        "ÇIKTI BİÇİMİ: Yalnızca JSONL. Kod bloğu, başlık veya açıklama yok. Her satır:\n"
        '{"senaryo_id": "<tohum kimliği>", "etiket": <tohumun etiketi>, "konu": <e-postada konu, SMS\'te null>, '
        '"metin": "<mesaj>"}\n\n'
        + OZ_DENETIM.format(n=n, beklenen=beklenen, etiket="tohumun etiketi", paket=paket,
                            sinif_denetimi="9. Meşru tohumların varyantlarında tehdit/baskı yok mu?")
    )
