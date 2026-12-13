"use client";

import { useState } from "react";
import { Activity, AlertTriangle, BarChart3, CheckCircle2, ChevronRight, FileSearch, LayoutDashboard, Menu, Moon, ShieldCheck, Sparkles, X } from "lucide-react";

const apiBase = (() => {
  const fallback = "https://oltalama-tespiti-api.onrender.com";
  const configured = (process.env.NEXT_PUBLIC_API_BASE ?? fallback).replace(/\/$/, "");
  try {
    const url = new URL(configured);
    const allowed = url.protocol === "https:" && url.hostname === "oltalama-tespiti-api.onrender.com";
    const local = url.protocol === "http:" && ["localhost", "127.0.0.1"].includes(url.hostname);
    return allowed || local ? configured : fallback;
  } catch {
    return fallback;
  }
})();

type TokenImportance = { token: string; skor: number };
type Result = { tahmin: 0 | 1; olasilik: number | null; normalize_metin: string; model: string; sure_ms: number | null; uyari: string; mod: "demo" | "real"; en_etkili_tokenlar?: TokenImportance[] };
type Scenario = { id: string; kanal: "sms" | "email"; konu: string | null; kurum: string; taktik: string; metin: string; nedenler: string[] };

const demoScenarios: Scenario[] = [
  { id: "DEMO-EMAIL-01", kanal: "email", konu: "Hesap güvenlik doğrulaması", kurum: "banka", taktik: "aciliyet", metin: "Sayın müşterimiz, hesabınızda olağan dışı giriş tespit edildi. 24 saat içinde doğrulama yapın: https://hesap-kontrol.example.invalid", nedenler: ["Kısa süre baskısı", "Kimlik doğrulama talebi", "Şüpheli bağlantı"] },
  { id: "DEMO-EMAIL-02", kanal: "email", konu: "Fatura ödeme bildirimi", kurum: "fatura", taktik: "korku_ceza", metin: "Ödenmemiş faturanız nedeniyle hizmetiniz bugün kesilecektir. Gecikme bedelini kaldırmak için ödeme sayfasını açın: https://odeme.example.invalid", nedenler: ["Hizmet kesintisi tehdidi", "Ödeme talebi", "Bağlantı üzerinden işlem yönlendirmesi"] },
  { id: "DEMO-EMAIL-03", kanal: "email", konu: "Kargo teslimat adresi güncellemesi", kurum: "kargo", taktik: "merak", metin: "Paketiniz teslim edilemedi. Adresinizi güncellemek için aşağıdaki formu doldurun: https://teslimat.example.invalid", nedenler: ["Teslimat bahanesi", "Kişisel bilgi isteme", "Alan adı belirsizliği"] },
  { id: "DEMO-EMAIL-04", kanal: "email", konu: "Ödülünüz hazır", kurum: "eticaret", taktik: "odul", metin: "Tebrikler, alışveriş ödülünüz hesabınıza tanımlandı. Ödülü almak için kart bilgilerinizi doğrulayın: https://hediye.example.invalid", nedenler: ["Beklenmeyen ödül", "Kart bilgisi isteme", "Şüpheli bağlantı"] },
  { id: "DEMO-EMAIL-05", kanal: "email", konu: "e-Devlet hesabı uyarısı", kurum: "edevlet", taktik: "otorite", metin: "Resmî bildirim: kimlik bilgilerinizin güncellenmesi gerekiyor. İşlemi tamamlamak için güvenli giriş bağlantısını kullanın: https://edevlet-giris.example.invalid", nedenler: ["Otorite taklidi", "Kimlik bilgisi talebi", "Resmî olmayan alan adı"] },
  { id: "DEMO-EMAIL-06", kanal: "email", konu: "İK belge onayı", kurum: "egitim", taktik: "otorite", metin: "Belgeniz insan kaynakları tarafından beklemeye alınmıştır. Maaş dosyanızın kapanmaması için hesabınıza giriş yapıp belgeyi onaylayın: https://ik-onay.example.invalid", nedenler: ["İş kaybı/maaş baskısı", "Hesaba giriş yönlendirmesi", "Belirsiz gönderen"] },
  { id: "DEMO-EMAIL-07", kanal: "email", konu: "Kripto cüzdan erişimi", kurum: "kripto", taktik: "korku_ceza", metin: "Cüzdanınız güvenlik incelemesine alındı. Erişimi korumak için kurtarma kelimelerinizi doğrulama formuna girin: https://wallet-check.example.invalid", nedenler: ["Kurtarma kelimesi isteme", "Hesap kilitleme tehdidi", "Şüpheli form"] },
  { id: "DEMO-EMAIL-08", kanal: "email", konu: "Üyelik yenileme", kurum: "sosyal_medya", taktik: "aciliyet", metin: "Üyeliğiniz bugün sona erecek. Hesabınızı korumak için ödeme yönteminizi yeniden onaylayın: https://uyelik.example.invalid", nedenler: ["Süre baskısı", "Ödeme yöntemi isteme", "Linke yönlendirme"] },
  { id: "DEMO-EMAIL-09", kanal: "email", konu: "Güvenlik ekibinden mesaj", kurum: "gsm", taktik: "otorite", metin: "Güvenlik ekibimiz hesabınızı askıya almamak için son bir doğrulama bekliyor. Onay kodunuzu bu sayfaya girin: https://gsm-guvenlik.example.invalid", nedenler: ["Güvenlik ekibi taklidi", "Onay kodu isteme", "Hesap askıya alma tehdidi"] },
  { id: "DEMO-EMAIL-10", kanal: "email", konu: "İade işlemi için bilgi gerekli", kurum: "eticaret", taktik: "merak", metin: "İade talebiniz onaylandı. Para transferinin yapılabilmesi için hesap bilgilerinizi doğrulamanız gerekiyor: https://iade.example.invalid", nedenler: ["Beklenmeyen iade vaadi", "Hesap bilgisi isteme", "Şüpheli bağlantı"] },
  { id: "DEMO-SMS-01", kanal: "sms", konu: null, kurum: "banka", taktik: "aciliyet", metin: "Hesabınız bloke edilmemesi için hemen doğrulayın: https://banka.example.invalid", nedenler: ["Acil eylem çağrısı", "Bloke tehdidi", "Şüpheli bağlantı"] },
  { id: "DEMO-SMS-02", kanal: "sms", konu: null, kurum: "kargo", taktik: "merak", metin: "Kargonuz gümrükte bekliyor. Teslimat için adres ücretini ödeyin: https://kargo.example.invalid", nedenler: ["Kargo bahanesi", "Beklenmeyen ücret", "Linke yönlendirme"] },
  { id: "DEMO-SMS-03", kanal: "sms", konu: null, kurum: "gib", taktik: "korku_ceza", metin: "Vergi borcunuz için son gün. Ceza uygulanmaması için ödeme bağlantısını kullanın: https://vergi.example.invalid", nedenler: ["Ceza tehdidi", "Son gün baskısı", "Ödeme bağlantısı"] },
  { id: "DEMO-SMS-04", kanal: "sms", konu: null, kurum: "ptt", taktik: "odul", metin: "Adınıza teslim alınmamış bir paket ve hediye puanınız var. Bilgi için tıklayın: https://ptt-bilgi.example.invalid", nedenler: ["Beklenmeyen hediye", "Kurum taklidi", "Linke yönlendirme"] },
  { id: "DEMO-SMS-05", kanal: "sms", konu: null, kurum: "gsm", taktik: "aciliyet", metin: "Numaranız 2 saat içinde kapatılacak. Yeniden etkinleştirmek için kimlik doğrulaması yapın: https://hat-aktif.example.invalid", nedenler: ["Kapatma tehdidi", "Zaman baskısı", "Kimlik bilgisi isteme"] },
  { id: "DEMO-SMS-06", kanal: "sms", konu: null, kurum: "eticaret", taktik: "odul", metin: "Çekilişten telefon kazandınız. Ödül gönderimi için kart doğrulama ücretini ödeyin: https://odul.example.invalid", nedenler: ["Gerçek dışı ödül", "Kart bilgisi/ücret isteme", "Şüpheli alan adı"] },
  { id: "DEMO-SMS-07", kanal: "sms", konu: null, kurum: "sosyal_medya", taktik: "otorite", metin: "Hesabınız topluluk kurallarını ihlal etti. İtiraz için 30 dakika içinde giriş yapın: https://itiraz.example.invalid", nedenler: ["Hesap kapatma tehdidi", "Kısa süre baskısı", "Giriş bilgisi isteme"] },
  { id: "DEMO-SMS-08", kanal: "sms", konu: null, kurum: "kripto", taktik: "korku_ceza", metin: "Cüzdan erişiminiz risk altında. Varlıklarınızı korumak için kurtarma ifadenizi doğrulayın: https://kripto-koruma.example.invalid", nedenler: ["Varlık kaybı korkusu", "Kurtarma ifadesi isteme", "Şüpheli bağlantı"] },
  { id: "DEMO-SMS-09", kanal: "sms", konu: null, kurum: "fatura", taktik: "aciliyet", metin: "Otomatik ödeme başarısız oldu. Hizmet kesilmemesi için kartınızı güncelleyin: https://fatura-guncelle.example.invalid", nedenler: ["Hizmet kesintisi tehdidi", "Kart bilgisi isteme", "Acil bağlantı"] },
  { id: "DEMO-SMS-10", kanal: "sms", konu: null, kurum: "edevlet", taktik: "otorite", metin: "Resmî işlem numaranız oluşturuldu. Dosyayı görmek için kimlik doğrulama bağlantısını açın: https://resmi-dosya.example.invalid", nedenler: ["Resmî kurum taklidi", "Kimlik doğrulama talebi", "Şüpheli bağlantı"] },
];

