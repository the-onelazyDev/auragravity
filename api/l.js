const fs = require('fs');
const path = require('path');

const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

let cachedTemplate = null;

function getTemplate() {
  if (!cachedTemplate) {
    const filePath = path.join(process.cwd(), 'letter.html');
    cachedTemplate = fs.readFileSync(filePath, 'utf8');
  }
  return cachedTemplate;
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

async function fetchLetterMeta(id) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 2500);
  try {
    const res = await fetch(`${SUPABASE_URL}/rest/v1/rpc/get_secret_letter`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
      },
      body: JSON.stringify({ letter_id: id }),
      signal: ctrl.signal,
    });
    if (!res.ok) return null;
    const rows = await res.json();
    return Array.isArray(rows) && rows[0] ? rows[0] : null;
  } catch (_) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

module.exports = async (req, res) => {
  try {
    let html = getTemplate();
    let id = (req.query && req.query.id) || '';
    if (!id && req.url) {
      const m = req.url.match(/\/l\/([a-zA-Z0-9_-]{4,20})/);
      if (m) id = m[1];
    }

    if (id && /^[a-zA-Z0-9_-]{4,20}$/.test(id)) {
      const row = await fetchLetterMeta(id);
      if (row) {
        const rawTo = String(row.to_name || '').trim();
        const safeTo = escapeHtml(rawTo);
        const ogTitle =
          rawTo && rawTo.toLowerCase() !== 'you'
            ? `💌 ${safeTo}, someone sealed a Secret 2027 Letter for you`
            : '💌 Someone sealed a Secret 2027 Letter for you';

        let ogDesc = '🕯️ Tap to break the 3D wax seal and read your private 2027 letter on auragravity.in ✨';
        if (row.lock_mode === 'pass') {
          ogDesc = '🔑 Locked with a secret word — tap to guess &amp; break the wax seal on auragravity.in ✨';
        } else if (row.lock_mode === 'ny2027') {
          ogDesc = '⏳ Sealed in digital wax until Jan 1, 2027 — tap to see the live countdown on auragravity.in ✨';
        }

        const pageUrl = `https://auragravity.in/l/${encodeURIComponent(id)}`;
        html = html
          .replace(/<title>[^<]*<\/title>/, `<title>${ogTitle} | AuraGravity</title>`)
          .replace(
            /<meta property="og:url" content="[^"]*" \/>/,
            `<meta property="og:url" content="${pageUrl}" />`
          )
          .replace(
            /<meta property="og:title" content="[^"]*" \/>/,
            `<meta property="og:title" content="${ogTitle}" />`
          )
          .replace(
            /<meta property="og:description" content="[^"]*" \/>/,
            `<meta property="og:description" content="${ogDesc}" />`
          )
          .replace(
            /<meta name="twitter:title" content="[^"]*" \/>/,
            `<meta name="twitter:title" content="${ogTitle}" />`
          )
          .replace(
            /<meta name="twitter:description" content="[^"]*" \/>/,
            `<meta name="twitter:description" content="${ogDesc}" />`
          );
      }
    }

    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.setHeader('Cache-Control', 'public, s-maxage=300, stale-while-revalidate=3600');
    return res.status(200).send(html);
  } catch (err) {
    res.setHeader('Content-Type', 'text/plain; charset=utf-8');
    return res.status(500).send('Unable to load letter');
  }
};
