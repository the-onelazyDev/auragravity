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

function getInitials(name) {
  const parts = String(name || 'AS').trim().split(/\s+/).filter(Boolean);
  return ((parts[0] && parts[0][0]) || 'A') + ((parts[1] && parts[1][0]) || (parts[0] && parts[0][1]) || 'S');
}

function sanitizePhoto(raw) {
  const s = String(raw || '').trim();
  if (/^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,220000}$/i.test(s)) {
    return s;
  }
  return '';
}

function splitSkills(d) {
  return [d.skills1, d.skills2, d.skills3]
    .flatMap((s) => String(s || '').split(','))
    .map((s) => s.trim())
    .filter(Boolean);
}

function buildProResumeHtml(tplId, layout, rawData) {
  const d = rawData && typeof rawData === 'object' ? rawData : {};
  const initials = getInitials(d.name).toUpperCase();
  const safePhoto = sanitizePhoto(d.photo);
  const avatarHtml = safePhoto
    ? `<img class="r-avatar" src="${safePhoto}" alt="${esc(d.name)}" />`
    : `<div class="r-monogram">${esc(initials)}</div>`;

  const expList = Array.isArray(d.exp) ? d.exp : [];
  const projList = Array.isArray(d.proj) ? d.proj : [];
  const eduList = Array.isArray(d.edu) ? d.edu : [];
  const achList = (Array.isArray(d.achievements) ? d.achievements : [])
    .map((a) => String(a || '').trim())
    .filter(Boolean);

  const expHtml = expList
    .map((e) => {
      const bullets = (Array.isArray(e && e.bullets) ? e.bullets : [])
        .map((b) => String(b || '').trim())
        .filter(Boolean);
      const cls = layout === 'sidebar-left' ? 'tl-entry' : 'r-entry';
      return `
        <div class="${cls}">
          <div class="r-entry-top"><span class="r-entry-title">${esc(e && e.title)}</span><span class="r-entry-date">${esc(e && e.dates)}</span></div>
          <div class="r-entry-top"><span class="r-entry-sub">${esc(e && e.org)}</span><span class="r-entry-date">${esc(e && e.loc)}</span></div>
          ${bullets.length ? `<ul class="r-ul">${bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>` : ''}
        </div>`;
    })
    .join('');

  const projHtml = projList
    .map((p) => {
      const bullets = (Array.isArray(p && p.bullets) ? p.bullets : [])
        .map((b) => String(b || '').trim())
        .filter(Boolean);
      return `
        <div class="r-entry">
          <div class="r-entry-top">
            <span class="r-entry-title">${esc(p && p.title)}${p && p.stack ? ` <span style="font-weight:500;color:#475569">| ${esc(p.stack)}</span>` : ''}</span>
            <span class="r-entry-date">${esc(p && p.dates)}</span>
          </div>
          ${bullets.length ? `<ul class="r-ul">${bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>` : ''}
        </div>`;
    })
    .join('');

  const eduHtml = eduList
    .map(
      (ed) => `
      <div class="r-entry">
        <div class="r-entry-top"><span class="r-entry-title">${esc(ed && ed.school)}</span><span class="r-entry-date">${esc(ed && ed.dates)}</span></div>
        <div class="r-entry-top"><span class="r-entry-sub">${esc(ed && ed.degree)}</span><span class="r-entry-date">${esc(ed && ed.score)}</span></div>
      </div>`
    )
    .join('');

  const achHtml = achList.length ? `<ul class="r-ul">${achList.map((a) => `<li>${esc(a)}</li>`).join('')}</ul>` : '';
  const hlItems = String(d.highlights || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, 3);
  const allSkills = splitSkills(d);
  const skillPillsDark = allSkills.map((s) => `<span class="sb-pill">${esc(s)}</span>`).join('');
  const skillPillsLight = allSkills.map((s) => `<span class="r-pill">${esc(s)}</span>`).join('');
  const skillLinesHtml = [
    d.skills1 ? `<div class="r-skill-line"><strong>Languages &amp; Core:</strong> ${esc(d.skills1)}</div>` : '',
    d.skills2 ? `<div class="r-skill-line"><strong>Frameworks &amp; Tech:</strong> ${esc(d.skills2)}</div>` : '',
    d.skills3 ? `<div class="r-skill-line"><strong>Tools &amp; Cloud:</strong> ${esc(d.skills3)}</div>` : '',
  ]
    .filter(Boolean)
    .join('');

  const contactsInline = [
    d.phone ? `📞 ${esc(d.phone)}` : '',
    d.email ? `<a href="mailto:${esc(d.email)}">${esc(d.email)}</a>` : '',
    d.city ? esc(d.city) : '',
    d.linkedin ? esc(d.linkedin) : '',
    d.portfolio ? esc(d.portfolio) : '',
  ]
    .filter(Boolean)
    .join(' • ');

  const summaryHtml =
    d.showSummary && String(d.summary || '').trim()
      ? `<p class="r-summary">${esc(d.summary)}</p>`
      : '';

  if (layout === 'sidebar-left') {
    const contactBlock = [
      d.phone ? `<div class="sb-contact-item">📞 ${esc(d.phone)}</div>` : '',
      d.email ? `<div class="sb-contact-item">✉️ ${esc(d.email)}</div>` : '',
      d.city ? `<div class="sb-contact-item">📍 ${esc(d.city)}</div>` : '',
      d.linkedin ? `<div class="sb-contact-item">🔗 ${esc(d.linkedin)}</div>` : '',
      d.portfolio ? `<div class="sb-contact-item">💻 ${esc(d.portfolio)}</div>` : '',
    ]
      .filter(Boolean)
      .join('');

    const sbEdu = eduList
      .map(
        (ed) => `
        <div style="margin-bottom:8px">
          <div class="sb-edu-title">${esc(ed && ed.school)}</div>
          <div class="sb-edu-sub">${esc(ed && ed.degree)}</div>
          <div class="sb-edu-sub">${esc(ed && ed.dates)} • ${esc(ed && ed.score)}</div>
        </div>`
      )
      .join('');

    const sbAch = achList
      .map((a) => `<div class="sb-edu-sub" style="margin-bottom:4px">• ${esc(a)}</div>`)
      .join('');

    return `
      <div class="sb-grid">
        <aside class="sb-aside">
          <div>
            ${avatarHtml}
            <h1 class="r-name">${esc(d.name || 'Your Full Name')}</h1>
            ${d.role ? `<div class="r-role">${esc(d.role)}</div>` : ''}
          </div>
          <div><div class="sb-sec-h">Contact</div>${contactBlock}</div>
          ${allSkills.length ? `<div><div class="sb-sec-h">Skills</div><div class="r-pill-wrap">${skillPillsDark}</div></div>` : ''}
          ${sbEdu ? `<div><div class="sb-sec-h">Education</div>${sbEdu}</div>` : ''}
          ${sbAch ? `<div><div class="sb-sec-h">Achievements</div>${sbAch}</div>` : ''}
        </aside>
        <div class="sb-main">
          ${summaryHtml ? `<section><h2 class="r-sec-title">Profile</h2>${summaryHtml}</section>` : ''}
          ${expHtml ? `<section><h2 class="r-sec-title">Experience</h2>${expHtml}</section>` : ''}
          ${projHtml ? `<section><h2 class="r-sec-title">Key Projects</h2>${projHtml}</section>` : ''}
        </div>
      </div>`;
  }

  if (layout === 'sidebar-right') {
    const kpiCards = hlItems.map((h) => `<div class="kpi-card">✦ ${esc(h)}</div>`).join('');
    const smallAvatar = safePhoto
      ? `<img class="r-avatar" style="margin:0;width:68px;height:68px" src="${safePhoto}" alt="${esc(d.name)}" />`
      : `<div class="r-monogram" style="margin:0;width:60px;height:60px;font-size:20px">${esc(initials)}</div>`;

    return `
      <div class="sr-wrap">
        <header class="sr-banner">
          <div>
            <h1 class="r-name">${esc(d.name || 'Your Full Name')}</h1>
            ${d.role ? `<div class="r-role">${esc(d.role)}</div>` : ''}
            ${contactsInline ? `<div class="r-contact">${contactsInline}</div>` : ''}
          </div>
          ${smallAvatar}
        </header>
        <div class="sr-body">
          <div class="sr-left">
            ${summaryHtml ? `<section><h2 class="r-sec-title">Executive Summary</h2>${summaryHtml}</section>` : ''}
            ${expHtml ? `<section><h2 class="r-sec-title">Experience</h2>${expHtml}</section>` : ''}
            ${projHtml ? `<section><h2 class="r-sec-title">Projects</h2>${projHtml}</section>` : ''}
          </div>
          <aside class="sr-right">
            ${kpiCards ? `<div><h2 class="r-sec-title">Key Impact</h2><div style="display:flex;flex-direction:column;gap:6px">${kpiCards}</div></div>` : ''}
            ${allSkills.length ? `<div><h2 class="r-sec-title">Core Skills</h2><div class="r-pill-wrap">${skillPillsLight}</div></div>` : ''}
            ${eduHtml ? `<div><h2 class="r-sec-title">Education</h2>${eduHtml}</div>` : ''}
            ${achHtml ? `<div><h2 class="r-sec-title">Achievements</h2>${achHtml}</div>` : ''}
          </aside>
        </div>
      </div>`;
  }

  // fullbleed
  const headerTag = `
    <header class="fb-head">
      <div>
        <h1 class="r-name">${esc(d.name || 'Your Full Name')}</h1>
        ${d.role ? `<div class="r-role">${esc(d.role)}</div>` : ''}
        ${tplId !== 'wallstreet' && contactsInline ? `<div class="r-contact">${contactsInline}</div>` : ''}
      </div>
      ${tplId === 'wallstreet' && contactsInline ? `<div class="r-contact">${contactsInline}</div>` : ''}
    </header>`;

  const bodyInner = `
    <div class="fb-body">
      ${tplId === 'wallstreet' && hlItems.length ? `<div class="ws-kpi-band">${hlItems.map((h) => `<div>✦ ${esc(h)}</div>`).join('')}</div>` : ''}
      ${summaryHtml ? `<section><h2 class="r-sec-title">Summary</h2>${summaryHtml}</section>` : ''}
      ${expHtml ? `<section><h2 class="r-sec-title">Experience</h2>${expHtml}</section>` : ''}
      ${projHtml ? `<section><h2 class="r-sec-title">Projects</h2>${projHtml}</section>` : ''}
      <div class="fb-2col">
        <div>
          ${eduHtml ? `<section><h2 class="r-sec-title">Education</h2>${eduHtml}</section>` : ''}
          ${achHtml ? `<section><h2 class="r-sec-title">Achievements</h2>${achHtml}</section>` : ''}
        </div>
        <div>
          ${allSkills.length ? `<section><h2 class="r-sec-title">Technical Skills</h2>${tplId === 'faang' || tplId === 'swiss' ? `<div class="r-pill-wrap">${skillPillsLight}</div>` : skillLinesHtml}</section>` : ''}
        </div>
      </div>
    </div>`;

  return tplId === 'oxford'
    ? `<div class="ox-frame"><div class="ox-inner">${headerTag}${bodyInner}</div></div>`
    : `<div class="fb-wrap">${headerTag}${bodyInner}</div>`;
}

async function callSupabaseRedeem(code, deviceId) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const resp = await fetch(`${SUPABASE_URL}/rest/v1/rpc/redeem_resume_pro_code`, {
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
      return { status: 503, data: { ok: false, error: 'Pro database RPC not initialized yet. Contact 7417174025.' } };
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
    const html = buildProResumeHtml(tplMeta.id, tplMeta.layout, body.data);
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
