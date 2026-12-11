# arsiv/ — kullanılmayan yöntem (sentetik üretim)

Bu klasördeki betikler, projenin **kendi sentetik oltalama verisini ürettiği** eski yöntemdendir
(API ile `generate.py`, sohbet paketleriyle `sohbet_paketi.py`, senaryo/prompt üretimi, gerçek tohumlu
varyantlar ve çapraz doğrulama). 11 Aralık 2026'da bu yöntem bırakıldı.

**Neden bırakıldı:** Gerçek bankaları taklit eden, gönderilmeye hazır oltalama mesajlarını sıfırdan üretmek
hem kötüye kullanıma açık hem de gereksiz. Yerine açık, lisanslı ve marka-maskeli veri setleri kullanılıyor
(OLTA-TR, TurkPhish v2, UCI Turkish Spam). Ayrıntı: veri kontratı v2.0 ve README.

Bu betikler yalnızca geçmişe referans için duruyor; aktif veri hattında kullanılmazlar.
