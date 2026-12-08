const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

const SACRED_HEADERS = {
  ganesh: '॥ श्री गणेशाय नमः ॥',
  om: 'ॐ श्री परमात्मने नमः',
  bismillah: '﷽ Bismillah-ir-Rahman-ir-Rahim',
  ikonkar: 'ੴ ਸਤਿ ਨਾਮੁ ॥',
  cross: '✝ With God’s Grace & Family Blessings',
  neutral: '✦ FAMILY & MARRIAGE BIODATA ✦',
};

const CORNER_SVG =
  '<svg class="bio-corner __POS__" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">' +
  '<path d="M4 4H46M4 4V46M4 4C18 4 22 18 14 26C9 31 4 26 4 20M12 12H32M12 12V32M22 4C22 14 14 22 4 22" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>' +
  '<circle cx="14" cy="14" r="2.6" fill="currentColor"/><circle cx="38" cy="10" r="1.8" fill="currentColor"/><circle cx="10" cy="38" r="1.8" fill="currentColor"/>' +
  '</svg>';

function esc(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function getInitials(name) {
  const parts = String(name || 'AS').trim().split(/\s+/).filter(Boolean);
  return (((parts[0] && parts[0][0]) || 'A') + ((parts[1] && parts[1][0]) || (parts[0] && parts[0][1]) || 'S')).toUpperCase();
}

function sanitizePhoto(raw) {
  const s = String(raw || '').trim();
  if (/^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}$/i.test(s)) {
    return s;
  }
  return '';
}

function kvRows(pairs) {
  return pairs
    .filter(([, v]) => String(v || '').trim())
    .map(([k, v]) => `<div class="b-kv"><span class="b-lbl">${esc(k)}</span><span class="b-val">${esc(v)}</span></div>`)
    .join('');
}

