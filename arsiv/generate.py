"""Sentetik üretim: scenarios.csv → data/raw/synth/<model>/<senaryo_id>_<etiket>.jsonl

Her senaryo 2 farklı modele verilir. Varsayılan modeller Claude ve Gemini'dir.
Grok pilotta oltalama isteklerinin tamamını HTTP 403 ile reddetti. Grok yalnızca meşru mesaj yazsaydı
"Grok üslubu = meşru" kısayolu oluşurdu; bu yüzden ana üretimde kullanılmaz (--modeller ile yine seçilebilir).
Her model o senaryo için N oltalama + N meşru varyant üretir.
Var olan dosyalar atlanır: betik yarıda kesilirse aynı komutla devam eder.
Başarısız iş (hata, reddetme, okunamayan çıktı) üçüncü modele devredilir ve loglanır.

Kullanım:
  python scripts/generate.py --limit 10            # pilot: ilk 10 senaryo
  python scripts/generate.py                       # tümü
  python scripts/generate.py --modeller gemini     # yalnızca elde olan anahtarlarla
  python scripts/generate.py --tohum --varyant 5   # gerçek tohumlu varyantlar (kontrat v1.3)

--tohum: data/tohum_scenarios.csv okunur (scripts/tohum_senaryolari.py üretir), her tohum yalnızca
kendi etiketinde ve tek modelle üretilir, çıktı data/raw/synth_tohum/ altına yazılır.
Bu çıktılar D2–D5'e karıştırılmamalıdır.
"""
import argparse
import csv
import datetime as dt
import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from prompts import SISTEM, mesru_prompt, oltalama_prompt, tohum_prompt

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

HAM_KLASOR = Path("data/raw/synth")
LOG = Path("data/reports/generate_log.jsonl")
# İkili seçim olasılıkları: model payları %35 / %35 / %30 olacak şekilde.
IKILI_OLASILIK = {("claude", "gemini"): 0.4, ("claude", "grok"): 0.3, ("gemini", "grok"): 0.3}
_REDDETME = re.compile(r"yardımcı olamam|yerine getiremem|I can(?:'|no)t|I'm unable|I won't", re.I)


# ---------- API istemcileri ----------
def _claude(prompt, sicaklik):
    import anthropic
    c = anthropic.Anthropic()
    # anthropic SDK 2.x'te Messages.create() temperature almıyor (pilotta TypeError); çeşitlilik prompt'tan gelir.
    r = c.messages.create(model=os.environ["CLAUDE_MODEL"], max_tokens=4096, system=SISTEM,
                          messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text")


def _gemini(prompt, sicaklik):
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    r = c.models.generate_content(
        model=os.environ["GEMINI_MODEL"], contents=prompt,
        config=types.GenerateContentConfig(system_instruction=SISTEM, temperature=sicaklik))
    return r.text or ""


def _grok(prompt, sicaklik):
    from openai import OpenAI
    c = OpenAI(api_key=os.environ["XAI_API_KEY"], base_url="https://api.x.ai/v1")
    r = c.chat.completions.create(
        model=os.environ["GROK_MODEL"], temperature=sicaklik,
        messages=[{"role": "system", "content": SISTEM}, {"role": "user", "content": prompt}])
    return r.choices[0].message.content or ""


ISTEMCILER = {"claude": _claude, "gemini": _gemini, "grok": _grok}


# ---------- yardımcılar ----------
def logla(olay):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    olay["zaman"] = dt.datetime.now().isoformat(timespec="seconds")
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(olay, ensure_ascii=False) + "\n")


def cikti_ayristir(ham: str, senaryo_id: str, etiket: int):
    """Model çıktısındaki JSON satırlarını ayıklar. Kod bloğu işaretlerini yok sayar."""
    kayitlar = []
    for satir in ham.replace("```jsonl", "").replace("```json", "").replace("```", "").splitlines():
        satir = satir.strip().rstrip(",")
        if not satir.startswith("{"):
            continue
        try:
            k = json.loads(satir)
        except json.JSONDecodeError:
            continue
        metin = (k.get("metin") or "").strip()
        if not metin:
            continue
        kayitlar.append({"senaryo_id": senaryo_id, "etiket": etiket,
                         "konu": k.get("konu") or None, "metin": metin})
    return kayitlar


def model_ciftleri(senaryolar, modeller, seed=42):
    rnd = random.Random(seed)
    ciftler = [c for c in IKILI_OLASILIK if c[0] in modeller and c[1] in modeller]
    if not ciftler:  # tek model varsa
        return {s["senaryo_id"]: (modeller[0],) for s in senaryolar}
    agirlik = [IKILI_OLASILIK[c] for c in ciftler]
    return {s["senaryo_id"]: rnd.choices(ciftler, agirlik)[0] for s in senaryolar}


