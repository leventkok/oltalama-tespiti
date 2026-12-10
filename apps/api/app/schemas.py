from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Kanal = Literal["sms", "email"]


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kanal: Kanal
    konu: str | None = Field(default=None, max_length=300)
    metin: str = Field(min_length=1, max_length=10000)
    model: str = Field(default="mock_demo", min_length=1, max_length=80)

    @field_validator("metin")
    @classmethod
    def metin_bos_olamaz(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Mesaj boş olamaz.")
        return value


class CompareRequest(PredictRequest):
    modeller: list[str] = Field(default_factory=list, max_length=8)


class TokenImportance(BaseModel):
    token: str
    skor: float


class PredictionResponse(BaseModel):
    model: str
    tahmin: Literal[0, 1]
    olasilik: float | None = None
    normalize_metin: str
    en_etkili_tokenlar: list[TokenImportance] = Field(default_factory=list)
    aciklama_yontemi: str | None = None
    sure_ms: int | None = None
    mod: Literal["demo", "real"]
    karar_skoru: float | None = None
    uyari: str
