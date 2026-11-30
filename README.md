# 🪐 AuraGravity (`auragravity.com`)

**The Living Brand Attention Cosmos** — Zero scrollbars, zero rectangular banner ads. Trending brands, gadgets, cars, sneakers, and apps float as liquid-glass orbs that physically grow, clash, and unlock daily sponsored drops based on real-time human pulses and live Google Trends velocity.

---

## 🚀 Run Locally (With Real SQLite Database)

```powershell
cd D:\auragravity
python server.py
```

* **Desktop Browser:** `http://localhost:8484`
* **Mobile Browser (Same Wi-Fi):** `http://<YOUR_WIFI_IPV4>:8484`
* All brand pulses, rivalry votes, custom brands, and Supernova campaigns are saved automatically in `auragravity.db`.

---

## ☁️ Deploy Online for ₹0/Month (Cloudflare Pages + Supabase Free Tier)

1. **Create Free Database:**
   * Sign up at [supabase.com](https://supabase.com) (₹0 Free Tier — 500MB PostgreSQL + Unlimited API requests).
   * Open **SQL Editor → New Query**, paste the contents of `supabase_schema.sql`, and click **Run**.
2. **Connect Frontend:**
   * Open `config.js` and paste your `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
3. **Host for ₹0 with Unlimited Bandwidth:**
   * Push `D:\auragravity` to GitHub and connect the repo to **Cloudflare Pages** (no build command needed; root directory `/`).
4. **Enable Free Auto-Data (Every 3 Hours):**
   * Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in GitHub **Settings → Secrets → Actions** so `.github/workflows/sync_trends.yml` automatically updates brand hype from Google Trends India & Google News RSS every 3 hours!

---

## 📂 Project Structure

* `index.html` / `style.css` / `app.js` — Zero-scroll Spacetime Cosmos UI, 3-level Galaxy & Product Moons zoom, Hold-to-Crack Supernova Vault, Rivalry SEO Arena, and 9:16 Instagram Story Aura generator.
* `config.js` & `db.js` — Dual-mode DB client (Local SQLite REST API ↔ Cloud Supabase PostgreSQL with 1.8s tap batching).
* `server.py` — Local multithreaded Python + SQLite server (`0.0.0.0:8484`).
* `supabase_schema.sql` — Production PostgreSQL schema, Row-Level Security policies, atomic RPC functions, and 22-brand seed data.
* `sync_live_trends.py` — Zero-dependency Google Trends & Google News RSS hype updater.
* `auragravity_insta_dp.jpg` — Official dark-mode Instagram Profile Picture (DP).
