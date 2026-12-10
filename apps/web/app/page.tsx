"use client";

import { useState } from "react";
import { Activity, AlertTriangle, BarChart3, CheckCircle2, ChevronRight, FileSearch, LayoutDashboard, Menu, Moon, ShieldCheck, Sparkles, X } from "lucide-react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Result = { tahmin: 0 | 1; olasilik: number | null; normalize_metin: string; model: string; sure_ms: number | null; uyari: string };

const nav = ["Genel Bakış", "Mesaj Analizi", "Model Karşılaştırma", "Açıklanabilir Yapay Zekâ", "Deney Sonuçları", "Demo Senaryoları", "Proje Hakkında"];

export default function Home() {
  const [open, setOpen] = useState(false);
  const [section, setSection] = useState("Genel Bakış");
  const [channel, setChannel] = useState<"sms" | "email">("sms");
  const [message, setMessage] = useState("");
  const [subject, setSubject] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function analyze() {
    setError(""); setResult(null); setLoading(true);
    try {
      const response = await fetch(`${apiUrl}/api/v1/predict`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kanal: channel, konu: channel === "email" ? subject || null : null, metin: message, model: "mock_demo" }) });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail ?? "Analiz yapılamadı.");
      setResult(payload);
    } catch (e) { setError(e instanceof Error ? e.message : "Sunucuya erişilemedi."); }
    finally { setLoading(false); }
  }

  return <div className="shell">
    <aside className={open ? "sidebar open" : "sidebar"}>
      <div className="brand"><span className="brand-mark"><ShieldCheck size={20} /></span><span>OLTALAMA<br /><small>TESPİT MERKEZİ</small></span><button className="icon mobile" onClick={() => setOpen(false)} aria-label="Menüyü kapat"><X size={18} /></button></div>
      <div className="mode"><span className="dot" /> Demo modu <span className="pill">v0.1</span></div>
      <nav>{nav.map((item, index) => <button key={item} className={section === item ? "nav-item active" : "nav-item"} onClick={() => { setSection(item); setOpen(false); }}><span className="nav-icon">{index === 0 ? <LayoutDashboard size={17} /> : index === 1 ? <FileSearch size={17} /> : index === 2 ? <BarChart3 size={17} /> : index === 3 ? <Sparkles size={17} /> : <Activity size={17} />}</span>{item}{section === item && <ChevronRight className="chevron" size={15} />}</button>)}</nav>
      <div className="sidebar-bottom"><div className="security-note"><ShieldCheck size={16} /><span>Veriler varsayılan olarak<br />kalıcı saklanmaz.</span></div><div className="user"><div className="avatar">M</div><div><strong>Metehan</strong><small>Proje geliştiricisi</small></div><button className="icon" aria-label="Tema değiştir"><Moon size={16} /></button></div></div>
    </aside>
    <main className="main"><header><button className="icon mobile menu-button" onClick={() => setOpen(true)} aria-label="Menüyü aç"><Menu size={21} /></button><div><p className="eyebrow">GÜVENLİK ANALİZİ / 10 ARALIK 2026</p><h1>{section}</h1></div><div className="header-actions"><span className="api-status"><span className="dot" /> API bağlantısı aktif</span><button className="icon" aria-label="Açık tema"><Moon size={18} /></button></div></header>
      {section === "Genel Bakış" ? <Dashboard onAnalyze={() => setSection("Mesaj Analizi")} /> : section === "Mesaj Analizi" ? <Analysis channel={channel} setChannel={setChannel} subject={subject} setSubject={setSubject} message={message} setMessage={setMessage} analyze={analyze} loading={loading} result={result} error={error} /> : <Empty section={section} />}
    </main>
  </div>;
}

