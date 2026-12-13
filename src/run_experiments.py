"""Deney koşturucu: configs/experiments.yaml'daki matrisi sırayla çalıştırır.

Sonuç dosyası olan kombinasyonlar atlanır; Colab koparsa aynı komutla devam edilir.

Kullanım:
  python src/run_experiments.py                     # tüm matris
  python src/run_experiments.py --modeller tfidf    # yalnızca klasik modeller
  python src/run_experiments.py --deneyler D3 --modeller berturk_full,berturk_lora
  python src/run_experiments.py --ozet              # results/ozet.csv üret
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml


def sonuc_var(deney, model, tip):
    if tip == "tfidf":
        return all(Path(f"results/{deney}_tfidf_{m}.json").exists() for m in ("lr", "svm", "nb"))
    return Path(f"results/{deney}_{model}.json").exists()


def komut(deney, d, model, m, altin, test2=None, test2_ad="ceviri"):
    ortak = ["--deney", deney, "--train", d["train"], "--val", d["val"], "--test", altin]
    if test2:
        ortak += ["--test2", test2, "--test2-ad", test2_ad]
    if m["tip"] == "tfidf":
        return [sys.executable, "src/train_tfidf.py", *ortak]
    k = [sys.executable, "src/train_transformer.py", *ortak, "--etiket", model,
         "--model-name", m["model_name"]]
    if m.get("lora"):
        k.append("--lora")
    return k


def ozet():
    satirlar = []
    for yol in sorted(Path("results").glob("*.json")):
        r = json.loads(yol.read_text(encoding="utf-8"))
        if not r["deney"].startswith("E_"):
            continue  # yalnızca açık-veri deneyleri; eski/duman/kaynaklar-arası sonuçları atla
        t = r["test"]
        satirlar.append(f"{r['deney']},{r['model']},{t['accuracy']:.4f},{t['precision']:.4f},"
                        f"{t['recall']:.4f},{t['f1']:.4f},{t['roc_auc'] or 0:.4f},{t['pr_auc'] or 0:.4f}")
    Path("results/ozet.csv").write_text(
        "deney,model,accuracy,precision,recall,f1,roc_auc,pr_auc\n" + "\n".join(satirlar) + "\n",
        encoding="utf-8")
    print("\n".join(satirlar))
    print("→ results/ozet.csv")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/experiments.yaml")
    p.add_argument("--deneyler", default=None)
    p.add_argument("--modeller", default=None)
    p.add_argument("--ozet", action="store_true")
    p.add_argument("--test2", default=None, help="ikinci test dosyası (ör. çeviri e-posta)")
    p.add_argument("--test2-ad", default="ceviri")
    p.add_argument("--yeniden", action="store_true",
                   help="mevcut sonuçları yok say, hepsini yeniden eğit (veri değişince)")
    a = p.parse_args()
    if a.ozet:
        return ozet()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    filtre_d = set(a.deneyler.split(",")) if a.deneyler else None
    filtre_m = set(a.modeller.split(",")) if a.modeller else None
    for blok in cfg["matris"]:
        for deney in blok["deneyler"]:
            for model in blok["modeller"]:
                if (filtre_d and deney not in filtre_d) or (filtre_m and model not in filtre_m):
                    continue
                m = cfg["modeller"][model]
                if not a.yeniden and sonuc_var(deney, model, m["tip"]):
                    print(f"atlandı: {deney} {model}")
                    continue
                k = komut(deney, cfg["deneyler"][deney], model, m, cfg["altin_test"], a.test2, a.test2_ad)
                print(">>", " ".join(k))
                subprocess.run(k, check=True)
    ozet()


if __name__ == "__main__":
    main()
