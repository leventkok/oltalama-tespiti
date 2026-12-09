"""Ortak değerlendirme: tüm modeller aynı metrikleri aynı biçimde yazar."""
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)


def hesapla(y_true, olasilik, esik=0.5) -> dict:
    y_true = np.asarray(y_true)
    olasilik = np.asarray(olasilik, dtype=float)
    y_pred = (olasilik >= esik).astype(int)
    iki_sinif = len(set(y_true.tolist())) == 2
    return {
        "n": int(len(y_true)),
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, olasilik) if iki_sinif else None,
        "pr_auc": average_precision_score(y_true, olasilik) if iki_sinif else None,
        "karisiklik": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
    }


def sonuc_yaz(deney, model, val, test, ekstra=None, klasor="results"):
    Path(klasor).mkdir(parents=True, exist_ok=True)
    yol = Path(klasor) / f"{deney}_{model}.json"
    with open(yol, "w", encoding="utf-8") as f:
        json.dump({"deney": deney, "model": model, "val": val, "test": test, **(ekstra or {})},
                  f, ensure_ascii=False, indent=2)
    print(f"{deney} {model} | test F1 {test['f1']:.3f} | PR-AUC {test['pr_auc'] or 0:.3f} → {yol}")


def tahmin_kayitlari(deney, model, kayitlar, olasilik, etkili=None, esik=0.5):
    """Kontrattaki predictions formatı."""
    etkili = etkili or [[] for _ in kayitlar]
    return [{"id": k["id"], "deney": deney, "model": model, "etiket": int(k["etiket"]),
             "tahmin": int(p >= esik), "olasilik": round(float(p), 4), "en_etkili_tokenlar": e}
            for k, p, e in zip(kayitlar, olasilik, etkili)]
