"""TurkishSMSCollection'dan gerçek SMS ayıklar (toplama formatında JSONL).

Spam sütunundaki marka/kampanya SMS'leri meşru (etiket 0) olarak, kurum başına sınırlı sayıda alınır;
sahte ödül / dava-icra gibi dolandırıcılık kalıpları etiket 1 olarak işaretlenir.

Kullanım:
  python scripts/turkishsms_ayikla.py data/raw/turkish_sms/TurkishSMSCollection.csv \
      data/raw/real/toplanan/toplanan_turkishsms_<tarih>.jsonl [kurum_basina_sinir]
"""
import sys, json, re
import pandas as pd
from collections import Counter, defaultdict
df = pd.read_csv(sys.argv[1], sep=";", encoding="utf-8-sig")
df["satir"] = range(2, len(df) + 2)
spam = df[df.GroupText == "Spam"]

KURUM = [  # (kurum, marka deseni) — ilk eşleşen kazanır
 ("banka", r"garanti|akbank|vakifbank|vakıfbank|halkbank|is bankasi|iş bankası|isbank|iscep|yapi kredi|yapı kredi|\bteb\b|cepteteb|denizbank|\bdeniz'|finansbank|ing bank|ziraat|kuveyt|albaraka|world ?(card|puan)|worldpuan|axess|bonus (kart|platinum|flas)|bonus\.com|maximum|paraf|kartfree|\bfree'|chip-para|cepbank|findeks|enpara|odeabank|sekerbank|şekerbank|hsbc"),
 ("gsm", r"turkcell|vodafone|\bavea|türk ?telekom|turk ?telekom|ttnet|superonline|turknet|trcll"),
 ("ptt", r"\bptt\b"),
 ("kargo", r"yurtici kargo|yurtiçi kargo|aras kargo|mng kargo|surat kargo|sürat kargo|ups kargo"),
 ("edevlet", r"\.gov\.tr|adalet|sgk|diyanet|nüfus|vergi dairesi"),
 ("eticaret", r"n11|hepsiburada|hps\.im|gittigidiyor|_gg\b|kliksa|trendyol|markafoni|sanalpazar|hizlial|morhipo|mizu\.com|bavul\.com|tozlu|watsons|gratis|ebebek|lcwaikiki|defacto|koton|boyner|ykm|beymen|teknosa|mediamarkt|vatan|carrefour|migros|hopi|elmasepeti|adl\.com|pierrecardin|dagi|kigili|suvari|sahibinden|yemeksepeti|dominos|domino's|burger king|pegasus|biletix|mybilet|obilet"),
]
FRAUD = {  # satır numarası (CSV) → (taktik, emin_mi, not)
}
fraud_rx = [
 (r"no.?lu telefon.*kazandiniz", "odul", "emin", "sahte ödül: banka adına telefon kazandınız, sabit hattı arayın"),
 (r"hakkiniz.{0,5}da acilmis bir dava", "korku_ceza", "emin", "dava/icra korkusuyla ücretli 118xx hattını aratma"),
 (r"tum borclarinizi kapatip.*cevaplayin", "odul", "supheli", "ücretli SMS yanıtıyla kredi vaadi"),
]
def tr_karakter_var(m): return bool(re.search(r"[çğışöüÇĞİŞÖÜ]", m))
kayitlar, kurum_sayac, atlanan = [], Counter(), Counter()
SINIR = int(sys.argv[3]) if len(sys.argv) > 3 else 40   # kurum başına üst sınır (çeşitlilik için)
for _, r in spam.iterrows():
    m = str(r.Message).strip()
    fr = next(((t, e, n) for rx, t, e, n in fraud_rx if re.search(rx, m, re.I)), None)
    base = {"toplayan": "TurkishSMSCollection", "kaynak_tipi": "diger", "alinma_tarihi": None, "kanal": "sms",
            "konu": None, "metin": m, "mesaj_turu": None, "ton": "yari_resmi",
            "dil_kalitesi": "temiz" if tr_karakter_var(m) else "hafif_hatali"}
    if fr:
        t, e, n = fr
        kayitlar.append({**base, "etiket": 1, "kurum": "banka" if "banka" in m.lower() else "edevlet" if "icra" in m.lower() else "diger",
                         "taktik": t, "emin_mi": e, "not": f"Kaggle TurkishSMSCollection satır {r.satir}; {n}"})
        continue
    kurum = next((k for k, rx in KURUM if re.search(rx, m, re.I)), None)
    if kurum is None:
        atlanan["marka_belirsiz"] += 1; continue
    if kurum_sayac[kurum] >= SINIR:
        atlanan["kurum_siniri"] += 1; continue
    kurum_sayac[kurum] += 1
    kayitlar.append({**base, "etiket": 0, "kurum": kurum, "taktik": "bilgilendirme", "mesaj_turu": "kampanya_duyurusu",
                     "emin_mi": "emin", "not": f"Kaggle TurkishSMSCollection satır {r.satir}; gerçek kurum reklam SMS'i (~2015)"})
SIRA = ["toplayan","kaynak_tipi","alinma_tarihi","kanal","konu","metin","etiket","kurum","taktik","mesaj_turu","dil_kalitesi","ton","emin_mi","not"]
with open(sys.argv[2], "w", encoding="utf-8") as f:
    for k in kayitlar: f.write(json.dumps({a: k[a] for a in SIRA}, ensure_ascii=False) + "\n")
print("yazılan:", len(kayitlar), "| oltalama:", sum(k["etiket"] for k in kayitlar), "| kurum:", dict(kurum_sayac), "| atlanan:", dict(atlanan))
