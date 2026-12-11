# Sohbet ekranıyla sentetik veri üretimi — ekip talimatı (kontrat v1.3)

API anahtarı ve faturalandırma yerine, hazır prompt paketleri sohbet ekranına yapıştırılarak üretilir.
Paketler `sohbet/paketler/<kişi>/` klasöründedir; sıra ve işaretleme listesi her kişinin `00_SIRA.md` dosyasındadır.

| Kişi | Sohbet modeli | Paket |
| --- | --- | --- |
| Levent | Claude (claude.ai) | 44 |
| Bircan | Gemini (gemini.google.com) | 40 |
| Metehan | ChatGPT (chatgpt.com) | 40 |

Her senaryo iki farklı kişiye düşer ve bir senaryonun oltalama ile meşru mesajlarını **aynı model** yazar.
Bu yüzden herkes **yalnızca kendi modelini** kullanır ve kendi paketlerini başkasıyla değiştirmez.

## Adımlar

1. `git pull` yap, `sohbet/paketler/<adın>/00_SIRA.md` dosyasını aç.
2. Sıradaki `.txt` paketinin **tamamını** kopyala, sohbete yapıştır, gönder. Paketi değiştirme, örnek ekleme.
3. Cevabın **tamamını** kopyala (en sondaki `{"paket": ...}` kontrol satırı dahil). Uzun cevaplarda sohbet
   "devam et" düğmesi çıkarırsa bas ve devamını da al.
4. Drive'da `oltalama-tespiti/sentetik_sohbet/<adın>/` klasörüne, paketle **aynı adla** `.jsonl` olarak kaydet
   (ör. `bircan_gemini_p07_sms_oltalama.jsonl`). Not Defteri'nde "Farklı kaydet → Tüm dosyalar, UTF-8".
5. `00_SIRA.md`'de o paketi işaretle. **Her 3 pakette yeni sohbet aç.**

## Uyarılar

Her paket, sohbetteki yapay zekâya kendi çıktısını denetletir. Bir sorun olursa cevap `⚠ UYARI:` satırıyla başlar
ve en sondaki kontrol satırının `"uyari"` alanı dolu olur.

| Uyarı | Ne yapılır |
| --- | --- |
| "Yeni bir sohbet açıp paketi orada çalıştırın" | Yeni sohbet aç, aynı paketi orada tekrar yapıştır; yeni cevabı kaydet. |
| Bir senaryo atlandı / yazmak istemedi | Cevabı yine kaydet ve Levent'e paket adını yaz. Aynı paketi zorlamak için prompt'u değiştirme. |
| Model tüm paketi reddetti | Kaydetme; Levent'e haber ver. Gerekirse bu kişinin paketleri başka modele aktarılır. |
| Cevap yarıda kesildi (kontrol satırı yok) | "Devam et" ile tamamla; olmazsa paketi yeni sohbette tekrar çalıştır. |

## Toplama ve denetim (Levent / Claude)

Tüm paketler bitince Drive'daki `sentetik_sohbet` klasörü zip olarak indirilir ve:

```bash
python scripts/sohbet_paketi.py kontrol --cevaplar <indirilen klasör>
```

`data/reports/sohbet_kontrol.md` raporu bozuk satırları, yasak yer tutucuları, yılları, "yazım hatası" cümlelerini,
reddetmeleri, meşru mesajlardaki baskı ifadelerini ve birebir kopyaları ayıklar; eksik ya da kontrol satırı olmayan
paketleri kişi kişi "yeniden yapılacak" olarak listeler. Temiz kayıtlar `data/raw/synth/<model>/` altına yazılır;
sonrası `preprocess.py synth` → `validate.py` → `dedupe.py` (yakın kopyalar) → `split.py`.

Gerçek tohumlu varyantlar altın test kilitlendikten sonra aynı yolla üretilir:
`python scripts/tohum_senaryolari.py ...` → `python scripts/sohbet_paketi.py hazirla --tohum`
(paketler `sohbet/paketler_tohum/` altına; denetim aynı `kontrol` komutuyla, çıktılar `data/raw/synth_tohum/`).
