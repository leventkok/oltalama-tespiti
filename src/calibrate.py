#!/usr/bin/env python3
"""Eşik kalibrasyonu ve dürüst değerlendirme (kontrat v2.0).

Sorun: modeller sentetik veriyle eğitildiği için 0.5 karar eşiği gerçek dağılıma oturmuyor
(precision ~taban çizgisi). Çözüm: eşiği GERÇEK veride seç — ama sızıntısız. Bu script
predictions/<deney>_<model>.jsonl dosyalarındaki kayıtlı olasılıklardan (yeniden eğitim YOK):

  - PR-AUC, ROC-AUC            : eşikten bağımsız (BİRİNCİL metrik).
  - F1@0.5                     : ham, kalibrasyonsuz (karşılaştırma için).
  - F1 (CV-kalibre)            : tabakalı k-kat CV; her katın eşiği DİĞER katlardan seçilir,
                                 kendi katını görmeden uygulanır → sızıntısız, dürüst tahmin.
  - F1 (oracle eşik)           : tüm veride en iyi eşik; İYİMSER ÜST SINIR olarak etiketlenir.

Kullanım: python src/calibrate.py            # results/ + predictions/ okur, tablo basar
"""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold


def oku(yol):
    y, p = [], []
    for satir in open(yol, encoding="utf-8"):
        s = satir.strip()
        if not s:
            continue
        k = json.loads(s)
        y.append(int(k["etiket"])); p.append(float(k["olasilik"]))
    return np.array(y), np.array(p)


def en_iyi_esik(y, p):
    """F1'i en yükseğe çıkaran eşik (adaylar: olasılıkların orta noktaları)."""
    adaylar = np.unique(np.concatenate([[0.0], p, [1.0]]))
    adaylar = (adaylar[:-1] + adaylar[1:]) / 2 if len(adaylar) > 1 else np.array([0.5])
    en = (0.5, -1.0)
    for t in adaylar:
        f = f1_score(y, (p >= t).astype(int), zero_division=0)
        if f > en[1]:
            en = (float(t), f)
    return en[0]


def cv_kalibre(y, p, k=5, tohum=42):
    """Tabakalı k-kat: eşik diğer katlarda seçilir, bu kata uygulanır. Sızıntısız tahminler."""
    k = min(k, int(y.sum()), int((1 - y).sum()))  # her katta iki sınıf bulunsun
    if k < 2:
        return None
    skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=tohum)
    tahmin = np.zeros_like(y)
    esikler = []
    for egit_idx, test_idx in skf.split(p.reshape(-1, 1), y):
        t = en_iyi_esik(y[egit_idx], p[egit_idx])
        esikler.append(t)
        tahmin[test_idx] = (p[test_idx] >= t).astype(int)
    return {
        "f1": f1_score(y, tahmin, zero_division=0),
        "precision": precision_score(y, tahmin, zero_division=0),
        "recall": recall_score(y, tahmin, zero_division=0),
        "esik_ort": float(np.mean(esikler)),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pred-dir", default="predictions")
    p.add_argument("--katlar", type=int, default=5)
    a = p.parse_args()

    satirlar = []
    for yol in sorted(Path(a.pred_dir).glob("*.jsonl")):
        ad = yol.stem
        if not ad.startswith("E_"):  # yalnızca açık-veri deneyleri
            continue
        y, pr = oku(yol)
        if len(set(y.tolist())) < 2:
            continue
        deney, model = ad.split("_", 2)[0] + "_" + ad.split("_")[1], ad.split("_", 2)[2]
        pr_auc = average_precision_score(y, pr)
        roc = roc_auc_score(y, pr)
        f1_05 = f1_score(y, (pr >= 0.5).astype(int), zero_division=0)
        cv = cv_kalibre(y, pr, a.katlar)
        t_or = en_iyi_esik(y, pr)
        f1_or = f1_score(y, (pr >= t_or).astype(int), zero_division=0)
        satirlar.append((deney, model, pr_auc, roc, f1_05,
                         cv["f1"] if cv else float("nan"),
                         cv["precision"] if cv else float("nan"),
                         cv["recall"] if cv else float("nan"),
                         f1_or))

    satirlar.sort(key=lambda r: r[2], reverse=True)  # PR-AUC'a göre
    print("| Deney | Model | PR-AUC | ROC-AUC | F1@0.5 | F1(CV-kalibre) | Pr(CV) | Re(CV) | F1(oracle↑) |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for d, m, pa, ro, f05, fcv, pcv, rcv, fo in satirlar:
        print(f"| {d} | {m} | {pa:.3f} | {ro:.3f} | {f05:.3f} | {fcv:.3f} | {pcv:.3f} | {rcv:.3f} | {fo:.3f} |")
    print("\nBİRİNCİL metrik: PR-AUC (eşikten bağımsız). F1(CV-kalibre) = sızıntısız, gerçekçi "
          "dağıtım tahmini. F1(oracle) = iyimser üst sınır (tüm veride en iyi eşik).")


if __name__ == "__main__":
    main()