function Dashboard({ onAnalyze }: { onAnalyze: () => void }) { return <>
  <section className="hero"><div><div className="label blue">PROJE DURUMU <span className="mini-dot" /></div><h2>Türkçe mesajlarda<br /><span>güvenli kararlar.</span></h2><p>Oltalama tespitini açıklanabilir yapay zekâ ile görünür ve anlaşılır hâle getiriyoruz.</p><button className="primary" onClick={onAnalyze}>Hızlı mesaj analizi <ChevronRight size={17} /></button></div><div className="hero-art"><div className="radar"><div /><div /><div /><span>AI</span></div><div className="scan-line" /></div></section>
  <div className="section-heading"><div><p className="eyebrow">SİSTEM ÖZETİ</p><h3>Bugünün görünümü</h3></div><span className="updated"><span className="dot green" /> Son güncelleme: şimdi</span></div>
  <section className="stat-grid"><Stat label="Kullanılabilir modeller" value="1" note="Demo modeli aktif" icon={<Sparkles size={18} />} /><Stat label="Hazır deney sonucu" value="—" note="Veri bekleniyor" icon={<BarChart3 size={18} />} /><Stat label="En iyi doğrulanmış F1" value="—" note="Metrik bulunamadı" icon={<Activity size={18} />} /><Stat label="API durumu" value="Aktif" note="Bağlantı sağlıklı" icon={<CheckCircle2 size={18} />} good /></section>
  <section className="lower-grid"><div className="panel chart-panel"><div className="panel-head"><div><p className="eyebrow">PERFORMANS</p><h3>Model karşılaştırması</h3></div><span className="empty-tag">Sonuç bekleniyor</span></div><div className="empty-chart"><BarChart3 size={30} /><p>Doğrulanmış deney sonuçları eklendiğinde<br />model performans grafiği burada görünecek.</p></div></div><div className="panel"><div className="panel-head"><div><p className="eyebrow">ÇALIŞMA MODU</p><h3>Demo ortamı</h3></div><span className="tag amber">● Demo</span></div><div className="mode-card"><div className="shield"><ShieldCheck size={22} /></div><div><strong>Deterministik fixture</strong><p>Model ağırlıkları olmadan arayüz ve API akışını test edin.</p></div></div><div className="notice"><AlertTriangle size={16} /><span>Demo çıktıları araştırma metriği veya güvenlik garantisi değildir.</span></div></div></section>
</> }

function Stat({ label, value, note, icon, good }: { label: string; value: string; note: string; icon: React.ReactNode; good?: boolean }) { return <div className="stat"><div className="stat-icon">{icon}</div><p>{label}</p><strong className={good ? "success" : ""}>{value}</strong><small>{note}</small></div> }

function Analysis({ channel, setChannel, subject, setSubject, message, setMessage, analyze, loading, result, error }: any) { return <section className="analysis-layout"><div className="panel form-panel"><div className="panel-head"><div><p className="eyebrow">YENİ ANALİZ</p><h3>Mesajınızı inceleyin</h3></div><span className="tag blue-tag">Mock adapter</span></div><div className="field"><label>Kanal</label><div className="segmented"><button className={channel === "sms" ? "selected" : ""} onClick={() => setChannel("sms")}>SMS</button><button className={channel === "email" ? "selected" : ""} onClick={() => setChannel("email")}>E-posta</button></div></div>{channel === "email" && <div className="field"><label htmlFor="subject">Konu <small>(isteğe bağlı)</small></label><input id="subject" value={subject} onChange={(e: any) => setSubject(e.target.value)} placeholder="E-posta konusu" /></div>}<div className="field"><label htmlFor="message">Mesaj metni</label><textarea id="message" value={message} onChange={(e: any) => setMessage(e.target.value)} placeholder="Analiz etmek istediğiniz mesajı buraya yazın..." rows={9} /><small className="counter">{message.length} / 10.000</small></div><button className="primary full" onClick={analyze} disabled={loading}>{loading ? "Analiz ediliyor…" : "Mesajı analiz et"}<ChevronRight size={17} /></button><p className="privacy"><ShieldCheck size={14} /> Mesajınız kalıcı olarak saklanmaz.</p>{error && <div className="error"><AlertTriangle size={17} />{error}</div>}</div><div className="result-column">{result ? <div className={result.tahmin === 1 ? "result danger" : "result safe"}><div className="result-icon">{result.tahmin === 1 ? <AlertTriangle size={25} /> : <CheckCircle2 size={25} />}</div><p className="eyebrow">ANALİZ SONUCU</p><h2>{result.tahmin === 1 ? "Oltalama şüphesi" : "Meşru mesaj"}</h2><p className="result-copy">{result.tahmin === 1 ? "Mesajda şüpheli davranış göstergeleri bulundu." : "Demo modeli belirgin bir oltalama göstergesi bulmadı."}</p><div className="result-meta"><span>Model <strong>{result.model}</strong></span><span>Skor <strong>{result.olasilik ?? "—"}</strong></span><span>Süre <strong>{result.sure_ms ?? "—"} ms</strong></span></div><div className="normalized"><small>NORMALİZE EDİLMİŞ MESAJ</small><p>{result.normalize_metin}</p></div><div className="notice"><AlertTriangle size={16} />{result.uyari}</div></div> : <div className="result-empty"><div className="empty-circle"><FileSearch size={27} /></div><h3>Analiz sonucu burada görünecek</h3><p>Bir mesaj girin ve analiz başlatın. Sonuçlar açıklama bilgileriyle birlikte gösterilir.</p></div>}</div></section> }

function Empty({ section }: { section: string }) { return <div className="empty-page"><div className="empty-circle"><Activity size={28} /></div><h2>{section}</h2><p>Bu ekran için doğrulanmış ekip çıktıları bekleniyor. Demo uygulamasında gerçek olmayan metrik veya açıklama gösterilmiyor.</p><span className="tag amber">Veri bekleniyor</span></div> }
