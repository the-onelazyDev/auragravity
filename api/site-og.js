const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

function sanitizeSlug(raw) {
  return String(raw || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9-]/g, '')
    .replace(/^-+|-+$/g, '')
    .slice(0, 32);
}

module.exports = async (req, res) => {
  const slug = sanitizeSlug(req.query && req.query.slug);
  if (!slug) {
    return res.redirect(302, 'https://auragravity.in/og-cover.jpg');
  }

  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 5000);
    const rpcRes = await fetch(`${SUPABASE_URL}/rest/v1/rpc/get_public_site`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
        Authorization: `Bearer ${SUPABASE_KEY}`,
      },
      body: JSON.stringify({ p_slug: slug }),
      signal: ctrl.signal,
    });
    clearTimeout(timer);
    if (!rpcRes.ok) {
      return res.redirect(302, 'https://auragravity.in/og-cover.jpg');
    }
    const site = await rpcRes.json();
    const p = site && site.payload && typeof site.payload === 'object' ? site.payload : {};
    const rawImg = String(p.bannerData || p.photoData || '');
    const m = rawImg.match(/^data:(image\/(?:jpeg|jpg|png|webp));base64,([A-Za-z0-9+/=]+)$/i);
    if (!m) {
      return res.redirect(302, 'https://auragravity.in/og-cover.jpg');
    }

    const mime = m[1].toLowerCase() === 'image/jpg' ? 'image/jpeg' : m[1].toLowerCase();
    const buf = Buffer.from(m[2], 'base64');
    res.setHeader('Content-Type', mime);
    res.setHeader('Content-Length', String(buf.length));
    res.setHeader('Cache-Control', 'public, max-age=3600, stale-while-revalidate=86400');
    return res.status(200).send(buf);
  } catch (_) {
    return res.redirect(302, 'https://auragravity.in/og-cover.jpg');
  }
};
