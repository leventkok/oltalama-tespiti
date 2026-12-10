from fastapi import APIRouter, HTTPException

from app.schemas import CompareRequest, PredictRequest, PredictionResponse
from app.services import service

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"durum": "hazır", "mod": service.mode}


@router.get("/models")
def models() -> dict:
    return {"mod": service.mode, "modeller": service.models()}


@router.post("/predict", response_model=PredictionResponse)
def predict(request: PredictRequest) -> PredictionResponse:
    try:
        return service.predict(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/compare")
def compare(request: CompareRequest) -> dict:
    return {"sonuclar": service.compare(request)}


@router.get("/demo/scenarios")
def scenarios() -> dict:
    return {"senaryolar": service.scenarios()}


@router.get("/results")
def results() -> dict:
    return {"durum": "boş", "mesaj": "Doğrulanmış toplu deney sonucu henüz teslim edilmedi."}


@router.get("/explanations/{explanation_id}")
def explanation(explanation_id: str) -> dict:
    raise HTTPException(status_code=404, detail=f"Açıklama bulunamadı: {explanation_id}")
