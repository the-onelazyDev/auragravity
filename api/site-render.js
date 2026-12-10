const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

function esc(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function sanitizeSlug(raw) {
  return String(raw || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9-]/g, '')
    .replace(/^-+|-+$/g, '')
    .slice(0, 32);
}

// Pure JS QR Code Matrix Encoder (zero external requests, reused from AuraInvite)
const QR = (() => {
  const EXP = new Uint8Array(512);
  const LOG = new Uint8Array(256);
  let v = 1;
  for (let i = 0; i < 255; i++) {
    EXP[i] = v;
    LOG[v] = i;
    v <<= 1;
    if (v & 0x100) v ^= 0x11d;
  }
  for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
  const mul = (a, b) => (a && b ? EXP[LOG[a] + LOG[b]] : 0);
  function rsPoly(ecLen) {
    let p = [1];
    for (let i = 0; i < ecLen; i++) {
      const np = new Array(p.length + 1).fill(0);
      for (let j = 0; j < p.length; j++) {
        np[j] ^= p[j];
        np[j + 1] ^= mul(p[j], EXP[i]);
      }
      p = np;
    }
    return p;
  }
  function rsRem(data, ecLen) {
    const gen = rsPoly(ecLen);
    const res = data.concat(new Array(ecLen).fill(0));
    for (let i = 0; i < data.length; i++) {
      const c = res[i];
      if (c) for (let j = 0; j < gen.length; j++) res[i + j] ^= mul(gen[j], c);
    }
    return res.slice(data.length);
  }
  const VERS = [
    null,
    [1, 19, 7, 1, []],
    [2, 34, 10, 1, [6, 18]],
    [3, 55, 15, 1, [6, 22]],
    [4, 80, 20, 1, [6, 26]],
    [5, 108, 26, 1, [6, 30]],
    [6, 136, 18, 2, [6, 34]],
    [7, 156, 20, 2, [6, 22, 38]],
    [8, 194, 24, 2, [6, 24, 42]],
    [9, 232, 30, 2, [6, 26, 46]],
    [10, 274, 18, 4, [6, 28, 50]],
  ];
  function encode(text) {
    const bytes = [...Buffer.from(String(text || 'https://auragravity.in'), 'utf8')];
    let vInfo = VERS[10];
    for (let i = 1; i < VERS.length; i++) {
      const overhead = i < 10 ? 2 : 3;
      if (bytes.length + overhead <= VERS[i][1]) {
        vInfo = VERS[i];
        break;
      }
    }
    const [ver, totalData, ecPerBlock, blocks, aligns] = vInfo;
    const size = 17 + ver * 4;
    const bits = [];
    const pushBits = (val, len) => {
      for (let i = len - 1; i >= 0; i--) bits.push((val >> i) & 1);
    };
    pushBits(0b0100, 4);
    const maxBytes = totalData - (ver < 10 ? 2 : 3);
    pushBits(Math.min(bytes.length, maxBytes), ver < 10 ? 8 : 16);
    for (let i = 0; i < Math.min(bytes.length, maxBytes); i++) pushBits(bytes[i], 8);
    for (let i = 0; i < 4 && bits.length < totalData * 8; i++) bits.push(0);
    while (bits.length % 8 !== 0) bits.push(0);
    let padToggle = 0;
    while (bits.length < totalData * 8) {
      pushBits(padToggle % 2 === 0 ? 0xec : 0x11, 8);
      padToggle++;
    }
    const codewords = [];
    for (let i = 0; i < bits.length; i += 8) {
      let b = 0;
      for (let k = 0; k < 8; k++) b = (b << 1) | bits[i + k];
      codewords.push(b);
    }
    const baseLen = Math.floor(totalData / blocks);
    const extra = totalData % blocks;
    const dataBlocks = [];
    const ecBlocks = [];
    let pos = 0;
    for (let b = 0; b < blocks; b++) {
      const blen = baseLen + (b >= blocks - extra ? 1 : 0);
      const slice = codewords.slice(pos, pos + blen);
      pos += blen;
      dataBlocks.push(slice);
      ecBlocks.push(rsRem(slice, ecPerBlock));
    }
    const finalBytes = [];
    const maxD = Math.max(...dataBlocks.map((d) => d.length));
    for (let i = 0; i < maxD; i++) for (const d of dataBlocks) if (i < d.length) finalBytes.push(d[i]);
    for (let i = 0; i < ecPerBlock; i++) for (const e of ecBlocks) if (i < e.length) finalBytes.push(e[i]);

    const mat = Array.from({ length: size }, () => new Array(size).fill(null));
    const isFn = Array.from({ length: size }, () => new Array(size).fill(false));
    const setFn = (r, c, val) => {
      if (r >= 0 && r < size && c >= 0 && c < size) {
        mat[r][c] = val;
        isFn[r][c] = true;
      }
    };
    function placeFinder(r0, c0) {
      for (let dr = -1; dr <= 7; dr++) {
        for (let dc = -1; dc <= 7; dc++) {
          const rr = r0 + dr;
          const cc = c0 + dc;
          if (rr < 0 || rr >= size || cc < 0 || cc >= size) continue;
          const on =
            dr >= 0 &&
            dr <= 6 &&
            dc >= 0 &&
            dc <= 6 &&
            (dr === 0 || dr === 6 || dc === 0 || dc === 6 || (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4));
          setFn(rr, cc, on);
        }
      }
    }
    placeFinder(0, 0);
    placeFinder(0, size - 7);
    placeFinder(size - 7, 0);
    for (const ar of aligns) {
      for (const ac of aligns) {
        if (mat[ar][ac] !== null) continue;
        for (let dr = -2; dr <= 2; dr++) {
          for (let dc = -2; dc <= 2; dc++) {
            setFn(ar + dr, ac + dc, Math.abs(dr) === 2 || Math.abs(dc) === 2 || (dr === 0 && dc === 0));
          }
        }
      }
    }
    for (let i = 8; i < size - 8; i++) {
      if (!isFn[6][i]) setFn(6, i, i % 2 === 0);
      if (!isFn[i][6]) setFn(i, 6, i % 2 === 0);
    }
    setFn(size - 8, 8, true);
    for (let i = 0; i < 9; i++) {
      if (!isFn[8][i]) setFn(8, i, false);
      if (!isFn[i][8]) setFn(i, 8, false);
    }
    for (let i = 0; i < 8; i++) {
      if (!isFn[8][size - 1 - i]) setFn(8, size - 1 - i, false);
      if (!isFn[size - 1 - i][8]) setFn(size - 1 - i, 8, false);
    }
    if (ver >= 7) {
      let d = ver;
      for (let i = 0; i < 12; i++) d = (d << 1) ^ ((d >> 11) & 1 ? 0x1f25 : 0);
      const vBits = (ver << 12) | d;
      for (let i = 0; i < 18; i++) {
        const bit = ((vBits >> i) & 1) === 1;
        setFn(Math.floor(i / 3), size - 11 + (i % 3), bit);
        setFn(size - 11 + (i % 3), Math.floor(i / 3), bit);
      }
    }
    const stream = [];
    for (const b of finalBytes) for (let i = 7; i >= 0; i--) stream.push((b >> i) & 1);
    let idx = 0;
    let up = true;
    for (let c = size - 1; c > 0; c -= 2) {
      if (c === 6) c--;
      for (let step = 0; step < size; step++) {
        const r = up ? size - 1 - step : step;
        for (let dc = 0; dc < 2; dc++) {
          const cc = c - dc;
          if (!isFn[r][cc]) {
            const raw = idx < stream.length ? stream[idx++] : 0;
            mat[r][cc] = raw ^ ((r + cc) % 2 === 0 ? 1 : 0) ? true : false;
          }
        }
      }
      up = !up;
    }
    const fmt = 0x77c4;
    const fCoords1 = [[8,0],[8,1],[8,2],[8,3],[8,4],[8,5],[8,7],[8,8],[7,8],[5,8],[4,8],[3,8],[2,8],[1,8],[0,8]];
    const fCoords2 = [[size-1,8],[size-2,8],[size-3,8],[size-4,8],[size-5,8],[size-6,8],[size-7,8],[8,size-8],[8,size-7],[8,size-6],[8,size-5],[8,size-4],[8,size-3],[8,size-2],[8,size-1]];
    for (let i = 0; i < 15; i++) {
      const bit = ((fmt >> (14 - i)) & 1) === 1;
      mat[fCoords1[i][0]][fCoords1[i][1]] = bit;
      mat[fCoords2[i][0]][fCoords2[i][1]] = bit;
    }
    return mat;
  }
  function toSvg(text) {
    const mat = encode(text);
    const n = mat.length;
    let paths = '';
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (mat[r][c]) paths += `M${c + 2},${r + 2}h1v1h-1z`;
    return `<svg viewBox="0 0 ${n + 4} ${n + 4}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg"><rect width="${n + 4}" height="${n + 4}" fill="#ffffff"/><path d="${paths}" fill="#0f172a"/></svg>`;
  }
  return { toSvg };
})();

