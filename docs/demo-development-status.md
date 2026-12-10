# Demo geliştirme durumu

## Tamamlanan

- İzole FastAPI demo API ve OpenAPI uçları.
- Pydantic request/response doğrulaması, CORS, model durumları ve kısmi karşılaştırma hatası.
- Deterministik mock adapter; olasılık ve karar skorunu ayrı alanlarda döndürür.
- Türkçe responsive dashboard, navigasyon, mesaj analizi, loading/error/empty state ve demo uyarıları.
- Yerel demo senaryoları; akademik veri ve kilitli testlerden bağımsız.
- Temel API testleri ve çalışma dokümantasyonu.

## Bekleyen

- Levent'in gerçek model artifact'ları ve XAI çıktıları.
- Bircan'ın ekipçe onaylanmış demo havuzu.
- Doğrulanmış toplu deney sonuçları, ROC/PR noktaları ve gerçek metrik tabloları.
- SHAP/LIME onaylı artifact görüntüleme; skor uydurulmayacak.

## Çalıştırma

Terminal 1: `pip install -r apps/api/requirements.txt` ve `uvicorn app.main:app --app-dir apps/api --reload --port 8000`

Terminal 2: `cd apps/web`, `npm install`, `npm run dev`
