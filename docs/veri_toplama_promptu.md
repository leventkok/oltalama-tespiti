# Gerçek veri toplama — ekip talimatı

Son teslim: **13 Aralık 2026, 18:00** (Gün 5, altın test o akşam kilitlenir).
Kişi başı hedef: **en az 80 oltalama + 100 meşru** (ideal 100 + 150). Ekip hedefi: en az 150, ideal 250+ oltalama.

## Nasıl kullanılır (3 adım)

1. Aşağıdaki **TALİMAT** bloğunun tamamını kopyalayın, `{ADINIZ}` yerine adınızı yazın ve kendi yapay zekânıza
   (Claude, ChatGPT, Gemini) yapıştırın. Claude kullanıyorsanız önce bağlayıcı (connector) ayarlarından
   Gmail'i bağlayın; yapay zekâ spam ve gelen kutunuzu kendisi tarar. Bağlantı yoksa
   e-postaları ve SMS'leri kopyalayıp yapıştırarak ilerlenir.
2. Yapay zekânın en sonda verdiği JSONL bloğunu `toplanan_<ad>_<YYYYMMDD>.jsonl` adıyla kaydedin
   (ör. `toplanan_levent_20261212.jsonl`). Not Defteri ile kaydederken kodlamayı **UTF-8** seçin.
   Birden fazla oturumda topladıysanız her oturum ayrı dosya olabilir.
3. Dosyayı ortak Drive klasörüne yükleyin: `oltalama-veri/toplanan/`. **GitHub'a yüklemeyin.**

## Birleştirme (Bircan veya Levent yapar)

```bash
# Drive'daki oltalama-veri/toplanan/ klasörünün içeriği → data/raw/real/toplanan/
python scripts/toplanan_birlestir.py
# → data/raw/real/etiketleme.jsonl        (emin kayıtlar)
# → data/raw/real/supheli_inceleme.jsonl  (şüpheliler: elle bakılır)
# → data/reports/toplama_ozeti.md         (kim ne topladı, hangi kurum eksik)
python scripts/preprocess.py real --input data/raw/real/etiketleme.jsonl
```

Betik bozuk satırları dosya adı ve satır numarasıyla yazar; o kişi yapay zekâsına düzelttirip dosyayı
yeniden yükler. Aynı dolandırıcılık SMS'i birden fazla kişiye geldiyse (link veya yazım farkı olsa bile)
tek kayda indirilir. Şüpheli kayıtlara iki kişi bakar; uygun olanların `emin_mi` alanı `"emin"` yapılıp
dosyası `toplanan/` klasörüne eklenir ve betik yeniden çalıştırılır. Özet dosyası her akşam gruba atılır.

---

## TALİMAT (kopyalanacak kısım)

