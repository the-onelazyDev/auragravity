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

function sanitizeImg(raw) {
  const s = String(raw || '').trim();
  if (/^data:image\/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}$/i.test(s)) {
    return s;
  }
  return '';
}

function fmtINR(n) {
  return '₹' + Number(n || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function numToIndianWords(amount) {
  const num = Math.round(Math.max(0, Number(amount) || 0));
  if (num === 0) return 'Rupees Zero Only';
  const ones = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen'];
  const tens = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety'];
  function two(n) {
    if (n === 0) return '';
    if (n < 20) return ones[n];
    return tens[Math.floor(n / 10)] + (n % 10 ? ' ' + ones[n % 10] : '');
  }
  function three(n) {
    if (n === 0) return '';
    const h = Math.floor(n / 100);
    const rem = n % 100;
    return (h ? ones[h] + ' Hundred' + (rem ? ' ' : '') : '') + two(rem);
  }
  const crore = Math.floor(num / 10000000);
  const lakh = Math.floor((num % 10000000) / 100000);
  const thousand = Math.floor((num % 100000) / 1000);
  const rest = num % 1000;
  const parts = [];
  if (crore) parts.push(three(crore) + ' Crore');
  if (lakh) parts.push(two(lakh) + ' Lakh');
  if (thousand) parts.push(two(thousand) + ' Thousand');
  if (rest) parts.push(three(rest));
  return 'Rupees ' + parts.join(' ') + ' Only';
}

function parseTax(taxMode) {
  const m = String(taxMode || '0').toLowerCase();
  if (m === 'cgst_5') return { type: 'cgst', rate: 5 };
  if (m === 'cgst_12') return { type: 'cgst', rate: 12 };
  if (m === 'cgst_18' || m === '18') return { type: 'cgst', rate: 18 };
  if (m === 'cgst_28') return { type: 'cgst', rate: 28 };
  if (m === 'igst_5') return { type: 'igst', rate: 5 };
  if (m === 'igst_12') return { type: 'igst', rate: 12 };
  if (m === 'igst_18' || m === 'igst18') return { type: 'igst', rate: 18 };
  if (m === 'igst_28') return { type: 'igst', rate: 28 };
  return { type: 'none', rate: 0 };
}

function buildProInvoiceHtml(tplId, layout, rawData) {
  const d = rawData && typeof rawData === 'object' ? rawData : {};
  const docType = esc(d.docType || 'INVOICE');
  const invNum = esc(d.invNum || 'INV-2026-042');
  const invDate = esc(d.invDate || '09 Dec 2026');
  const dueDate = esc(d.dueDate || 'Upon Receipt');
  const bizName = esc(d.bizName || 'Your Business Studio');
  const bizGstin = esc(d.bizGstin || '');
  const bizAddr = esc(d.bizAddr || '');
  const bizPhone = esc(d.bizPhone || '');
  const upiId = String(d.upiId || '').trim();
  const bankDetails = esc(d.bankDetails || '');
  const clientName = esc(d.clientName || 'Client Name');
  const clientGstin = esc(d.clientGstin || '');
  const clientAddr = esc(d.clientAddr || '');
  const notes = esc(d.notes || 'Thank you for your business!');
  const stampText = esc(d.stampText || 'VERIFIED\nAUTHORIZED');
  const logoSrc = sanitizeImg(d.logo);
  const sigSrc = sanitizeImg(d.signature);
  const customQrSrc = sanitizeImg(d.customQr);

  const rawItems = Array.isArray(d.items) ? d.items.slice(0, 8) : [];
  let subtotal = 0;
  const rowsHtml = rawItems
    .filter((it) => it && String(it.desc || '').trim())
    .map((it) => {
      const qty = Math.max(0, Number(it.qty) || 0);
      const rate = Math.max(0, Number(it.rate) || 0);
      const amt = qty * rate;
      subtotal += amt;
      return `
        <tr>
          <td><strong>${esc(it.desc)}</strong></td>
          <td class="num">${esc(it.hsn || '—')}</td>
          <td class="num">${qty}</td>
          <td class="num">${fmtINR(rate)}</td>
          <td class="num"><strong>${fmtINR(amt)}</strong></td>
        </tr>`;
    })
    .join('');

  const discVal = Math.max(0, Number(d.discountVal) || 0);
  const discAmt = d.discountType === 'pct' ? subtotal * Math.min(100, discVal) / 100 : Math.min(subtotal, discVal);
  const taxable = Math.max(0, subtotal - discAmt);
  const taxInfo = parseTax(d.taxMode);
  const taxAmt = taxable * (taxInfo.rate / 100);
  const grandTotal = taxable + taxAmt;
  const words = numToIndianWords(grandTotal);

  const qrMode = ['auto', 'upload', 'none'].includes(d.qrMode) ? d.qrMode : 'auto';
  let qrBlock = '';
  if (qrMode === 'upload' && customQrSrc) {
    qrBlock = `
      <div class="inv-upi-box">
        <div class="inv-qr-frame"><img src="${customQrSrc}" alt="Merchant Payment QR" /></div>
        <div class="inv-upi-copy">
          <h4>⚡ Scan &amp; Pay ${fmtINR(grandTotal)}</h4>
          <p>Scan Merchant QR via GPay, PhonePe, Paytm or BHIM.</p>
          ${upiId ? `<span class="inv-upi-pill">${esc(upiId)}</span>` : ''}
        </div>
      </div>`;
  } else if (qrMode === 'auto' && upiId) {
    const upiUri = `upi://pay?pa=${encodeURIComponent(upiId)}&pn=${encodeURIComponent(String(d.bizName || 'Business'))}&am=${grandTotal.toFixed(2)}&cu=INR&tn=${encodeURIComponent(String(d.invNum || 'Invoice'))}`;
    qrBlock = `
      <div class="inv-upi-box">
        <div class="inv-qr-mount" data-qr-url="${esc(upiUri)}"></div>
        <div class="inv-upi-copy">
          <h4>⚡ Scan &amp; Pay Exact ${fmtINR(grandTotal)}</h4>
          <p>Pre-fills exact rupee amount cleanly via GPay, PhonePe, Paytm or BHIM.</p>
          <span class="inv-upi-pill">${esc(upiId)}</span>
        </div>
      </div>`;
  }

  let taxRows = '';
  if (taxInfo.type === 'cgst') {
    const half = taxInfo.rate / 2;
    taxRows = `<div class="inv-sum-line"><span>CGST (${half}%)</span><span>${fmtINR(taxAmt / 2)}</span></div><div class="inv-sum-line"><span>SGST (${half}%)</span><span>${fmtINR(taxAmt / 2)}</span></div>`;
  } else if (taxInfo.type === 'igst') {
    taxRows = `<div class="inv-sum-line"><span>IGST (${taxInfo.rate}%)</span><span>${fmtINR(taxAmt)}</span></div>`;
  }

  const summaryHtml = `
    <div class="inv-sum-box">
      <div class="inv-sum-line"><span>Subtotal</span><span>${fmtINR(subtotal)}</span></div>
      ${discAmt > 0 ? `<div class="inv-sum-line"><span>Discount</span><span>− ${fmtINR(discAmt)}</span></div>` : ''}
      ${taxRows}
      <div class="inv-grand-row"><span>Total Due</span><span>${fmtINR(grandTotal)}</span></div>
      <div class="inv-words">${esc(words)}</div>
    </div>`;

  const logoHtml = logoSrc ? `<img class="inv-logo" src="${logoSrc}" alt="${bizName}" />` : '';
  const sigImgHtml = sigSrc ? `<img class="inv-sig-img" src="${sigSrc}" alt="Signature" />` : '';
  const stampHtml = stampText ? `<div class="inv-stamp">${stampText.replace(/\n/g, '<br/>')}</div>` : '';

  const coreTableAndFooter = `
    <div class="inv-parties">
      <div>
        <div class="inv-p-lbl">Billed To</div>
        <div class="inv-p-title">${clientName}</div>
        ${clientGstin ? `<div class="inv-p-sub">GSTIN: <strong>${clientGstin}</strong></div>` : ''}
        ${clientAddr ? `<div class="inv-p-sub">${clientAddr}</div>` : ''}
      </div>
      <div>
        <div class="inv-p-lbl">Invoice Summary</div>
        <div class="inv-p-sub"><strong>No:</strong> ${invNum}</div>
        <div class="inv-p-sub"><strong>Issued:</strong> ${invDate}</div>
        <div class="inv-p-sub"><strong>Due:</strong> ${dueDate}</div>
      </div>
    </div>

    <table class="inv-table">
      <thead>
        <tr>
          <th>Description</th>
          <th class="num">HSN/SAC</th>
          <th class="num">Qty</th>
          <th class="num">Rate (₹)</th>
          <th class="num">Amount (₹)</th>
        </tr>
      </thead>
      <tbody>${rowsHtml || '<tr><td colspan="5">Add line items to populate invoice</td></tr>'}</tbody>
    </table>

    <div class="inv-totals-grid">
      <div style="display:flex;flex-direction:column;gap:10px">
        ${qrBlock}
        ${bankDetails ? `<div class="inv-bank-note"><strong>Bank / Settlement:</strong> ${bankDetails}</div>` : ''}
      </div>
      ${summaryHtml}
    </div>

    <div class="inv-foot">
      <div class="inv-notes"><strong>Notes &amp; Terms:</strong><br/>${notes}</div>
      <div class="inv-sign-wrap">
        ${stampHtml}
        <div class="inv-sig-box">
          ${sigImgHtml}
          <div class="inv-sig-line">Authorized Signatory</div>
        </div>
      </div>
    </div>
  `;

  if (layout === 'sidebar-pro') {
    return `
      <div class="inv-sb-shell">
        <aside class="inv-sb-aside">
          <div>
            ${logoHtml}
            <div class="inv-sb-kicker">${docType}</div>
            <h1 class="inv-biz-name">${bizName}</h1>
          </div>
          <div class="inv-sb-meta">
            ${bizGstin ? `<div><strong>GSTIN</strong><span>${bizGstin}</span></div>` : ''}
            ${bizPhone ? `<div><strong>Phone</strong><span>${bizPhone}</span></div>` : ''}
            ${bizAddr ? `<div><strong>Address</strong><span>${bizAddr}</span></div>` : ''}
            ${upiId ? `<div><strong>UPI ID</strong><span>${esc(upiId)}</span></div>` : ''}
          </div>
          <div class="inv-sb-total-card">
            <span>AMOUNT DUE</span>
            <strong>${fmtINR(grandTotal)}</strong>
          </div>
        </aside>
        <div class="inv-sb-main">
          <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1.5px solid #E2E8F0;padding-bottom:10px">
            <div class="inv-doc-type">${docType}</div>
            <div class="inv-doc-num">#${invNum} • ${invDate}</div>
          </div>
          ${coreTableAndFooter}
        </div>
      </div>`;
  }

  if (layout === 'editorial-pro') {
    return `
      <div class="inv-ed-shell">
        <header class="inv-ed-head">
          <div style="display:flex;align-items:center;gap:14px">
            ${logoHtml}
            <div>
              <h1 class="inv-biz-name">${bizName}</h1>
              <div class="inv-biz-meta">
                ${[bizGstin ? `GSTIN: ${bizGstin}` : '', bizPhone, bizAddr].filter(Boolean).join(' • ')}
              </div>
            </div>
          </div>
          <div style="text-align:right">
            <div class="inv-doc-type">${docType}</div>
            <div class="inv-doc-num">#${invNum} • ${invDate}</div>
          </div>
        </header>
        ${coreTableAndFooter}
      </div>`;
  }

  // Default: banner-pro
  return `
    <div class="inv-ban-shell">
      <header class="inv-ban-head">
        <div style="display:flex;align-items:center;gap:14px">
          ${logoHtml}
          <div>
            <h1 class="inv-biz-name">${bizName}</h1>
            <div class="inv-biz-meta">
              ${[bizGstin ? `GSTIN: ${bizGstin}` : '', bizPhone, bizAddr].filter(Boolean).join(' • ')}
            </div>
          </div>
        </div>
        <div style="text-align:right">
          <div class="inv-doc-type">${docType}</div>
          <div class="inv-doc-num">#${invNum} • ${invDate}</div>
        </div>
      </header>
      <div class="inv-ban-body">
        ${coreTableAndFooter}
      </div>
    </div>`;
}

async function callSupabaseRedeem(code, deviceId) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const resp = await fetch(`${SUPABASE_URL}/rest/v1/rpc/redeem_invoice_pro_code`, {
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
      return { status: 503, data: { ok: false, error: 'Invoice Pro database RPC not initialized yet. Contact 7417174025.' } };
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

  if (req.method === 'OPTIONS') return res.status(204).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method not allowed' });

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

  if (rpc.status !== 200) return res.status(rpc.status).json(rpc.data);
  const dbRes = rpc.data;
  if (!dbRes.ok) return res.status(403).json({ ok: false, error: dbRes.error || 'Invalid Unlock Code' });

  const templates = Array.isArray(dbRes.templates) ? dbRes.templates : [];

  if (action === 'render') {
    const tplId = String(body.tpl || '').trim().toLowerCase();
    const tplMeta = templates.find((t) => t && t.id === tplId);
    if (!tplMeta) return res.status(404).json({ ok: false, error: 'Selected Pro template is not active.' });
    const html = buildProInvoiceHtml(tplMeta.id, tplMeta.layout, body.data);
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
