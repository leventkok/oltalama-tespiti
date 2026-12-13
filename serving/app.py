"""FastAPI servisi — Mete'nin arayüzünün beklediği sözleşmeyle birebir aynı.

Uçlar: GET /health, GET /models, POST /predict, POST /compare, GET /demo/scenarios
Başlangıçta MODEL_REPO_ID HF Hub reposu indirilir ve adapter yüklenir.

Ortam değişkenleri:
  MODEL_REPO_ID : HF Hub model reposu, ör. "leventkok/oltalama-tespiti-model" (ZORUNLU)
  HF_TOKEN      : özel repo için okuma token'ı (Space secret olarak) (özel repoda ZORUNLU)
"""
import os
import sys
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator

Kanal = Literal["sms", "email"]


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kanal: Kanal
    konu: str | None = Field(default=None, max_length=300)
    metin: str = Field(min_length=1, max_length=10000)
    model: str = Field(default="gercek", min_length=1, max_length=80)

    @field_validator("metin")
    @classmethod
    def _bos_olamaz(cls, value):
        if not value.strip():
            raise ValueError("Mesaj boş olamaz.")
        return value


class CompareRequest(PredictRequest):
    modeller: list[str] = Field(default_factory=list, max_length=8)


ADAPTER = None
YUKLEME_HATASI = None


def _hazirla():
    global ADAPTER, YUKLEME_HATASI
    try:
        from huggingface_hub import snapshot_download
        repo = os.environ["MODEL_REPO_ID"]
        token = os.environ.get("HF_TOKEN")
        yerel = snapshot_download(repo_id=repo, token=token)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from adapter import Adapter
        ADAPTER = Adapter(yerel)
    except Exception as exc:  # başlatma hatasını /health üzerinden göster
        YUKLEME_HATASI = str(exc)


@asynccontextmanager
async def lifespan(_app):
    _hazirla()
    yield


app = FastAPI(title="Türkçe Oltalama Tespiti API", lifespan=lifespan)
cors_origins = [
    origin.strip() for origin in os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware, allow_origins=cors_origins, allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    if ADAPTER:
        return {"durum": "hazır", "mod": "real", "model": ADAPTER.meta.get("model_id")}
    return {"durum": "yükleniyor" if not YUKLEME_HATASI else "hata", "mod": "real",
            "hata": YUKLEME_HATASI}


@app.get("/models")
def models():
    m = ADAPTER.meta if ADAPTER else {}
    return {"mod": "real", "modeller": [{
        "id": m.get("model_id", "gercek"),
        "ad": m.get("ad", "Gerçek model"),
        "durum": "hazır" if ADAPTER else "yükleniyor",
        "aciklama": bool(m.get("xai_oltalama")),
        "olasilik": True,
    }]}


@app.post("/predict")
def predict(request: PredictRequest):
    if ADAPTER is None:
        raise HTTPException(status_code=503,
                            detail=YUKLEME_HATASI or "Model yükleniyor, birkaç saniye sonra tekrar deneyin.")
    try:
        return ADAPTER.tahmin_et(request.kanal, request.konu, request.metin)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/compare")
def compare(request: CompareRequest):
    if ADAPTER is None:
        raise HTTPException(status_code=503, detail=YUKLEME_HATASI or "Model yükleniyor.")
    # Tek gerçek model sunuluyor; aynı sonucu tek elemanlı listede döndürürüz.
    return {"sonuclar": [ADAPTER.tahmin_et(request.kanal, request.konu, request.metin)]}


@app.get("/demo/scenarios")
def scenarios():
    return {"senaryolar": [
        {"id": "DEMO-001", "kanal": "sms", "etiket": 0, "kurum": "kargo", "taktik": "bilgilendirme",
         "metin": "Kargonuz dağıtıma çıktı. Takip için müşteri hizmetlerini arayabilirsiniz."},
        {"id": "DEMO-002", "kanal": "sms", "etiket": 1, "kurum": "banka", "taktik": "aciliyet",
         "metin": "Hesabınız kapanmaması için hemen doğrulama bağlantısını kullanın: https://ornek.invalid"},
    ]}
