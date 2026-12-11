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
    "hafif_hatali": "birkaç küçük yazım/noktalama hatası var",
    "bozuk": "belirgin dil bilgisi hataları, devrik ve çeviri kokan cümleler var",
}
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
                        "birçok gerçek SMS böyle gönderiliyor")
    return "\n".join(satirlar) + "\n"

KURALLAR_ORTAK = (
    "- Bağlantı gerekiyorsa yalnızca [LINK] yaz. Gerçek ya da uydurma alan adı yazma.\n"
    "- Kişi adı yerine [AD], telefon yerine [TELEFON], hesap/kart numarası yerine [HESAP], "
    "takip/sipariş numarası veya doğrulama kodu yerine [NUMARA] yaz.\n"
    "- \"Saygılarımızla, [Kurum Adı]\" gibi şablon kapanışlar, köşeli parantezli başka alanlar, "
    "emoji ve markdown kullanma.\n"
    "- Açıklama, başlık veya not ekleme."
)

EK_JSONL = (
    "\n\nBu senaryodan {n} farklı varyant üret. Her varyant farklı bir cümleyle başlasın.\n"
    "Çıktıyı yalnızca JSONL olarak ver: her satırda bir JSON nesnesi, başka hiçbir metin yok.\n"
    "Her satır şu biçimde olsun:\n"
    '{{"senaryo_id": "{senaryo_id}", "etiket": {etiket}, "konu": <string veya null>, "metin": "<mesaj>"}}\n'
    "SMS ise konu null olsun."
)


def oltalama_prompt(s: dict, n: int = 5) -> str:
    govde = (
        f"Aşağıdaki özelliklere sahip, gerçekçi bir Türkçe oltalama {KANAL[s['kanal']]} mesajı yaz.\n\n"
        f"- Taklit edilen kurum: {s['kurum_adi']} ({s['kurum']})\n"
        f"- Kullanılan taktik: {TAKTIK[s['taktik']]}\n"
        f"- Uzunluk: {UZUNLUK_TANIMI[(s['kanal'], s['uzunluk'])]}\n"
        f"- Dil kalitesi: {DIL_KALITESI[s['dil_kalitesi']]}\n"
        f"- Ton: {TON[s['ton']]}\n"
        + _ortak_ozellikler(s, 1) + "\n"
        "Kurallar:\n" + KURALLAR_ORTAK + "\n"
        "- Gerçek bir dolandırıcı nasıl yazıyorsa öyle yaz. Abartılı, karikatür gibi bir metin yazma."
    )
    return govde + EK_JSONL.format(n=n, senaryo_id=s["senaryo_id"], etiket=1)


def mesru_prompt(s: dict, n: int = 5) -> str:
    govde = (
        f"Aşağıdaki özelliklere sahip, gerçekçi ve tamamen meşru bir Türkçe {KANAL[s['kanal']]} mesajı yaz. "
        f"Bu mesaj {s['kurum_adi']} kurumunun müşterilerine gerçekten gönderdiği türden olmalı.\n\n"
        f"- Kurum: {s['kurum_adi']} ({s['kurum']})\n"
        f"- Mesaj türü: {s['mesaj_turu'].replace('_', ' ')}\n"
        f"- Uzunluk: {UZUNLUK_TANIMI[(s['kanal'], s['uzunluk'])]}\n"
        f"- Dil kalitesi: {DIL_KALITESI[s['dil_kalitesi']]}\n"
        f"- Ton: {TON[s['ton']]}\n"
        + _ortak_ozellikler(s, 0) + "\n"
        "Kurallar:\n" + KURALLAR_ORTAK + "\n"
        "- Şifre, kart bilgisi veya kimlik bilgisi isteme; gerçek kurumlar bunu mesajla istemez."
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
