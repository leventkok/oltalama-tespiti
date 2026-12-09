"""Kopya ve çok benzer kayıt elemesi (kontrat: eşik kosinüs > 0.90).

1. Birebir kopyalar (küçük harf + noktalama/boşluk temizliği sonrası) atılır.
2. Kendi içinde benzerliği eşiği aşan çiftlerden ikincisi atılır.
3. --karsi verilirse (ör. altın test), ona eşiği aşan kayıtlar tamamen atılır.

Yöntem: varsayılan "embedding" (sentence-transformers, çok dilli model).
İnternet/model yoksa "tfidf" (karakter 3-5 gram) kullanılabilir.

Kullanım:
  python scripts/dedupe.py --input data/interim/synth_clean.jsonl \
      --karsi data/processed/golden_test.jsonl --out data/processed/synth_all.jsonl
"""
import argparse
import re
import unicodedata

import numpy as np

from schema import oku_jsonl, yaz_jsonl

EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def anahtar(metin):
    m = unicodedata.normalize("NFC", metin).lower()
    return re.sub(r"[\W_]+", " ", m).strip()


def vektorle(metinler, yontem, vektorleyici=None):
    if yontem == "embedding":
        from sentence_transformers import SentenceTransformer
        model = vektorleyici or SentenceTransformer(EMBED_MODEL)
        return model.encode(metinler, normalize_embeddings=True, batch_size=64,
                            show_progress_bar=True), model
    from sklearn.feature_extraction.text import TfidfVectorizer
    vek = vektorleyici or TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1).fit(metinler)
    X = vek.transform(metinler)
    return X, vek


def benzerlik(A, B):
    S = A @ B.T
    return S.toarray() if hasattr(S, "toarray") else np.asarray(S)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--karsi", default=None, help="eşleşen kayıtları tamamen atılacak referans dosya")
    p.add_argument("--esik", type=float, default=0.90)
    p.add_argument("--yontem", choices=["embedding", "tfidf"], default="embedding")
    a = p.parse_args()

    kayitlar = oku_jsonl(a.input)
    n0 = len(kayitlar)

    # 1) birebir kopyalar
    gorulen, tekil = set(), []
    for k in kayitlar:
        h = anahtar(k["metin"])
        if h not in gorulen:
            gorulen.add(h); tekil.append(k)
    n1 = len(tekil)

    metinler = [k["metin"] for k in tekil]
    X, vek = vektorle(metinler, a.yontem)

    # 2) kendi içinde yakın kopyalar (açgözlü: ilk gelen kalır)
    sil = np.zeros(len(tekil), dtype=bool)
    parca = 1000
    for bas in range(0, len(tekil), parca):
        S = benzerlik(X[bas:bas + parca], X)
        for i in range(S.shape[0]):
            gi = bas + i
            if sil[gi]:
                continue
            adaylar = np.where(S[i] > a.esik)[0]
            for j in adaylar:
                if j > gi:
                    sil[j] = True
    kalan = [k for k, s in zip(tekil, sil) if not s]
    n2 = len(kalan)

    # 3) referansa (altın test) yakın olanlar
    n3 = n2
    if a.karsi:
        ref = [k["metin"] for k in oku_jsonl(a.karsi)]
        Xk, _ = vektorle([k["metin"] for k in kalan], a.yontem, vek if a.yontem == "tfidf" else None)
        Xr, _ = vektorle(ref, a.yontem, vek if a.yontem == "tfidf" else None)
        maks = np.zeros(len(kalan))
        for bas in range(0, len(kalan), parca):
            maks[bas:bas + parca] = benzerlik(Xk[bas:bas + parca], Xr).max(axis=1)
        kalan = [k for k, m in zip(kalan, maks) if m <= a.esik]
        n3 = len(kalan)

    yaz_jsonl(kalan, a.out)
    print(f"girdi {n0} | birebir kopya -{n0 - n1} | yakın kopya -{n1 - n2} | "
          f"referansa yakın -{n2 - n3} | kalan {n3} → {a.out}")


if __name__ == "__main__":
    main()