const nav = ["Genel Bakış", "Mesaj Analizi", "Model Karşılaştırma", "Açıklanabilir Yapay Zekâ", "Deney Sonuçları", "Demo Senaryoları", "Proje Hakkında"];

export default function Home() {
  const [open, setOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(false);
  const [section, setSection] = useState("Genel Bakış");
  const [channel, setChannel] = useState<"sms" | "email">("sms");
  const [message, setMessage] = useState("");
  const [subject, setSubject] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [selectedScenario, setSelectedScenario] = useState<Scenario | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function analyze() {
    if (!message.trim()) { setError("Mesaj boş olamaz."); return; }
    if (message.length > 10000) { setError("Mesaj 10.000 karakterden uzun olamaz."); return; }
    setError(""); setResult(null); setLoading(true);
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(`${apiBase}/predict`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kanal: channel, konu: channel === "email" ? subject || null : null, metin: message }), signal: controller.signal });
      const raw = await response.text();
      let payload: { detail?: string } & Partial<Result> = {};
      try { payload = JSON.parse(raw); } catch { throw new Error("API geçerli bir yanıt döndürmedi."); }
      if (!response.ok) throw new Error(payload.detail ?? "Analiz yapılamadı.");
      setResult(payload as Result);
    } catch (e) { setError(e instanceof DOMException && e.name === "AbortError" ? "API yanıtı zaman aşımına uğradı." : e instanceof Error ? e.message : "Sunucuya erişilemedi."); }
    finally { window.clearTimeout(timeout); setLoading(false); }
  }

  function useScenario(scenario: Scenario) {
    setSelectedScenario(scenario);
    setChannel(scenario.kanal);
    setSubject(scenario.konu ?? "");
    setMessage(scenario.metin);
    setResult(null);
    setError("");
    setSection("Mesaj Analizi");
  }

  return <div className={darkMode ? "shell dark" : "shell"}>
    <aside className={open ? "sidebar open" : "sidebar"}>
      <div className="brand"><span className="brand-mark"><ShieldCheck size={20} /></span><span>OLTALAMA<br /><small>TESPİT MERKEZİ</small></span><button className="icon mobile" onClick={() => setOpen(false)} aria-label="Menüyü kapat"><X size={18} /></button></div>
      <div className="mode"><span className="dot green" /> Gerçek API <span className="pill">tfidf_lr</span></div>
      <nav>{nav.map((item, index) => <button key={item} className={section === item ? "nav-item active" : "nav-item"} onClick={() => { setSection(item); setOpen(false); }}><span className="nav-icon">{index === 0 ? <LayoutDashboard size={17} /> : index === 1 ? <FileSearch size={17} /> : index === 2 ? <BarChart3 size={17} /> : index === 3 ? <Sparkles size={17} /> : <Activity size={17} />}</span>{item}{section === item && <ChevronRight className="chevron" size={15} />}</button>)}</nav>
      <div className="sidebar-bottom"><div className="security-note"><ShieldCheck size={16} /><span>Veriler varsayılan olarak<br />kalıcı saklanmaz.</span></div><div className="user"><div className="avatar">M</div><div><strong>Metehan</strong><small>Proje geliştiricisi</small></div><button className="icon theme-toggle" onClick={() => setDarkMode((value) => !value)} aria-label={darkMode ? "Açık temaya geç" : "Koyu temaya geç"} title={darkMode ? "Açık temaya geç" : "Koyu temaya geç"}><Moon size={16} /></button></div></div>
    </aside>
    <main className="main"><header><button className="icon mobile menu-button" onClick={() => setOpen(true)} aria-label="Menüyü aç"><Menu size={21} /></button><div><p className="eyebrow">GÜVENLİK ANALİZİ / 13 ARALIK 2026</p><h1>{section}</h1></div><div className="header-actions"><span className="api-status"><span className="dot" /> Gerçek API bağlantısı</span><button className="icon theme-toggle" onClick={() => setDarkMode((value) => !value)} aria-label={darkMode ? "Açık temaya geç" : "Koyu temaya geç"} title={darkMode ? "Açık temaya geç" : "Koyu temaya geç"}><Moon size={18} /></button></div></header>
      {section === "Genel Bakış" ? <Dashboard onAnalyze={() => setSection("Mesaj Analizi")} /> : section === "Mesaj Analizi" ? <Analysis channel={channel} setChannel={setChannel} subject={subject} setSubject={setSubject} message={message} setMessage={setMessage} analyze={analyze} loading={loading} result={result} error={error} scenario={selectedScenario} /> : section === "Demo Senaryoları" ? <Scenarios onUse={useScenario} /> : section === "Proje Hakkında" ? <About /> : <Empty section={section} />}
    </main>
  </div>;
}

