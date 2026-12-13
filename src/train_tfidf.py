"""Klasik modeller: TF-IDF (kelime 1-2 gram + karakter 3-5 gram) + LR / Linear SVM / Complement NB.

C değeri doğrulama F1'ine göre seçilir. Altın testte ölçülür.
Çıktılar: results/<deney>_tfidf_<model>.json, predictions/..., models/....joblib

Kullanım:
  python src/train_tfidf.py --deney D3 --train data/splits/D3_train.jsonl --val data/splits/D3_val.jsonl
"""
import argparse
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from data import altin_test_yukle, oku_jsonl, xy, yaz_jsonl
from metin import turkce_kucuk
from metrics import hesapla, sonuc_yaz, tahmin_kayitlari

# [LINK] gibi yer tutucular tek token kalsın diye özel desen
TOKEN_DESENI = r"(?u)\[[a-zA-ZçğıöşüÇĞİÖŞÜ]+\]|\b\w\w+\b"



def ozellikler():
    return FeatureUnion([
        ("kelime", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                                   preprocessor=turkce_kucuk, token_pattern=TOKEN_DESENI)),
        ("karakter", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2,
                                     sublinear_tf=True, preprocessor=turkce_kucuk)),
    ])


def siniflandirici(ad, C):
    if ad == "lr":
        return LogisticRegression(C=C, max_iter=3000, class_weight="balanced")
    if ad == "svm":
        return CalibratedClassifierCV(LinearSVC(C=C, class_weight="balanced"), cv=3)
    if ad == "nb":
        return ComplementNB(alpha=C)
    raise ValueError(ad)


IZGARA = {"lr": [0.3, 1, 3, 10], "svm": [0.1, 0.3, 1, 3], "nb": [0.1, 0.3, 1.0]}


def lr_etkili_tokenlar(pipe, metinler, k=10):
    """LR için örnek başına katkı = özellik değeri × katsayı; en büyük |katkı| ilk k."""
    X = pipe.named_steps["ozellik"].transform(metinler)
    adlar = pipe.named_steps["ozellik"].get_feature_names_out()
    katsayi = pipe.named_steps["model"].coef_[0]
    sonuc = []
    for i in range(X.shape[0]):
        satir = X.getrow(i)
        katki = satir.data * katsayi[satir.indices]
        sira = np.argsort(-np.abs(katki))[:k]
        sonuc.append([[adlar[satir.indices[j]].split("__", 1)[-1], round(float(katki[j]), 4)] for j in sira])
    return sonuc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deney", required=True)
    p.add_argument("--train", required=True)
    p.add_argument("--val", required=True)
    p.add_argument("--test", default="data/processed/golden_test.jsonl")
    p.add_argument("--test2", default=None, help="ikinci test (ör. çeviri e-posta)")
    p.add_argument("--test2-ad", default="ceviri")
    p.add_argument("--modeller", default="lr,svm,nb")
    a = p.parse_args()

    tr, va, te = oku_jsonl(a.train), oku_jsonl(a.val), altin_test_yukle(a.test)
    Xtr, ytr = xy(tr)
    Xva, yva = xy(va)
    Xte, yte = xy(te)
    te2 = altin_test_yukle(a.test2) if a.test2 else None
    if te2 is not None:
        Xte2, yte2 = xy(te2)

    for ad in a.modeller.split(","):
        en_iyi = None
        for C in IZGARA[ad]:
            pipe = Pipeline([("ozellik", ozellikler()), ("model", siniflandirici(ad, C))]).fit(Xtr, ytr)
            f1 = f1_score(yva, pipe.predict(Xva), zero_division=0)
            if en_iyi is None or f1 > en_iyi[0]:
                en_iyi = (f1, C, pipe)
        _, C, pipe = en_iyi
        model_adi = f"tfidf_{ad}"
        p_va = pipe.predict_proba(Xva)[:, 1]
        p_te = pipe.predict_proba(Xte)[:, 1]
        sonuc_yaz(a.deney, model_adi, hesapla(yva, p_va), hesapla(yte, p_te), {"C": C})
        etkili = lr_etkili_tokenlar(pipe, Xte) if ad == "lr" else None
        yaz_jsonl(tahmin_kayitlari(a.deney, model_adi, te, p_te, etkili),
                  f"predictions/{a.deney}_{model_adi}.jsonl")
        if te2 is not None:
            p_te2 = pipe.predict_proba(Xte2)[:, 1]
            etkili2 = lr_etkili_tokenlar(pipe, Xte2) if ad == "lr" else None
            ad2 = f"{model_adi}__{a.test2_ad}"
            sonuc_yaz(a.deney, ad2, hesapla(yva, p_va), hesapla(yte2, p_te2), {"C": C})
            yaz_jsonl(tahmin_kayitlari(a.deney, ad2, te2, p_te2, etkili2),
                      f"predictions/{a.deney}_{ad2}.jsonl")
        Path("models").mkdir(exist_ok=True)
        joblib.dump(pipe, f"models/{a.deney}_{model_adi}.joblib")


if __name__ == "__main__":
    main()
