"""SHAP / LIME açıklamaları.

TF-IDF modelleri: LIME.  Transformer modelleri: SHAP + LIME ve ikisinin uyumu (ilk 10 token Jaccard).
Çıktılar:
  results/explanations/<deney>_<model>_<yontem>.jsonl  — örnek başına (token, ağırlık) listesi
  results/explanations/<deney>_<model>_<yontem>.html   — Metehan için vurgulu görünüm
  predictions/<deney>_<model>.jsonl                    — en_etkili_tokenlar alanı güncellenir

Kullanım:
  python src/explain.py --deney D3 --model tfidf_lr --n 50
  python src/explain.py --deney D3 --model berturk_full --n 0        # 0 = altın testin tamamı
"""
import argparse
import html
from pathlib import Path

import numpy as np

from data import altin_test_yukle, girdi_metni, oku_jsonl, yaz_jsonl

KLASOR = Path("results/explanations")
CLASS_NAMES = ["mesru", "oltalama"]


def tahminci(deney, model):
    """predict_proba(list[str]) -> np.ndarray(n, 2) döndüren fonksiyon."""
    if model.startswith("tfidf_"):
        import joblib
        pipe = joblib.load(f"models/{deney}_{model}.joblib")
        return pipe.predict_proba, None
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline
    yol = f"models/{deney}_{model}"
    tok = AutoTokenizer.from_pretrained(yol)
    try:
        mdl = AutoModelForSequenceClassification.from_pretrained(yol)
    except Exception:  # LoRA adaptörü
        from peft import AutoPeftModelForSequenceClassification
        mdl = AutoPeftModelForSequenceClassification.from_pretrained(yol).merge_and_unload()
    cihaz = 0 if torch.cuda.is_available() else -1
    pipe = pipeline("text-classification", model=mdl, tokenizer=tok, device=cihaz, top_k=None,
                    truncation=True, max_length=256)

    def proba(metinler):
        cikti = pipe(list(metinler), batch_size=32)
        return np.array([[d["score"] for d in sorted(c, key=lambda d: d["label"] != "mesru")]
                         for c in cikti])
    return proba, pipe


def lime_acikla(proba, metinler, num_features=10, num_samples=500):
    from lime.lime_text import LimeTextExplainer
    ex = LimeTextExplainer(class_names=CLASS_NAMES, split_expression=r"\s+", bow=True, random_state=42)
    sonuc, htmller = [], []
    for m in metinler:
        e = ex.explain_instance(m, proba, num_features=num_features, num_samples=num_samples, labels=(1,))
        sonuc.append([[t, round(float(w), 4)] for t, w in e.as_list(label=1)])
        htmller.append(e.as_html(labels=(1,)))
    return sonuc, htmller


def shap_acikla(pipe, metinler, k=10):
    import shap
    ex = shap.Explainer(pipe)
    sv = ex(list(metinler))
    sonuc = []
    for i in range(len(metinler)):
        tokenlar = sv[i].data
        degerler = sv[i].values[:, 1] if sv[i].values.ndim == 2 else sv[i].values
        sira = np.argsort(-np.abs(degerler))[:k]
        sonuc.append([[str(tokenlar[j]).strip(), round(float(degerler[j]), 4)] for j in sira])
    return sonuc, shap.plots.text(sv[:, :, 1], display=False)


def jaccard_ilk_k(a, b, k=10):
    sa = {t.lower().strip("#▁ ") for t, _ in a[:k]}
    sb = {t.lower().strip("#▁ ") for t, _ in b[:k]}
    return len(sa & sb) / max(1, len(sa | sb))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deney", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--n", type=int, default=50, help="açıklanacak örnek sayısı, 0 = tümü")
    p.add_argument("--test", default="data/processed/golden_test.jsonl")
    a = p.parse_args()

    te = altin_test_yukle(a.test)
    if a.n:
        rnd = np.random.default_rng(42)
        te = [te[i] for i in sorted(rnd.choice(len(te), min(a.n, len(te)), replace=False))]
    metinler = [girdi_metni(k) for k in te]
    proba, pipe = tahminci(a.deney, a.model)
    KLASOR.mkdir(parents=True, exist_ok=True)
    ad = f"{a.deney}_{a.model}"

    lime_sonuc, lime_html = lime_acikla(proba, metinler)
    yaz_jsonl([{"id": k["id"], "tokenlar": s} for k, s in zip(te, lime_sonuc)], KLASOR / f"{ad}_lime.jsonl")
    (KLASOR / f"{ad}_lime.html").write_text(
        "".join(f"<h3>{html.escape(k['id'])} (etiket {k['etiket']})</h3>{h}" for k, h in zip(te, lime_html)),
        encoding="utf-8")
    ana = lime_sonuc

    if pipe is not None:
        shap_sonuc, shap_html = shap_acikla(pipe, metinler)
        yaz_jsonl([{"id": k["id"], "tokenlar": s} for k, s in zip(te, shap_sonuc)], KLASOR / f"{ad}_shap.jsonl")
        (KLASOR / f"{ad}_shap.html").write_text(shap_html, encoding="utf-8")
        uyum = [jaccard_ilk_k(s, l) for s, l in zip(shap_sonuc, lime_sonuc)]
        print(f"SHAP–LIME ilk 10 token uyumu (Jaccard): {np.mean(uyum):.3f} ± {np.std(uyum):.3f}")
        ana = shap_sonuc

    # predictions dosyasındaki en_etkili_tokenlar alanını doldur
    tahmin_yolu = Path(f"predictions/{ad}.jsonl")
    if tahmin_yolu.exists():
        harita = {k["id"]: s for k, s in zip(te, ana)}
        tahminler = oku_jsonl(tahmin_yolu)
        for t in tahminler:
            if t["id"] in harita:
                t["en_etkili_tokenlar"] = harita[t["id"]]
        yaz_jsonl(tahminler, tahmin_yolu)
    print(f"{len(te)} örnek açıklandı → {KLASOR}/{ad}_*")


if __name__ == "__main__":
    main()