function Dashboard({ onAnalyze }: { onAnalyze: () => void }) { return <>
  <section className="hero"><div><div className="label blue">PROJE DURUMU <span className="mini-dot" /></div><h2>Türkçe mesajlarda<br /><span>güvenli kararlar.</span></h2><p>Oltalama tespitini açıklanabilir yapay zekâ ile görünür ve anlaşılır hâle getiriyoruz.</p><button className="primary" onClick={onAnalyze}>Hızlı mesaj analizi <ChevronRight size={17} /></button></div><div className="hero-art"><div className="radar"><div /><div /><div /><span>AI</span></div><div className="scan-line" /></div></section>
  <div className="section-heading"><div><p className="eyebrow">SİSTEM ÖZETİ</p><h3>Bugünün görünümü</h3></div><span className="updated"><span className="dot green" /> Son güncelleme: şimdi</span></div>
  <section className="stat-grid"><Stat label="Sunulan model" value="1" note="TF-IDF + Logistic Regression" icon={<Sparkles size={18} />} /><Stat label="Hazır deney sonucu" value="—" note="Toplu sonuç bekleniyor" icon={<BarChart3 size={18} />} /><Stat label="En iyi doğrulanmış F1" value="—" note="Metrik bulunamadı" icon={<Activity size={18} />} /><Stat label="API durumu" value="Canlı" note="Render üzerinde çalışıyor" icon={<CheckCircle2 size={18} />} good /></section>
  <section className="lower-grid"><div className="panel chart-panel"><div className="panel-head"><div><p className="eyebrow">PERFORMANS</p><h3>Model karşılaştırması</h3></div><span className="empty-tag">Sonuç bekleniyor</span></div><div className="empty-chart"><BarChart3 size={30} /><p>Doğrulanmış toplu deney sonuçları eklendiğinde<br />model performans grafiği burada görünecek.</p></div></div><div className="panel"><div className="panel-head"><div><p className="eyebrow">ÇALIŞMA MODU</p><h3>Gerçek model</h3></div><span className="tag blue-tag">● tfidf_lr</span></div><div className="mode-card"><div className="shield"><ShieldCheck size={22} /></div><div><strong>Render API + kalibreli model</strong><p>Mesajınız canlı API’ye gönderilir ve sunucuda normalize edilerek analiz edilir.</p></div></div><div className="notice"><AlertTriangle size={16} /><span>Model sonucu olasılıksal bir tahmindir; kesin güvenlik garantisi değildir.</span></div></div></section>
</> }

