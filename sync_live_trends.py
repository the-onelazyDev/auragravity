"""
AuraGravity — ₹0 Automated Live Trend & News Buzz Updater
Fetches FREE public RSS feeds (Google Trends India + Google News India)
using only Python's built-in standard library (zero pip packages required!)
and boosts matching brands in either:
  1. Local SQLite database (`auragravity.db`), AND/OR
  2. Cloud Supabase PostgreSQL (if SUPABASE_URL & SUPABASE_SERVICE_ROLE_KEY env vars are set).
"""

import json
import os
import sqlite3
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

DB_PATH = Path(__file__).parent / "auragravity.db"

GOOGLE_TRENDS_INDIA_RSS = "https://trends.google.com/trending/rss?geo=IN"
GOOGLE_NEWS_BRAND_RSS = (
    "https://news.google.com/rss/search?q="
    + urllib.parse.quote(
        "Apple OR Samsung OR Nike OR Adidas OR Tesla OR BMW OR Mercedes OR Porsche OR Ferrari OR Mahindra OR Tata Motors OR Zomato OR Swiggy OR Rolex OR Sony OR Google"
    )
    + "&hl=en-IN&gl=IN&ceid=IN:en"
)


def fetch_rss_titles(url: str, timeout: int = 8) -> list[str]:
    titles: list[str] = []
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (AuraGravity-TrendBot/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item/title"):
            if item.text:
                titles.append(item.text.lower())
    except Exception as exc:
        print(f"[TrendSync] Feed notice ({url[:42]}...): {exc}")
    return titles


def sync_trends_to_sqlite(db_path: Path = DB_PATH) -> dict:
    if not db_path.exists():
        return {"updated": [], "headlines_scanned": 0}

    headlines = fetch_rss_titles(GOOGLE_TRENDS_INDIA_RSS) + fetch_rss_titles(GOOGLE_NEWS_BRAND_RSS)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    brands = cur.execute("SELECT id, name, moons_json FROM brands").fetchall()

    boosted = []
    for b in brands:
        b_id = b["id"]
        b_name = b["name"].lower()
        moons = json.loads(b["moons_json"] or "[]")
        keywords = [b_name] + [m.lower().split()[0] for m in moons if len(m) > 3]

        hits = sum(1 for h in headlines for kw in keywords if kw in h)
        if hits > 0:
            delta = min(hits * 12, 95)
            cur.execute(
                "UPDATE brands SET score = score + ? WHERE id = ?",
                (delta, b_id),
            )
            boosted.append({"id": b_id, "name": b["name"], "delta": delta, "mentions": hits})

    conn.commit()
    conn.close()
    return {"updated": boosted, "headlines_scanned": len(headlines)}


def sync_trends_to_supabase(boosted_items: list[dict]) -> None:
    sb_url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    sb_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_ANON_KEY", "")
    if not sb_url or not sb_key:
        return

    for item in boosted_items:
        payload = json.dumps({"target_id": item["id"], "delta": item["delta"]}).encode("utf-8")
        req = urllib.request.Request(
            f"{sb_url}/rest/v1/rpc/pulse_brand",
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=8):
                pass
        except Exception as exc:
            print(f"[SupabaseSync] Failed for {item['id']}: {exc}")


if __name__ == "__main__":
    result = sync_trends_to_sqlite()
    sync_trends_to_supabase(result["updated"])
    print(json.dumps(result, indent=2))
