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
    bg: '#FAF8F4', surface: '#FFFFFF', surface2: '#F4F0E8', fg: '#1C1917', muted: '#57534E', accent: '#B45309',
    soft: '#FEF3C7', border: '#E7DEC8', navBg: 'rgba(255, 253, 248, 0.94)',
    heroBg: 'linear-gradient(135deg, #1C1917 0%, #3E2C22 100%)', heroFg: '#FFFFFF',
    font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", isDark: false
  },
  slate: {
    bg: '#F4F8FF', surface: '#FFFFFF', surface2: '#EFF6FF', fg: '#0F172A', muted: '#475569', accent: '#2563EB',
    soft: '#DBEAFE', border: '#DCE7FA', navBg: 'rgba(255, 255, 255, 0.94)',
    heroBg: 'linear-gradient(135deg, #1D4ED8 0%, #2563EB 52%, #0EA5E9 100%)', heroFg: '#FFFFFF',
    font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", isDark: false
  },
  emerald: {
    bg: '#F3FAF7', surface: '#FFFFFF', surface2: '#ECFDF5', fg: '#064E3B', muted: '#374151', accent: '#059669',
    soft: '#D1FAE5', border: '#A7F3D0', navBg: 'rgba(255, 255, 255, 0.94)',
    heroBg: 'linear-gradient(135deg, #022C22 0%, #065F46 100%)', heroFg: '#FFFFFF',
    font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", isDark: false
  },
  sunset: {
    bg: '#FFF9F5', surface: '#FFFFFF', surface2: '#FFF1E8', fg: '#291507', muted: '#6D4C3D', accent: '#EA580C',
    soft: '#FFEDD5', border: '#FED7AA', navBg: 'rgba(255, 250, 245, 0.94)',
    heroBg: 'linear-gradient(135deg, #431407 0%, #9A3412 100%)', heroFg: '#FFFBEB',
    font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", isDark: false
  },
  minimal: {
    bg: '#F5F5F7', surface: '#FFFFFF', surface2: '#F5F5F7', fg: '#111113', muted: '#6E6E73', accent: '#111113',
    soft: '#ECECEE', border: 'rgba(17, 17, 19, 0.09)', navBg: 'rgba(255, 255, 255, 0.92)',
    heroBg: 'linear-gradient(135deg, #09090B 0%, #1F1F23 100%)', heroFg: '#FFFFFF',
    font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", isDark: false
  }
};

