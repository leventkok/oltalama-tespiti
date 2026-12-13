"""Transformer ince ayarı: tam fine-tuning veya LoRA (--lora).

Varsayılan model BERTurk (dbmdz/bert-base-turkish-cased). XLM-R için --model-name xlm-roberta-base.
Erken durdurma doğrulama F1'ine göre. Altın testte ölçülür.
Çıktılar: results/<deney>_<etiket>.json, predictions/..., models/<deney>_<etiket>/

Kullanım (Colab T4):
  python src/train_transformer.py --deney D3 --train data/splits/D3_train.jsonl --val data/splits/D3_val.jsonl \
      --etiket berturk_full
  python src/train_transformer.py --deney D3 ... --etiket berturk_lora --lora --lr 2e-4
  python src/train_transformer.py --deney D3 ... --etiket xlmr_full --model-name xlm-roberta-base
"""
import argparse
import inspect
import math
import time

import numpy as np
import torch
from datasets import Dataset
from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                          DataCollatorWithPadding, EarlyStoppingCallback, Trainer,
                          TrainingArguments, set_seed)

from data import altin_test_yukle, oku_jsonl, xy, yaz_jsonl
from metrics import hesapla, sonuc_yaz, tahmin_kayitlari


def egitim_argumanlari(**kw):
    """transformers sürümleri arasında parametre adları değişiyor (ör. v5'te warmup_ratio kalktı,
    eski sürümlerde eval_strategy yerine evaluation_strategy vardı). Kurulu sürümün tanımadığı
    parametreler atlanır ve ekrana yazılır."""
    gecerli = set(inspect.signature(TrainingArguments.__init__).parameters)
    if "eval_strategy" not in gecerli and "evaluation_strategy" in gecerli:
        kw["evaluation_strategy"] = kw.pop("eval_strategy")
    atlanan = [k for k in kw if k not in gecerli]
    if atlanan:
        print("uyarı: bu transformers sürümü tanımadığı için atlandı:", atlanan)
    return TrainingArguments(**{k: v for k, v in kw.items() if k in gecerli})


def veri_kumesi(kayitlar, tok, max_len):
    X, y = xy(kayitlar)
    ds = Dataset.from_dict({"text": X, "label": y})
    return ds.map(lambda b: tok(b["text"], truncation=True, max_length=max_len), batched=True,
                  remove_columns=["text"])


def olasiliklar(trainer, ds):
    logits = trainer.predict(ds).predictions
    return torch.softmax(torch.tensor(logits), dim=-1)[:, 1].numpy()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deney", required=True)
    p.add_argument("--train", required=True)
    p.add_argument("--val", required=True)
    p.add_argument("--test", default="data/processed/golden_test.jsonl")
    p.add_argument("--test2", default=None, help="ikinci test (ör. çeviri e-posta)")
    p.add_argument("--test2-ad", default="ceviri")
    p.add_argument("--model-name", default="dbmdz/bert-base-turkish-cased")
    p.add_argument("--etiket", required=True, help="sonuç dosyalarındaki model adı, ör. berturk_full")
    p.add_argument("--lora", action="store_true")
    p.add_argument("--lora-r", type=int, default=16)
    p.add_argument("--lora-alpha", type=int, default=32)
    p.add_argument("--lr", type=float, default=None, help="varsayılan: tam 2e-5, LoRA 2e-4")
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--max-len", type=int, default=256)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    set_seed(a.seed)
    lr = a.lr or (2e-4 if a.lora else 2e-5)

    tok = AutoTokenizer.from_pretrained(a.model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        a.model_name, num_labels=2, id2label={0: "mesru", 1: "oltalama"},
        label2id={"mesru": 0, "oltalama": 1})
    if a.lora:
        from peft import LoraConfig, TaskType, get_peft_model
        model = get_peft_model(model, LoraConfig(
            task_type=TaskType.SEQ_CLS, r=a.lora_r, lora_alpha=a.lora_alpha, lora_dropout=0.1,
            target_modules=["query", "value"]))
    egitilebilir = sum(p.numel() for p in model.parameters() if p.requires_grad)
    toplam = sum(p.numel() for p in model.parameters())
    print(f"eğitilebilir parametre: {egitilebilir:,} / {toplam:,} ({egitilebilir / toplam:.2%})")

    tr, va, te = oku_jsonl(a.train), oku_jsonl(a.val), altin_test_yukle(a.test)
    ds_tr, ds_va, ds_te = (veri_kumesi(x, tok, a.max_len) for x in (tr, va, te))
    te2 = altin_test_yukle(a.test2) if a.test2 else None
    ds_te2 = veri_kumesi(te2, tok, a.max_len) if te2 is not None else None

    def f1_hesapla(ep):
        pred = np.argmax(ep.predictions, axis=-1)
        from sklearn.metrics import f1_score
        return {"f1": f1_score(ep.label_ids, pred, zero_division=0)}

    cikti = f"models/{a.deney}_{a.etiket}"
    toplam_adim = math.ceil(len(ds_tr) / a.batch) * a.epochs
    args = egitim_argumanlari(
        output_dir=cikti, learning_rate=lr, per_device_train_batch_size=a.batch,
        per_device_eval_batch_size=a.batch * 2, num_train_epochs=a.epochs, weight_decay=0.01,
        warmup_steps=int(0.1 * toplam_adim), eval_strategy="epoch", save_strategy="epoch",
        save_total_limit=1, load_best_model_at_end=True, metric_for_best_model="f1",
        greater_is_better=True, fp16=torch.cuda.is_available(), logging_steps=50,
        report_to="none", seed=a.seed)
    trainer = Trainer(model=model, args=args, train_dataset=ds_tr, eval_dataset=ds_va,
                      data_collator=DataCollatorWithPadding(tok), compute_metrics=f1_hesapla,
                      callbacks=[EarlyStoppingCallback(early_stopping_patience=2)])
    t0 = time.time()
    trainer.train()
    sure = round(time.time() - t0)

    p_va, p_te = olasiliklar(trainer, ds_va), olasiliklar(trainer, ds_te)
    _, y_va = xy(va)
    _, y_te = xy(te)
    sonuc_yaz(a.deney, a.etiket, hesapla(y_va, p_va), hesapla(y_te, p_te),
              {"model_name": a.model_name, "lora": a.lora, "lr": lr, "egitilebilir_param": egitilebilir,
               "toplam_param": toplam, "egitim_suresi_sn": sure, "seed": a.seed})
    yaz_jsonl(tahmin_kayitlari(a.deney, a.etiket, te, p_te), f"predictions/{a.deney}_{a.etiket}.jsonl")
    if te2 is not None:
        p_te2b = olasiliklar(trainer, ds_te2)
        _, y_te2 = xy(te2)
        ad2 = f"{a.etiket}__{a.test2_ad}"
        sonuc_yaz(a.deney, ad2, hesapla(y_va, p_va), hesapla(y_te2, p_te2b), {"model_name": a.model_name})
        yaz_jsonl(tahmin_kayitlari(a.deney, ad2, te2, p_te2b), f"predictions/{a.deney}_{ad2}.jsonl")
    trainer.save_model(cikti)
    tok.save_pretrained(cikti)


if __name__ == "__main__":
    main()