function buildProBiodataHtml(tplId, layout, rawData) {
  const d = rawData && typeof rawData === 'object' ? rawData : {};
  const sacredKey = d.sacred && SACRED_HEADERS[d.sacred] ? d.sacred : 'ganesh';
  const sacredLine = SACRED_HEADERS[sacredKey];
  const shape = ['circle', 'arch', 'rounded'].includes(d.photoShape) ? d.photoShape : 'arch';
  const initials = getInitials(d.fullName);
  const safePhoto = sanitizePhoto(d.photo);

  const portraitHtml = safePhoto
    ? `<img class="b-photo shape-${shape}" src="${safePhoto}" alt="${esc(d.fullName)}" />`
    : `<div class="b-monogram shape-${shape}">${esc(initials)}</div>`;

  const dobCombined = [d.dob, d.birthTime ? `at ${d.birthTime}` : '', d.birthPlace].filter(Boolean).join(' • ');
  const personalPairs = [
    ['Full Name', d.fullName],
    ['Date & Time', dobCombined],
    ['Age / Height', [d.age, d.height].filter(Boolean).join(' • ')],
    ['Religion / Caste', [d.religion, d.caste].filter(Boolean).join(' • ')],
    ['Gotra / Manglik', [d.gotra, d.manglik].filter(Boolean).join(' • ')],
    ['Complexion / Diet', [d.complexion, d.diet].filter(Boolean).join(' • ')],
    ['Languages', d.languages],
  ];

  const careerPairs = [
    ['Highest Degree', d.education],
    ['College / Institute', d.college],
    ['Profession / Role', d.occupation],
    ['Organization', d.company],
    ['Annual Income', d.income],
    ['Work Location', d.workCity],
  ];

  const familyPairs = [
    ["Father's Name", [d.fatherName, d.fatherOcc ? `(${d.fatherOcc})` : ''].filter(Boolean).join(' ')],
    ["Mother's Name", [d.motherName, d.motherOcc ? `(${d.motherOcc})` : ''].filter(Boolean).join(' ')],
    ['Siblings', d.siblings],
    ['Maternal (Nana/Mama)', d.maternal],
    ['Family Type / Values', d.familyType],
    ['Native / Hometown', d.hometown],
  ];

  const contactPairs = [
    ['Contact Person', d.contactPerson],
    ['Mobile / WhatsApp', d.phone],
    ['Email', d.email],
    ['Residence Address', d.address],
  ];

  const personalHtml = kvRows(personalPairs);
  const careerHtml = kvRows(careerPairs);
  const familyHtml = kvRows(familyPairs);
  const contactHtml = kvRows(contactPairs);
  const aboutText = String(d.about || '').trim();
  const partnerText = String(d.expectations || '').trim();
  const subLine = [d.occupation, d.workCity || d.hometown].filter(Boolean).join(' • ');

  if (layout === 'sidebar-royal') {
    const sideVitals = [
      ['Date of Birth', d.dob],
      ['Birth Time & Place', [d.birthTime, d.birthPlace].filter(Boolean).join(', ')],
      ['Age / Height', [d.age, d.height].filter(Boolean).join(' • ')],
      ['Religion / Caste', [d.religion, d.caste].filter(Boolean).join(' • ')],
      ['Gotra / Manglik', [d.gotra, d.manglik].filter(Boolean).join(' • ')],
      ['Diet / Complexion', [d.diet, d.complexion].filter(Boolean).join(' • ')],
      ['Languages', d.languages],
    ]
      .filter(([, v]) => String(v || '').trim())
      .map(([k, v]) => `<div class="bio-sb-row"><strong>${esc(k)}</strong>${esc(v)}</div>`)
      .join('');

    const sideContact = [
      ['Contact', d.contactPerson],
      ['Phone', d.phone],
      ['Email', d.email],
      ['Address', d.address],
    ]
      .filter(([, v]) => String(v || '').trim())
      .map(([k, v]) => `<div class="bio-sb-row"><strong>${esc(k)}</strong>${esc(v)}</div>`)
      .join('');

    return `
      <div class="bio-sb-grid">
        <aside class="bio-sb-aside">
          <div style="display:flex;flex-direction:column;align-items:center;text-align:center;gap:8px">
            ${portraitHtml}
            <div class="b-sacred" style="text-align:center">${esc(sacredLine)}</div>
            <h1 class="b-name" style="text-align:center">${esc(d.fullName || 'Candidate Name')}</h1>
            ${subLine ? `<div class="b-sub" style="text-align:center">${esc(subLine)}</div>` : ''}
          </div>
          ${sideVitals ? `<div><div class="bio-sb-h">Personal Profile</div>${sideVitals}</div>` : ''}
          ${sideContact ? `<div><div class="bio-sb-h">Family Contact</div>${sideContact}</div>` : ''}
        </aside>
        <div class="bio-sb-main">
          ${careerHtml ? `<section><h2 class="b-sec-h">Education &amp; Career</h2>${careerHtml}</section>` : ''}
          ${familyHtml ? `<section><h2 class="b-sec-h">Family Background</h2>${familyHtml}</section>` : ''}
          ${aboutText ? `<section><h2 class="b-sec-h">About &amp; Lifestyle</h2><p class="b-about">${esc(aboutText)}</p></section>` : ''}
          ${partnerText ? `<section><h2 class="b-sec-h">Partner Preference</h2><p class="b-about">${esc(partnerText)}</p></section>` : ''}
        </div>
      </div>`;
  }

  if (layout === 'masthead-royal') {
    return `
      <div class="bio-mh-wrap">
        <header class="bio-mh-top">
          <div style="flex:1">
            <div class="b-sacred">${esc(sacredLine)}</div>
            <h1 class="b-name">${esc(d.fullName || 'Candidate Name')}</h1>
            ${subLine ? `<div class="b-sub">${esc(subLine)}</div>` : ''}
          </div>
          ${portraitHtml}
        </header>
        <div class="bio-mh-body">
          <div class="bio-2col">
            <div class="bio-sec-card"><h2 class="b-sec-h">Personal Details</h2>${personalHtml}</div>
            <div class="bio-sec-card"><h2 class="b-sec-h">Education &amp; Career</h2>${careerHtml}</div>
          </div>
          <div class="bio-sec-card"><h2 class="b-sec-h">Family Background</h2>${familyHtml}</div>
          ${aboutText || partnerText ? `
            <div class="bio-2col">
              ${aboutText ? `<div class="bio-sec-card"><h2 class="b-sec-h">About Me &amp; Hobbies</h2><p class="b-about">${esc(aboutText)}</p></div>` : ''}
              ${partnerText ? `<div class="bio-sec-card"><h2 class="b-sec-h">Partner Expectations</h2><p class="b-about">${esc(partnerText)}</p></div>` : ''}
            </div>` : ''}
          ${contactHtml ? `<div class="bio-contact-band"><div style="width:100%"><h2 class="b-sec-h" style="margin-bottom:5px">Contact &amp; Residence</h2><div class="bio-2col">${contactHtml}</div></div></div>` : ''}
        </div>
      </div>`;
  }

  if (layout === 'editorial-luxe') {
    return `
      <div class="bio-ed-wrap">
        <header class="bio-ed-head">
          <div>
            <div class="b-sacred" style="color:var(--r-accent)">${esc(sacredLine)}</div>
            <h1 class="b-name">${esc(d.fullName || 'Candidate Name')}</h1>
            ${subLine ? `<div class="b-sub" style="color:#57534E;margin-top:4px">${esc(subLine)}</div>` : ''}
          </div>
          ${portraitHtml}
        </header>
        <div class="bio-2col">
          <div class="bio-sec-card"><h2 class="b-sec-h">Personal Details</h2>${personalHtml}</div>
          <div class="bio-sec-card"><h2 class="b-sec-h">Education &amp; Career</h2>${careerHtml}</div>
        </div>
        <div class="bio-sec-card"><h2 class="b-sec-h">Family Heritage</h2>${familyHtml}</div>
        ${aboutText || partnerText ? `
          <div class="bio-2col">
            ${aboutText ? `<div class="bio-sec-card"><h2 class="b-sec-h">Personal Note</h2><p class="b-about">${esc(aboutText)}</p></div>` : ''}
            ${partnerText ? `<div class="bio-sec-card"><h2 class="b-sec-h">Partner Preference</h2><p class="b-about">${esc(partnerText)}</p></div>` : ''}
          </div>` : ''}
        ${contactHtml ? `<div class="bio-contact-band"><div style="width:100%"><h2 class="b-sec-h" style="margin-bottom:5px">Family Contact Details</h2><div class="bio-2col">${contactHtml}</div></div></div>` : ''}
      </div>`;
  }

  // Default: framed-ornate
  const corners = ['tl', 'tr', 'bl', 'br'].map((pos) => CORNER_SVG.replace('__POS__', pos)).join('');
  return `
    <div class="bio-ornate-outer">
      <div class="bio-ornate-inner">
        <div class="bio-ornate-body">
          ${corners}
          <div class="b-sacred" style="text-align:center;color:var(--r-accent)">${esc(sacredLine)}</div>
          <div class="bio-hero-row">
            <div style="flex:1">
              <h1 class="b-name">${esc(d.fullName || 'Candidate Name')}</h1>
              ${subLine ? `<div class="b-sub" style="color:#57534E;margin-top:3px">${esc(subLine)}</div>` : ''}
              ${d.age || d.height || d.dob ? `<div style="font-size:11.2px;font-weight:600;color:#44403C;margin-top:6px">${esc([d.dob, d.age, d.height].filter(Boolean).join(' • '))}</div>` : ''}
            </div>
            ${portraitHtml}
          </div>
          <div class="bio-2col">
            <div class="bio-sec-card"><h2 class="b-sec-h">Personal Details</h2>${personalHtml}</div>
            <div class="bio-sec-card"><h2 class="b-sec-h">Education &amp; Career</h2>${careerHtml}</div>
          </div>
          <div class="bio-sec-card"><h2 class="b-sec-h">Family Background</h2>${familyHtml}</div>
          ${aboutText || partnerText ? `
            <div class="bio-2col">
              ${aboutText ? `<div class="bio-sec-card"><h2 class="b-sec-h">About &amp; Lifestyle</h2><p class="b-about">${esc(aboutText)}</p></div>` : ''}
              ${partnerText ? `<div class="bio-sec-card"><h2 class="b-sec-h">Partner Expectations</h2><p class="b-about">${esc(partnerText)}</p></div>` : ''}
            </div>` : ''}
          ${contactHtml ? `<div class="bio-contact-band"><div style="width:100%"><h2 class="b-sec-h" style="margin-bottom:5px">Contact &amp; Residence</h2><div class="bio-2col">${contactHtml}</div></div></div>` : ''}
        </div>
      </div>
    </div>`;
}

