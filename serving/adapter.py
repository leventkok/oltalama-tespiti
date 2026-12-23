"""Gerçek model adapter — eğitimdeki metin işleme ile BİREBİR aynı.

Akış: normalize(konu, metin) -> girdi_metni(konu, metin) -> model -> P(oltalama) -> eşik.

Model klasörü (HF Hub'dan indirilen repo) şunları içerir:
  - meta.json                 : model_type, esik, model_id, ad, max_len, (ops.) xai_oltalama
  - normalize.py              : eğitimdeki maskeleme (TEK doğru kaynak, modelle birlikte sürümlenir)
  - model.joblib              : tfidf modeli (model_type="tfidf") — metin.py gerektirir
  - metin.py                  : tfidf pipeline'ının preprocessor'ı (joblib unpickle için ŞART)
  - config.json/*.safetensors : transformer modeli (model_type="transformer")
"""
import json
import sys
import time
from pathlib import Path


def girdi_metni(konu, metin):
    """src/data.py ile aynı: e-postada konu+metin, SMS'te yalnızca metin."""
    return f"{konu}\n{metin}" if konu else metin


class Adapter:
    def __init__(self, model_dir):
        self.dir = Path(model_dir)
        # normalize.py ve (tfidf için) metin.py bu klasörden import edilir
        if str(self.dir) not in sys.path:
            sys.path.insert(0, str(self.dir))
        self.meta = json.loads((self.dir / "meta.json").read_text(encoding="utf-8"))
        self.tip = self.meta["model_type"]
        self.esik = float(self.meta.get("esik", 0.5))
        self.max_len = int(self.meta.get("max_len", 256))
        from normalize import normalize  # modelle birlikte gelen maskeleme
        self._normalize = normalize
        self._yukle()

    def _yukle(self):
        if self.tip == "tfidf":
            import joblib
            self.pipe = joblib.load(self.dir / "model.joblib")  # metin.turkce_kucuk gerekir
        elif self.tip == "transformer":
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            self.torch = torch
            self.tok = AutoTokenizer.from_pretrained(str(self.dir))
            self.model = AutoModelForSequenceClassification.from_pretrained(str(self.dir)).eval()
        else:
            raise ValueError(f"bilinmeyen model_type: {self.tip}")

    def _olasilik(self, text):
        if self.tip == "tfidf":
            return float(self.pipe.predict_proba([text])[0, 1])
        enc = self.tok(text, truncation=True, max_length=self.max_len, return_tensors="pt")
        with self.torch.no_grad():
            logits = self.model(**enc).logits
        return float(self.torch.softmax(logits, dim=-1)[0, 1])

    def _etkili_tokenlar(self, text, topk=10):
        """TF-IDF + LR için CANLI açıklama: her kelime özelliğinin karara katkısı =
        tfidf_ağırlığı × LR_katsayısı. Pozitif katkı oltalamaya, negatif meşruya iter.
        Yalnızca okunur 'kelime' (1-2 gram) özellikleri gösterilir; karakter n-gramları atlanır."""
        if self.tip != "tfidf":
            return None
        ozellik = self.pipe.named_steps["ozellik"]
        model = self.pipe.named_steps["model"]
        X = ozellik.transform([text]).tocoo()
        adlar = ozellik.get_feature_names_out()
        coef = model.coef_[0]
        gorulen, katki = set(), []
        for j, v in zip(X.col.tolist(), X.data.tolist()):
            ad = adlar[j]
            if not ad.startswith("kelime__"):
                continue
            tok = ad.split("__", 1)[1]
            if tok in gorulen:
                continue
            gorulen.add(tok)
            katki.append((tok, float(v) * float(coef[j])))
        katki.sort(key=lambda kv: -abs(kv[1]))
        return [
            {"token": tok, "skor": round(c, 3), "yon": "oltalama" if c > 0 else "mesru"}
            for tok, c in katki[:topk]
        ]

    def tahmin_et(self, kanal, konu, metin):
        t0 = time.perf_counter()
        # Gerçek veri yolu: sentetik=False, izinli=None (preprocess.py real ile aynı)
        konu_n, metin_n, _ = self._normalize(konu, metin)
        if kanal != "email":
            konu_n = None  # SMS'te konu modele verilmez
        text = girdi_metni(konu_n, metin_n)
        p = self._olasilik(text)
        # Kanala özel eşik: e-posta ile SMS'in olasılık dağılımı farklı. E-postada meşru ile
        # oltalama iyi ayrıştığı (meşru ~düşük, oltalama ~0.9+) için daha yüksek eşik kullanılır;
        # bu, meşru e-postalardaki yanlış-pozitifi keser. SMS'te golden-kalibreli eşik.
        esik = float(self.meta.get("esik_email", self.esik)) if kanal == "email" else self.esik
        tahmin = 1 if p >= esik else 0
        # Opsiyonel kelime vurgusu: meta'daki (model üzerinde önceden hesaplanmış) SHAP∩LIME
        # oltalama sürükleyicilerinden mesajda GEÇENLER. Skor uydurulmaz; yoksa boş döner.
        if self.tip == "tfidf":
            tokens = self._etkili_tokenlar(text)
            yontem = "TF-IDF × LR katkısı (canlı)" if tokens else None
        else:
            dusuk = text.casefold()
            tokens = [
                {"token": k, "skor": round(float(s), 3)}
                for k, s in (self.meta.get("xai_oltalama") or {}).items()
                if k in dusuk
            ][:10]
            yontem = "SHAP∩LIME (önceden hesaplanmış)" if tokens else None
        return {
            "model": self.meta.get("model_id", "gercek"),
            "tahmin": tahmin,
            "olasilik": round(p, 4),
            "normalize_metin": text,
            "en_etkili_tokenlar": tokens,
            "aciklama_yontemi": yontem,
            "sure_ms": max(1, round((time.perf_counter() - t0) * 1000)),
            "mod": "real",
            "karar_skoru": round(p, 4),
            "uyari": (f"Karar eşiği={esik:.2f} ({kanal}; kalibre). "
                      "Sonuç olasılıksal bir tahmindir, kesin güvenlik hükmü değildir."),
        }
