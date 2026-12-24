# Sentetik veri üretimi (augmentasyon)

Bu script'ler, sınıflandırıcıyı güçlendirmek için **maskeli, jenerik** sentetik örnekler üretir.
Gerçek kurum taklidi YOK (markalar `[KURUM]`), çalışan link YOK (`[LINK]`). Üretilen `.jsonl`
dosyaları Drive'daki `data/raw/real/egitim/` altına konur; **bu depoya gerçek veri konmaz.**

- `gen_sentetik_odul_oltalama.py` — ödül/promosyon tarzı oltalama (etiket=1, e-posta)
- `gen_sentetik_mesru_sms.py` — meşru SMS (etiket=0): banka bildirimi, kod, kargo, operatör, randevu...
- `gen_sentetik_email_aug.py` — meşru güvenlik bildirimleri (etiket=0) + eksik oltalama türleri (etiket=1)
- `gen_sentetik_oltalama_sms.py` — kısa oltalama SMS (etiket=1): kargo/e-Devlet/ceza/kart/ödül scam

Ayrıca gerçek telefon SMS'leri OCR ile okunup `normalize()` + isim maskelemesiyle temizlenerek
meşru sınıfa eklenmiştir (kişisel veri; depoya konmaz, Drive'da tutulur).
