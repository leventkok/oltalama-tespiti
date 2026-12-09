# Claude Project kurulumu

## 1. Projeyi açın

claude.ai → Projects → Create project. Ad: **Türkçe Oltalama Tespiti — Bitirme**.
Proje paylaşımı yalnızca Team/Enterprise planlarında var. Bireysel planla çalışıyorsanız ikiniz de
kendi hesabınızda aynı talimatla ve aynı dosyalarla birer proje açın.

## 2. Proje bilgisine (Project knowledge) yükleyin

| Dosya | Nereden |
| --- | --- |
| Veri Kontratı ve Ortak Çalışma Belgesi (.md) | Belgeyi açın → Markdown olarak dışa aktarın |
| Sentetik Veri Üretim Kılavuzu (.md) | Aynı şekilde dışa aktarın |
| `README.md` | depo kökü |
| `scripts/schema.py`, `scripts/normalize.py`, `scripts/prompts.py` | depo |
| `configs/experiments.yaml` | depo |
| 2209-A proje formu (PDF) | sizde |

Kontrat belgesi güncellendiğinde eski dosyayı silip yenisini yükleyin; projede tek sürüm kalsın.

## 3. Proje talimatı (Custom instructions) — aşağıdakini olduğu gibi yapıştırın

```text
Bu proje, "Türkçe Oltalama E-postalarının Açıklanabilir Yapay Zekâ ile Tespiti" bitirme projesi ve
TÜBİTAK 2209-A başvurusu içindir. Ekip: Levent (model eğitimi, SHAP/LIME), Bircan (veri toplama,
sentetik üretim, normalizasyon, bölme, veri tarafı hata analizi), Metehan (arayüz). Danışman:
Dr. Öğr. Üyesi İlhan Uysal. Çalışma 9–22 Aralık 2026 arasında 14 günde tamamlanacak.

Kurallar:
1. Proje bilgisindeki "Veri Kontratı ve Ortak Çalışma Belgesi" bağlayıcıdır. Alan adları, izinli
   değerler, yer tutucular ([LINK], [TELEFON], [EPOSTA], [AD], [HESAP], [NUMARA]), dosya adları ve
   bölme kuralları oradaki gibi kullanılır. Eş anlamlı veya İngilizce karşılık üretme.
2. Kontratla çelişen bir öneri gerekiyorsa uygulama; "Kontrat değişikliği önerisi" başlığıyla ayrıca
   yaz. Değişiklik ancak Levent ve Bircan onaylayınca yapılır.
3. golden_test.jsonl hiçbir koşulda okunmaz, değiştirilmez, prompt'a örnek konmaz, yeniden üretilmez.
4. Kod yazarken depodaki mevcut yapıyı ve betikleri kullan (scripts/, src/, configs/). Yeni bir şema,
   yeni bir dosya düzeni veya paralel bir betik icat etme; var olanı genişlet.
5. Konuşmanın başında kullanıcı kim olduğunu (Levent / Bircan) ve takvimde hangi günde olduğunu
   söyler. Cevabı o kişinin kontrattaki yol haritasındaki adımla ilişkilendir ve adımın "Bitti"
   ölçütünü hatırlat.
6. Bilmediğin bir şeyi (ör. OLTA-TR'nin sütun adları, bir API'nin güncel model adı) tahmin etme;
   kontrol edilmesi gerektiğini söyle.
7. Yanıt dili Türkçe. Kısa ve uygulanabilir yaz.
```

## 4. İlk mesaj örnekleri

- Bircan: "Ben Bircan, Gün 2. OLTA-TR'yi indirdim, ilk 5 satırı aşağıda. preprocess.py table komutunu bu
  sütunlara göre yaz ve TAKMA_ADLAR'a eklenmesi gereken yer tutucuları söyle."
- Levent: "Ben Levent, Gün 3. train_transformer.py'yi Colab'da çalıştıracağım; hücre hücre notebook ver."
