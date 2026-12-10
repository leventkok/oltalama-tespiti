import os
import re
import time
import unicodedata
from dataclasses import dataclass

from app.schemas import CompareRequest, PredictRequest, PredictionResponse

_PLACEHOLDERS = re.compile(r"\[(?:LINK|TELEFON|EPOSTA|AD|HESAP|NUMARA)\]")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_PHONE = re.compile(r"(?:\+90|0)\s?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}")


def normalize_for_demo(subject: str | None, body: str) -> str:
    """Small adapter boundary; production mode must delegate to scripts/normalize.py."""
    value = unicodedata.normalize("NFC", f"{subject}\n{body}" if subject else body)
    value = _EMAIL.sub("[EPOSTA]", value)
    value = _URL.sub("[LINK]", value)
    value = _PHONE.sub("[TELEFON]", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


@dataclass(frozen=True)
class ModelInfo:
    id: str
    ad: str
    durum: str
    aciklama: bool
    olasilik: bool


class PredictionService:
    def __init__(self) -> None:
        self.mode = os.getenv("APP_MODE", "demo").lower()

    def models(self) -> list[dict]:
        return [
            ModelInfo("mock_demo", "Demo modeli", "hazır", True, True).__dict__,
            ModelInfo("tfidf_lr", "TF-IDF + Logistic Regression", "beklemede", False, True).__dict__,
            ModelInfo("berturk_full", "BERTurk Full Fine-Tuning", "beklemede", False, True).__dict__,
            ModelInfo("berturk_lora", "BERTurk LoRA", "beklemede", False, True).__dict__,
            ModelInfo("xlmr_full", "XLM-RoBERTa", "beklemede", False, True).__dict__,
        ]

    def _mock(self, request: PredictRequest) -> PredictionResponse:
        started = time.perf_counter()
        normalized = normalize_for_demo(request.konu, request.metin)
        lower = normalized.casefold()
        signals = {"acil": 0.25, "hemen": 0.25, "doğrula": 0.2, "ödül": 0.2, "ceza": 0.2, "[link]": 0.3}
        score = min(0.99, sum(weight for word, weight in signals.items() if word in lower))
        prediction = 1 if score >= 0.35 else 0
        probability = round(0.5 + (score if prediction else -score), 3)
        tokens = [
            {"token": word, "skor": round(weight, 3)}
            for word, weight in signals.items() if word in lower
        ]
        return PredictionResponse(
            model=request.model,
            tahmin=prediction,
            olasilik=probability,
            normalize_metin=normalized,
            en_etkili_tokenlar=tokens,
            aciklama_yontemi="demo fixture açıklaması",
            sure_ms=max(1, round((time.perf_counter() - started) * 1000)),
            mod="demo",
            karar_skoru=round(score, 3),
            uyari="Bu sonuç deterministik demo fixture'ıdır; güvenlik garantisi değildir.",
        )

    def predict(self, request: PredictRequest) -> PredictionResponse:
        if request.model != "mock_demo":
            raise RuntimeError("Seçilen gerçek model teslim edilmedi; demo moduna otomatik geçiş yapılmadı.")
        if self.mode != "demo":
            raise RuntimeError("Gerçek model modu etkin, ancak güvenilir model artifact'ı bulunamadı.")
        return self._mock(request)

    def compare(self, request: CompareRequest) -> list[dict]:
        model_ids = request.modeller or ["mock_demo", "tfidf_lr", "berturk_full"]
        results = []
        for model in model_ids:
            try:
                results.append(self.predict(request.model_copy(update={"model": model})).model_dump())
            except (RuntimeError, ValueError) as exc:
                results.append({"model": model, "durum": "hata", "hata": str(exc)})
        return results

    def scenarios(self) -> list[dict]:
        return [
            {"id": "DEMO-001", "kanal": "sms", "etiket": 0, "kurum": "kargo", "taktik": "bilgilendirme", "metin": "Kargonuz dağıtıma çıktı. Takip bilgisi için müşteri hizmetlerini arayabilirsiniz."},
            {"id": "DEMO-002", "kanal": "sms", "etiket": 1, "kurum": "banka", "taktik": "aciliyet", "metin": "Hesabınız kapanmaması için hemen doğrulama bağlantısını kullanın: https://demo.invalid"},
        ]


service = PredictionService()
