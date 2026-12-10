# Demo mimarisi

Demo uygulaması araştırma kodundan izole edilmiştir: `apps/api` FastAPI iletişim katmanını, `apps/web` Next.js arayüzünü içerir. Araştırma amaçlı `src/`, `scripts/` ve `configs/experiments.yaml` değiştirilmemiştir.

Akış: kullanıcı girdisi → Pydantic doğrulaması → model adapter servisi → normalize edilmiş metin → tahmin yanıtı. Demo modunda yalnızca deterministik `mock_demo` adapter çalışır. Gerçek model artifact'ları teslim edilmeden otomatik fallback yapılmaz.

Güvenlik sınırları: kullanıcı metni HTML olarak render edilmez, linkler tıklanabilir yapılmaz, ham veri klasörleri statik sunulmaz, tahminler kalıcı saklanmaz.
