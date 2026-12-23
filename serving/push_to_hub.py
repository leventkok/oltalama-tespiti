"""Eğitilen modeli HF Hub'a yükler (Colab'da çalıştırın).

Yüklenen repo, servisin ihtiyaç duyduğu HER ŞEYİ içerir:
  model dosyaları + normalize.py + (tfidf ise) metin.py + meta.json (kalibre eşik dahil).

Kullanım (Colab hücresi):
    !cd /content/oltalama-tespiti && pip -q install huggingface_hub
    from huggingface_hub import login; login()          # HF token (write) iste
    import sys; sys.path.insert(0, "serving")
    import push_to_hub
    push_to_hub.calistir(
        repo_id="leventkok/oltalama-tespiti-model",      # kendi kullanıcı adınla
        model="E_birlesik_tfidf_lr",                      # veya "E_birlesik_berturk_lora"
        ozel=True,                                        # özel repo
    )
"""
import json
import os
import shutil
import sys
from pathlib import Path

KOK = Path("/content/oltalama-tespiti")


def _esik_hesapla(deney_etiket):
    """calibrate.cv_kalibre ile sızıntısız, CV-ortalamalı karar eşiği."""
    sys.path.insert(0, str(KOK / "src"))
    from calibrate import cv_kalibre, oku
    tahmin = KOK / "predictions" / f"{deney_etiket}.jsonl"
    y, p = oku(tahmin)
    sonuc = cv_kalibre(y, p)
    return round(float(sonuc["esik_ort"]), 4) if sonuc else 0.5


def _esik_email_hesapla(hazir_dir, model_type):
    """E-posta kanalı eşiği: gerçek meşru e-posta testinde ~%1 yanlış-pozitif veren nokta
    (99. persentil), [0.60, 0.90] aralığına sıkıştırılır. Eğitim verisi büyüdükçe skorlar
    aşağı kaydığından taban 0.70 yerine 0.60: 0.60-0.70 arası oltalamayı da yakalar,
    %99 persentil mantığı yanlış-pozitifi yine ~%1'de tutar."""
    test = "/content/drive/MyDrive/oltalama-tespiti/data/raw/real/mesru_email_test.jsonl"
    if model_type != "tfidf" or not os.path.exists(test):
        return 0.70
    import joblib, json as _j, sys as _s
    import numpy as _np
    _s.path.insert(0, str(hazir_dir))
    from normalize import normalize
    pipe = joblib.load(hazir_dir / "model.joblib")
    P = []
    for line in open(test, encoding="utf-8"):
        if not line.strip():
            continue
        r = _j.loads(line)
        k, m, _ = normalize(r.get("konu"), r["metin"])
        metin = f"{k}\n{m}" if (k and r.get("kanal") == "email") else m
        P.append(pipe.predict_proba([metin])[0, 1])
    e = float(_np.percentile(_np.array(P), 99))
    return round(min(max(e, 0.60), 0.90), 4)


