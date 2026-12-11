"""Bulwark gerçek Türkçe set (HF: SavienWalker/bulwark-bench-tr, CC BY 4.0) → toplanan formatı.

Yalnızca GERÇEK alt kümeleri (real_sms, real_email, real_other) alır; sentetik alt kümeleri atlar.
İkili oltalama-meşru kapsamı (kontrat v2.0):
  label legitimate → etiket 0 (meşru)
  label fraud      → etiket 1 (oltalama); ANCAK bahis/kumar içerenler kapsam dışı, atlanır
  label spam       → reklam; oltalama değil, atlanır
Çıktı data/raw/real/toplanan/ altına yazılır ve toplanan_birlestir.py ile diğer gerçek veriyle birleşir.

Colab'da indirme:
  from huggingface_hub import snapshot_download
  yol = snapshot_download("SavienWalker/bulwark-bench-tr", repo_type="dataset")
  !python scripts/bulwark_cek.py --repo {yol}

Kullanım: python scripts/bulwark_cek.py --repo <indirilen klasör> [--out data/raw/real/toplanan/toplanan_bulwark.jsonl]
"""
import argparse
import json
import re
from pathlib import Path

BAHIS = re.compile(r"bahis|kumar|casino|iddaa|\bbet\b|betting|slot|rulet|poker|freebet|deneme bonus", re.I)
KANAL = {"sms": "sms", "email": "email", "e-mail": "email", "eposta": "email"}


def kayitlari_oku(repo):
    """Repo altındaki tüm json/jsonl dosyalarından kayıtları toplar."""
    for yol in sorted(Path(repo).rglob("*")):
        if yol.suffix not in (".json", ".jsonl") or not yol.is_file():
            continue
        ham = yol.read_text(encoding="utf-8").strip()
        if not ham:
            continue
        try:
            veri = json.loads(ham)
            kayitlar = veri if isinstance(veri, list) else veri.get("data", veri.get("rows", [veri]))
        except json.JSONDecodeError:
            kayitlar = [json.loads(s) for s in ham.splitlines() if s.strip()]
        for k in kayitlar:
            if isinstance(k, dict) and ("text" in k or "metin" in k):
                k.setdefault("_dosya", yol.name)
                yield k


def gercek_mi(k):
    if k.get("is_synthetic") in (True, "true", "True", 1):
        return False
    alt = str(k.get("subset") or k.get("split") or k.get("eval_split") or k.get("_dosya") or "").lower()
    if "synthetic" in alt or "synth" in alt:
        return False
    return str(k.get("is_synthetic")).lower() in ("false", "none", "") or alt.startswith("real") or "real" in alt


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", required=True, help="snapshot_download ile inen Bulwark klasörü")
    p.add_argument("--out", default="data/raw/real/toplanan/toplanan_bulwark.jsonl")
    a = p.parse_args()

    cikti, sayac = [], {"mesru": 0, "oltalama": 0, "bahis_atlandi": 0, "spam_atlandi": 0, "sentetik_atlandi": 0}
    for k in kayitlari_oku(a.repo):
        if not gercek_mi(k):
            sayac["sentetik_atlandi"] += 1
            continue
        metin = str(k.get("text") or k.get("metin") or "").strip()
        if not metin:
            continue
        etiket_ham = str(k.get("label") or "").lower()
        kategori = str(k.get("category") or "") + " " + str(k.get("hard_tags") or "")
        kanal = KANAL.get(str(k.get("channel") or "").lower(), "sms")
        if etiket_ham in ("legitimate", "legit", "meşru", "mesru", "ham"):
            etiket, emin = 0, "emin"
        elif etiket_ham in ("fraud", "phishing", "oltalama", "scam"):
            if BAHIS.search(kategori) or BAHIS.search(metin):
                sayac["bahis_atlandi"] += 1
                continue  # bahis/kumar oltalama kapsamı dışı
            etiket, emin = 1, "emin"
        else:  # spam / reklam
            sayac["spam_atlandi"] += 1
            continue
        sayac["mesru" if etiket == 0 else "oltalama"] += 1
        cikti.append({
            "toplayan": "bulwark", "kaynak_tipi": "diger",
            "alinma_tarihi": str(k.get("date") or "")[:7] or None, "kanal": kanal,
            "konu": None, "metin": metin, "etiket": etiket, "kurum": "diger",
            "taktik": "bilgilendirme" if etiket == 0 else "aciliyet", "mesaj_turu": None,
            "dil_kalitesi": "hafif_hatali", "ton": "resmi", "emin_mi": emin,
            "not": f"kaynak=Bulwark (SavienWalker/bulwark-bench-tr, CC BY 4.0); label={etiket_ham}; "
                   "taktik/dil/ton otomatik varsayılan (dış set)"})

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for k in cikti:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
    print(f"Bulwark: {len(cikti)} gerçek kayıt → {a.out}")
    print(" ", sayac)
    print("Not: bahis/kumar ve reklam-spam ikili oltalama kapsamı dışı tutuldu (kontrat v2.0).")


if __name__ == "__main__":
    main()