const FREE_THEMES = {
  ivory: {
    bg: '#FFFDF8', fg: '#1C1917', muted: '#57534E', accent: '#B45309', soft: '#FEF3C7', border: '#E7DEC8',
    heroBg: 'linear-gradient(135deg, #1C1917 0%, #44403C 100%)', heroFg: '#FFFFFF', font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif"
  },
  slate: {
    bg: '#F8FAFC', fg: '#0F172A', muted: '#475569', accent: '#1D4ED8', soft: '#DBEAFE', border: '#CBD5E1',
    heroBg: 'linear-gradient(135deg, #0F172A 0%, #334155 100%)', heroFg: '#FFFFFF', font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif"
  },
  emerald: {
    bg: '#F4FBF7', fg: '#064E3B', muted: '#374151', accent: '#047857', soft: '#D1FAE5', border: '#A7F3D0',
    heroBg: 'linear-gradient(135deg, #022C22 0%, #065F46 100%)', heroFg: '#FFFFFF', font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif"
  }
};

const PRO_THEMES = {
  obsidian: {
    bg: '#FAF9F6', fg: '#0F172A', muted: '#475569', accent: '#D97706', soft: '#FEF3C7', border: '#E2E8F0',
    heroBg: 'linear-gradient(135deg, #09090B 0%, #27272A 100%)', heroFg: '#FDE68A', font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif"
  },
  marble: {
    bg: '#FAF7F5', fg: '#271219', muted: '#6B4F57', accent: '#881337', soft: '#FFE4E6', border: '#F3D4DA',
    heroBg: 'linear-gradient(135deg, #4C0519 0%, #881337 100%)', heroFg: '#FFF1F2', font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif"
  },
  sapphire: {
    bg: '#F4F7FC', fg: '#0F172A', muted: '#475569', accent: '#1D4ED8', soft: '#DBEAFE', border: '#BFDBFE',
    heroBg: 'linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%)', heroFg: '#FFFFFF', font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif"
  },
  saffron: {
    bg: '#FFFBF2', fg: '#291507', muted: '#6D4C3D', accent: '#C2410C', soft: '#FFEDD5', border: '#FED7AA',
    heroBg: 'linear-gradient(135deg, #7C2D12 0%, #C2410C 100%)', heroFg: '#FFFBEB', font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif"
  }
};

