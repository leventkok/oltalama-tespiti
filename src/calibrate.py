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


def bootstrap_ci(y, p, metrik, n=1000, tohum=42):
    """Altın test küçük (n~57) → tek sayı oynak. %95 bootstrap güven aralığı."""
    rng = np.random.default_rng(tohum)
    skorlar = []
    idx = np.arange(len(y))
    for _ in range(n):
        o = rng.choice(idx, len(idx), replace=True)
        if len(set(y[o].tolist())) < 2:
            continue
        skorlar.append(metrik(y[o], p[o]))
    if not skorlar:
        return (float("nan"), float("nan"))
    return (float(np.percentile(skorlar, 2.5)), float(np.percentile(skorlar, 97.5)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pred-dir", default="predictions")
    p.add_argument("--katlar", type=int, default=5)
    p.add_argument("--bootstrap", type=int, default=1000, help="güven aralığı için yeniden örnekleme")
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
        tur = "ceviri" if model.endswith("__ceviri") else "gercek"
        model = model.replace("__ceviri", "")
        pr_auc = average_precision_score(y, pr)
        roc = roc_auc_score(y, pr)
        f1_05 = f1_score(y, (pr >= 0.5).astype(int), zero_division=0)
        cv = cv_kalibre(y, pr, a.katlar)
        pa_ci = bootstrap_ci(y, pr, average_precision_score, a.bootstrap)
        ro_ci = bootstrap_ci(y, pr, roc_auc_score, a.bootstrap)
        satirlar.append((tur, deney, model, pr_auc, pa_ci, roc, ro_ci, f1_05,
                         cv["f1"] if cv else float("nan"),
                         cv["precision"] if cv else float("nan"),
                         cv["recall"] if cv else float("nan"),
                         int(y.sum()), int(len(y))))

    def tablo(baslik, grup):
        if not grup:
            return
        grup = sorted(grup, key=lambda r: r[5], reverse=True)  # ROC-AUC'a göre
        print(f"\n### {baslik}  (test: {grup[0][-2]} oltalama / {grup[0][-1]} toplam)")
        print("| Deney | Model | PR-AUC [%95] | ROC-AUC [%95] | F1@0.5 | F1(CV) | Pr(CV) | Re(CV) |")
        print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for tur, d, m, pa, pci, ro, rci, f05, fcv, pcv, rcv, npos, ntot in grup:
            print(f"| {d} | {m} | {pa:.3f} [{pci[0]:.2f}–{pci[1]:.2f}] | {ro:.3f} [{rci[0]:.2f}–{rci[1]:.2f}] "
                  f"| {f05:.3f} | {fcv:.3f} | {pcv:.3f} | {rcv:.3f} |")

    tablo("BİRİNCİL — Yerli gerçek test (SMS ağırlıklı)", [r for r in satirlar if r[0] == "gercek"])
    tablo("İKİNCİL — Çeviri e-posta testi (translationese; simetrik)", [r for r in satirlar if r[0] == "ceviri"])
    print("\nBİRİNCİL metrik: PR-AUC/ROC-AUC + %95 bootstrap GA. F1(CV)=sızıntısız kalibre eşik. "
          "Dikkat: recall~1.0 + düşük precision = 'çoğuna oltalama de' trivial tuzağı, gerçek ayrım değil.")


if __name__ == "__main__":
    main()