def calistir(repo_id, model="E_birlesik_tfidf_lr", ozel=True, max_len=256):
    from huggingface_hub import HfApi, create_repo
    hazir = Path("/content/_model_paketi")
    if hazir.exists():
        shutil.rmtree(hazir)
    hazir.mkdir(parents=True)

    import re
    m = re.match(r"(E_[a-z]+)_(.+)", model)    # E_birlesik_tfidf_lr -> ("E_birlesik", "tfidf_lr")
    deney, etiket = m.group(1), m.group(2)
    tfidf = "tfidf" in model

    esik_kalibre = _esik_hesapla(model)
    # Demo güvenliği: küçük yerli test + doymuş olasılıklar bazen uç eşik üretir (ör. 0.998),
    # bu da canlı demoda saçma kararlara yol açar. Makul aralık dışındaysa 0.5'e düş.
    esik = esik_kalibre if 0.2 <= esik_kalibre <= 0.8 else 0.5
    if esik != esik_kalibre:
        print(f"⚠ kalibre eşik {esik_kalibre} uç değerde; demo için eşik={esik} kullanılacak")

    # --- ortak dosyalar: normalize.py (eğitimdeki maskeleme) ---
    shutil.copy(KOK / "scripts" / "normalize.py", hazir / "normalize.py")

    if tfidf:
        # tfidf: joblib + metin.py (unpickle için ŞART)
        shutil.copy(KOK / "models" / f"{model}.joblib", hazir / "model.joblib")
        shutil.copy(KOK / "src" / "metin.py", hazir / "metin.py")
        model_type = "tfidf"
        import sklearn
        print("scikit-learn sürümü (requirements.txt'e bunu yaz):", sklearn.__version__)
    else:
        # transformer: LoRA ise birleştir, değilse doğrudan kopyala
        model_type = "transformer"
        kaynak = KOK / "models" / model
        if "lora" in model:
            import torch
            from peft import PeftModel
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            taban_adi = "dbmdz/bert-base-turkish-cased"
            taban = AutoModelForSequenceClassification.from_pretrained(
                taban_adi, num_labels=2, id2label={0: "mesru", 1: "oltalama"},
                label2id={"mesru": 0, "oltalama": 1})
            birlesik = PeftModel.from_pretrained(taban, str(kaynak)).merge_and_unload()
            birlesik.save_pretrained(hazir)
            AutoTokenizer.from_pretrained(str(kaynak)).save_pretrained(hazir)
        else:
            for dosya in kaynak.iterdir():
                if dosya.is_file():
                    shutil.copy(dosya, hazir / dosya.name)

    meta = {
        "model_type": model_type,
        "deney": deney,
        "etiket": etiket,
        "model_id": etiket,
        "ad": f"{etiket} ({deney})",
        "esik": esik,
        "esik_kalibre": esik_kalibre,
        "esik_email": _esik_email_hesapla(hazir, model_type),
        "max_len": max_len,
        "xai_oltalama": {},   # ops.: ileride SHAP∩LIME kelime→skor eklenebilir
    }
    (hazir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("meta.json:", json.dumps(meta, ensure_ascii=False))

    # --- YÜKLEMEDEN ÖNCE yerelde doğrula (merge/paketleme bozuksa burada yakala) ---
    sys.path.insert(0, str(KOK / "serving"))
    from adapter import Adapter
    _a = Adapter(str(hazir))
    _r = _a.tahmin_et("sms", None, "ACİL! Hesabınız kapanmak üzere, hemen https://sahte.tr/giris doğrulayın")
    print(f"yerel doğrulama (SMS oltalama) → tahmin={_r['tahmin']} olasilik={_r['olasilik']} (1 beklenir)")
    _r2 = _a.tahmin_et("email", "İletişim tercihleri",
                       "Değerli vatandaşlarımız, belediyemizin duyuru ve etkinliklerini sizlere iletebilmek "
                       "için iletişim tercihlerinizi öğrenmek istiyoruz. Katılımınız için teşekkür ederiz.")
    print(f"yerel doğrulama (meşru e-posta) → tahmin={_r2['tahmin']} olasilik={_r2['olasilik']} "
          f"(0 beklenir; e-posta eşiği={meta['esik_email']})")
    assert _r["olasilik"] is not None, "paket bozuk: olasılık üretilemedi"

    create_repo(repo_id, repo_type="model", private=ozel, exist_ok=True)
    # delete_patterns=["*"]: repoyu önce temizle (model değişince eski dosyalar kalmasın)
    HfApi().upload_folder(folder_path=str(hazir), repo_id=repo_id, repo_type="model",
                          delete_patterns=["*"])
    print(f"\n✅ Yüklendi → https://huggingface.co/{repo_id}")
    print(f"   Space'te MODEL_REPO_ID = {repo_id}")
    print(f"   Karar eşiği (kalibre) = {esik}")