function initials(txt) {
  const parts = String(txt || 'AG').trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return 'AG';
  return (parts[0][0] + (parts[1] ? parts[1][0] : '')).toUpperCase();
}

function waClean(num) {
  const d = String(num || '').replace(/[^0-9]/g, '');
  return d.length === 10 ? '91' + d : d;
}

function renderStatusShell({ title, eyebrow, heading, desc, ctaText, ctaHref, secondaryText, secondaryHref }) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${esc(title)}</title>
  <link rel="icon" type="image/svg+xml" href="https://auragravity.in/favicon.svg" />
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;700;800&family=Playfair+Display:wght@700;800&display=swap" rel="stylesheet" />
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 20px; background: #F6F4EF; color: #171717; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; }
    .box { max-width: 480px; width: 100%; background: #FFFFFF; border: 1px solid #E5DFD3; border-radius: 24px; padding: 30px 24px; text-align: center; box-shadow: 0 24px 60px rgba(17,24,39,0.08); }
    .pill { display: inline-block; padding: 5px 12px; border-radius: 999px; background: #FFEDD5; color: #9A3412; border: 1px solid #FDBA74; font-size: 11px; font-weight: 800; letter-spacing: 0.05em; text-transform: uppercase; }
    h1 { font-family: 'Playfair Display', Georgia, serif; font-size: 28px; margin: 14px 0 10px; line-height: 1.18; }
    p { color: #57534E; font-size: 14.5px; line-height: 1.55; margin: 0 0 20px; }
    .btn { display: inline-block; width: 100%; padding: 13px 18px; border-radius: 999px; background: linear-gradient(135deg, #C2410C, #9A3412); color: #fff; text-decoration: none; font-weight: 800; font-size: 14.5px; }
    .sub { display: inline-block; margin-top: 12px; color: #57534E; font-size: 13px; font-weight: 700; text-decoration: underline; }
  </style>
</head>
<body>
  <main class="box">
    <span class="pill">${esc(eyebrow)}</span>
    <h1>${esc(heading)}</h1>
    <p>${esc(desc)}</p>
    <a class="btn" href="${esc(ctaHref)}">${esc(ctaText)}</a>
    ${secondaryText ? `<a class="sub" href="${esc(secondaryHref)}">${esc(secondaryText)}</a>` : ''}
  </main>
</body>
</html>`;
}

function renderLiveSiteHtml(site) {
  const slug = sanitizeSlug(site.slug) || 'aurasite';
  const p = site.payload && typeof site.payload === 'object' ? site.payload : {};
  const feats = new Set(Array.isArray(site.active_features) ? site.active_features : []);

  const hasCatalog = feats.has('catalog');
  const hasUpi = feats.has('upi_qr');
  const hasLead = feats.has('lead_form');
  const hasProBrand = feats.has('pro_brand');

  // Strict server-side theme gating: Pro themes require 'pro_brand'
  const requestedTheme = String(p.theme || 'ivory').toLowerCase();
  const theme = hasProBrand
    ? (PRO_THEMES[requestedTheme] || FREE_THEMES[requestedTheme] || FREE_THEMES.ivory)
    : (FREE_THEMES[requestedTheme] || FREE_THEMES.ivory);

  const isHi = p.lang === 'hi';
  const biz = cleanText(p.biz, slug.toUpperCase());
  const name = cleanText(p.name, biz);
  const role = cleanText(p.role, '');
  const city = cleanText(p.city, 'India');
  const tag = cleanText(p.tag, '');
  const phone = cleanText(p.phone, '');
  const waRaw = cleanText(p.wa || phone, '');
  const waNum = waClean(waRaw);
  const email = cleanText(p.email, '');
  const hours = cleanText(p.hours, '');
  const upi = cleanText(p.upi, '');
  const insta = cleanText(p.insta, '');
  const liveUrl = `https://${slug}.auragravity.in`;
  const mapDest = String(p.mapUrl || '').trim() || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([biz, city].filter(Boolean).join(', '))}`;

  const t = isHi
    ? {
        verified: '✓ सत्यापित बिजनेस वेबसाइट',
        navSrv: 'सेवाएं',
        navPay: 'UPI भुगतान',
        navLead: 'पूछताछ',
        call: 'कॉल करें',
        wa: 'व्हाट्सऐप',
        map: 'लोकेशन',
        vcf: 'सेव (.vcf)',
        srvHead: 'प्रमुख सेवाएं एवं प्रोडक्ट्स',
        tapEnq: 'व्हाट्सऐप पूछताछ',
        enqBtn: 'पूछें →',
        payQr: 'स्कैन व भुगतान (UPI)',
        payAppBtn: 'UPI ऐप से भुगतान',
        copyUpi: 'UPI कॉपी करें',
        callNow: '📞 कॉल करें',
        waNow: '💬 व्हाट्सऐप',
        leadHead: 'फ्री कॉल-बैक / पूछताछ फॉर्म',
        leadName: 'आपका नाम',
        leadPhone: 'मोबाइल / व्हाट्सऐप नंबर',
        leadMsg: 'आपको क्या जानकारी चाहिए?',
        leadBtn: 'रिक्वेस्ट भेजें →',
        leadOk: '✅ धन्यवाद! आपकी जानकारी बिजनेस को भेज दी गई है।',
        shareQr: 'यह वेबसाइट शेयर करें',
        waShare: 'व्हाट्सऐप पर भेजें',
        viral: '<strong>AuraGravity.in</strong> पर बनी वेबसाइट • ₹99/माह से अपनी वेबसाइट बनाएं →',
        swLead: 'कस्टम सॉफ्टवेयर, बिलिंग POS या CRM चाहिए? → AuraGravity सॉफ्टवेयर देखें',
      }
    : {
        verified: '✓ Verified Business Website',
        navSrv: 'Services',
        navPay: 'UPI Pay',
        navLead: 'Enquiry',
        call: 'Call',
        wa: 'WhatsApp',
        map: 'Maps',
        vcf: 'Save .vcf',
        srvHead: 'Products & Services',
        tapEnq: 'Tap to WhatsApp',
        enqBtn: 'Enquire →',
        payQr: 'Scan & Pay (UPI)',
        payAppBtn: 'Pay via UPI App',
        copyUpi: 'Copy UPI ID',
        callNow: '📞 Call Now',
        waNow: '💬 WhatsApp',
        leadHead: 'Request a Callback / Inquiry',
        leadName: 'Your Name',
        leadPhone: 'Phone / WhatsApp Number',
        leadMsg: 'How can we help you?',
        leadBtn: 'Send Inquiry →',
        leadOk: '✅ Thank you! Your inquiry has been sent to the owner.',
        shareQr: 'Share This Website',
        waShare: 'Share on WhatsApp',
        viral: 'Powered by <strong>AuraGravity.in</strong> • Launch your site from ₹99/mo →',
        swLead: 'Need custom Showroom POS, CRM or ERP? → Explore AuraGravity Software',
      };

  const photo = /^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}$/i.test(String(p.photoData || ''))
    ? String(p.photoData)
    : '';
  const avatarHtml = photo
    ? `<img src="${photo}" alt="${esc(biz)}" />`
    : esc(initials(biz || name));

  const services = Array.isArray(p.services) ? p.services.slice(0, 8) : [];
  const catalogSection = hasCatalog && services.length
    ? `
      <section class="card-sec" id="secCatalog">
        <div class="sec-h"><span>${esc(t.srvHead)}</span><span class="sec-sub">${esc(t.tapEnq)}</span></div>
        <div class="srv-list">
          ${services
            .map((s) => {
              const title = cleanText(s && s.title, '');
              if (!title) return '';
              const price = cleanText(s && s.price, '');
              const sPhoto = /^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,120000}$/i.test(String((s && s.photo) || ''))
                ? `<img class="srv-thumb" src="${s.photo}" alt="${esc(title)}" />`
                : '';
              const waMsg = `Hi, I am interested in "${title}"${price ? ` (${price})` : ''} via ${liveUrl}`;
              const waHref = waNum ? `https://wa.me/${waNum}?text=${encodeURIComponent(waMsg)}` : '#';
              return `
                <div class="srv-item">
                  <div class="srv-left">
                    ${sPhoto}
                    <div>
                      <div class="srv-title">${esc(title)}</div>
                      ${price ? `<div class="srv-price">${esc(price)}</div>` : ''}
                    </div>
                  </div>
                  ${waNum ? `<a class="srv-btn" target="_blank" rel="noopener" href="${esc(waHref)}">${esc(t.enqBtn)}</a>` : ''}
                </div>`;
            })
            .join('')}
        </div>
      </section>`
    : '';

  const upiUri = `upi://pay?pa=${encodeURIComponent(upi)}&pn=${encodeURIComponent(biz)}&cu=INR`;
  const upiSection = hasUpi && upi
    ? `
      <section class="qr-card" id="secUpiQr">
        <div class="qr-title">${esc(t.payQr)}</div>
        <div class="qr-svg">${QR.toSvg(upiUri)}</div>
        <div class="qr-meta">${esc(upi)}</div>
        <div class="qr-actions">
          <a class="qr-btn primary" id="payUpiAppBtn" href="${esc(upiUri)}">${esc(t.payAppBtn)}</a>
          <button type="button" class="qr-btn" id="copyUpiBtn" data-upi="${esc(upi)}">${esc(t.copyUpi)}</button>
        </div>
      </section>`
    : '';

  const shareSection = `
      <section class="qr-card" id="secShareQr">
        <div class="qr-title">${esc(t.shareQr)}</div>
        <div class="qr-svg">${QR.toSvg(liveUrl)}</div>
        <div class="qr-meta">${esc(slug)}.auragravity.in</div>
        <a class="qr-btn" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(`${biz} — ${liveUrl}`)}">${esc(t.waShare)}</a>
      </section>`;

  const leadSection = hasLead
    ? `
      <section class="card-sec" id="secLeadForm">
        <div class="sec-h"><span>${esc(t.leadHead)}</span></div>
        <form id="visitorLeadForm" class="lead-form">
          <input type="text" id="leadName" required placeholder="${esc(t.leadName)}" />
          <input type="tel" id="leadPhone" required placeholder="${esc(t.leadPhone)}" />
          <textarea id="leadMsg" rows="2" placeholder="${esc(t.leadMsg)}"></textarea>
          <button type="submit" class="lead-submit" id="leadSubmitBtn">${esc(t.leadBtn)}</button>
          <div id="leadStatus" class="lead-status hidden"></div>
        </form>
      </section>`
    : '';

  const brandingFooter = hasProBrand
    ? ''
    : `
      <footer class="site-footer" id="siteBrandingFooter">
        <a class="viral-cta" href="https://auragravity.in/sites">${t.viral}</a>
        <a class="sw-cta" href="https://auragravity.in/software">${esc(t.swLead)}</a>
      </footer>`;

  const telHref = phone ? `tel:${phone.replace(/\s+/g, '')}` : '#';
  const waDirectHref = waNum ? `https://wa.me/${waNum}?text=${encodeURIComponent('Hi, visiting ' + liveUrl)}` : '#';
  const shareQrSvg = QR.toSvg(liveUrl);
  const bottomPairCount = (hasUpi && upi ? 1 : 0) + (hasLead ? 1 : 0);
  const ogDesc = [role, city, tag].filter(Boolean).join(' • ') || `${biz} official digital card & mini-website.`;
  const vcfData = {
    fn: name || biz,
    org: biz,
    title: role,
    tel: phone,
    email,
    url: liveUrl,
    adr: city,
    slug,
  };

  return `<!doctype html>
<html lang="${isHi ? 'hi' : 'en'}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="${theme.accent}" />
  <title>${esc(biz)} — ${esc(city)} | ${esc(slug)}.auragravity.in</title>
  <meta name="description" content="${esc(ogDesc)}" />
  <meta property="og:title" content="${esc(biz)}" />
  <meta property="og:description" content="${esc(ogDesc)}" />
  <meta property="og:url" content="${esc(liveUrl)}" />
  <link rel="icon" type="image/svg+xml" href="https://auragravity.in/favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: ${theme.bg};
      --fg: ${theme.fg};
      --muted: ${theme.muted};
      --accent: ${theme.accent};
      --soft: ${theme.soft};
      --border: ${theme.border};
      --hero-bg: ${theme.heroBg};
      --hero-fg: ${theme.heroFg};
      --head-font: ${theme.font};
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    html { scroll-behavior: smooth; }
    html, body { margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: 'Plus Jakarta Sans', 'Noto Sans Devanagari', system-ui, sans-serif; overflow-x: hidden; }
    a { color: inherit; text-decoration: none; }
    a, button, input, textarea { touch-action: manipulation; }

    .desktop-nav {
      display: none; position: sticky; top: 0; z-index: 50;
      background: rgba(255, 255, 255, 0.94); backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }
    .dnav-inner {
      max-width: 1120px; margin: 0 auto; padding: 10px 24px;
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
    }
    .dnav-brand { display: inline-flex; align-items: center; gap: 10px; font-weight: 800; font-size: 15px; min-width: 0; }
    .dnav-logo {
      width: 34px; height: 34px; border-radius: 50%; background: var(--hero-bg); color: var(--hero-fg);
      display: grid; place-items: center; font-size: 13px; font-weight: 800; overflow: hidden; flex-shrink: 0;
    }
    .dnav-logo img { width: 100%; height: 100%; object-fit: cover; }
    .dnav-links { display: flex; align-items: center; gap: 18px; font-size: 13.5px; font-weight: 700; color: var(--muted); }
    .dnav-links a:hover { color: var(--accent); }
    .dnav-ctas { display: flex; align-items: center; gap: 8px; }
    .dnav-btn {
      padding: 8px 13px; border-radius: 999px; border: 1px solid var(--border); background: #FFFFFF;
      font-size: 12.5px; font-weight: 800; color: var(--fg); cursor: pointer; white-space: nowrap;
    }
    .dnav-btn.wa { background: #16A34A; color: #FFFFFF; border-color: #16A34A; }

    .hero { background: var(--hero-bg); color: var(--hero-fg); padding: 26px 18px 22px; }
    .hero-inner { max-width: 1120px; margin: 0 auto; text-align: center; }
    .hero-side-card { display: none; }
    .desktop-hero-ctas { display: none; }
    .verified {
      display: inline-block; font-size: 10.5px; font-weight: 800; letter-spacing: 0.05em; text-transform: uppercase;
      background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.28); padding: 4px 11px; border-radius: 999px; margin-bottom: 12px;
    }
    .avatar {
      width: 86px; height: 86px; border-radius: 50%; margin: 0 auto 12px;
      border: 3px solid rgba(255,255,255,0.85); background: rgba(255,255,255,0.14);
      display: grid; place-items: center; font-family: var(--head-font); font-size: 28px; font-weight: 800; overflow: hidden;
    }
    .avatar img { width: 100%; height: 100%; object-fit: cover; }
    h1 { margin: 0; font-family: var(--head-font); font-size: clamp(22px, 4.5vw, 40px); font-weight: 800; line-height: 1.15; overflow-wrap: anywhere; }
    .person { margin-top: 6px; font-size: 14px; font-weight: 700; opacity: 0.92; overflow-wrap: anywhere; }
    .tagline { margin-top: 8px; font-size: 13.5px; opacity: 0.86; line-height: 1.5; max-width: 620px; overflow-wrap: anywhere; }
    .chips { margin-top: 14px; display: flex; flex-wrap: wrap; justify-content: center; gap: 7px; font-size: 11.5px; font-weight: 700; }
    .chips span { background: rgba(255,255,255,0.15); padding: 5px 11px; border-radius: 999px; max-width: 100%; overflow-wrap: anywhere; }

    .site-container { max-width: 1120px; margin: 0 auto; padding: 16px; display: flex; flex-direction: column; gap: 16px; }
    .dock { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
    .dock-btn {
      min-height: 44px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
      background: #FFFFFF; border: 1px solid var(--border); border-radius: 13px; padding: 10px 4px;
      font-size: 11px; font-weight: 800; color: var(--fg); cursor: pointer; text-align: center;
    }
    .dock-btn.wa { background: #ECFDF5; border-color: #A7F3D0; color: #065F46; }
    .dock-btn .ico { font-size: 17px; }

    .card-sec { background: #FFFFFF; border: 1px solid var(--border); border-radius: 18px; padding: 16px; display: flex; flex-direction: column; gap: 12px; box-shadow: 0 6px 20px rgba(15,23,42,0.04); }
    .sec-h { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.07em; color: var(--accent); }
    .sec-sub { font-size: 10.5px; opacity: 0.8; }
    .srv-list { display: flex; flex-direction: column; gap: 10px; }
    .srv-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px; border-radius: 13px; background: var(--bg); border: 1px solid var(--border); }
    .srv-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
    .srv-thumb { width: 48px; height: 48px; border-radius: 10px; object-fit: cover; flex-shrink: 0; border: 1px solid var(--border); }
    .srv-title { font-size: 13.5px; font-weight: 700; color: var(--fg); line-height: 1.35; overflow-wrap: anywhere; }
    .srv-price { font-size: 12px; font-weight: 800; color: var(--accent); margin-top: 3px; }
    .srv-btn {
      flex-shrink: 0; min-height: 44px; display: inline-flex; align-items: center; justify-content: center;
      padding: 8px 13px; border-radius: 10px; background: #DCFCE7; color: #166534; border: 1px solid #86EFAC;
      font-size: 12px; font-weight: 800; white-space: nowrap;
    }

    .bottom-grid { display: flex; flex-direction: column; gap: 14px; }
    .qr-pair { display: grid; grid-template-columns: ${hasUpi && upi ? '1fr 1fr' : '1fr'}; gap: 12px; }
    .qr-card { background: #FFFFFF; border: 1px solid var(--border); border-radius: 18px; padding: 16px 12px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px; box-shadow: 0 6px 20px rgba(15,23,42,0.04); }
    .qr-title { font-size: 12px; font-weight: 800; color: var(--fg); }
    .qr-svg svg { width: 108px; height: 108px; border: 1px solid #E2E8F0; border-radius: 10px; padding: 4px; background: #fff; display: block; }
    .qr-meta { font-size: 11px; color: var(--muted); font-weight: 700; word-break: break-all; }
    .qr-actions { display: flex; flex-direction: column; gap: 6px; width: 100%; max-width: 240px; }
    .qr-btn {
      min-height: 44px; display: inline-flex; align-items: center; justify-content: center; width: 100%;
      border: 1px solid var(--border); background: var(--bg); color: var(--fg); border-radius: 10px;
      padding: 8px 12px; font-size: 12px; font-weight: 800; cursor: pointer;
    }
    .qr-btn.primary { background: var(--hero-bg); color: var(--hero-fg); border-color: transparent; }

    .lead-form { display: flex; flex-direction: column; gap: 9px; }
    .lead-form input, .lead-form textarea {
      width: 100%; border: 1px solid var(--border); background: var(--bg); color: var(--fg);
      border-radius: 11px; padding: 10px 12px; font-family: inherit; font-size: 14px; font-weight: 600;
    }
    .lead-submit { min-height: 44px; border: none; border-radius: 11px; padding: 11px; background: var(--hero-bg); color: var(--hero-fg); font-family: inherit; font-size: 14px; font-weight: 800; cursor: pointer; }
    .lead-status { font-size: 12.5px; font-weight: 700; color: #166534; background: #DCFCE7; border-radius: 8px; padding: 8px 10px; }
    .hidden { display: none !important; }
    .site-footer { border-top: 1px dashed var(--border); padding-top: 14px; display: flex; flex-direction: column; gap: 8px; text-align: center; }
    .viral-cta { font-size: 12px; font-weight: 700; color: var(--muted); }
    .sw-cta { display: inline-block; margin: 0 auto; padding: 10px 16px; border-radius: 12px; background: var(--soft); color: var(--fg); border: 1px solid var(--border); font-size: 12px; font-weight: 800; }
    .manage-bar { text-align: center; font-size: 12px; color: var(--muted); font-weight: 700; padding-bottom: 12px; }
    .manage-bar a { text-decoration: underline; }
    .mobile-sticky-bar { display: none; }

    @media (min-width: 768px) {
      .desktop-nav { display: block; }
      .dock { display: none; }
      .hero { padding: 40px 24px; }
      .site-container { padding: 28px 24px 48px; gap: 22px; }
      .srv-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; }
      .srv-item { flex-direction: column; align-items: stretch; justify-content: space-between; padding: 14px; }
      .srv-btn { width: 100%; }
      .desktop-hero-ctas { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; justify-content: center; }
      .dh-btn {
        min-height: 44px; padding: 10px 18px; border-radius: 999px; font-size: 13.5px; font-weight: 800;
        display: inline-flex; align-items: center; gap: 6px; border: 1px solid rgba(255,255,255,0.28);
        background: rgba(255,255,255,0.14); color: var(--hero-fg); cursor: pointer;
      }
      .dh-btn.wa { background: #16A34A; color: #FFFFFF; border-color: #16A34A; }
    }
    @media (min-width: 900px) {
      .hero-inner {
        display: grid; grid-template-columns: 1.25fr 0.75fr; gap: 36px; align-items: center; text-align: left;
      }
      .hero-main .avatar { display: none; }
      .chips, .desktop-hero-ctas { justify-content: flex-start; }
      .hero-side-card {
        display: flex; flex-direction: column; align-items: center; text-align: center; gap: 10px;
        background: rgba(255,255,255,0.11); border: 1px solid rgba(255,255,255,0.24);
        border-radius: 22px; padding: 20px; backdrop-filter: blur(8px);
      }
      .hero-side-qr svg { width: 108px; height: 108px; border-radius: 10px; padding: 4px; background: #FFFFFF; display: block; }
      .hero-side-domain { font-size: 12px; font-weight: 800; letter-spacing: 0.02em; background: rgba(0,0,0,0.24); padding: 5px 12px; border-radius: 999px; }
      .bottom-grid {
        display: grid;
        grid-template-columns: ${bottomPairCount === 2 ? '0.9fr 1.1fr' : 'minmax(0, 600px)'};
        justify-content: ${bottomPairCount === 2 ? 'stretch' : 'center'};
        gap: 20px; align-items: start;
      }
      .qr-pair { grid-template-columns: 1fr; }
      #secShareQr { display: none; }
    }
    @media (max-width: 640px) {
      .lead-form input, .lead-form textarea { font-size: 16px; }
      .manage-bar { padding-bottom: 84px; }
      .mobile-sticky-bar {
        position: fixed; left: 0; right: 0; bottom: 0; z-index: 60;
        display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
        background: rgba(255, 255, 255, 0.96); backdrop-filter: blur(10px);
        border-top: 1px solid var(--border);
        padding: 10px 12px max(10px, env(safe-area-inset-bottom));
        box-shadow: 0 -8px 24px rgba(15, 23, 42, 0.08);
      }
      .sticky-btn {
        min-height: 44px; display: flex; align-items: center; justify-content: center; gap: 6px;
        border-radius: 12px; font-size: 13.5px; font-weight: 800;
      }
      .sticky-btn.call { background: var(--hero-bg); color: var(--hero-fg); }
      .sticky-btn.wa { background: #16A34A; color: #FFFFFF; }
    }
    @media (max-width: 360px) {
      .dock { grid-template-columns: repeat(2, 1fr); }
      .qr-pair { grid-template-columns: 1fr; }
      .srv-item { flex-wrap: wrap; }
      .srv-btn { width: 100%; }
    }
  </style>
</head>
<body>
  <header class="desktop-nav" id="desktopNav">
    <div class="dnav-inner">
      <a href="#top" class="dnav-brand">
        <span class="dnav-logo">${avatarHtml}</span>
        <span>${esc(biz)}</span>
      </a>
      <nav class="dnav-links" aria-label="Section Navigation">
        ${hasCatalog && services.length ? `<a href="#secCatalog">${esc(t.navSrv)}</a>` : ''}
        ${hasUpi && upi ? `<a href="#secUpiQr">${esc(t.navPay)}</a>` : ''}
        ${hasLead ? `<a href="#secLeadForm">${esc(t.navLead)}</a>` : ''}
      </nav>
      <div class="dnav-ctas">
        <a class="dnav-btn" href="${esc(telHref)}">📞 ${esc(t.call)}</a>
        <a class="dnav-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}">💬 ${esc(t.wa)}</a>
        <button type="button" class="dnav-btn save-vcf-trigger">📇 ${esc(t.vcf)}</button>
      </div>
    </div>
  </header>

  <section class="hero" id="top">
    <div class="hero-inner">
      <div class="hero-main">
        <div class="verified">${esc(t.verified)}</div>
        <div class="avatar">${avatarHtml}</div>
        <h1>${esc(biz)}</h1>
        ${(name || role) ? `<div class="person">${esc([name, role].filter(Boolean).join(' • '))}</div>` : ''}
        ${tag ? `<div class="tagline">${esc(tag)}</div>` : ''}
        <div class="chips">
          ${city ? `<span>📍 ${esc(city)}</span>` : ''}
          ${hours ? `<span>🕒 ${esc(hours)}</span>` : ''}
          ${insta ? `<span>📸 ${esc(insta)}</span>` : ''}
        </div>
        <div class="desktop-hero-ctas">
          <a class="dh-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}">💬 ${esc(t.wa)}</a>
          <a class="dh-btn" href="${esc(telHref)}">📞 ${esc(t.call)}</a>
          <a class="dh-btn" target="_blank" rel="noopener" href="${esc(mapDest)}">📍 ${esc(t.map)}</a>
          <button type="button" class="dh-btn save-vcf-trigger">📇 ${esc(t.vcf)}</button>
        </div>
      </div>

      <aside class="hero-side-card">
        <div class="avatar" style="margin-bottom:4px">${avatarHtml}</div>
        <div class="hero-side-domain">🔒 ${esc(slug)}.auragravity.in</div>
        <div class="hero-side-qr">${shareQrSvg}</div>
        <span style="font-size:11px;opacity:0.86;font-weight:700">${esc(t.shareQr)}</span>
      </aside>
    </div>
  </section>

  <main class="site-container" data-slug="${esc(slug)}" data-plan="${esc(site.plan_status || 'trial')}">
    <nav class="dock" aria-label="Quick Actions">
      <a class="dock-btn" href="${esc(telHref)}"><span class="ico">📞</span><span>${esc(t.call)}</span></a>
      <a class="dock-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}"><span class="ico">💬</span><span>${esc(t.wa)}</span></a>
      <a class="dock-btn" target="_blank" rel="noopener" href="${esc(mapDest)}"><span class="ico">📍</span><span>${esc(t.map)}</span></a>
      <button type="button" class="dock-btn save-vcf-trigger" id="saveVcfBtn"><span class="ico">📇</span><span>${esc(t.vcf)}</span></button>
    </nav>

    ${catalogSection}

    <div class="bottom-grid">
      <div class="qr-pair">
        ${upiSection}
        ${shareSection}
      </div>
      ${leadSection}
    </div>

    ${brandingFooter}

    <div class="manage-bar">
      <a href="https://auragravity.in/sites?manage=${encodeURIComponent(slug)}">Owner? Edit Site or View Leads →</a>
    </div>
  </main>

  <div class="mobile-sticky-bar" id="mobileStickyBar">
    <a class="sticky-btn call" href="${esc(telHref)}">${esc(t.callNow)}</a>
    <a class="sticky-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}">${esc(t.waNow)}</a>
  </div>

  <script>
    (function () {
      var vcfMeta = ${JSON.stringify(vcfData)};
      document.querySelectorAll('.save-vcf-trigger').forEach(function (vcfBtn) {
        vcfBtn.addEventListener('click', function () {
          var vcf = [
            'BEGIN:VCARD',
            'VERSION:3.0',
            'FN:' + (vcfMeta.fn || ''),
            'ORG:' + (vcfMeta.org || ''),
            'TITLE:' + (vcfMeta.title || ''),
            'TEL;TYPE=CELL:' + (vcfMeta.tel || ''),
            'EMAIL:' + (vcfMeta.email || ''),
            'URL:' + (vcfMeta.url || ''),
            'ADR:;;' + (vcfMeta.adr || ''),
            'END:VCARD'
          ].join('\\r\\n');
          var blob = new Blob([vcf], { type: 'text/vcard;charset=utf-8' });
          var a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = (vcfMeta.slug || 'contact') + '.vcf';
          a.click();
          URL.revokeObjectURL(a.href);
        });
      });

      var copyUpiBtn = document.getElementById('copyUpiBtn');
      if (copyUpiBtn) {
        copyUpiBtn.addEventListener('click', async function () {
          var u = copyUpiBtn.getAttribute('data-upi') || '';
          try { await navigator.clipboard.writeText(u); } catch (_) {}
          var orig = copyUpiBtn.textContent;
          copyUpiBtn.textContent = '✓ ' + u;
          setTimeout(function () { copyUpiBtn.textContent = orig; }, 1800);
        });
      }

      var leadForm = document.getElementById('visitorLeadForm');
      if (leadForm) {
        leadForm.addEventListener('submit', async function (e) {
          e.preventDefault();
          var btn = document.getElementById('leadSubmitBtn');
          var st = document.getElementById('leadStatus');
          btn.disabled = true;
          try {
            var res = await fetch('/api/site', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                action: 'submit_lead',
                slug: vcfMeta.slug,
                name: document.getElementById('leadName').value,
                phone: document.getElementById('leadPhone').value,
                message: document.getElementById('leadMsg').value
              })
            });
            var data = await res.json();
            st.classList.remove('hidden');
            if (res.ok && data.ok) {
              st.style.color = '#166534';
              st.style.background = '#DCFCE7';
              st.textContent = ${JSON.stringify(t.leadOk)};
              leadForm.reset();
            } else {
              st.style.color = '#991B1B';
              st.style.background = '#FEE2E2';
              st.textContent = data.error || 'Could not submit inquiry.';
            }
          } catch (_) {
            st.classList.remove('hidden');
            st.textContent = 'Network error. Please try WhatsApp instead.';
          } finally {
            btn.disabled = false;
          }
        });
      }
    })();
  </script>
</body>
</html>`;
}

function cleanText(val, fallback) {
  const s = String(val || '').trim();
  return s || fallback;
}

async function fetchPublicSite(slug) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const res = await fetch(`${SUPABASE_URL}/rest/v1/rpc/get_public_site`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
        Authorization: `Bearer ${SUPABASE_KEY}`,
      },
      body: JSON.stringify({ p_slug: slug }),
      signal: ctrl.signal,
    });
    if (!res.ok) return null;
    return await res.json();
  } catch (_) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

