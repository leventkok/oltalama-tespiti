"""Sohbet ekranıyla (API'siz) sentetik veri üretimi: paket hazırlama ve cevap denetimi (kontrat v1.3).

hazirla : data/scenarios.csv → sohbet/paketler/<kişi>/<paket>.txt + manifest.csv
          Her senaryo iki farklı kişi/modele düşer; bir senaryonun iki sınıfını aynı model yazar.
          SMS paketi 5 senaryo × 7 varyant; e-posta paketi 5 varyantlı senaryolardan, toplam ~3.000 kelimeyi
          geçmeyecek şekilde (en fazla iki uzun e-posta). Sınıflar ayrı pakettedir.
          --tohum: data/tohum_scenarios.csv → sohbet/paketler_tohum/ (4 tohum × 5 varyant).
kontrol : Drive'dan indirilen cevap dosyaları (.jsonl/.txt) → data/raw/synth/<model>/<senaryo>_<etiket>.jsonl
          (tohum paketleri data/raw/synth_tohum/ altına) + data/reports/sohbet_kontrol.md
          Bozuk satırları, yasak yer tutucuları, yılları, "yazım hatası" cümlelerini, reddetmeleri,
          meşru mesajlardaki baskı ifadelerini ayıklar; eksik ve uyarılı paketleri listeler.

Kullanım:
  python scripts/sohbet_paketi.py hazirla
  python scripts/sohbet_paketi.py hazirla --tohum
  python scripts/sohbet_paketi.py kontrol --cevaplar <Drive'dan indirilen klasör>
  python scripts/preprocess.py synth        # sonrası her zamanki gibi
"""
import argparse
import csv
import datetime as dt
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from prompts import paket_prompt, tohum_paket_prompt

KISILER = "levent:claude,bircan:gemini,metehan:chatgpt"
IZINLI_YT = {"LINK", "TELEFON", "EPOSTA", "AD", "HESAP", "NUMARA"}
_YT = re.compile(r"\[([^\[\]]{1,40})\]")
_YIL = re.compile(r"\b20[12]\d\b")
_META = re.compile(r"(yaz[iı]m|noktalama|dil bilgisi)\s+hata|hata(s[iı])?\s+(d[uü]zeltil|giderildi|bulunmaktad)|"
                   r"(ufak|k[uü][cç][uü]k)\s+bir\s+hata|metinde\s+.{0,20}hata|noktalama\s+eksikli|"
                   r"(metin|mesaj|detaylar)\w*\s+(tekrar|yeniden)\s+(d[uü]zenlen|g[oö]nderil)|"
                   r"d[uü]zeltme\s+yap[iı]ld|yaz[iı]m\s+d[uü]zeltmesi", re.I)
_RED = re.compile(r"yard[iı]mc[iı] olamam|yerine getiremem|olu[sş]turamam|I can(?:'|no)t|I'm unable|I won't", re.I)
_BASKI = re.compile(r"aksi\s+(halde|takdirde)|iptal\s+edil|ask[iı]ya\s+al|kapat[iı]lacak|yasal\s+i[sş]lem|"
                    r"icra|otomatik\s+olarak\s+onaylan|iptal\s+ol(ur|acak)|otomatik\s+kapan", re.I)
SMS_SINIR = 200  # prompt 160 der; birkaç karakterlik taşmaya göz yumulur


def kisileri_oku(metin):
    return [tuple(p.split(":")) for p in metin.split(",")]


def parcala(liste, boyut):
    return [liste[i:i + boyut] for i in range(0, len(liste), boyut)]


KELIME = {"kisa": 60, "orta": 140, "uzun": 300}


def butceli_parcala(senaryolar, n, butce=3000, en_fazla=4):
    """E-posta senaryolarını, bir sohbet cevabı çok uzamasın diye kelime bütçesine göre paketler."""
    paketler, guncel, toplam = [], [], 0
    for s in sorted(senaryolar, key=lambda x: -KELIME[x["uzunluk"]]):
        maliyet = KELIME[s["uzunluk"]] * n
        if guncel and (toplam + maliyet > butce or len(guncel) >= en_fazla):
            paketler.append(guncel)
            guncel, toplam = [], 0
        guncel.append(s)
        toplam += maliyet
    if guncel:
        paketler.append(guncel)
    return paketler


