"""
AuraGravity — Local Real-Database Server (SQLite + Static HTTP on 0.0.0.0:8484)
Zero external pip packages required! Uses Python's built-in `sqlite3` + `http.server`.
Stores all brands, product moons, rivalries, live votes, and Supernova campaigns
permanently in `auragravity.db` while mirroring the exact Supabase schema.
"""

import html
import json
import os
import re
import sqlite3
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from sync_live_trends import sync_trends_to_sqlite

BASE_DIR = Path(__file__).parent.resolve()
DB_PATH = BASE_DIR / "auragravity.db"
PORT = int(os.environ.get("PORT", "8484"))

SEED_BRANDS = [
    ("apple", "Apple", "", "tech", 1, 0, "#00F0FF", 9840, 98, "Spatial ecosystem & flagship silicon", ["samsung", "google"], ["iPhone 17 Pro", "MacBook Pro M4", "AirPods Pro 3", "Watch Ultra 3", "Vision Air"]),
    ("samsung", "Samsung", "S✦", "tech", 1, 0, "#5B8CFF", 9690, 95, "Galaxy AI Ultra & foldable pioneer", ["apple", "oneplus"], ["Galaxy S26 Ultra", "Galaxy Z Fold 8", "Galaxy Ring", "Buds 3 Pro"]),
    ("porsche", "Porsche", "911", "auto", 1, 0, "#FF2E93", 9560, 98, "Precision engineering dream machine", ["ferrari", "bmw"], ["911 GT3 RS", "Taycan Turbo GT", "Cayenne Coupe", "Macan Electric"]),
    ("nike", "Nike", "✓", "lifestyle", 1, 0, "#B8FF01", 9480, 96, "Air culture & global streetwear icon", ["adidas", "puma"], ["Air Jordan 1 High", "Dunk Low Panda", "Air Force 1", "Air Max Dn"]),
    ("zomato", "Zomato", "Z!", "lifestyle", 1, 0, "#FF3355", 9420, 95, "Food culture, Blinkit & District live events", ["swiggy", "zepto"], ["Zomato Food", "Blinkit 10-Min", "District Events", "Zomato Gold"]),
    ("thar", "Mahindra", "4×4", "auto", 1, 0, "#FF7A00", 9290, 96, "Iconic Indian SUV & EV powerhouse", ["tata", "creta"], ["Thar Roxx", "Scorpio-N", "XUV700", "BE 6e Electric", "XUV 9e"]),
    ("tesla", "Tesla", "T⚡", "auto", 1, 0, "#E11D48", 9180, 97, "Autonomous EVs & futuristic mobility", ["bmw", "porsche"], ["Model 3 Highland", "Model Y", "Cybertruck", "Roadster"]),
    ("bmw", "BMW", "BMW", "auto", 1, 0, "#38BDF8", 9090, 95, "Ultimate driving machines & M performance", ["mercedes", "porsche"], ["M4 Competition", "M340i", "X7 M60i", "i7 Electric"]),
    ("adidas", "Adidas", "///", "lifestyle", 1, 0, "#EAEFFF", 8960, 93, "Originals heritage & global sport style", ["nike", "puma"], ["Samba OG", "Ultraboost 5", "Gazelle", "Predator"]),
    ("rolex", "Rolex", "♛", "lifestyle", 1, 0, "#FFD166", 8890, 98, "Timeless Swiss luxury horology crown", ["porsche", "apple"], ["Submariner", "Daytona", "Datejust 41", "GMT-Master II"]),
    ("sony", "Sony", "PS5", "tech", 1, 0, "#38B6FF", 8780, 92, "PlayStation gaming & flagship audio king", ["apple", "samsung"], ["PS5 Pro", "WH-1000XM6", "Alpha A7 IV", "Bravia OLED"]),
    ("google", "Google", "G✦", "tech", 1, 0, "#00D4AA", 8710, 94, "Gemini AI, Pixel hardware & Android", ["apple", "samsung"], ["Pixel 10 Pro", "Gemini AI", "YouTube Premium", "Pixel Watch 4"]),
    ("tata", "Tata Motors", "TATA", "auto", 0, 0, "#2DD4BF", 8640, 95, "5-star safety & India EV revolution", ["thar", "creta"], ["Curvv EV", "Harrier EV", "Safari Dark", "Nexon.ev", "Punch"]),
    ("mercedes", "Mercedes", "★", "auto", 0, 0, "#CBD5E1", 8590, 96, "G-Wagon prestige & AMG luxury icons", ["bmw", "porsche"], ["G-Wagon G63", "AMG GT", "Maybach S680", "E-Class"]),
    ("ferrari", "Ferrari", "🐎", "auto", 0, 0, "#EF4444", 8540, 99, "Italian supercar racing legend", ["porsche", "mercedes"], ["SF90 Stradale", "296 GTB", "Purosangue", "Roma Spider"]),
    ("creta", "Hyundai", "H⚡", "auto", 0, 0, "#34D399", 8480, 90, "Tech-loaded urban SUV & EV leader", ["thar", "tata"], ["Creta N-Line", "Ioniq 5", "Verna Turbo", "Creta EV"]),
    ("swiggy", "Swiggy", "SWG", "lifestyle", 0, 0, "#FB923C", 8420, 93, "Food delivery, Instamart & Dineout giant", ["zomato", "zepto"], ["Swiggy Food", "Instamart 10-Min", "Dineout", "Swiggy One"]),
    ("zepto", "Zepto", "⚡Z", "lifestyle", 0, 0, "#B042FF", 8360, 93, "10-minute hyper-speed quick commerce", ["zomato", "swiggy"], ["Zepto 10-Min", "Zepto Cafe", "Zepto Pass", "SuperSaver"]),
    ("oneplus", "OnePlus", "1+", "tech", 0, 0, "#F87171", 8290, 91, "Never Settle flagship speed & OxygenOS", ["samsung", "apple"], ["OnePlus 14 Pro", "OnePlus Open 2", "Pad Pro", "Buds Pro 3"]),
    ("puma", "Puma", "🐆", "lifestyle", 0, 0, "#FACC15", 8210, 90, "Motorsport drip & speedcat sneakers", ["nike", "adidas"], ["Palermo", "Speedcat OG", "Nitro Velocity", "Suede XL"]),
    ("starbucks", "Starbucks", "☕", "lifestyle", 0, 0, "#22C55E", 8140, 92, "Global coffee culture & Reserve cafes", ["zomato", "swiggy"], ["Java Chip Frappe", "Iced Matcha", "Cold Brew", "Reserve Roastery"]),
    ("netflix", "Netflix", "N", "tech", 0, 0, "#DC2626", 8090, 94, "Global streaming originals & cinema", ["google", "sony"], ["Originals 4K", "Stranger Things", "Squid Game", "Live Sports"]),
]

