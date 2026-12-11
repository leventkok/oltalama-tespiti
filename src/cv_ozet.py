"""Çapraz doğrulama (D1cv, D6) sonuçlarını özetler → results/cv_ozet.csv

Her deney × model için: katların ortalama ± std F1 / recall / precision ve tüm katların
tahminleri birleştirilerek hesaplanan toplu (pooled) metrikler. Küçük katlarda toplu değer daha güvenilirdir.

Kullanım: python src/cv_ozet.py
"""
import glob
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from metrics import hesapla


def main():
    gruplar = defaultdict(list)
    for yol in glob.glob("results/*_k[0-9]*_*.json"):
        m = re.match(r"(D1cv|D6)_k(\d+)_(.+)\.json", Path(yol).name)
        if m:
            gruplar[(m.group(1), m.group(3))].append(json.load(open(yol, encoding="utf-8"))["test"])
    if not gruplar:
        raise SystemExit("results/ altında D1cv_k*/D6_k* sonucu yok")
    satirlar = ["deney,model,kat,f1_ort,f1_std,recall_ort,precision_ort,toplu_f1,toplu_recall,toplu_precision,toplu_pr_auc"]
    for (deney, model), testler in sorted(gruplar.items()):
        f1 = [t["f1"] for t in testler]
        tahmin = [json.loads(s) for yol in sorted(glob.glob(f"predictions/{deney}_k*_{model}.jsonl"))
                  for s in open(yol, encoding="utf-8") if s.strip()]
        toplu = hesapla([t["etiket"] for t in tahmin], [t["olasilik"] for t in tahmin]) if tahmin else None
        satirlar.append(",".join(str(x) for x in [
            deney, model, len(testler), round(np.mean(f1), 4), round(np.std(f1), 4),
            round(np.mean([t["recall"] for t in testler]), 4),
            round(np.mean([t["precision"] for t in testler]), 4),
            *(round(toplu[m], 4) if toplu and toplu[m] is not None else "" for m in
              ("f1", "recall", "precision", "pr_auc"))]))
    Path("results/cv_ozet.csv").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print("\n".join(satirlar))
    print("→ results/cv_ozet.csv")


if __name__ == "__main__":
    main()
