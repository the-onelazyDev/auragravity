const crypto = require('crypto');

const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

const VALID_THEMES = new Set([
  'ivory', 'slate', 'emerald', 'sunset', 'minimal',
  'obsidian', 'marble', 'sapphire', 'saffron', 'rose'
]);

function sanitizeSlug(raw) {
  return String(raw || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9-]/g, '')
    .replace(/^-+|-+$/g, '')
    .slice(0, 32);
}

function pinHash(slug, pin) {
  return crypto
    .createHash('sha256')
    .update(`${slug}:${String(pin || '').trim()}`)
    .digest('hex');
}

function sanitizeImg(raw, maxLen = 280000) {
  const s = String(raw || '').trim();
  if (s.length <= maxLen && /^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]+$/i.test(s)) {
    return s;
  }
  return '';
}

function cleanStr(val, max = 140) {
  return String(val || '').trim().slice(0, max);
}

function sanitizePayload(raw) {
  const p = raw && typeof raw === 'object' ? raw : {};
  const theme = VALID_THEMES.has(String(p.theme || '').toLowerCase()) ? String(p.theme).toLowerCase() : 'ivory';
  const lang = p.lang === 'hi' ? 'hi' : 'en';
  const rawSvcs = Array.isArray(p.services) ? p.services.slice(0, 8) : [];
  const services = rawSvcs
    .map((s) => ({
      title: cleanStr(s && s.title, 90),
      price: cleanStr(s && s.price, 32),
      photo: sanitizeImg(s && s.photo, 120000),
    }))
    .filter((s) => s.title);

  const rawReviews = Array.isArray(p.reviews) ? p.reviews.slice(0, 6) : [];
  const reviews = rawReviews
    .map((r) => ({
      name: cleanStr(r && r.name, 60),
      role: cleanStr(r && r.role, 70),
      rating: Math.max(1, Math.min(5, parseInt(r && r.rating, 10) || 5)),
      text: cleanStr(r && r.text, 240),
    }))
    .filter((r) => r.name && r.text);

  return {
    lang,
    theme,
    biz: cleanStr(p.biz, 90),
    name: cleanStr(p.name, 70),
    role: cleanStr(p.role, 90),
    city: cleanStr(p.city, 80),
    tag: cleanStr(p.tag, 160),
    about: cleanStr(p.about, 420),
    phone: cleanStr(p.phone, 24),
    wa: cleanStr(p.wa, 24),
    email: cleanStr(p.email, 90),
    hours: cleanStr(p.hours, 60),
    upi: cleanStr(p.upi, 70),
    insta: cleanStr(p.insta, 60),
    mapUrl: cleanStr(p.mapUrl, 300),
    photoData: sanitizeImg(p.photoData, 280000),
    bannerData: sanitizeImg(p.bannerData, 360000),
    selectedFeatures: (Array.isArray(p.selectedFeatures) ? p.selectedFeatures : [])
      .filter((f) => ['upi_qr', 'catalog', 'lead_form', 'pro_brand'].includes(String(f))),
    services,
    reviews,
  };
}

async function callRpc(fnName, params) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 7000);
  try {
    const res = await fetch(`${SUPABASE_URL}/rest/v1/rpc/${fnName}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
        Authorization: `Bearer ${SUPABASE_KEY}`,
      },
      body: JSON.stringify(params || {}),
      signal: ctrl.signal,
    });
    const text = await res.text();
    let data = {};
    try {
      data = JSON.parse(text || '{}');
    } catch (_) {
      data = { ok: false, error: 'Invalid response from database.' };
    }
    const rawReviews = Array.isArray(p.reviews) ? p.reviews.slice(0, 6) : [];
  const reviews = rawReviews
    .map((r) => ({
      name: cleanStr(r && r.name, 60),
      role: cleanStr(r && r.role, 70),
      rating: Math.max(1, Math.min(5, parseInt(r && r.rating, 10) || 5)),
      text: cleanStr(r && r.text, 240),
    }))
    .filter((r) => r.name && r.text);

  return { status: res.status, data };
  } finally {
    clearTimeout(timer);
  }
}

module.exports = async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') return res.status(204).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method not allowed' });

  let body = {};
  try {
    body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : req.body || {};
  } catch (_) {
    return res.status(400).json({ ok: false, error: 'Invalid JSON body' });
  }

  const action = String(body.action || '').trim().toLowerCase();
  const slug = sanitizeSlug(body.slug);

  try {
    if (action === 'check_slug') {
      const rpc = await callRpc('check_site_slug', { p_slug: slug });
      return res.status(rpc.status === 200 ? 200 : 500).json(rpc.data);
    }

    if (action === 'submit_lead') {
      if (!slug) return res.status(400).json({ ok: false, error: 'Missing site link.' });
      const rpc = await callRpc('submit_site_lead', {
        p_slug: slug,
        p_name: cleanStr(body.name, 100),
        p_phone: cleanStr(body.phone, 32),
        p_message: cleanStr(body.message, 500),
      });
      const ok = rpc.status === 200 && rpc.data && rpc.data.ok;
      return res.status(ok ? 200 : 400).json(rpc.data);
    }

    if (action === 'publish') {
      const pin = String(body.pin || '').trim();
      if (!/^[a-z0-9][a-z0-9-]{2,31}$/.test(slug)) {
        return res.status(400).json({ ok: false, error: 'Website link must be 3–32 lowercase letters, numbers, or hyphens.' });
      }
      if (pin.length < 4 || pin.length > 16) {
        return res.status(400).json({ ok: false, error: 'Choose an Owner PIN (4 to 16 characters) so only you can edit.' });
      }
      const payload = sanitizePayload(body.payload);
      const monthlyPrice = Math.max(99, Math.min(9999, parseInt(body.monthly_price, 10) || 99));
      const rpc = await callRpc('publish_or_update_site', {
        p_slug: slug,
        p_pin_hash: pinHash(slug, pin),
        p_owner_phone: cleanStr(body.owner_phone || payload.wa || payload.phone, 24),
        p_payload: payload,
        p_monthly_price: monthlyPrice,
      });
      const ok = rpc.status === 200 && rpc.data && rpc.data.ok;
      return res.status(ok ? 200 : 403).json(rpc.data);
    }

    if (action === 'load_owner') {
      const pin = String(body.pin || '').trim();
      if (!slug || pin.length < 4) {
        return res.status(400).json({ ok: false, error: 'Enter your website link and Owner PIN.' });
      }
      const rpc = await callRpc('get_owner_site', {
        p_slug: slug,
        p_pin_hash: pinHash(slug, pin),
      });
      const ok = rpc.status === 200 && rpc.data && rpc.data.ok;
      return res.status(ok ? 200 : 403).json(rpc.data);
    }

    if (action === 'redeem_code') {
      const pin = String(body.pin || '').trim();
      const code = String(body.code || '').trim().toUpperCase();
      if (!slug || pin.length < 4 || code.length < 6) {
        return res.status(400).json({ ok: false, error: 'Enter your website link, Owner PIN, and Plan Code.' });
      }
      const rpc = await callRpc('redeem_site_plan_code', {
        p_slug: slug,
        p_pin_hash: pinHash(slug, pin),
        p_code: code,
      });
      const ok = rpc.status === 200 && rpc.data && rpc.data.ok;
      return res.status(ok ? 200 : 403).json(rpc.data);
    }

    return res.status(400).json({ ok: false, error: 'Unknown action' });
  } catch (_) {
    return res.status(503).json({ ok: false, error: 'Site service temporarily unavailable.' });
  }
};