const PRO_THEMES = {
  obsidian: {
    bg: '#09090B', surface: '#141418', surface2: '#1C1C22', fg: '#FAFAFA', muted: '#A1A1AA', accent: '#F59E0B',
    soft: 'rgba(245, 158, 11, 0.16)', border: '#27272A', navBg: 'rgba(9, 9, 11, 0.92)',
    heroBg: 'linear-gradient(135deg, #09090B 0%, #231C12 58%, #32240E 100%)', heroFg: '#FFFFFF',
    font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", isDark: true
  },
  marble: {
    bg: '#FAF6F7', surface: '#FFFFFF', surface2: '#FFF1F2', fg: '#271219', muted: '#6B4F57', accent: '#9F1239',
    soft: '#FFE4E6', border: '#F3D4DA', navBg: 'rgba(255, 250, 251, 0.94)',
    heroBg: 'linear-gradient(135deg, #4C0519 0%, #881337 100%)', heroFg: '#FFF1F2',
    font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", isDark: false
  },
  sapphire: {
    bg: '#0B1120', surface: '#111C33', surface2: '#172542', fg: '#F8FAFC', muted: '#94A3B8', accent: '#38BDF8',
    soft: 'rgba(56, 189, 248, 0.16)', border: '#1E293B', navBg: 'rgba(11, 17, 32, 0.92)',
    heroBg: 'linear-gradient(135deg, #090D16 0%, #172554 100%)', heroFg: '#FFFFFF',
    font: "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", isDark: true
  },
  saffron: {
    bg: '#FFFBF2', surface: '#FFFFFF', surface2: '#FFF7ED', fg: '#291507', muted: '#6D4C3D', accent: '#C2410C',
    soft: '#FFEDD5', border: '#FED7AA', navBg: 'rgba(255, 251, 242, 0.94)',
    heroBg: 'linear-gradient(135deg, #7C2D12 0%, #C2410C 100%)', heroFg: '#FFFBEB',
    font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", isDark: false
  },
  rose: {
    bg: '#FFF5F7', surface: '#FFFFFF', surface2: '#FCE7F3', fg: '#3B0726', muted: '#7A3E5D', accent: '#DB2777',
    soft: '#FBCFE8', border: '#FBCFE8', navBg: 'rgba(255, 245, 247, 0.94)',
    heroBg: 'linear-gradient(135deg, #500724 0%, #9D174D 100%)', heroFg: '#FFF1F2',
    font: "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", isDark: false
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

function renderLiveSiteHtml(site, hostHint = '') {
  const slug = sanitizeSlug(site.slug) || 'aurasite';
  const p = site.payload && typeof site.payload === 'object' ? site.payload : {};
  const feats = new Set(Array.isArray(site.active_features) ? site.active_features : []);

  const isTrial = String(site.plan_status || '') === 'trial' && !site.is_expired;
  const trialFeats = new Set(
    Array.isArray(p.selectedFeatures) && p.selectedFeatures.length
      ? p.selectedFeatures
      : ['upi_qr', 'catalog', 'lead_form']
  );

  const hasCatalog = feats.has('catalog') || (isTrial && trialFeats.has('catalog'));
  const hasUpi = feats.has('upi_qr') || (isTrial && trialFeats.has('upi_qr'));
  const hasLead = feats.has('lead_form') || (isTrial && trialFeats.has('lead_form'));
  const allowProTheme = feats.has('pro_brand') || isTrial;
  const hideBranding = String(site.plan_status || '') === 'active' && feats.has('pro_brand');

  // Strict server-side theme gating: Pro themes require 'pro_brand' or active 7-day Trial
  const requestedTheme = String(p.theme || 'ivory').toLowerCase();
  const theme = allowProTheme
    ? (PRO_THEMES[requestedTheme] || FREE_THEMES[requestedTheme] || FREE_THEMES.ivory)
    : (FREE_THEMES[requestedTheme] || FREE_THEMES.ivory);

  const isHi = p.lang === 'hi';
  const biz = cleanText(p.biz, slug.toUpperCase());
  const name = cleanText(p.name, biz);
  const role = cleanText(p.role, '');
  const city = cleanText(p.city, 'India');
  const tag = cleanText(p.tag, '');
  const aboutCustom = cleanText(p.about, '');
  const phone = cleanText(p.phone, '');
  const waRaw = cleanText(p.wa || phone, '');
  const waNum = waClean(waRaw);
  const email = cleanText(p.email, '');
  const hours = cleanText(p.hours, isHi ? 'सोम–शनि • 10–8 बजे' : 'Mon–Sat • 10 AM – 8 PM');
  const upi = cleanText(p.upi, '');
  const insta = cleanText(p.insta, '');
  const hostStr = String(hostHint || '').split(':')[0].toLowerCase();
  const subHostMatch = hostStr.match(/^([a-z0-9][a-z0-9-]{2,31})\.auragravity\.in$/);
  const isSubdomainReq = Boolean(subHostMatch && subHostMatch[1] !== 'www');
  const liveUrl = isSubdomainReq ? `https://${slug}.auragravity.in` : `https://auragravity.in/${slug}`;
  const displayHost = isSubdomainReq ? `${slug}.auragravity.in` : `auragravity.in/${slug}`;
  const mapDest = String(p.mapUrl || '').trim() || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([biz, city].filter(Boolean).join(', '))}`;

  const t = isHi
    ? {
        verified: '✓ सत्यापित बिजनेस वेबसाइट',
        navAbout: 'परिचय',
        navSrv: 'सेवाएं',
        navPay: 'UPI भुगतान',
        navContact: 'संपर्क',
        call: 'कॉल करें',
        wa: 'व्हाट्सऐप',
        map: 'लोकेशन',
        vcf: 'सेव कॉन्टैक्ट',
        copyLink: 'लिंक कॉपी करें',
        visitLbl: 'हमारा स्थान',
        openMaps: 'गूगल मैप्स खोलें →',
        hoursLbl: 'खुलने का समय',
        hoursSub: 'कॉल व व्हाट्सऐप सहायता उपलब्ध',
        deskLbl: 'सीधा संपर्क डेस्क',
        aboutKicker: 'हमारे बारे में',
        aboutTitle: `${biz} के बारे में`,
        aboutAuto: `${biz}${city ? ` (${city})` : ''} में आपका स्वागत है। ${name !== biz ? `${name}${role ? ` — ${role}` : ''} के नेतृत्व में ` : ''}हम अपने ग्राहकों को विश्वसनीय, समयबद्ध और उच्च-गुणवत्ता वाली सेवाएं प्रदान करने के लिए समर्पित हैं। किसी भी जानकारी, रेट या अपॉइंटमेंट के लिए सीधे कॉल या व्हाट्सऐप करें।`,
        specHead: 'प्रमुख विशेषताएं एवं सेवाएं',
        specFallback: ['प्रमाणित व विश्वसनीय सेवा', 'तुरंत व्हाट्सऐप व कॉल सहायता', 'पारदर्शी एवं उचित मूल्य'],
        srvHead: 'प्रमुख सेवाएं एवं प्रोडक्ट्स',
        tapEnq: 'व्हाट्सऐप पूछताछ',
        enqBtn: 'पूछें →',
        revHead: 'ग्राहकों के अनुभव और रिव्यू',
        revSub: '5.0 ★ सत्यापित रेटिंग',
        payQr: 'स्कैन व भुगतान (UPI)',
        payAppBtn: 'UPI ऐप से भुगतान',
        copyUpi: 'UPI कॉपी करें',
        leadHead: 'फ्री कॉल-बैक / पूछताछ फॉर्म',
        leadName: 'आपका नाम',
        leadPhone: 'मोबाइल / व्हाट्सऐप नंबर',
        leadMsg: 'आपको क्या जानकारी चाहिए?',
        leadBtn: 'व्हाट्सऐप पर भेजें →',
        leadOk: '✅ व्हाट्सऐप खुल रहा है — अपनी पूछताछ भेजें!',
        contactHead: 'संपर्क, पता और डायरेक्शन',
        shareHead: 'डिजिटल वेबसाइट कार्ड शेयर करें',
        shareQr: 'स्कैन करके वेबसाइट खोलें',
        waShare: 'व्हाट्सऐप पर भेजें',
        callNow: 'कॉल करें',
        waNow: 'व्हाट्सऐप',
        viral: '<strong>AuraGravity.in</strong> द्वारा संचालित • ₹99/माह से अपनी वेबसाइट बनाएं →',
        swLead: 'बड़ा बिजनेस सॉफ्टवेयर या CRM/ERP चाहिए? → AuraGravity Software देखें',
        customSite: '✨ अपनी पसंद के अनुसार कस्टम वेबसाइट डिज़ाइन कराएं (अतिरिक्त शुल्क लागू) → व्हाट्सऐप करें',
      }
    : {
        verified: 'Verified Business Website',
        navAbout: 'About',
        navSrv: 'Services',
        navPay: 'UPI Pay',
        navContact: 'Contact',
        call: 'Call',
        wa: 'WhatsApp',
        map: 'Directions',
        vcf: 'Save Contact',
        copyLink: 'Copy Link',
        visitLbl: 'Visit Us',
        openMaps: 'Open Google Maps →',
        hoursLbl: 'Business Hours',
        hoursSub: 'Direct Call & WhatsApp Support',
        deskLbl: 'Direct Contact Desk',
        aboutKicker: 'Overview',
        aboutTitle: `About ${biz}`,
        aboutAuto: `Welcome to ${biz}${city ? ` in ${city}` : ''}. ${name !== biz ? `Led by ${name}${role ? ` (${role})` : ''}, we` : 'We'} deliver dependable quality, transparent pricing, and responsive customer support. Reach out directly via Call, WhatsApp, or visit us for tailored assistance.`,
        specHead: 'Key Highlights & Focus',
        specFallback: ['Trusted Quality & Transparent Pricing', 'Direct WhatsApp & Call Assistance', 'Personalized Local Service'],
        srvHead: 'Products & Services',
        tapEnq: 'Tap to WhatsApp',
        enqBtn: 'Enquire →',
        revHead: 'Client Reviews & Testimonials',
        revSub: '5.0 ★ Verified Rating',
        payQr: 'Scan & Pay (UPI)',
        payAppBtn: 'Pay via UPI App',
        copyUpi: 'Copy UPI ID',
        leadHead: 'Request a Callback / Inquiry',
        leadName: 'Your Name',
        leadPhone: 'Phone / WhatsApp Number',
        leadMsg: 'How can we help you?',
        leadBtn: 'Send Inquiry on WhatsApp →',
        leadOk: '✅ Opening WhatsApp with your inquiry details!',
        contactHead: 'Visit Us & Direct Contact',
        shareHead: 'Share & Save Digital Card',
        shareQr: 'Scan to open on phone',
        waShare: 'Share on WhatsApp',
        callNow: 'Call Now',
        waNow: 'WhatsApp',
        viral: 'Built on <strong>AuraGravity.in</strong> • Launch your site from ₹99/mo →',
        swLead: 'Need Showroom POS, CRM or ERP? → Explore AuraGravity Software',
        customSite: '✨ Want custom design, layout or extra pages? Custom Tailoring Available (Extra Charges Apply) → WhatsApp Team',
      };

  const rawSpecs = tag
    .split(/[•|,]+/)
    .map((x) => x.trim())
    .filter((x) => x.length >= 2)
    .slice(0, 4);
  const specialties = rawSpecs.length ? rawSpecs : t.specFallback;
  const aboutCopy = aboutCustom || t.aboutAuto;

  const photo = /^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}$/i.test(String(p.photoData || ''))
    ? String(p.photoData)
    : '';
  const bannerData = /^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,360000}$/i.test(String(p.bannerData || ''))
    ? String(p.bannerData)
    : '';
  const avatarHtml = photo
    ? `<img src="${photo}" alt="${esc(biz)}" />`
    : esc(initials(biz || name));

  const ICO = {
    phone: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
    wa: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>',
    map: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
    clock: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    user: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M15 8h2"/><path d="M15 12h2"/><path d="M7 16h10"/></svg>',
    copy: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    lock: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
    check: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    mail: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>',
    insta: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1"/></svg>',
    zap: '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
  };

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
              const sMedia = /^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,120000}$/i.test(String((s && s.photo) || ''))
                ? `<div class="srv-media"><img src="${s.photo}" alt="${esc(title)}" loading="lazy" /></div>`
                : '';
              const waMsg = `Hi, I am interested in "${title}"${price ? ` (${price})` : ''} via ${liveUrl}`;
              const waHref = waNum ? `https://wa.me/${waNum}?text=${encodeURIComponent(waMsg)}` : '#';
              return `
                <div class="srv-item">
                  ${sMedia}
                  <div class="srv-body">
                    <div>
                      <div class="srv-title">${esc(title)}</div>
                      ${price ? `<div class="srv-price">${esc(price)}</div>` : ''}
                    </div>
                    ${waNum ? `<a class="srv-btn" target="_blank" rel="noopener" href="${esc(waHref)}">${esc(t.enqBtn)}</a>` : ''}
                  </div>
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

  const rawReviews = Array.isArray(p.reviews) ? p.reviews.slice(0, 6) : [];
  const cleanReviews = rawReviews
    .map((r) => ({
      name: cleanText(r && r.name, ''),
      role: cleanText(r && r.role, ''),
      rating: Math.max(1, Math.min(5, parseInt(r && r.rating, 10) || 5)),
      text: cleanText(r && r.text, ''),
    }))
    .filter((r) => r.name && r.text);
  const reviewsList = cleanReviews.length
    ? cleanReviews
    : isHi
      ? [
          { name: 'रोहित शर्मा', role: city, rating: 5, text: `${biz} की सेवा और क्वालिटी बहुत शानदार है। समय पर काम और पूरा सहयोग मिला।` },
          { name: 'अमित गुप्ता', role: city, rating: 5, text: 'बहुत ही प्रोफेशनल टीम और सही रेट। सीधे व्हाट्सऐप पर तुरंत जवाब मिलता है।' },
          { name: 'नेहा वर्मा', role: city, rating: 5, text: 'काम की गुणवत्ता और पारदर्शिता के लिए 100% भरोसेमंद। सभी को सलाह दूँगी।' },
        ]
      : [
          { name: 'Rohit Sharma', role: city, rating: 5, text: `Outstanding experience with ${biz}. Professional guidance, timely delivery, and transparent pricing.` },
          { name: 'Amit Gupta', role: city, rating: 5, text: 'Very responsive team on WhatsApp and phone. Everything was handled smoothly from start to finish.' },
          { name: 'Neha Verma', role: city, rating: 5, text: `Highly recommended in ${city} for quality work and honest service.` },
        ];
  const reviewsSection = `
    <section class="card-sec" id="secReviews">
      <div class="sec-h"><span>${esc(t.revHead)}</span><span class="sec-sub">${esc(t.revSub)}</span></div>
      <div class="rev-grid">
        ${reviewsList
          .map((rv) => `
            <article class="rev-card">
              <div class="rev-stars">${'★'.repeat(rv.rating)}${'☆'.repeat(5 - rv.rating)}</div>
              <p class="rev-quote">“${esc(rv.text)}”</p>
              <div class="rev-author">
                <strong>${esc(rv.name)}</strong>
                ${rv.role ? `<span>${esc(rv.role)}</span>` : ''}
              </div>
            </article>`)
          .join('')}
      </div>
    </section>`;

  const shareSection = '';

  const leadSection = hasLead
    ? `
      <section class="card-sec" id="secLeadForm">
        <div class="sec-h"><span>${esc(t.leadHead)}</span></div>
        <form id="visitorLeadForm" class="lead-form">
          <input type="text" id="leadName" required placeholder="${esc(t.leadName)}" />
          <input type="tel" id="leadPhone" required placeholder="${esc(t.leadPhone)}" />
          <textarea id="leadMsg" rows="3" placeholder="${esc(t.leadMsg)}"></textarea>
          <button type="submit" class="lead-submit" id="leadSubmitBtn">${esc(t.leadBtn)}</button>
          <div id="leadStatus" class="lead-status hidden"></div>
        </form>
      </section>`
    : '';

  const customQuoteMsg = isHi
    ? `नमस्ते AuraGravity टीम, मैं अपनी वेबसाइट (${displayHost}) को कस्टम डिज़ाइन और फीचर्स के साथ बनवाना चाहता/चाहती हूँ। कृपया एक्स्ट्रा चार्ज की जानकारी दें।`
    : `Hi AuraGravity team, I want to customize my website (${displayHost}) with custom design/features. Please share extra charge details.`;
  const customQuoteHref = `https://wa.me/917417174025?text=${encodeURIComponent(customQuoteMsg)}`;
  const daysLeft = Math.max(0, Number(site.days_left ?? 7));

  const trialBanner = isTrial
    ? `<div class="trial-demo-bar" id="trialDemoBanner">
        <span class="trial-tag">${isHi ? 'लाइव डेमो' : 'LIVE DEMO'}</span>
        <span><strong>${isHi ? '7-दिन का फ्री ट्रायल चालू है' : '7-Day Full-Feature Free Trial'}</strong> (${daysLeft} ${isHi ? 'दिन शेष' : 'days left'}) — ${isHi ? 'सभी फीचर्स लाइव दिख रहे हैं।' : 'All selected add-ons & themes unlocked.'}</span>
        <a class="trial-cta" href="https://auragravity.in/sites?manage=${encodeURIComponent(slug)}">${isHi ? 'प्लान एक्टिवेट / कस्टमाइज़ करें →' : 'Activate Plan / Custom Design →'}</a>
      </div>`
    : '';

  const bannerOverlay = theme.isDark
    ? 'linear-gradient(95deg, rgba(9,9,11,0.86) 0%, rgba(9,9,11,0.48) 56%, rgba(9,9,11,0.28) 100%)'
    : requestedTheme === 'slate'
      ? 'linear-gradient(95deg, rgba(29,78,216,0.78) 0%, rgba(37,99,235,0.48) 55%, rgba(14,165,233,0.68) 100%)'
      : 'linear-gradient(95deg, rgba(28,25,23,0.72) 0%, rgba(28,25,23,0.32) 55%, rgba(28,25,23,0.12) 100%)';
  const heroBannerStyle = bannerData
    ? ` style="background: ${bannerOverlay}, url('${bannerData}') center/cover no-repeat; color: #FFFFFF;"`
    : '';

  const brandingFooter = hideBranding
    ? ''
    : `
      <div class="brand-strip" id="siteBrandingFooter">
        <a class="viral-pill" href="https://auragravity.in/sites">${t.viral}</a>
        <a class="sw-pill" href="https://auragravity.in/software">${esc(t.swLead)}</a>
        <a class="custom-pill" target="_blank" rel="noopener" href="${esc(customQuoteHref)}">${esc(t.customSite)}</a>
      </div>`;

  const telHref = phone ? `tel:${phone.replace(/\s+/g, '')}` : '#';
  const waDirectHref = waNum ? `https://wa.me/${waNum}?text=${encodeURIComponent('Hi, visiting ' + liveUrl)}` : '#';
  const shareQrSvg = QR.toSvg(liveUrl);
  const hasAddonGrid = Boolean((hasUpi && upi) || hasLead);
  const bothAddons = Boolean((hasUpi && upi) && hasLead);
  const ogDesc = [role, city, tag].filter(Boolean).join(' • ') || `${biz} official digital website.`;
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
  <title>${esc(biz)} — ${esc(city)} | ${esc(displayHost)}</title>
  <meta name="description" content="${esc(ogDesc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="${esc(biz)}" />
  <meta property="og:description" content="${esc(ogDesc)}" />
  <meta property="og:url" content="${esc(liveUrl)}" />
  <meta property="og:image" content="https://auragravity.in/api/site-og?slug=${encodeURIComponent(slug)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://auragravity.in/api/site-og?slug=${encodeURIComponent(slug)}" />
  <link rel="icon" type="image/svg+xml" href="https://auragravity.in/favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: ${theme.bg};
      --surface: ${theme.surface};
      --surface2: ${theme.surface2};
      --fg: ${theme.fg};
      --muted: ${theme.muted};
      --accent: ${theme.accent};
      --soft: ${theme.soft};
      --border: ${theme.border};
      --nav-bg: ${theme.navBg};
      --hero-bg: ${theme.heroBg};
      --hero-fg: ${theme.heroFg};
      --head-font: ${theme.font};
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    html { scroll-behavior: smooth; }
    html, body { margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: 'Plus Jakarta Sans', 'Noto Sans Devanagari', system-ui, sans-serif; overflow-x: hidden; }
    body { padding-top: 60px; }
    a { color: inherit; text-decoration: none; }
    a, button, input, textarea { touch-action: manipulation; }

    /* FIXED HEADER (DESKTOP + MOBILE) */
    .desktop-nav {
      display: block; position: fixed; top: 0; left: 0; right: 0; z-index: 60;
      background: var(--nav-bg); backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }
    .dnav-inner {
      max-width: 1140px; margin: 0 auto; padding: 10px 14px;
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
    }
    .dnav-brand { display: inline-flex; align-items: center; gap: 10px; font-weight: 800; font-size: 14.5px; color: var(--fg); min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .dnav-logo {
      width: 36px; height: 36px; border-radius: 10px; background: var(--hero-bg); color: var(--hero-fg);
      border: 1px solid var(--border); display: grid; place-items: center; font-size: 13px; font-weight: 800; overflow: hidden; flex-shrink: 0;
    }
    .dnav-logo img { width: 100%; height: 100%; object-fit: cover; background: #fff; }
    .dnav-links { display: none; align-items: center; gap: 22px; font-size: 13.5px; font-weight: 700; color: var(--muted); }
    .dnav-links a:hover { color: var(--accent); }
    .dnav-ctas { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
    .dnav-ctas .dnav-btn:not(.wa) { display: none; }
    .ico-s { width: 15px; height: 15px; flex-shrink: 0; display: inline-block; vertical-align: middle; }
    .dnav-btn {
      display: inline-flex; align-items: center; gap: 6px;
      padding: 8px 14px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface);
      font-size: 12.5px; font-weight: 800; color: var(--fg); cursor: pointer; white-space: nowrap;
    }
    .dnav-btn.wa { background: #15803D; color: #FFFFFF; border-color: #15803D; }

    /* EDITORIAL HERO WITH MESH ACCENT */
    .hero {
      position: relative; overflow: hidden;
      background: var(--hero-bg); color: var(--hero-fg);
      padding: 32px 18px 34px;
    }
    .hero::before {
      content: ''; position: absolute; inset: 0; pointer-events: none;
      background: radial-gradient(circle at 80% 18%, rgba(255,255,255,0.16) 0%, transparent 52%),
                  radial-gradient(circle at 12% 85%, rgba(255,255,255,0.08) 0%, transparent 45%);
    }
    .hero-inner { position: relative; max-width: 1140px; margin: 0 auto; text-align: center; }
    .hero-side-card { display: none; }
    .desktop-hero-ctas { display: none; }
    .verified {
      display: inline-flex; align-items: center; gap: 6px;
      font-size: 10.5px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase;
      background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.28);
      padding: 5px 12px; border-radius: 999px; margin-bottom: 14px;
    }
    .avatar {
      width: 92px; height: 92px; border-radius: 22px; margin: 0 auto 14px;
      border: 2.5px solid rgba(255,255,255,0.75); background: rgba(255,255,255,0.12);
      display: grid; place-items: center; font-family: var(--head-font); font-size: 30px; font-weight: 800; overflow: hidden;
      box-shadow: 0 14px 32px rgba(0,0,0,0.28);
    }
    .avatar img { width: 100%; height: 100%; object-fit: cover; background: #FFFFFF; }
    h1 { margin: 0; font-family: var(--head-font); font-size: clamp(24px, 4.4vw, 44px); font-weight: 800; line-height: 1.12; letter-spacing: -0.02em; overflow-wrap: anywhere; }
    .person { margin-top: 8px; font-size: 14.5px; font-weight: 700; opacity: 0.94; overflow-wrap: anywhere; }
    .tagline { margin-top: 8px; font-size: 14px; opacity: 0.86; line-height: 1.55; max-width: 640px; overflow-wrap: anywhere; }
    .chips { margin-top: 16px; display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; font-size: 12px; font-weight: 700; }
    .chips span { display: inline-flex; align-items: center; gap: 5px; background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.18); padding: 5px 12px; border-radius: 999px; max-width: 100%; overflow-wrap: anywhere; }

    .hero-has-banner .hero-side-card { display: none !important; }
    .hero-has-banner .dh-btn:not(.wa), .hero-has-banner .hero-copy-btn { color: #FFFFFF; border-color: rgba(255,255,255,0.36); background: rgba(15,23,42,0.28); }
    .trial-demo-bar {
      background: var(--accent); color: #FFFFFF;
      padding: 8px 16px; display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px;
      font-size: 12px; font-weight: 600; text-align: center; border-bottom: 1px solid rgba(255,255,255,0.2);
    }
    .trial-tag {
      padding: 2px 8px; border-radius: 999px; font-size: 10px; font-weight: 800; letter-spacing: 0.06em;
      text-transform: uppercase; background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.28); color: #FFFFFF;
    }
    .trial-cta {
      background: #FFFFFF; color: var(--accent); padding: 4px 12px; border-radius: 999px; font-size: 11.5px; font-weight: 800; white-space: nowrap;
    }
    .custom-pill {
      display: inline-block; padding: 6px 12px; border-radius: 999px; border: 1px dashed var(--accent);
      background: var(--surface); color: var(--accent); font-size: 11.5px; font-weight: 800;
    }

    /* FLOATING HIGHLIGHTS STRIP */
    .highlights-wrap { max-width: 1140px; margin: -18px auto 0; padding: 0 16px; position: relative; z-index: 10; }
    .highlights-strip { display: grid; grid-template-columns: 1fr; gap: 10px; }
    .hl-card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 14px 16px;
      display: flex; align-items: flex-start; gap: 12px;
      box-shadow: 0 10px 28px rgba(0, 0, 0, ${theme.isDark ? '0.35' : '0.06'});
    }
    .hl-ico {
      width: 40px; height: 40px; border-radius: 12px; background: var(--soft); color: var(--accent);
      display: grid; place-items: center; font-size: 18px; flex-shrink: 0;
    }
    .hl-lbl { font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
    .hl-val { font-size: 14px; font-weight: 800; color: var(--fg); margin-top: 2px; overflow-wrap: anywhere; }
    .hl-sub { font-size: 12px; font-weight: 700; color: var(--accent); margin-top: 3px; display: inline-block; }

    /* MAIN CONTENT */
    .site-container { max-width: 1140px; margin: 0 auto; padding: 18px 16px 32px; display: flex; flex-direction: column; gap: 18px; }

    /* MOBILE ACTION DOCK */
    .dock { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
    .dock-btn {
      min-height: 44px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
      background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 10px 4px;
      font-size: 11px; font-weight: 800; color: var(--fg); cursor: pointer; text-align: center;
    }
    .dock-btn.wa { background: ${theme.isDark ? 'rgba(22,163,74,0.18)' : '#ECFDF5'}; border-color: ${theme.isDark ? 'rgba(34,197,94,0.4)' : '#A7F3D0'}; color: ${theme.isDark ? '#4ADE80' : '#065F46'}; }
    .dock-btn .ico { font-size: 17px; }

    /* CARD SECTIONS */
    .card-sec {
      background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 18px;
      display: flex; flex-direction: column; gap: 14px;
      box-shadow: 0 8px 26px rgba(0, 0, 0, ${theme.isDark ? '0.28' : '0.04'});
    }
    .sec-h { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent); }
    .sec-sub { font-size: 11px; color: var(--muted); text-transform: none; letter-spacing: 0; font-weight: 700; }

    /* ABOUT & SPECIALTIES (ALWAYS IN BASE) */
    .about-grid { display: grid; grid-template-columns: 1fr; gap: 18px; }
    .about-title { margin: 0; font-family: var(--head-font); font-size: clamp(20px, 3vw, 26px); font-weight: 800; color: var(--fg); line-height: 1.2; }
    .about-copy { margin: 8px 0 0; font-size: 14.5px; line-height: 1.68; color: var(--muted); overflow-wrap: anywhere; }
    .leader-chip {
      margin-top: 14px; display: inline-flex; align-items: center; gap: 10px;
      background: var(--surface2); border: 1px solid var(--border); border-radius: 12px; padding: 8px 12px;
    }
    .leader-dot { width: 32px; height: 32px; border-radius: 9px; background: var(--hero-bg); color: var(--hero-fg); display: grid; place-items: center; font-size: 12px; font-weight: 800; flex-shrink: 0; }
    .specs-list { display: flex; flex-direction: column; gap: 10px; }
    .spec-card {
      background: var(--surface2); border: 1px solid var(--border); border-radius: 14px; padding: 12px 14px;
      display: flex; align-items: center; gap: 12px;
    }
    .spec-num {
      width: 30px; height: 30px; border-radius: 9px; background: var(--soft); color: var(--accent);
      display: grid; place-items: center; font-size: 12px; font-weight: 800; flex-shrink: 0;
    }
    .spec-txt { font-size: 13.5px; font-weight: 700; color: var(--fg); line-height: 1.35; overflow-wrap: anywhere; }

    /* SERVICES GRID */
    .srv-list { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .srv-item {
      display: flex; flex-direction: column; justify-content: space-between; gap: 12px; padding: 14px;
      border-radius: 16px; background: var(--surface2); border: 1px solid var(--border);
      transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    .srv-media {
      width: 100%; aspect-ratio: 16 / 10; border-radius: 11px; overflow: hidden;
      background: var(--surface2); border: 1px solid var(--border);
    }
    .srv-media img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .srv-body { display: flex; flex-direction: column; justify-content: space-between; gap: 10px; flex: 1; }
    .srv-title { font-size: 14.5px; font-weight: 800; color: var(--fg); line-height: 1.35; overflow-wrap: anywhere; }
    .srv-price { font-size: 13px; font-weight: 800; color: var(--accent); margin-top: 4px; }
    .srv-btn {
      width: 100%; min-height: 44px; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      padding: 9px 14px; border-radius: 11px; background: var(--accent); color: #FFFFFF;
      font-size: 12.5px; font-weight: 800; white-space: nowrap;
    }

    /* CLIENT REVIEWS */
    .rev-grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .rev-card {
      background: var(--surface2); border: 1px solid var(--border); border-radius: 16px; padding: 16px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
    }
    .rev-stars { color: #F59E0B; font-size: 14px; letter-spacing: 2px; line-height: 1; }
    .rev-quote { margin: 0; font-size: 13.5px; line-height: 1.55; color: var(--fg); overflow-wrap: anywhere; }
    .rev-author { display: flex; flex-direction: column; gap: 2px; font-size: 12.5px; }
    .rev-author strong { color: var(--fg); font-weight: 800; }
    .rev-author span { color: var(--muted); font-size: 11.5px; font-weight: 600; }

    /* ADD-ON ROW (UPI + LEAD FORM) */
    .addon-grid { display: grid; grid-template-columns: 1fr; gap: 16px; }
    .qr-card {
      background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 18px;
      display: flex; flex-direction: column; align-items: center; text-align: center; gap: 9px;
      box-shadow: 0 8px 26px rgba(0, 0, 0, ${theme.isDark ? '0.28' : '0.04'});
    }
    .qr-title { font-size: 13px; font-weight: 800; color: var(--fg); }
    .qr-svg svg { width: 118px; height: 118px; border: 1px solid #E2E8F0; border-radius: 12px; padding: 5px; background: #fff; display: block; }
    .qr-meta { font-size: 11.5px; color: var(--muted); font-weight: 700; word-break: break-all; }
    .qr-actions { display: flex; flex-direction: column; gap: 7px; width: 100%; max-width: 260px; }
    .qr-btn {
      min-height: 44px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; width: 100%;
      border: 1px solid var(--border); background: var(--surface2); color: var(--fg); border-radius: 11px;
      padding: 9px 14px; font-size: 12.5px; font-weight: 800; cursor: pointer;
    }
    .qr-btn.primary { background: var(--accent); color: #FFFFFF; border-color: transparent; }

    .lead-form { display: flex; flex-direction: column; gap: 10px; }
    .lead-form input, .lead-form textarea {
      width: 100%; border: 1px solid var(--border); background: var(--surface2); color: var(--fg);
      border-radius: 11px; padding: 11px 13px; font-family: inherit; font-size: 14px; font-weight: 600;
    }
    .lead-submit { min-height: 44px; border: none; border-radius: 11px; padding: 12px; background: var(--accent); color: #FFFFFF; font-family: inherit; font-size: 14px; font-weight: 800; cursor: pointer; }
    .lead-status { font-size: 12.5px; font-weight: 700; color: #166534; background: #DCFCE7; border-radius: 8px; padding: 9px 11px; }

    /* CONTACT + SHARE BAND (ALWAYS IN BASE) */
    .contact-grid { display: grid; grid-template-columns: 1fr; gap: 16px; }
    .contact-rows { display: flex; flex-direction: column; gap: 9px; }
    .c-row {
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
      padding: 10px 12px; background: var(--surface2); border: 1px solid var(--border); border-radius: 12px;
      font-size: 13px; font-weight: 700; color: var(--fg);
    }
    .c-row span:first-child { color: var(--muted); font-size: 12px; }

    .hidden { display: none !important; }

    /* FOOTER */
    .site-footer-meta {
      border-top: 1px solid var(--border); padding-top: 18px;
      display: flex; flex-direction: column; align-items: center; gap: 10px; text-align: center;
      font-size: 12px; color: var(--muted); font-weight: 700;
    }
    .brand-strip { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
    .viral-pill, .sw-pill {
      display: inline-block; padding: 6px 12px; border-radius: 999px;
      border: 1px solid var(--border); background: var(--surface); color: var(--muted); font-size: 11.5px; font-weight: 700;
    }
    .sw-pill { background: var(--soft); color: var(--fg); border-color: transparent; }
    .manage-link { text-decoration: underline; opacity: 0.85; }
    .mobile-sticky-bar { display: none; }

    @media (min-width: 768px) {
      body { padding-top: 62px; }
      .dnav-inner { padding: 11px 24px; }
      .dnav-brand { font-size: 15.5px; }
      .dnav-links { display: flex; }
      .dnav-ctas .dnav-btn:not(.wa) { display: inline-flex; }
      .dock { display: none; }
      .hero { padding: 48px 24px 56px; }
      .highlights-wrap { margin-top: -28px; padding: 0 24px; }
      .highlights-strip { grid-template-columns: repeat(3, 1fr); gap: 14px; }
      .site-container { padding: 26px 24px 52px; gap: 24px; }
      .card-sec { padding: 24px; }
      .about-grid { grid-template-columns: 1.15fr 0.85fr; gap: 24px; align-items: start; }
      .srv-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px; }
      .srv-item { padding: 15px; }
      .rev-grid { grid-template-columns: repeat(3, 1fr); gap: 14px; }
      .contact-grid { grid-template-columns: 1.15fr 0.85fr; gap: 20px; align-items: stretch; }
      .desktop-hero-ctas { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; justify-content: center; }
      .dh-btn {
        min-height: 44px; padding: 10px 18px; border-radius: 999px; font-size: 13.5px; font-weight: 800;
        display: inline-flex; align-items: center; gap: 6px; border: 1px solid rgba(255,255,255,0.28);
        background: rgba(255,255,255,0.12); color: var(--hero-fg); cursor: pointer;
      }
      .dh-btn.wa { background: #15803D; color: #FFFFFF; border-color: #15803D; }
    }
    @media (min-width: 900px) {
      .hero-inner {
        display: grid; grid-template-columns: 1.28fr 0.72fr; gap: 38px; align-items: center; text-align: left;
      }
      .hero-main .avatar { display: none; }
      .chips, .desktop-hero-ctas { justify-content: flex-start; }
      .hero-side-card {
        display: flex; flex-direction: column; align-items: center; text-align: center; gap: 11px;
        background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.24);
        border-radius: 24px; padding: 22px; backdrop-filter: blur(10px);
        box-shadow: 0 22px 48px rgba(0,0,0,0.25);
      }
      .hero-side-qr svg { width: 114px; height: 114px; border-radius: 12px; padding: 5px; background: #FFFFFF; display: block; }
      .hero-side-domain { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 800; letter-spacing: 0.02em; background: rgba(0,0,0,0.34); padding: 6px 13px; border-radius: 999px; }
      .hero-copy-btn {
        display: inline-flex; align-items: center; gap: 6px;
        border: 1px solid rgba(255,255,255,0.3); background: rgba(255,255,255,0.14); color: var(--hero-fg);
        border-radius: 999px; padding: 6px 14px; font-size: 11.5px; font-weight: 800; cursor: pointer;
      }
      .addon-grid {
        grid-template-columns: ${bothAddons ? '0.85fr 1.15fr' : 'minmax(0, 620px)'};
        justify-content: ${bothAddons ? 'stretch' : 'center'};
      }
      .site-footer-meta { flex-direction: row; justify-content: space-between; text-align: left; }
    }
    @media (max-width: 640px) {
      .highlights-wrap { margin-top: -14px; }
      .lead-form input, .lead-form textarea { font-size: 16px; }
      .site-footer-meta { padding-bottom: 84px; }
      .mobile-sticky-bar {
        position: fixed; left: 0; right: 0; bottom: 0; z-index: 60;
        display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
        background: var(--nav-bg); backdrop-filter: blur(12px);
        border-top: 1px solid var(--border);
        padding: 10px 12px max(10px, env(safe-area-inset-bottom));
        box-shadow: 0 -8px 24px rgba(0, 0, 0, ${theme.isDark ? '0.45' : '0.08'});
      }
      .sticky-btn {
        min-height: 44px; display: flex; align-items: center; justify-content: center; gap: 6px;
        border-radius: 12px; font-size: 13.5px; font-weight: 800;
      }
      .sticky-btn.call { background: var(--surface2); color: var(--fg); border: 1px solid var(--border); }
      .sticky-btn.wa { background: #15803D; color: #FFFFFF; }
    }
    @media (max-width: 360px) {
      .dock { grid-template-columns: repeat(2, 1fr); }
    }
  </style>
</head>
<body>
  ${trialBanner}
  <header class="desktop-nav" id="desktopNav">
    <div class="dnav-inner">
      <a href="#top" class="dnav-brand">
        <span class="dnav-logo">${avatarHtml}</span>
        <span>${esc(biz)}</span>
      </a>
      <nav class="dnav-links" aria-label="Section Navigation">
        <a href="#secAbout">${esc(t.navAbout)}</a>
        ${hasCatalog && services.length ? `<a href="#secCatalog">${esc(t.navSrv)}</a>` : ''}
        ${hasUpi && upi ? `<a href="#secUpiQr">${esc(t.navPay)}</a>` : ''}
        <a href="${hasLead ? '#secLeadForm' : '#secContact'}">${esc(t.navContact)}</a>
      </nav>
      <div class="dnav-ctas">
        <a class="dnav-btn" href="${esc(telHref)}">${ICO.phone} ${esc(t.call)}</a>
        <a class="dnav-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}">${ICO.wa} ${esc(t.wa)}</a>
        <button type="button" class="dnav-btn save-vcf-trigger">${ICO.user} ${esc(t.vcf)}</button>
      </div>
    </div>
  </header>

  <section class="hero${bannerData ? ' hero-has-banner' : ''}" id="top"${heroBannerStyle}>
    <div class="hero-inner">
      <div class="hero-main">
        <div class="verified">${ICO.check} ${esc(t.verified)}</div>
        <div class="avatar">${avatarHtml}</div>
        <h1>${esc(biz)}</h1>
        ${(name || role) ? `<div class="person">${esc([name, role].filter(Boolean).join(' • '))}</div>` : ''}
        ${tag ? `<div class="tagline">${esc(tag)}</div>` : ''}
        <div class="chips">
          ${city ? `<span>${ICO.map} ${esc(city)}</span>` : ''}
          ${hours ? `<span>${ICO.clock} ${esc(hours)}</span>` : ''}
          ${insta ? `<span>${ICO.insta} ${esc(insta)}</span>` : ''}
        </div>
        <div class="desktop-hero-ctas">
          <a class="dh-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}">${ICO.wa} ${esc(t.wa)}</a>
          <a class="dh-btn" href="${esc(telHref)}">${ICO.phone} ${esc(t.call)}</a>
          <a class="dh-btn" target="_blank" rel="noopener" href="${esc(mapDest)}">${ICO.map} ${esc(t.map)}</a>
          <button type="button" class="dh-btn save-vcf-trigger">${ICO.user} ${esc(t.vcf)}</button>
        </div>
      </div>

      <aside class="hero-side-card">
        <div class="avatar" style="margin-bottom:4px">${avatarHtml}</div>
        <div class="hero-side-domain">${ICO.lock} ${esc(displayHost)}</div>
        <div class="hero-side-qr">${shareQrSvg}</div>
        <button type="button" class="hero-copy-btn copy-site-link" data-url="${esc(liveUrl)}">${ICO.copy} ${esc(t.copyLink)}</button>
      </aside>
    </div>
  </section>

  <div class="highlights-wrap">
    <section class="highlights-strip" aria-label="Business Quick Highlights">
      <div class="hl-card">
        <div class="hl-ico">${ICO.map}</div>
        <div>
          <div class="hl-lbl">${esc(t.visitLbl)}</div>
          <div class="hl-val">${esc(city)}</div>
          <a class="hl-sub" target="_blank" rel="noopener" href="${esc(mapDest)}">${esc(t.openMaps)}</a>
        </div>
      </div>
      <div class="hl-card">
        <div class="hl-ico">${ICO.clock}</div>
        <div>
          <div class="hl-lbl">${esc(t.hoursLbl)}</div>
          <div class="hl-val">${esc(hours)}</div>
          <div class="hl-sub" style="color:var(--muted)">${esc(t.hoursSub)}</div>
        </div>
      </div>
      <div class="hl-card">
        <div class="hl-ico">${ICO.zap}</div>
        <div>
          <div class="hl-lbl">${esc(t.deskLbl)}</div>
          <div class="hl-val">${esc(phone || waRaw || liveUrl)}</div>
          <div class="hl-sub" style="color:var(--muted)">${esc(email || insta || displayHost)}</div>
        </div>
      </div>
    </section>
  </div>

  <main class="site-container" data-slug="${esc(slug)}" data-plan="${esc(site.plan_status || 'trial')}">
    <nav class="dock" aria-label="Quick Actions">
      <a class="dock-btn" href="${esc(telHref)}"><span class="ico">${ICO.phone}</span><span>${esc(t.call)}</span></a>
      <a class="dock-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}"><span class="ico">${ICO.wa}</span><span>${esc(t.wa)}</span></a>
      <a class="dock-btn" target="_blank" rel="noopener" href="${esc(mapDest)}"><span class="ico">${ICO.map}</span><span>${esc(t.map)}</span></a>
      <button type="button" class="dock-btn save-vcf-trigger" id="saveVcfBtn"><span class="ico">${ICO.user}</span><span>${esc(t.vcf)}</span></button>
    </nav>

    <section class="card-sec" id="secAbout">
      <div class="about-grid">
        <div>
          <div class="sec-h"><span>${esc(t.aboutKicker)}</span></div>
          <h2 class="about-title">${esc(t.aboutTitle)}</h2>
          <p class="about-copy">${esc(aboutCopy)}</p>
          ${(name || role) ? `
            <div class="leader-chip">
              <div class="leader-dot">${esc(initials(name || biz))}</div>
              <div>
                <div style="font-size:13px;font-weight:800;color:var(--fg)">${esc(name)}</div>
                ${role ? `<div style="font-size:11.5px;font-weight:600;color:var(--muted)">${esc(role)}</div>` : ''}
              </div>
            </div>` : ''}
        </div>
        <div>
          <div class="sec-h" style="margin-bottom:10px"><span>${esc(t.specHead)}</span></div>
          <div class="specs-list">
            ${specialties.map((sp, i) => `
              <div class="spec-card">
                <div class="spec-num">0${i + 1}</div>
                <div class="spec-txt">${esc(sp)}</div>
              </div>`).join('')}
          </div>
        </div>
      </div>
    </section>

    ${catalogSection}

    ${reviewsSection}

    ${hasAddonGrid ? `<div class="addon-grid">${upiSection}${leadSection}</div>` : ''}

    <section class="contact-grid" id="secContact">
      <div class="card-sec">
        <div class="sec-h"><span>${esc(t.contactHead)}</span></div>
        <div class="contact-rows">
          ${phone ? `<a class="c-row" href="${esc(telHref)}"><span style="display:inline-flex;align-items:center;gap:6px">${ICO.phone} Phone</span><span>${esc(phone)}</span></a>` : ''}
          ${waNum ? `<a class="c-row" target="_blank" rel="noopener" href="${esc(waDirectHref)}"><span style="display:inline-flex;align-items:center;gap:6px">${ICO.wa} WhatsApp</span><span>+${esc(waNum)}</span></a>` : ''}
          ${email ? `<a class="c-row" href="mailto:${esc(email)}"><span style="display:inline-flex;align-items:center;gap:6px">${ICO.mail} Email</span><span>${esc(email)}</span></a>` : ''}
          ${insta ? `<div class="c-row"><span style="display:inline-flex;align-items:center;gap:6px">${ICO.insta} Instagram</span><span>${esc(insta)}</span></div>` : ''}
          <div class="c-row"><span style="display:inline-flex;align-items:center;gap:6px">${ICO.map} Location</span><span>${esc(city)}</span></div>
          <div class="c-row"><span style="display:inline-flex;align-items:center;gap:6px">${ICO.clock} Hours</span><span>${esc(hours)}</span></div>
        </div>
        <a class="qr-btn primary" target="_blank" rel="noopener" href="${esc(mapDest)}">${ICO.map} ${esc(t.openMaps)}</a>
      </div>

      <div class="qr-card" id="secShareQr">
        <div class="qr-title">${esc(t.shareHead)}</div>
        <div class="qr-svg">${shareQrSvg}</div>
        <div class="qr-meta">${esc(displayHost)}</div>
        <div class="qr-actions">
          <button type="button" class="qr-btn copy-site-link" data-url="${esc(liveUrl)}">${ICO.copy} ${esc(t.copyLink)}</button>
          <a class="qr-btn" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(`${biz} — ${liveUrl}`)}">${ICO.wa} ${esc(t.waShare)}</a>
          <button type="button" class="qr-btn save-vcf-trigger">${ICO.user} ${esc(t.vcf)}</button>
        </div>
      </div>
    </section>

    <footer class="site-footer-meta">
      <div>© 2026 ${esc(biz)}${city ? ` • ${esc(city)}` : ''}</div>
      ${brandingFooter}
      <a class="manage-link" href="https://auragravity.in/sites?manage=${encodeURIComponent(slug)}">Owner? Edit Site or View Leads →</a>
    </footer>
  </main>

  <div class="mobile-sticky-bar" id="mobileStickyBar">
    <a class="sticky-btn call" href="${esc(telHref)}">${ICO.phone} ${esc(t.callNow)}</a>
    <a class="sticky-btn wa" target="_blank" rel="noopener" href="${esc(waDirectHref)}">${ICO.wa} ${esc(t.waNow)}</a>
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

      document.querySelectorAll('.copy-site-link').forEach(function (btn) {
        btn.addEventListener('click', async function () {
          var u = btn.getAttribute('data-url') || '';
          try { await navigator.clipboard.writeText(u); } catch (_) {}
          var orig = btn.textContent;
          btn.textContent = '✓ Copied!';
          setTimeout(function () { btn.textContent = orig; }, 1800);
        });
      });

      var leadForm = document.getElementById('visitorLeadForm');
      if (leadForm) {
        leadForm.addEventListener('submit', function (e) {
          e.preventDefault();
          var vName = String(document.getElementById('leadName').value || '').trim();
          var vPhone = String(document.getElementById('leadPhone').value || '').trim();
          var vMsg = String(document.getElementById('leadMsg').value || '').trim();
          var st = document.getElementById('leadStatus');
          var waTarget = ${JSON.stringify(waNum)};
          if (!waTarget) {
            st.classList.remove('hidden');
            st.style.color = '#991B1B';
            st.style.background = '#FEE2E2';
            st.textContent = 'Owner WhatsApp number is not configured.';
            return;
          }
          var txt = 'New Website Inquiry (' + (vcfMeta.org || vcfMeta.slug) + ')\\nName: ' + vName + '\\nPhone: ' + vPhone + (vMsg ? '\\nMessage: ' + vMsg : '') + '\\nVia: ' + (vcfMeta.url || '');
          var waUrl = 'https://wa.me/' + waTarget + '?text=' + encodeURIComponent(txt);
          st.classList.remove('hidden');
          st.style.color = '#166534';
          st.style.background = '#DCFCE7';
          st.textContent = ${JSON.stringify(t.leadOk)};
          window.location.href = waUrl;
          leadForm.reset();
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
    const m = req.url.match(/\/s\/([a-z0-9-]{3,32})/i) || req.url.match(/^\/([a-z0-9][a-z0-9-]{2,31})(?:\?|$)/i);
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

  return res.status(200).send(renderLiveSiteHtml(site, req.headers && req.headers.host));
};