def is_calistir(s, etiket, model, yedekler, varyant, sicaklik, deneme=4, klasor=HAM_KLASOR, tohum=False):
    hedef = klasor / model / f"{s['senaryo_id']}_{etiket}.jsonl"
    if hedef.exists():
        return "atlandi"
    if tohum:
        prompt = tohum_prompt(s, varyant)
    else:
        prompt = oltalama_prompt(s, varyant) if etiket == 1 else mesru_prompt(s, varyant)
    for d in range(deneme):
        try:
            ham = ISTEMCILER[model](prompt, sicaklik)
            if _REDDETME.search(ham[:300]):
                logla({"senaryo_id": s["senaryo_id"], "etiket": etiket, "model": model, "olay": "reddetme"})
                break
            kayitlar = cikti_ayristir(ham, s["senaryo_id"], etiket)
            if not kayitlar:
                logla({"senaryo_id": s["senaryo_id"], "etiket": etiket, "model": model,
                       "olay": "okunamayan_cikti", "ornek": ham[:300]})
                continue
            bugun = dt.date.today().isoformat()
            hedef.parent.mkdir(parents=True, exist_ok=True)
            with open(hedef, "w", encoding="utf-8") as f:
                for k in kayitlar:
                    k.update(ureten_model=model, olusturma_tarihi=bugun,
                             mesaj_turu=s["mesaj_turu"] if etiket == 0 else None)
                    f.write(json.dumps(k, ensure_ascii=False) + "\n")
            return f"{len(kayitlar)} kayıt"
        except Exception as e:  # ağ, kota, hız sınırı
            logla({"senaryo_id": s["senaryo_id"], "etiket": etiket, "model": model,
                   "olay": "hata", "deneme": d + 1, "hata": str(e)[:300]})
            if isinstance(e, TypeError):  # kod/SDK hatası: tekrar denemek işe yaramaz
                break
            kota = re.search(r"429|503|RESOURCE_EXHAUSTED|UNAVAILABLE|rate", str(e), re.I)
            time.sleep((30 if kota else 5) * 2 ** d)
    if yedekler:  # devret
        return is_calistir(s, etiket, yedekler[0], yedekler[1:], varyant, sicaklik,
                           klasor=klasor, tohum=tohum)
    return "basarisiz"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--senaryolar", default=None,
                   help="varsayılan: data/scenarios.csv (--tohum ile data/tohum_scenarios.csv)")
    p.add_argument("--tohum", action="store_true", help="gerçek tohumlu varyant üretimi")
    p.add_argument("--limit", type=int, default=None, help="pilot için ilk N senaryo")
    p.add_argument("--varyant", type=int, default=7, help="istek başına varyant sayısı")
    p.add_argument("--sicaklik", type=float, default=0.9)
    p.add_argument("--workers", type=int, default=2, help="Gemini kotasına takılırsanız 1 yapın")
    p.add_argument("--modeller", default="claude,gemini")
    a = p.parse_args()

    modeller = [m.strip() for m in a.modeller.split(",") if m.strip()]
    yol = a.senaryolar or ("data/tohum_scenarios.csv" if a.tohum else "data/scenarios.csv")
    with open(yol, encoding="utf-8") as f:
        senaryolar = list(csv.DictReader(f))[: a.limit]
    klasor = Path("data/raw/synth_tohum") if a.tohum else HAM_KLASOR

    isler = []
    if a.tohum:  # her tohum tek modele, modeller sırayla dönerek (üslup çeşitliliği)
        for i, s in enumerate(senaryolar):
            model = modeller[i % len(modeller)]
            isler.append((s, int(s["etiket"]), model, [m for m in modeller if m != model]))
    else:
        ciftler = model_ciftleri(senaryolar, modeller)
        for s in senaryolar:
            cift = ciftler[s["senaryo_id"]]
            for model in cift:
                yedek = [m for m in modeller if m not in cift]
                for etiket in (1, 0):
                    isler.append((s, etiket, model, yedek))

    print(f"{len(senaryolar)} senaryo, {len(isler)} istek, modeller: {modeller}")
    with ThreadPoolExecutor(a.workers) as ex:
        fut = {ex.submit(is_calistir, s, e, m, y, a.varyant, a.sicaklik, klasor=klasor, tohum=a.tohum):
               (s["senaryo_id"], e, m) for s, e, m, y in isler}
        for i, f in enumerate(as_completed(fut), 1):
            sid, e, m = fut[f]
            print(f"[{i}/{len(isler)}] {sid} etiket={e} {m}: {f.result()}")


if __name__ == "__main__":
    main()