SEED_RIVALRIES = [
    ("apple-vs-samsung", "apple", "samsung", '"Which 2026 Flagship Ecosystem Truly Wins?"', "apple-iphone-17-pro-vs-samsung-s26-ultra", 18420, 15690),
    ("nike-vs-adidas", "nike", "adidas", '"2026 Global Sneaker & Streetwear King?"', "nike-vs-adidas-sneaker-hype-index", 16920, 15380),
    ("thar-vs-tata", "thar", "tata", '"India’s Ultimate SUV King: Mahindra vs Tata?"', "mahindra-thar-roxx-vs-tata-harrier-ev", 19840, 18410),
    ("bmw-vs-mercedes", "bmw", "mercedes", '"Dream German Luxury Garage: BMW M4 or G-Wagon?"', "bmw-m4-vs-mercedes-g-wagon-2026", 14920, 14380),
    ("zomato-vs-swiggy", "zomato", "swiggy", '"India’s #1 Food & 10-Min Delivery App?"', "zomato-blinkit-vs-swiggy-instamart-battle", 24190, 22850),
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS brands (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            sym TEXT NOT NULL,
            cat TEXT NOT NULL,
            vip INTEGER NOT NULL DEFAULT 0,
            sponsored INTEGER NOT NULL DEFAULT 0,
            color TEXT NOT NULL,
            score INTEGER NOT NULL DEFAULT 7500,
            hype INTEGER NOT NULL DEFAULT 90,
            tagline TEXT NOT NULL DEFAULT '',
            rivals_json TEXT NOT NULL DEFAULT '[]',
            moons_json TEXT NOT NULL DEFAULT '[]'
        );

        CREATE TABLE IF NOT EXISTS rivalries (
            id TEXT PRIMARY KEY,
            left_id TEXT NOT NULL,
            right_id TEXT NOT NULL,
            question TEXT NOT NULL,
            slug TEXT NOT NULL,
            left_votes INTEGER NOT NULL DEFAULT 1000,
            right_votes INTEGER NOT NULL DEFAULT 1000
        );

        CREATE TABLE IF NOT EXISTS supernova_campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_name TEXT NOT NULL,
            sub_label TEXT NOT NULL,
            color TEXT NOT NULL,
            vault_title TEXT NOT NULL,
            vault_offer TEXT NOT NULL,
            vault_code TEXT NOT NULL,
            unlock_count INTEGER NOT NULL DEFAULT 14820,
            is_active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS secret_letters (
            id TEXT PRIMARY KEY,
            to_name TEXT NOT NULL,
            from_name TEXT NOT NULL,
            msg TEXT NOT NULL,
            theme TEXT NOT NULL DEFAULT 'crimson',
            stamp TEXT NOT NULL DEFAULT '❤️',
            lock_mode TEXT NOT NULL DEFAULT 'instant',
            pass_word TEXT NOT NULL DEFAULT '',
            pass_clue TEXT NOT NULL DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS ask_inboxes (
            slug TEXT PRIMARY KEY,
            owner_name TEXT NOT NULL,
            prompt TEXT NOT NULL,
            theme TEXT NOT NULL DEFAULT 'neon',
            owner_token TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS ask_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inbox_slug TEXT NOT NULL,
            mood TEXT NOT NULL DEFAULT '👀 Honest',
            message TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    if cur.execute("SELECT COUNT(*) FROM brands").fetchone()[0] == 0:
        for b in SEED_BRANDS:
            cur.execute(
                """
                INSERT INTO brands (id, name, sym, cat, vip, sponsored, color, score, hype, tagline, rivals_json, moons_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9], json.dumps(b[10]), json.dumps(b[11])),
            )

    if cur.execute("SELECT COUNT(*) FROM rivalries").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO rivalries (id, left_id, right_id, question, slug, left_votes, right_votes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            SEED_RIVALRIES,
        )

    if cur.execute("SELECT COUNT(*) FROM supernova_campaigns WHERE is_active = 1").fetchone()[0] == 0:
        cur.execute(
            """
            INSERT INTO supernova_campaigns (brand_name, sub_label, color, vault_title, vault_offer, vault_code, unlock_count, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                "APPLE × NIKE",
                "18,420 Unlocked • Exclusive VIP Drop",
                "#00F0FF",
                "APPLE × NIKE • 2026 VIP DROP",
                "Priority Pass + Exclusive Member Drop Access",
                "AURAGRAVITY-26",
                18420,
            ),
        )

    conn.commit()
    conn.close()


def read_full_state() -> dict:
    conn = get_conn()
    cur = conn.cursor()
    brand_rows = cur.execute("SELECT * FROM brands ORDER BY score DESC").fetchall()
    rivalry_rows = cur.execute("SELECT * FROM rivalries").fetchall()
    camp = cur.execute(
        "SELECT * FROM supernova_campaigns WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()

    brands = [
        {
            "id": r["id"],
            "name": r["name"],
            "sym": r["sym"],
            "cat": r["cat"],
            "vip": bool(r["vip"]),
            "sponsored": bool(r["sponsored"]),
            "color": r["color"],
            "score": r["score"],
            "hype": r["hype"],
            "tagline": r["tagline"],
            "rivals": json.loads(r["rivals_json"] or "[]"),
            "moons": json.loads(r["moons_json"] or "[]"),
        }
        for r in brand_rows
    ]

    rivalries = [
        {
            "id": r["id"],
            "leftId": r["left_id"],
            "rightId": r["right_id"],
            "question": r["question"],
            "slug": r["slug"],
            "leftVotes": r["left_votes"],
            "rightVotes": r["right_votes"],
        }
        for r in rivalry_rows
    ]

    supernova = (
        {
            "brand": camp["brand_name"],
            "sub": camp["sub_label"],
            "color": camp["color"],
            "vaultTitle": camp["vault_title"],
            "vaultOffer": camp["vault_offer"],
            "vaultCode": camp["vault_code"],
            "unlockCount": camp["unlock_count"],
        }
        if camp
        else None
    )

    return {"dbMode": "sqlite-local", "brands": brands, "rivalries": rivalries, "supernova": supernova}


class AuraGravityHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            self._send_json(read_full_state())
            return
        if parsed.path == "/api/letters/count":
            conn = get_conn()
            cnt = conn.execute("SELECT COUNT(*) FROM secret_letters").fetchone()[0]
            conn.close()
            self._send_json({"count": int(cnt)})
            return
        if parsed.path.startswith("/api/letters/"):
            letter_id = parsed.path[len("/api/letters/"):].strip("/")
            if not re.fullmatch(r"[a-zA-Z0-9_-]{4,20}", letter_id):
                self._send_json({"error": "Invalid letter id"}, 400)
                return
            conn = get_conn()
            row = conn.execute(
                "SELECT id, to_name, from_name, msg, theme, stamp, lock_mode, pass_word, pass_clue FROM secret_letters WHERE id = ?",
                (letter_id,),
            ).fetchone()
            conn.close()
            if not row:
                self._send_json({"error": "Letter not found"}, 404)
                return
            self._send_json(
                {
                    "id": row["id"],
                    "to": row["to_name"],
                    "from": row["from_name"],
                    "msg": row["msg"],
                    "theme": row["theme"],
                    "stamp": row["stamp"],
                    "lock": row["lock_mode"],
                    "pass": row["pass_word"],
                    "clue": row["pass_clue"],
                }
            )
            return
        if parsed.path.startswith("/l/") and len(parsed.path) > 3:
            letter_id = parsed.path[len("/l/"):].strip("/")
            page_html = (BASE_DIR / "letter.html").read_text(encoding="utf-8")
            row = None
            if re.fullmatch(r"[a-zA-Z0-9_-]{4,20}", letter_id):
                conn = get_conn()
                r = conn.execute(
                    "SELECT to_name, lock_mode FROM secret_letters WHERE id = ?",
                    (letter_id,),
                ).fetchone()
                conn.close()
                if r:
                    row = {"to_name": r["to_name"], "lock_mode": r["lock_mode"]}
                else:
                    try:
                        req = urllib.request.Request(
                            "https://kqgxpxwvmybpahbajcpq.supabase.co/rest/v1/rpc/get_secret_letter",
                            data=json.dumps({"letter_id": letter_id}).encode("utf-8"),
                            headers={
                                "Content-Type": "application/json",
                                "apikey": "sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG",
                            },
                        )
                        with urllib.request.urlopen(req, timeout=2.0) as resp:
                            rows = json.loads(resp.read().decode("utf-8"))
                            if isinstance(rows, list) and rows:
                                row = rows[0]
                    except Exception:
                        pass
            if row:
                raw_to = str(row.get("to_name") or "").strip()
                safe_to = html.escape(raw_to, quote=True)
                og_title = (
                    f"💌 {safe_to}, someone sealed a Secret 2027 Letter for you"
                    if raw_to and raw_to.lower() != "you"
                    else "💌 Someone sealed a Secret 2027 Letter for you"
                )
                lock_mode = row.get("lock_mode") or "instant"
                if lock_mode == "pass":
                    og_desc = "🔑 Locked with a secret word — tap to guess &amp; break the wax seal on auragravity.in ✨"
                elif lock_mode == "ny2027":
                    og_desc = "⏳ Sealed in digital wax until Jan 1, 2027 — tap to see the live countdown on auragravity.in ✨"
                else:
                    og_desc = "🕯️ Tap to break the 3D wax seal and read your private 2027 letter on auragravity.in ✨"
                page_url = f"https://auragravity.in/l/{letter_id}"
                page_html = re.sub(r"<title>[^<]*</title>", f"<title>{og_title} | AuraGravity</title>", page_html, count=1)
                page_html = re.sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{page_url}" />', page_html, count=1)
                page_html = re.sub(r'<meta property="og:title" content="[^"]*" />', f'<meta property="og:title" content="{og_title}" />', page_html, count=1)
                page_html = re.sub(r'<meta property="og:description" content="[^"]*" />', f'<meta property="og:description" content="{og_desc}" />', page_html, count=1)
                page_html = re.sub(r'<meta name="twitter:title" content="[^"]*" />', f'<meta name="twitter:title" content="{og_title}" />', page_html, count=1)
                page_html = re.sub(r'<meta name="twitter:description" content="[^"]*" />', f'<meta name="twitter:description" content="{og_desc}" />', page_html, count=1)
            raw = page_html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
            return
        if parsed.path == "/api/ask/count":
            conn = get_conn()
            cnt = conn.execute("SELECT COUNT(*) FROM ask_messages").fetchone()[0]
            conn.close()
            self._send_json({"count": int(cnt)})
            return
        if parsed.path.startswith("/api/ask/inbox/"):
            slug = parsed.path[len("/api/ask/inbox/"):].strip("/")
            if not re.fullmatch(r"[a-zA-Z0-9_-]{3,36}", slug):
                self._send_json({"error": "Invalid inbox slug"}, 400)
                return
            conn = get_conn()
            row = conn.execute(
                "SELECT slug, owner_name, prompt, theme, created_at FROM ask_inboxes WHERE slug = ?",
                (slug,),
            ).fetchone()
            conn.close()
            if not row:
                self._send_json({"error": "Inbox not found"}, 404)
                return
            self._send_json(
                {
                    "slug": row["slug"],
                    "owner_name": row["owner_name"],
                    "prompt": row["prompt"],
                    "theme": row["theme"],
                    "created_at": row["created_at"],
                }
            )
            return
        if parsed.path.startswith("/a/") and len(parsed.path) > 3:
            slug = parsed.path[len("/a/"):].strip("/")
            page_html = (BASE_DIR / "ask.html").read_text(encoding="utf-8")
            row = None
            if re.fullmatch(r"[a-zA-Z0-9_-]{3,36}", slug):
                conn = get_conn()
                r = conn.execute(
                    "SELECT owner_name, prompt FROM ask_inboxes WHERE slug = ?",
                    (slug,),
                ).fetchone()
                conn.close()
                if r:
                    row = {"owner_name": r["owner_name"], "prompt": r["prompt"]}
                else:
                    try:
                        req = urllib.request.Request(
                            "https://kqgxpxwvmybpahbajcpq.supabase.co/rest/v1/rpc/get_ask_inbox",
                            data=json.dumps({"target_slug": slug}).encode("utf-8"),
                            headers={
                                "Content-Type": "application/json",
                                "apikey": "sb_publishable_mf9zS1f9g8-9NuYHYhhWnw_pWFCBkXG",
                            },
                        )
                        with urllib.request.urlopen(req, timeout=2.0) as resp:
                            rows = json.loads(resp.read().decode("utf-8"))
                            if isinstance(rows, list) and rows:
                                row = rows[0]
                    except Exception:
                        pass
            if row:
                safe_owner = html.escape(str(row.get("owner_name") or "Your Friend").strip(), quote=True)
                safe_prompt = html.escape(str(row.get("prompt") or "Tell me one honest thing before 2026 ends 👀").strip(), quote=True)
                og_title = f"👀 Tell {safe_owner} one honest thing before 2026 ends"
                og_desc = f'"{safe_prompt}" — 100% anonymous on auragravity.in ✨'
                page_url = f"https://auragravity.in/a/{slug}"
                page_html = re.sub(r"<title>[^<]*</title>", f"<title>{og_title} | AuraGravity</title>", page_html, count=1)
                page_html = re.sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{page_url}" />', page_html, count=1)
                page_html = re.sub(r'<meta property="og:title" content="[^"]*" />', f'<meta property="og:title" content="{og_title}" />', page_html, count=1)
                page_html = re.sub(r'<meta property="og:description" content="[^"]*" />', f'<meta property="og:description" content="{og_desc}" />', page_html, count=1)
                page_html = re.sub(r'<meta name="twitter:title" content="[^"]*" />', f'<meta name="twitter:title" content="{og_title}" />', page_html, count=1)
                page_html = re.sub(r'<meta name="twitter:description" content="[^"]*" />', f'<meta name="twitter:description" content="{og_desc}" />', page_html, count=1)
            raw = page_html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
            return
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        body = self._read_body()

        if parsed.path == "/api/ask/inbox":
            slug = str(body.get("slug", "")).strip()
            owner_token = str(body.get("owner_token", "")).strip()
            if not re.fullmatch(r"[a-zA-Z0-9_-]{3,36}", slug) or len(owner_token) < 8:
                self._send_json({"error": "Invalid slug or token"}, 400)
                return
            conn = get_conn()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO ask_inboxes (slug, owner_name, prompt, theme, owner_token) VALUES (?, ?, ?, ?, ?)",
                (
                    slug,
                    str(body.get("owner_name", "Anonymous"))[:40],
                    str(body.get("prompt", "Tell me one honest thing before 2026 ends 👀"))[:220],
                    str(body.get("theme", "neon"))[:20],
                    owner_token,
                ),
            )
            conn.commit()
            conn.close()
            self._send_json({"ok": True, "slug": slug})
            return

        if parsed.path == "/api/ask/message":
            inbox_slug = str(body.get("inbox_slug", "")).strip()
            msg = str(body.get("message", "")).strip()
            if not re.fullmatch(r"[a-zA-Z0-9_-]{3,36}", inbox_slug) or not msg or len(msg) > 500:
                self._send_json({"error": "Invalid confession payload"}, 400)
                return
            conn = get_conn()
            cur = conn.cursor()
            exists = cur.execute("SELECT 1 FROM ask_inboxes WHERE slug = ?", (inbox_slug,)).fetchone()
            if not exists:
                conn.close()
                self._send_json({"error": "Inbox not found"}, 404)
                return
            cur.execute(
                "INSERT INTO ask_messages (inbox_slug, mood, message) VALUES (?, ?, ?)",
                (inbox_slug, str(body.get("mood", "👀 Honest"))[:24], msg),
            )
            conn.commit()
            conn.close()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/ask/messages":
            slug = str(body.get("slug", "")).strip()
            token = str(body.get("token", "")).strip()
            conn = get_conn()
            rows = conn.execute(
                """
                SELECT m.id, m.inbox_slug, m.mood, m.message, m.created_at
                FROM ask_messages m
                INNER JOIN ask_inboxes i ON i.slug = m.inbox_slug
                WHERE m.inbox_slug = ? AND i.owner_token = ?
                ORDER BY m.created_at DESC
                LIMIT 100
                """,
                (slug, token),
            ).fetchall()
            conn.close()
            self._send_json([dict(r) for r in rows])
            return

        if parsed.path == "/api/letters":
            letter_id = str(body.get("id", "")).strip()
            msg = str(body.get("msg", "")).strip()
            if not re.fullmatch(r"[a-zA-Z0-9_-]{5,16}", letter_id):
                self._send_json({"error": "Invalid letter id"}, 400)
                return
            if not msg or len(msg) > 1000:
                self._send_json({"error": "Message must be 1 to 1000 characters"}, 400)
                return
            conn = get_conn()
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO secret_letters (id, to_name, from_name, msg, theme, stamp, lock_mode, pass_word, pass_clue)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    letter_id,
                    str(body.get("to_name", "You"))[:40],
                    str(body.get("from_name", "Someone Special"))[:40],
                    msg,
                    str(body.get("theme", "crimson"))[:20],
                    str(body.get("stamp", "❤️"))[:16],
                    str(body.get("lock_mode", "instant"))[:16],
                    str(body.get("pass_word", ""))[:60],
                    str(body.get("pass_clue", ""))[:120],
                ),
            )
            conn.commit()
            conn.close()
            self._send_json({"ok": True, "id": letter_id})
            return

        if parsed.path == "/api/pulse":
            pulses = body.get("pulses")
            conn = get_conn()
            cur = conn.cursor()
            if isinstance(pulses, dict):
                for b_id, delta in pulses.items():
                    capped = max(1, min(int(delta), 300))
                    cur.execute("UPDATE brands SET score = score + ? WHERE id = ?", (capped, str(b_id)))
            elif "id" in body:
                capped = max(1, min(int(body.get("delta", 10)), 250))
                cur.execute("UPDATE brands SET score = score + ? WHERE id = ?", (capped, str(body["id"])))
            conn.commit()
            conn.close()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/rivalry/vote":
            riv_id = str(body.get("id", ""))
            side = body.get("side", "left")
            delta = max(1, min(int(body.get("delta", 25)), 100))
            conn = get_conn()
            cur = conn.cursor()
            if side == "left":
                cur.execute("UPDATE rivalries SET left_votes = left_votes + ? WHERE id = ?", (delta, riv_id))
            else:
                cur.execute("UPDATE rivalries SET right_votes = right_votes + ? WHERE id = ?", (delta, riv_id))
            conn.commit()
            conn.close()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/brand":
            b_id = str(body.get("id", "")).strip()
            name = str(body.get("name", "")).strip()
            if not b_id or not name:
                self._send_json({"error": "Missing brand id or name"}, 400)
                return
            sym = str(body.get("sym", name[:3].upper()))
            cat = body.get("cat") if body.get("cat") in ("tech", "auto", "lifestyle") else "lifestyle"
            vip = 1 if body.get("vip") else 0
            sponsored = 1 if body.get("sponsored") else 0
            color = str(body.get("color", "#00F0FF"))
            score = int(body.get("score", 9500 if vip else 7620))
            tagline = str(body.get("tagline", "Live Brand in AuraGravity Index"))
            rivals = body.get("rivals") or ["apple", "thar"]
            moons = body.get("moons") or [f"{name} Flagship", f"{name} Pro", f"{name} Studio", f"{name} 2026"]

            conn = get_conn()
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO brands (id, name, sym, cat, vip, sponsored, color, score, hype, tagline, rivals_json, moons_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 96, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    color=excluded.color,
                    vip=MAX(brands.vip, excluded.vip),
                    sponsored=MAX(brands.sponsored, excluded.sponsored),
                    score=MAX(brands.score, excluded.score),
                    moons_json=excluded.moons_json
                """,
                (b_id, name, sym, cat, vip, sponsored, color, score, tagline, json.dumps(rivals), json.dumps(moons)),
            )
            conn.commit()
            conn.close()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/supernova":
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("UPDATE supernova_campaigns SET is_active = 0")
            cur.execute(
                """
                INSERT INTO supernova_campaigns (brand_name, sub_label, color, vault_title, vault_offer, vault_code, unlock_count, is_active)
                VALUES (?, ?, ?, ?, ?, ?, 14825, 1)
                """,
                (
                    str(body.get("brand", "AURAGRAVITY")),
                    str(body.get("sub", "Exclusive Secret Drop")),
                    str(body.get("color", "#FF5E3A")),
                    str(body.get("vaultTitle", "EXCLUSIVE VIP DROP")),
                    str(body.get("vaultOffer", "Priority Reward Unlocked")),
                    str(body.get("vaultCode", "AURA-2026")),
                ),
            )
            conn.commit()
            conn.close()
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/sync-trends":
            res = sync_trends_to_sqlite(DB_PATH)
            self._send_json({"ok": True, **res})
            return

        self._send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    init_db()
    print(f"🪐 AuraGravity Real-DB Server running on http://0.0.0.0:{PORT} (DB: {DB_PATH})")
    server = ThreadingHTTPServer(("0.0.0.0", PORT), AuraGravityHandler)
    server.serve_forever()