function Stat({ label, value, note, icon, good }: { label: string; value: string; note: string; icon: React.ReactNode; good?: boolean }) { return <div className="stat"><div className="stat-icon">{icon}</div><p>{label}</p><strong className={good ? "success" : ""}>{value}</strong><small>{note}</small></div> }

function Analysis({ channel, setChannel, subject, setSubject, message, setMessage, analyze, loading, result, error }: any) { return <section className="analysis-layout"><div className="panel form-panel"><div className="panel-head"><div><p className="eyebrow">YENİ ANALİZ</p><h3>Mesajınızı inceleyin</h3></div><span className="tag blue-tag">Gerçek model · tfidf_lr</span></div><div className="field"><label>Kanal</label><div className="segmented"><button className={channel === "sms" ? "selected" : ""} onClick={() => setChannel("sms")}>SMS</button><button className={channel === "email" ? "selected" : ""} onClick={() => setChannel("email")}>E-posta</button></div></div>{channel === "email" && <div className="field"><label htmlFor="subject">Konu <small>(isteğe bağlı)</small></label><input id="subject" value={subject} onChange={(e: any) => setSubject(e.target.value)} placeholder="E-posta konusu" /></div>}<div className="field"><label htmlFor="message">Mesaj metni</label><textarea id="message" value={message} onChange={(e: any) => setMessage(e.target.value)} placeholder="Analiz etmek istediğiniz mesajı buraya yazın..." rows={9} /><small className="counter">{message.length} / 10.000</small></div><button className="primary full" onClick={analyze} disabled={loading}>{loading ? "Analiz ediliyor…" : "Mesajı analiz et"}<ChevronRight size={17} /></button><p className="privacy"><ShieldCheck size={14} /> Mesajınız kalıcı olarak saklanmaz.</p>{error && <div className="error"><AlertTriangle size={17} />{error}</div>}</div><div className="result-column">{result ? <div className={result.tahmin === 1 ? "result danger" : "result safe"}><div className="result-icon">{result.tahmin === 1 ? <AlertTriangle size={25} /> : <CheckCircle2 size={25} />}</div><p className="eyebrow">ANALİZ SONUCU · {result.mod === "real" ? "GERÇEK MODEL" : "DEMO"}</p><h2>{result.tahmin === 1 ? "Oltalama şüphesi" : "Meşru mesaj"}</h2><p className="result-copy">{result.tahmin === 1 ? "Mesajda şüpheli davranış göstergeleri bulundu." : "Model belirgin bir oltalama göstergesi bulmadı."}</p><div className="result-meta"><span>Model <strong>{result.model}</strong></span><span>P(oltalama) <strong>{result.olasilik ?? "—"}</strong></span><span>Süre <strong>{result.sure_ms ?? "—"} ms</strong></span></div><div className="normalized"><small>NORMALİZE EDİLMİŞ MESAJ</small><p>{result.normalize_metin}</p></div><div className="notice"><AlertTriangle size={16} />{result.uyari}</div></div> : <div className="result-empty"><div className="empty-circle"><FileSearch size={27} /></div><h3>Analiz sonucu burada görünecek</h3><p>Bir mesaj girin ve analiz başlatın. Sonuçlar açıklama bilgileriyle birlikte gösterilir.</p></div>}</div></section> }

