const fs = require('fs');
const path = require('path');

const SUPABASE_URL = 'https://kqgxpxwvmybpahbajcpq.supabase.co';
const SUPABASE_KEY = 'sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG';

let cachedTemplate = null;

function getTemplate() {
  if (!cachedTemplate) {
    const filePath = path.join(process.cwd(), 'ask.html');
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

async function fetchInboxMeta(slug) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 2500);
  try {
    const res = await fetch(`${SUPABASE_URL}/rest/v1/rpc/get_ask_inbox`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        apikey: SUPABASE_KEY,
      },
      body: JSON.stringify({ target_slug: slug }),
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
    let slug = (req.query && req.query.slug) || '';
    if (!slug && req.url) {
      const m = req.url.match(/\/a\/([a-zA-Z0-9_-]{3,36})/);
      if (m) slug = m[1];
    }

    if (slug && /^[a-zA-Z0-9_-]{3,36}$/.test(slug)) {
      const row = await fetchInboxMeta(slug);
      if (row) {
        const safeOwner = escapeHtml(String(row.owner_name || '').trim() || 'Your Friend');
        const safePrompt = escapeHtml(
          String(row.prompt || '').trim() || 'Tell me one honest thing before 2026 ends 👀'
        );
        const ogTitle = `👀 Tell ${safeOwner} one honest thing before 2026 ends`;
        const ogDesc = `"${safePrompt}" — 100% anonymous on auragravity.in ✨`;
        const pageUrl = `https://auragravity.in/a/${encodeURIComponent(slug)}`;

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
    res.setHeader('Cache-Control', 'public, s-maxage=180, stale-while-revalidate=3600');
    return res.status(200).send(html);
  } catch (_) {
    res.setHeader('Content-Type', 'text/plain; charset=utf-8');
    return res.status(500).send('Unable to load AuraAsk');
  }
};
