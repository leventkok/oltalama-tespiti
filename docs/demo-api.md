# Demo API

Base URL: `http://localhost:8000/api/v1`

- `GET /health`: API ve çalışma modu.
- `GET /models`: model adapter durumları.
- `POST /predict`: `{ kanal, konu?, metin, model }` ile analiz.
- `POST /compare`: aynı girdiyi birden çok modelle dener; kısmi hatalar korunur.
- `GET /demo/scenarios`: yalnızca yerel, zararsız fixture'lar.
- `GET /results`: doğrulanmış toplu sonuçlar geldiğinde genişletilecek boş durum.
- `GET /explanations/{id}`: onaylı açıklama artifact'ı teslim edilene kadar 404.

`olasilik` yalnızca adapter gerçekten olasılık üretiyorsa doldurulur. `karar_skoru` olasılık değildir.