function Scenarios({ onUse }: { onUse: (scenario: Scenario) => void }) {
  const [filter, setFilter] = useState<"all" | "email" | "sms">("all");
  const visible = demoScenarios.filter((scenario) => filter === "all" || scenario.kanal === filter);
  return <section>
    <div className="scenario-intro panel"><div><p className="eyebrow">GÜVENLİ DEMO FIXTURELARI</p><h3>Oltalama senaryolarını keşfedin</h3><p className="scenario-description">Bu 20 mesaj yalnızca arayüz ve model entegrasyonunu denemek için üretilmiştir. Gerçek kişi, kurum veya alan adı içermez.</p></div><span className="tag amber">20 sentetik örnek</span></div>
    <div className="scenario-toolbar"><div className="segmented"><button className={filter === "all" ? "selected" : ""} onClick={() => setFilter("all")}>Tümü (20)</button><button className={filter === "email" ? "selected" : ""} onClick={() => setFilter("email")}>E-posta (10)</button><button className={filter === "sms" ? "selected" : ""} onClick={() => setFilter("sms")}>SMS (10)</button></div><span className="updated">Beklenen etiket: oltalama</span></div>
    <div className="scenario-grid">{visible.map((scenario) => <article className="scenario-card panel" key={scenario.id}><div className="scenario-card-head"><span className="scenario-id">{scenario.id}</span><span className="tag blue-tag">{scenario.kanal === "email" ? "E-posta" : "SMS"}</span></div><h3>{scenario.konu ?? "Mesaj senaryosu"}</h3><p className="scenario-meta">{scenario.kurum} · {scenario.taktik}</p><p className="scenario-text">{scenario.metin}</p><div className="reason-list"><small>OLAYDAKİ RİSK İŞARETLERİ</small>{scenario.nedenler.map((reason) => <span key={reason}><AlertTriangle size={13} />{reason}</span>)}</div><button className="primary full" onClick={() => onUse(scenario)}>Mesaj analizine aktar <ChevronRight size={16} /></button></article>)}</div>
    <div className="notice"><AlertTriangle size={16} /><span>Bu gerekçeler demo senaryosunun önceden tanımlanmış risk açıklamasıdır. Canlı API gerçek XAI tokenları döndürmezse model açıklaması uydurulmaz.</span></div>
  </section>;
}