async function callSupabaseRedeem(code, deviceId) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const resp = await fetch(`${SUPABASE_URL}/rest/v1/rpc/redeem_biodata_pro_code`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
      },
      body: JSON.stringify({ input_code: code, device_id: deviceId }),
      signal: ctrl.signal,
    });
    const text = await resp.text();
    let json = null;
    try {
      json = JSON.parse(text);
    } catch (_) {
      json = null;
    }
    if (resp.status === 404 || (json && json.code === 'PGRST202')) {
      return { status: 503, data: { ok: false, error: 'Biodata Pro database RPC not initialized yet. Contact 7417174025.' } };
    }
    if (!resp.ok || !json || typeof json !== 'object') {
      return { status: 502, data: { ok: false, error: 'Unable to verify Pro access right now.' } };
    }
    return { status: 200, data: json };
  } finally {
    clearTimeout(timer);
  }
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    return res.status(204).end();
  }
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  let body = {};
  try {
    body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : req.body || {};
  } catch (_) {
    return res.status(400).json({ ok: false, error: 'Invalid JSON body' });
  }

  const action = String(body.action || 'verify').trim().toLowerCase();
  const code = String(body.code || '').trim().toUpperCase();
  const deviceId = String(body.device_id || '').trim().slice(0, 80);

  if (code.length < 6 || deviceId.length < 6) {
    return res.status(403).json({ ok: false, error: 'Enter a valid Unlock Code' });
  }

  let rpc;
  try {
    rpc = await callSupabaseRedeem(code, deviceId);
  } catch (_) {
    return res.status(503).json({ ok: false, error: 'Verification service temporarily unavailable.' });
  }

  if (rpc.status !== 200) {
    return res.status(rpc.status).json(rpc.data);
  }
  const dbRes = rpc.data;
  if (!dbRes.ok) {
    return res.status(403).json({ ok: false, error: dbRes.error || 'Invalid Unlock Code' });
  }

  const templates = Array.isArray(dbRes.templates) ? dbRes.templates : [];

  if (action === 'render') {
    const tplId = String(body.tpl || '').trim().toLowerCase();
    const tplMeta = templates.find((t) => t && t.id === tplId);
    if (!tplMeta) {
      return res.status(404).json({ ok: false, error: 'Selected Pro template is not active.' });
    }
    const html = buildProBiodataHtml(tplMeta.id, tplMeta.layout, body.data);
    return res.status(200).json({
      ok: true,
      tpl: tplMeta.id,
      layout: tplMeta.layout,
      html,
      css: tplMeta.css || '',
      uses_left: dbRes.uses_left,
      max_uses: dbRes.max_uses,
    });
  }

  const combinedCss = templates.map((t) => (t && t.css) || '').join('\n');
  const metaOnly = templates.map(({ css, ...rest }) => rest);
  return res.status(200).json({
    ok: true,
    uses_left: dbRes.uses_left,
    max_uses: dbRes.max_uses,
    css: combinedCss,
    templates: metaOnly,
  });
};