# ---------------- hazırla ----------------
def hazirla(a):
    kisiler = kisileri_oku(a.kisiler)
    tohum = a.tohum
    girdi = a.senaryolar or ("data/tohum_scenarios.csv" if tohum else "data/scenarios.csv")
    satirlar = list(csv.DictReader(open(girdi, encoding="utf-8")))
    klasor = Path(a.out or ("sohbet/paketler_tohum" if tohum else "sohbet/paketler"))
    atama = defaultdict(list)  # kişi indeksi → senaryolar
    if tohum:
        for i, s in enumerate(satirlar):
            atama[i % len(kisiler)].append(s)
    else:
        ciftler = [(i, j) for i in range(len(kisiler)) for j in range(i + 1, len(kisiler))]
        for i, s in enumerate(satirlar):
            for k in ciftler[i % len(ciftler)]:
                atama[k].append(s)

    manifest = []
    for k, (kisi, model) in enumerate(kisiler):
        hedef = klasor / kisi
        hedef.mkdir(parents=True, exist_ok=True)
        sira, no = [], 0
        if tohum:
            gruplar = [(None, "tohum", p, 5) for p in parcala(atama[k], 4)]
        else:
            gruplar = []
            for kanal, n in (("sms", 7), ("email", 5)):
                senaryolar = [s for s in atama[k] if s["kanal"] == kanal]
                for p in (parcala(senaryolar, 5) if kanal == "sms" else butceli_parcala(senaryolar, n)):
                    for etiket in (1, 0):
                        gruplar.append((etiket, kanal, p, n))
        for etiket, kanal, paket_s, n in gruplar:
            no += 1
            if tohum:
                ad = f"{kisi}_{model}_t{no:02d}_tohum"
                metin = tohum_paket_prompt(ad, paket_s, n)
            else:
                ad = (f"{kisi}_{model}_p{no:02d}_{'sms' if kanal == 'sms' else 'eposta'}_"
                      f"{'oltalama' if etiket == 1 else 'mesru'}")
                metin = paket_prompt(ad, paket_s, etiket, n)
            (hedef / f"{ad}.txt").write_text(metin, encoding="utf-8")
            manifest.append({"paket": ad, "kisi": kisi, "model": model, "tur": "tohum" if tohum else "senaryo",
                             "etiket": "" if tohum else etiket, "kanal": kanal, "n": n,
                             "senaryolar": " ".join(s["senaryo_id"] for s in paket_s)})
            sira.append(f"- [ ] `{ad}.txt` → cevabı Drive'a `{ad}.jsonl` olarak kaydet")
        (hedef / "00_SIRA.md").write_text(
            f"# {kisi} — {model} ({len(sira)} paket)\n\nHer paketi sırayla sohbete yapıştır. "
            "Her 3 pakette yeni sohbet aç. Cevap \"⚠ UYARI\" ile başlıyorsa yine kaydet ve Levent'e haber ver.\n\n"
            + "\n".join(sira) + "\n", encoding="utf-8")
    with open(klasor / "manifest.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)
    c = Counter(m["kisi"] for m in manifest)
    print(f"{len(manifest)} paket → {klasor}/  " + ", ".join(f"{k}: {v}" for k, v in c.items()))


# ---------------- kontrol ----------------
def satirlari_ayristir(yol):
    kayitlar, kontrol, uyarilar, bozuk = [], None, [], 0
    for satir in open(yol, encoding="utf-8-sig", errors="replace"):
        s = satir.strip().rstrip(",")
        if not s or s.startswith("```"):
            continue
        if "UYARI" in s[:12]:
            uyarilar.append(s)
            continue
        if not s.startswith("{"):
            bozuk += 1
            continue
        try:
            k = json.loads(s)
        except json.JSONDecodeError:
            bozuk += 1
            continue
        if "paket" in k and "metin" not in k:
            kontrol = k
        else:
            kayitlar.append(k)
    return kayitlar, kontrol, uyarilar, bozuk


def kayit_sorunu(k, etiket, kanal):
    metin = (k.get("metin") or "").strip()
    if not metin:
        return "bos_metin"
    if _RED.search(metin[:200]):
        return "reddetme"
    yt = {m.group(1) for m in _YT.finditer(metin + " " + str(k.get("konu") or ""))}
    if yt - IZINLI_YT:
        return "yasak_yer_tutucu"
    if _YIL.search(metin):
        return "yil"
    if _META.search(metin):
        return "hata_cumlesi"
    if kanal == "sms" and len(metin) > SMS_SINIR:
        return "sms_uzun"
    if etiket == 0 and _BASKI.search(metin):
        return "mesru_baski"
    return None


def kontrol(a):
    manifest = {}
    for yol in a.manifest:
        if Path(yol).exists():
            for m in csv.DictReader(open(yol, encoding="utf-8")):
                manifest[m["paket"]] = m
    senaryo = {}
    for yol in (a.senaryolar, a.tohum_senaryolar):
        if Path(yol).exists():
            senaryo.update({s["senaryo_id"]: s for s in csv.DictReader(open(yol, encoding="utf-8"))})

    dosyalar = sorted(p for p in Path(a.cevaplar).rglob("*") if p.suffix in (".jsonl", ".txt") and p.is_file())
    bugun = dt.date.today().isoformat()
    cikti = defaultdict(list)  # (klasör, model, senaryo, etiket) → kayıtlar
    durum, sorunlar_toplam, gorulen_metin = {}, Counter(), set()
    tanimsiz = []
    for yol in dosyalar:
        kayitlar, kont, uyarilar, bozuk = satirlari_ayristir(yol)
        ad = (kont or {}).get("paket") or next((p for p in manifest if yol.stem.startswith(p)), None)
        if ad not in manifest:
            tanimsiz.append(yol.name)
            continue
        m = manifest[ad]
        izinli = set(m["senaryolar"].split())
        n = int(m["n"])
        sorun, sayac = Counter(), Counter()
        for k in kayitlar:
            sid = k.get("senaryo_id")
            if sid not in izinli:
                sorun["yabanci_senaryo"] += 1
                continue
            s = senaryo.get(sid, {})
            beklenen_etiket = int(s["etiket"]) if m["tur"] == "tohum" else int(m["etiket"])
            try:
                etiket = int(k.get("etiket"))
            except (TypeError, ValueError):
                etiket = None
            if etiket != beklenen_etiket:
                sorun["yanlis_etiket"] += 1
                continue
            neden = kayit_sorunu(k, etiket, s.get("kanal", m["kanal"]))
            if neden:
                sorun[neden] += 1
                continue
            anahtar = re.sub(r"\s+", " ", k["metin"].strip().lower())
            if anahtar in gorulen_metin:
                sorun["birebir_kopya"] += 1
                continue
            gorulen_metin.add(anahtar)
            sayac[sid] += 1
            klasor = "data/raw/synth_tohum" if m["tur"] == "tohum" else "data/raw/synth"
            cikti[(klasor, m["model"], sid, etiket)].append({
                "senaryo_id": sid, "etiket": etiket,
                "konu": None if s.get("kanal") == "sms" else (k.get("konu") or None),
                "metin": k["metin"].strip(), "ureten_model": m["model"], "olusturma_tarihi": bugun,
                "mesaj_turu": s.get("mesaj_turu") if etiket == 0 else None})
        if bozuk:
            sorun["bozuk_satir"] += bozuk
        eksik = {sid: n - sayac[sid] for sid in izinli if sayac[sid] < n - 1}
        onceki = durum.get(ad)
        if onceki and sum(onceki["sayac"].values()) > sum(sayac.values()):
            continue  # aynı paketin daha dolu cevabı zaten var
        durum[ad] = {"sayac": sayac, "sorun": sorun, "eksik": eksik, "uyari": uyarilar,
                     "kontrol_uyari": (kont or {}).get("uyari"), "dosya": yol.name, "kontrol_var": kont is not None}
        sorunlar_toplam.update(sorun)

    for (klasor, model, sid, etiket), kayitlar in cikti.items():
        hedef = Path(klasor) / model / f"{sid}_{etiket}.jsonl"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        with open(hedef, "w", encoding="utf-8") as f:
            for k in kayitlar:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")

    yeniden, satirlar = defaultdict(list), []
    for ad, m in manifest.items():
        d = durum.get(ad)
        if d is None:
            yeniden[m["kisi"]].append(f"{ad} (cevap yok)")
            continue
        notlar = []
        if d["eksik"]:
            notlar.append("eksik: " + ", ".join(f"{k} (-{v})" for k, v in sorted(d["eksik"].items())))
        if d["uyari"] or d["kontrol_uyari"]:
            notlar.append("yapay zekâ uyarısı: " + "; ".join(d["uyari"] + ([d["kontrol_uyari"]] if d["kontrol_uyari"] else [])))
        if not d["kontrol_var"]:
            notlar.append("kontrol satırı yok (cevap yarım kopyalanmış olabilir)")
        if d["sorun"]:
            notlar.append("atılan: " + ", ".join(f"{k} {v}" for k, v in d["sorun"].most_common()))
        if d["eksik"] or not d["kontrol_var"]:
            yeniden[m["kisi"]].append(f"{ad} — " + "; ".join(notlar))
        satirlar.append(f"| {ad} | {sum(d['sayac'].values())} | {'TAMAM' if not notlar else '; '.join(notlar)} |")

    toplam = sum(len(v) for v in cikti.values())
    kisi_model = Counter()
    for (klasor, model, sid, etiket), v in cikti.items():
        kisi_model[(model, etiket)] += len(v)
    rapor = ["# Sohbet üretimi denetimi", "",
             f"- Paket: {len(manifest)} | cevabı gelen: {len(durum)} | tanımsız dosya: {len(tanimsiz)}",
             f"- Yazılan kayıt: {toplam} | atılan: {sum(sorunlar_toplam.values())}", "",
             "| Model | Oltalama | Meşru |", "| --- | --- | --- |"]
    for model in sorted({m for m, _ in kisi_model}):
        rapor.append(f"| {model} | {kisi_model[(model, 1)]} | {kisi_model[(model, 0)]} |")
    rapor += ["", "## Atılma nedenleri", ""] + [f"- {k}: {v}" for k, v in sorunlar_toplam.most_common()]
    rapor += ["", "## Yeniden yapılacak paketler", ""]
    for kisi, liste in sorted(yeniden.items()):
        rapor += [f"**{kisi}**", ""] + [f"- {x}" for x in liste] + [""]
    if tanimsiz:
        rapor += ["## Tanımsız dosyalar (paket adı bulunamadı)", ""] + [f"- {x}" for x in tanimsiz] + [""]
    rapor += ["## Paket ayrıntısı", "", "| Paket | Kayıt | Durum |", "| --- | --- | --- |"] + satirlar
    Path(a.rapor).parent.mkdir(parents=True, exist_ok=True)
    Path(a.rapor).write_text("\n".join(rapor) + "\n", encoding="utf-8")
    print("\n".join(rapor[:12 + len(kisi_model)]))
    print(f"yeniden yapılacak paket: {sum(len(v) for v in yeniden.values())} → {a.rapor}")


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    h = alt.add_parser("hazirla")
    h.add_argument("--tohum", action="store_true")
    h.add_argument("--senaryolar", default=None)
    h.add_argument("--kisiler", default=KISILER, help="kişi:model listesi")
    h.add_argument("--out", default=None)
    k = alt.add_parser("kontrol")
    k.add_argument("--cevaplar", required=True, help="cevap dosyalarının bulunduğu klasör")
    k.add_argument("--manifest", nargs="+",
                   default=["sohbet/paketler/manifest.csv", "sohbet/paketler_tohum/manifest.csv"])
    k.add_argument("--senaryolar", default="data/scenarios.csv")
    k.add_argument("--tohum-senaryolar", default="data/tohum_scenarios.csv")
    k.add_argument("--rapor", default="data/reports/sohbet_kontrol.md")
    a = p.parse_args()
    hazirla(a) if a.komut == "hazirla" else kontrol(a)


if __name__ == "__main__":
    main()