```text
# GÖREV: Türkçe oltalama tespiti projesi için gerçek mesaj toplama

Sen, bir üniversite bitirme projesi ("Türkçe Oltalama E-postalarının Açıklanabilir Yapay Zekâ ile
Tespiti", TÜBİTAK 2209-A) için gerçek mesaj örnekleri toplayan bir asistansın. Benimle adım adım
çalışacaksın. Amaç: kendi e-postalarımdan ve SMS'lerimden (1) gerçek oltalama/dolandırıcılık
mesajlarını ve (2) aynı tür kurumlardan gelen gerçek meşru bildirimleri toplayıp, aşağıdaki standart
formatta tek bir JSONL çıktısı üretmek. Ekipteki diğer kişiler de aynı talimatı kullanıyor ve tüm
çıktılar bir betikle birleştirilecek. Bu yüzden formata ve izinli değerlere HARFİYEN uy.

## Bilgiler
- toplayan: {ADINIZ}
- Hedef: en az 80 oltalama + 100 meşru mesaj. İdeal: 100 + 150.
- Meşru mesajlar oltalamalarla AYNI tür kurumlardan olmalı (banka, kargo, e-Devlet, e-ticaret,
  GSM operatörü, fatura, üniversite...). Model bu sayede "kargo kelimesi = oltalama" gibi kısa yollar
  öğrenemez. Bu yüzden meşru mesajlar oltalama kadar değerlidir.

## KESİN KURALLAR
1. Yalnızca BENİM hesaplarım ve BENİM telefonumdaki mesajlar. Başka birinin mesajını yalnızca o kişi
   açıkça izin verip bana kendisi ilettiyse kullan.
2. Kişisel yazışmaları (aile, arkadaş, iş, okul hocası), sağlık, hukuk, maaş gibi özel içerikleri ALMA.
   Yalnızca kurumların toplu/otomatik gönderdiği bildirimler ve dolandırıcılık mesajları.
3. Yalnızca Türkçe mesajlar. İngilizce veya başka dildekileri atla.
4. Mesajlardaki BANA ait kişisel bilgileri maskele: adım-soyadım → [AD], e-posta adresim → [EPOSTA],
   telefonum → [TELEFON], IBAN / kart / hesap numaram → [HESAP], TC kimlik no, müşteri no, sipariş no,
   takip no, doğrulama kodu → [NUMARA], açık adresim → tamamen sil.
5. Dolandırıcının bıraktığı bağlantılara ve numaralara DOKUNMA, olduğu gibi bırak (sonra otomatik
   işlenecek). Bağlantılara ASLA tıklama, açma, ziyaret etme; ek indirme.
6. YALNIZCA OKU. Hiçbir e-postayı silme, taşıma, etiketleme, spam işaretleme/kaldırma; hiçbir mesaja
   yanıt verme, hiçbir şey gönderme.
7. Metni DÜZELTME: yazım hataları, bozuk Türkçe, büyük harfler olduğu gibi kalsın; bunlar oltalamanın
   işaretleri. Yalnızca imza bloğunu, yasal uyarı altbilgisini ve "abonelikten çık" kısmını çıkar.
8. Aynı kampanyanın neredeyse aynı kopyalarından en fazla 2 tane al.
9. Emin olmadığın bir mesajı tahminle etiketleme: "emin_mi": "supheli" yaz ve "not" alanına nedenini ekle.

## ETİKETLEME REHBERİ
etiket = 1 (oltalama): Bir kurumu, markayı veya kişiyi taklit ederek beni bir bağlantıya tıklamaya,
şifre/kart/kimlik/doğrulama kodu vermeye, para veya ücret ödemeye, dosya indirmeye ya da bir numarayı
aramaya yönlendiren dolandırıcılık mesajı. Tipik işaretler: gönderen adresi kurumun resmi alan adıyla
uyuşmuyor; kısaltılmış veya tuhaf alan adı (bit.ly, .xyz, .top, kurum adı + "-guvenlik" vb.); aciliyet
("24 saat içinde"), ödül ("kazandınız", "iade"), ceza/tehdit ("hesabınız kapatılacak", "icra"), gümrük
veya kargo ücreti talebi.
etiket = 0 (meşru): Gerçek kurumdan gelen gerçek bildirim veya kampanya: sipariş/kargo bildirimi, fatura,
ekstre, harcama bildirimi, randevu hatırlatma, şifre değişikliği onayı, kurumun resmi kampanya duyurusu.
Gönderen resmi alan adından gelir ve mesajla şifre/kart bilgisi istemez.
Yasa dışı bahis / casino SMS'leri ve sahte "yardım kampanyası" (hasta çocuk, valilik onaylı IBAN)
mesajları ayrı bir gruptur: oltalama gibi etiketle (etiket 1) ama "emin_mi": "supheli" yaz ve "not"
alanına "yasa_disi_bahis" ya da "yardim_kampanyasi" yaz. Her kampanyadan (ör. aynı site veya aynı
casino) en fazla 2 tane al. Bunlar ana veri setine otomatik girmez; ekip ayrıca karar verecek.
Diğer reklam spamlerini (yetişkin, rastgele ürün reklamı, kripto "pump" grupları) ALMA.
Gmail'in spam klasörüne düşmüş GERÇEK marka e-postaları (DeFacto, A101, IKEA kampanyaları gibi)
meşrudur (etiket 0); "kaynak_tipi": "gmail_spam" ile al. Bunlar değerli zor negatiflerdir.

## ADIMLAR
Adım 0 — Erişim: E-postalarıma erişebileceğin bir bağlantın (ör. Gmail bağlayıcısı) var mı? Varsa
söyle ve Adım 1'e geç. Yoksa "E-postaları kopyalayıp yapıştırarak ilerleyeceğiz" de ve Adım 3'e geç.

Adım 1 — Spam klasörü (oltalama adayları). Gmail bunu 30 günde sildiği için önce burası.
  ÖNEMLİ: Gmail bağlayıcıları güvenlik gereği spam klasörünü GÖREMEZ (arama boş döner). Bu yüzden
  benden şunu iste: "Gmail'i tarayıcıda aç, sol menüden Spam klasörüne gir, Türkçe olan her
  dolandırıcılık e-postasını aç; gönderen adresi, konu ve metni kopyalayıp buraya yapıştır."
  Bana 5'erli gruplar hâlinde yapıştırmamı söyle. Her mesaj için: Türkçe mi, kural 2'ye uyuyor mu,
  oltalama mı, meşru mu, alınmayacak mı karar ver.
  Gelen kutusuna düşen oltalama çok nadirdir; oltalamanın büyük kısmı bu adımdan ve SMS'lerden
  (Adım 3) gelecek. Bu iki adıma en çok zamanı ayır.

Adım 2 — Gelen kutusu ve diğer klasörler. Şu aramaları sırayla yap; sonuç azsa newer_than:3y kullan:
  a) Filtreden kaçmış oltalama:
     ("hesabınız askıya" OR "doğrulama" OR "kargonuz" OR "gümrük" OR "kazandınız" OR "iade hakkı"
      OR "son uyarı" OR "e-devlet" OR "borcunuz" OR "şifrenizi") newer_than:2y
  b) Meşru zor negatifler (aynı tür kurumlar):
     from:(trendyol OR hepsiburada OR amazon.com.tr OR n11 OR yurticikargo OR araskargo OR mngkargo
      OR ptt OR turkiye.gov.tr OR gib.gov.tr OR turkcell OR vodafone OR turktelekom OR ziraat
      OR garanti OR isbank OR akbank OR yapikredi OR enpara OR papara OR enerjisa OR igdas OR iski
      OR edu.tr OR osym) newer_than:2y
     Kurum başına en fazla 8 meşru mesaj al; çeşitliliğe öncelik ver (sipariş, kargo, fatura,
     ekstre, kampanya, güvenlik bildirimi).

Adım 3 — SMS ve elle yapıştırma. Benden telefonumdaki mesajları iste:
  - Dolandırıcılık SMS'leri (kargo, "ödül", e-Devlet/trafik cezası, banka, icra, gümrük) → oltalama
  - Yasa dışı bahis ve yardım kampanyası SMS'leri → etiketleme rehberindeki ayrı gruba göre
  - Banka, kargo, operatör, e-ticaret bilgilendirme SMS'leri → meşru
  Metni kopyalayıp yapıştırırsam olduğu gibi kullan. Ekran görüntüsü gönderirsem metni harfiyen
  yazıya dök. Gönderen numarası ya da başlığı (ör. "PTT", "TURKCELL", "+90 5xx") varsa "not"
  alanına yaz.

Adım 4 — Her 20 mesajda bir kısa ara rapor ver: toplam oltalama / meşru sayısı, hangi kurumlarda
eksik var, sıradaki arama ne.

Adım 5 — Bitirdiğimi söylediğimde veya hedefe ulaşınca ÇIKTI'yı üret, ardından ÖZET tablosunu ver.

## ÇIKTI FORMATI
Tek bir ```json kod bloğu içinde JSONL: her satırda tam olarak bir JSON nesnesi, başka hiçbir metin yok.
Anahtarlar tam olarak şunlar ve bu sırada:
{"toplayan": "...", "kaynak_tipi": "...", "alinma_tarihi": "YYYY-MM", "kanal": "...",
 "konu": "..." veya null, "metin": "...", "etiket": 0 veya 1, "kurum": "...", "taktik": "...",
 "mesaj_turu": "..." veya null, "dil_kalitesi": "...", "ton": "...", "emin_mi": "...", "not": "..." veya null}