function About() {
  return <section className="about-page">
    <div className="about-hero panel"><div><p className="eyebrow">TÜBİTAK 2209-A · BİTİRME PROJESİ</p><h2>Türkçe mesajlarda<br /><span>açıklanabilir oltalama tespiti.</span></h2><p>Türkçe SMS ve e-posta mesajlarını makine öğrenmesiyle oltalama açısından sınıflandıran, kararın arkasındaki işaretleri görünür kılmayı amaçlayan bir araştırma ve demo platformu geliştiriyoruz.</p></div><div className="about-emblem"><ShieldCheck size={42} /><small>GÜVENLİ<br />MESAJLAŞMA</small></div></div>
    <div className="about-grid"><div className="panel about-section"><p className="eyebrow">BİZ KİMİZ?</p><h3>Üç rol, ortak bir güvenlik problemi</h3><p>Bu proje üniversite bitirme çalışması ve TÜBİTAK 2209-A araştırma çalışması kapsamında yürütülmektedir. Amacımız, Türkçe oltalama mesajlarının tespitini yalnızca bir sınıf etiketi olarak değil, anlaşılabilir bir analiz akışı olarak sunmaktır.</p><div className="team-list"><Team initials="B" name="Bircan" role="Veri ve kalite" detail="Veri toplama, sentetik veri üretimi, normalizasyon, veri setleri ve veri kalitesi." /><Team initials="L" name="Levent" role="Model ve XAI" detail="TF-IDF, BERTurk, BERTurk LoRA, XLM-R, deneyler, metrikler ve SHAP/LIME çıktıları." /><Team initials="M" name="Metehan" role="Arayüz ve entegrasyon" detail="Arayüz, model entegrasyonu, demo uygulaması, test senaryoları ve görselleştirme." /></div></div><div className="panel about-section"><p className="eyebrow">NE YAPIYORUZ?</p><h3>Güvenlik kararını görünür hâle getiriyoruz</h3><div className="about-points"><Point title="Sınıflandırma" text="Mesajı meşru veya oltalama olarak değerlendiriyoruz." icon={<CheckCircle2 size={17} />} /><Point title="Normalizasyon" text="Link, telefon, e-posta ve hesap bilgilerini güvenli yer tutucularla koruyoruz." icon={<ShieldCheck size={17} />} /><Point title="Açıklanabilirlik" text="Model tarafından sağlanan token ve XAI çıktıları varsa sonucu destekliyoruz." icon={<Sparkles size={17} />} /><Point title="Demo entegrasyonu" text="SMS ve e-posta analizini gerçek model API’si üzerinden kullanılabilir kılıyoruz." icon={<Activity size={17} />} /></div></div></div>
    <div className="about-grid three"><div className="panel about-section"><p className="eyebrow">NASIL ÇALIŞIYOR?</p><h3>Arayüzden karara</h3><div className="flow"><span>Mesaj</span><ChevronRight size={15} /><span>Normalizasyon</span><ChevronRight size={15} /><span>Model</span><ChevronRight size={15} /><span>Sonuç</span></div><p>Canlı serviste TF-IDF + Logistic Regression modeli kullanılmaktadır. Olasılık değeri oltalama sınıfına aittir; karar eşiği sunucu tarafında uygulanır.</p></div><div className="panel about-section"><p className="eyebrow">TEKNOLOJİ</p><h3>Kullandığımız yapı</h3><div className="tech-list"><span>Next.js</span><span>TypeScript</span><span>FastAPI</span><span>Python</span><span>scikit-learn</span><span>Hugging Face</span></div></div><div className="panel about-section"><p className="eyebrow">SINIRLARIMIZ</p><h3>Bu sistem ne değildir?</h3><p>Bu uygulama kesin güvenlik garantisi vermez. Model sonucu olasılıksal bir tahmindir; kullanıcı mesajları otomatik olarak açılmaz, linklere istek gönderilmez ve gerçek XAI çıktısı yoksa açıklama uydurulmaz.</p><span className="tag amber">Araştırma demosu</span></div></div>
    <div className="about-footer"><ShieldCheck size={15} /> Demo sonuçları araştırma metriği değildir. Gerçek model artifact’ları, onaylı demo verileri ve doğrulanmış deney sonuçları teslim edildikçe platform genişletilecektir.</div>
  </section>;
}

function Team({ initials, name, role, detail }: { initials: string; name: string; role: string; detail: string }) { return <div className="team-row"><div className="team-avatar">{initials}</div><div><strong>{name} <small>{role}</small></strong><p>{detail}</p></div></div> }

function Point({ title, text, icon }: { title: string; text: string; icon: React.ReactNode }) { return <div className="about-point"><div className="about-point-icon">{icon}</div><div><strong>{title}</strong><p>{text}</p></div></div> }

function Empty({ section }: { section: string }) { return <div className="empty-page"><div className="empty-circle"><Activity size={28} /></div><h2>{section}</h2><p>Bu ekran için doğrulanmış ekip çıktıları bekleniyor. Demo uygulamasında gerçek olmayan metrik veya açıklama gösterilmiyor.</p><span className="tag amber">Veri bekleniyor</span></div> }