module.exports = async (req, res) => {
  let slug = sanitizeSlug(req.query && req.query.slug);
  if (!slug && req.headers && req.headers.host) {
    const m = String(req.headers.host).match(/^([a-z0-9-]+)\.auragravity\.in/i);
    if (m && m[1].toLowerCase() !== 'www') slug = sanitizeSlug(m[1]);
  }
  if (!slug && req.url) {
    const m = req.url.match(/\/s\/([a-z0-9-]{3,32})/i);
    if (m) slug = sanitizeSlug(m[1]);
  }

  if (!slug || !/^[a-z0-9][a-z0-9-]{2,31}$/.test(slug)) {
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    return res.status(404).send(
      renderStatusShell({
        title: 'Launch Your Website | AuraGravity',
        eyebrow: 'AuraSites • ₹99/mo',
        heading: 'Claim Your Custom Website Link',
        desc: 'Launch your own {name}.auragravity.in website in 2 minutes with a 7-day free trial and modular monthly features.',
        ctaText: 'Create Your Website Free →',
        ctaHref: 'https://auragravity.in/sites',
      })
    );
  }

  const site = await fetchPublicSite(slug);
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store, max-age=0');

  if (!site || !site.found) {
    return res.status(404).send(
      renderStatusShell({
        title: `Claim ${slug}.auragravity.in | AuraSites`,
        eyebrow: 'Available Subdomain',
        heading: `https://${slug}.auragravity.in is Available!`,
        desc: 'Claim this custom link right now — includes 7-day free trial, mobile digital card, WhatsApp button & Print PDF. Starts at just ₹99/mo.',
        ctaText: `Claim ${slug}.auragravity.in Free →`,
        ctaHref: `https://auragravity.in/sites?slug=${encodeURIComponent(slug)}`,
        secondaryText: 'Explore AuraGravity Everyday Studio',
        secondaryHref: 'https://auragravity.in/',
      })
    );
  }

  if (site.is_expired) {
    return res.status(402).send(
      renderStatusShell({
        title: `${slug}.auragravity.in — Subscription Paused`,
        eyebrow: 'Monthly Plan Expired',
        heading: 'This Website Subscription Is Paused',
        desc: `If you own ${slug}.auragravity.in, enter your Owner PIN and renew your monthly plan (starting ₹99/mo via UPI) to bring it back online immediately.`,
        ctaText: 'Owner? Renew Plan Now →',
        ctaHref: `https://auragravity.in/sites?manage=${encodeURIComponent(slug)}`,
        secondaryText: 'Back to AuraGravity.in',
        secondaryHref: 'https://auragravity.in/',
      })
    );
  }

  return res.status(200).send(renderLiveSiteHtml(site));
};
