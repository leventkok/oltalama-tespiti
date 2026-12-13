# Vercel dağıtım kontrol listesi

## Vercel Project Settings

Vercel projesinin **Root Directory** değeri `apps/web` olmalıdır.

- Framework Preset: Next.js
- Build Command: `npm run build`
- Install Command: `npm ci`
- Node.js: Vercel’in güncel LTS sürümü

Production environment variable:

```env
NEXT_PUBLIC_API_BASE=https://oltalama-tespiti-api.onrender.com
```

`NEXT_PUBLIC_` değişkenleri tarayıcıya gönderilir; bu nedenle buraya API anahtarı veya gizli bilgi yazmayın.

## Render API CORS

Render servisinde `CORS_ORIGINS` değişkenini Vercel alan adınızla ayarlayın:

```env
CORS_ORIGINS=https://<proje>.vercel.app,http://localhost:3000
```

Preview deployment kullanacaksanız ilgili preview origin'lerini de virgülle ekleyin. API wildcard CORS kullanmaz.

## Yayın öncesi doğrulama

```powershell
cd apps\web
npm ci
npm run build
npm audit --audit-level=moderate
```

Tarayıcı kontrolleri:

- `https://<proje>.vercel.app` açılıyor mu?
- Mesaj analizi gerçek API’ye gidiyor mu?
- E-posta ve SMS kanalları çalışıyor mu?
- Boş mesaj ve zaman aşımı hataları kullanıcıya güvenli gösteriliyor mu?
- Sayfa response header'larında CSP, HSTS, `X-Content-Type-Options` ve `X-Frame-Options` var mı?
- Demo mesajlarındaki linkler tıklanabilir veya otomatik açılır değil mi?

## Git güvenliği

`.env.local` repoya commit edilmemelidir. Yerel dosya daha önce izlendiyse push öncesi:

```powershell
git rm --cached apps/web/.env.local
```

Dosyayı silmeden Git takibinden çıkarır; Vercel değişkenleri Vercel panelinden yönetilir.
