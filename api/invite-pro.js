const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

const SACRED_HEADERS = {
  ganesh: '॥ श्री गणेशाय नमः ॥',
  om: 'ॐ श्री परमात्मने नमः',
  bismillah: '﷽ Bismillah-ir-Rahman-ir-Rahim',
  ikonkar: 'ੴ ਸਤਿ ਨਾਮੁ ॥',
  cross: '✝ With God’s Grace & Family Blessings',
  neutral: '✦ CORDIAL INVITATION ✦',
};

const CORNER_SVG =
  '<svg class="inv-corner __POS__" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">' +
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
  const clean = String(name || 'AA').replace(/&/g, ' ').trim();
  const parts = clean.split(/\s+/).filter(Boolean);
  return (((parts[0] && parts[0][0]) || 'A') + ((parts[1] && parts[1][0]) || (parts[0] && parts[0][1]) || 'A')).toUpperCase();
}

function sanitizePhoto(raw) {
  const s = String(raw || '').trim();
  if (/^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}$/i.test(s)) {
    return s;
  }
  return '';
}

function buildMapUrl(rawUrl, venueName, venueAddr) {
  const u = String(rawUrl || '').trim();
  if (/^https?:\/\//i.test(u)) return u.slice(0, 320);
  const query = [venueName, venueAddr].filter(Boolean).join(', ').trim();
  return query ? `https://maps.google.com/?q=${encodeURIComponent(query)}` : '';
}

function buildProInviteHtml(tplId, layout, rawData) {
  const d = rawData && typeof rawData === 'object' ? rawData : {};
  const isHi = d.lang === 'hi';
  const sacredKey = d.sacred && SACRED_HEADERS[d.sacred] ? d.sacred : 'ganesh';
  const sacredLine = (isHi && sacredKey === 'neutral') ? '✦ सादर निमंत्रण ✦' : SACRED_HEADERS[sacredKey];
  const shape = d.photoShape && ['circle', 'arch', 'rounded'].includes(d.photoShape) ? d.photoShape : 'arch';
  const safePhoto = sanitizePhoto(d.photo);
  const portraitHtml = safePhoto
    ? `<img class="inv-photo shape-${shape}" src="${safePhoto}" alt="${esc(d.names || 'Invitation')}" />`
    : `<div class="inv-monogram shape-${shape}">${esc(getInitials(d.names))}</div>`;

  const kicker = esc(d.eventType || (isHi ? 'शुभ विवाह निमंत्रण' : 'Wedding Invitation'));
  const hostLine = esc(d.hostLine || 'Together with their families, joyfully invite you');
  const names = esc(d.names || 'Aarav & Ananya');
  const subNote = esc(d.subNote || 'Request the honour of your gracious presence & blessings');
  const dateText = esc(d.dateText || 'Sunday, 14th December 2026');
  const timeText = esc(d.timeText || '7:00 PM Onwards');
  const venueName = esc(d.venueName || 'The Grand Taj Courtyard');
  const venueAddr = esc(d.venueAddr || 'Civil Lines, Jaipur, Rajasthan');
  const rsvpText = esc(d.rsvp || '');
  const familySign = esc(d.familySign || '');

  const events = Array.isArray(d.events) ? d.events.slice(0, 3) : [];
  const itinHtml = events
    .filter((ev) => ev && (String(ev.name || '').trim() || String(ev.when || '').trim()))
    .map(
      (ev) =>
        `<div class="inv-itin-row"><strong>${esc(ev.name || '')}</strong><span>${esc(ev.when || '')}</span></div>`
    )
    .join('');

  const mapUrl = d.showQr !== false ? buildMapUrl(d.mapUrl, d.venueName, d.venueAddr) : '';
  const qrBlock = mapUrl
    ? `<div class="inv-qr-box"><div class="inv-qr-mount" data-qr-url="${esc(mapUrl)}"></div><div class="inv-qr-cap"><strong>${isHi ? '📍 मैप के लिए स्कैन करें' : '📍 SCAN FOR VENUE MAP'}</strong><span>${isHi ? 'गूगल मैप्स लोकेशन' : 'Google Maps Directions'}</span></div></div>`
    : '';
  const rsvpLbl = isHi ? 'संपर्क:' : 'RSVP:';

  const bodyBlock = `
    ${portraitHtml}
    <p class="inv-host inv-muted">${hostLine}</p>
    <p class="inv-sub inv-muted">${subNote}</p>
    <div class="inv-card-box">
      <div class="inv-date-line">${dateText} • ${timeText}</div>
      <div class="inv-venue-name">${venueName}</div>
      <div class="inv-venue-addr inv-muted">${venueAddr}</div>
    </div>
    ${itinHtml ? `<div class="inv-itin-list">${itinHtml}</div>` : ''}
    <div class="inv-footer-row">
      <div class="inv-rsvp-col">
        ${rsvpText ? `<div class="inv-rsvp">${rsvpLbl} <strong>${rsvpText}</strong></div>` : ''}
        ${familySign ? `<div class="inv-sign inv-muted">${familySign}</div>` : ''}
      </div>
      ${qrBlock}
    </div>
  `;

  if (layout === 'palace-frame' || layout === 'festive-arch') {
    return `
      <div class="inv-palace-top">
        <div class="inv-sacred">${esc(sacredLine)}</div>
        <div class="inv-kicker">${kicker}</div>
        <h1 class="inv-names">${names}</h1>
      </div>
      <div class="inv-palace-body">
        ${bodyBlock}
      </div>`;
  }

  const corners = ['tl', 'tr', 'bl', 'br'].map((pos) => CORNER_SVG.replace('__POS__', pos)).join('');
  return `
    <div class="inv-outer">
      <div class="inv-inner">
        ${corners}
        <div class="inv-head-stack">
          <div class="inv-sacred">${esc(sacredLine)}</div>
          <div class="inv-kicker">${kicker}</div>
          <h1 class="inv-names">${names}</h1>
        </div>
        ${bodyBlock}
      </div>
    </div>`;
}

async function callSupabaseRedeem(code, deviceId) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const resp = await fetch(`${SUPABASE_URL}/rest/v1/rpc/redeem_invite_pro_code`, {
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
      return { status: 503, data: { ok: false, error: 'Invite Pro database RPC not initialized yet. Contact 7417174025.' } };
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
    const html = buildProInviteHtml(tplMeta.id, tplMeta.layout, body.data);
    return res.status(200).json({
      ok: true,
      tpl: tplMeta.id,
      layout: tplMeta.layout,
      html,
      css: tplMeta.css || '',
      theme: tplMeta.theme || {},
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
