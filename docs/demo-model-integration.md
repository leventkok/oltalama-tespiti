# Model entegrasyonu

Aktif adapter: `mock_demo`. TF-IDF, BERTurk Full, BERTurk LoRA ve XLM-R için API model kayıtları hazırda beklemede gösterilir.

Levent'ten beklenen teslimatlar: güvenilir model artifact dizini, model kimliği ve deney eşlemesi, `predict`/`predict_proba` sözleşmesi, olasılığın hangi sınıfa ait olduğu, cihaz tercihi ve gerçek XAI çıktılarının onaylı dosya yolu. Adapter üretim kodu teslim edilmeden eğitim başlatılmaz.

Normalizasyon için üretim adapter'ı `scripts/normalize.py` ve `src/data.py` ile uyumlu olmalı; demo servisi yalnızca UI akışını çalıştıran açıkça sınırlı bir sınır katmanıdır.
