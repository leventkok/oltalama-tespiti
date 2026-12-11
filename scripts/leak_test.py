"""Kaynak sızıntı testi (kontrat: Teslim öncesi doğrulama).

TF-IDF + Logistic Regression ile yalnızca "gerçek mi sentetik mi" tahmin edilir.
5 katlı çapraz doğrulama doğruluğu %90'ı geçiyorsa sentetik metinde ayırt edici izler var demektir;
en ayırt edici kelimeler incelenip temizlenir.

Kullanım:
  python scripts/leak_test.py --gercek data/processed/real_pool.jsonl --sentetik data/processed/synth_all.jsonl
"""
import argparse

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

from schema import oku_jsonl


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--gercek", required=True)
    p.add_argument("--sentetik", required=True, nargs="+")
    p.add_argument("--etiket", type=int, choices=[0, 1], default=None,
                   help="yalnızca bu sınıfta test et (ör. 0 = meşrular)")
    a = p.parse_args()

    g = oku_jsonl(a.gercek)
    s = [k for yol in a.sentetik for k in oku_jsonl(yol)]
    if a.etiket is not None:
        g = [k for k in g if k["etiket"] == a.etiket]
        s = [k for k in s if k["etiket"] == a.etiket]
    rng = np.random.default_rng(42)
    if len(s) > 3 * len(g):  # dengesizliği sınırla
        s = list(rng.choice(s, 3 * len(g), replace=False))
    X = [k["metin"] for k in g] + [k["metin"] for k in s]
    y = [0] * len(g) + [1] * len(s)

    pipe = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                                         preprocessor=lambda m: m.replace("İ", "i").replace("I", "ı").lower()),
                         LogisticRegression(max_iter=2000, class_weight="balanced"))
    skor = cross_val_score(pipe, X, y, cv=5, scoring="balanced_accuracy")
    pipe.fit(X, y)
    vek, lr = pipe.named_steps["tfidfvectorizer"], pipe.named_steps["logisticregression"]
    adlar = np.array(vek.get_feature_names_out())
    sira = np.argsort(lr.coef_[0])

    print(f"gerçek {len(g)} | sentetik {len(s)} | dengeli doğruluk {skor.mean():.3f} ± {skor.std():.3f}")
    print("\nSENTETİĞİ ele veren 20 ifade:", ", ".join(adlar[sira[-20:]][::-1]))
    print("GERÇEĞİ ele veren 20 ifade:  ", ", ".join(adlar[sira[:20]]))
    if skor.mean() > 0.90:
        print("\n⚠ %90 üstü: sentetik veride belirgin izler var. Yukarıdaki ifadeleri inceleyin.")


if __name__ == "__main__":
    main()