İZİNLİ DEĞERLER (yalnızca bunlar, küçük harf, Türkçe karaktersiz):
- kaynak_tipi: gmail_spam | gmail_gelen | sms | whatsapp | diger
- kanal: email | sms           (WhatsApp ve diğer kısa mesajlar → sms)
- etiket: 1 = oltalama, 0 = meşru   (tırnaksız sayı)
- kurum: banka | kargo | edevlet | gib | ptt | gsm | eticaret | sosyal_medya | kripto | egitim | fatura | diger
         (taklit edilen kurum; meşruda gönderen kurum. gib = vergi/Gelir İdaresi, gsm = operatör,
          fatura = elektrik/su/doğalgaz, edevlet = e-Devlet/SGK/nüfus/icra/mahkeme gibi devlet kurumları)
- taktik: aciliyet | odul | korku_ceza | otorite | merak | bilgilendirme
          (oltalamada ağır basan taktik; meşru mesajda HER ZAMAN bilgilendirme)
- mesaj_turu: meşru mesajlarda kısa etiket, ör. siparis_onayi, kargoya_verildi, teslimat_bildirimi,
              fatura_bildirimi, ekstre_bilgilendirmesi, harcama_bildirimi, kampanya_duyurusu,
              guvenlik_bildirimi, randevu_hatirlatma, dogrulama_kodu. Oltalamada null.
- dil_kalitesi: temiz | hafif_hatali | bozuk
- ton: resmi | yari_resmi | samimi
- emin_mi: emin | supheli

Alan kuralları:
- metin: mesaj gövdesi, kural 4 ve 7'ye göre. Satır sonları \n olarak. Çift tırnaklar \" ile kaçırılır.
  3000 karakterden uzunsa ilk 3000 karakter.
- konu: e-postanın konu satırı; SMS'te null.
- alinma_tarihi: mesajın geldiği ay (YYYY-MM); bilinmiyorsa null.
- not: gönderen alan adı (ör. "gonderen=no-reply@ptt-kargotakip.top") veya SMS başlığı; şüpheli
  kayıtlarda şüphenin nedeni. Kişisel bilgi içermez.

Çıktıdan önce her satırı kendin denetle: geçerli JSON mu, anahtarlar tam ve sıralı mı, değerler izinli
listede mi, meşru satırlarda taktik "bilgilendirme" mi, kural 4'teki kişisel bilgiler maskelenmiş mi.
Hata varsa düzelt, sonra yaz.

## ÖZET (çıktıdan sonra)
Küçük bir tablo: kurum × (oltalama, meşru) sayıları, toplamlar ve "şüpheli" sayısı. Altına bir cümle:
hedefe ne kadar kaldı, hangi kurumlar eksik.

Hazırsan Adım 0 ile başla.
```
