"""
AuraGravity — Local Real-Database Server (SQLite + Static HTTP on 0.0.0.0:8484)
Zero external pip packages required! Uses Python's built-in `sqlite3` + `http.server`.
Stores all brands, product moons, rivalries, live votes, and Supernova campaigns
permanently in `auragravity.db` while mirroring the exact Supabase schema.
"""

import hashlib
import html
import json
import math
import os
import re
import sqlite3
import urllib.request
import urllib.parse
from datetime import datetime, timedelta, timezone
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

_SB_BASE_CSS = """
.sb-grid { display: grid; grid-template-columns: 256px 1fr; min-height: 1122px; width: 100%; }
.sb-aside { padding: 28px 20px; color: #F8FAFC; display: flex; flex-direction: column; gap: 14px; }
.sb-aside .r-name { font-family: var(--display); font-size: 23px; font-weight: 800; line-height: 1.1; color: #FFFFFF; }
.sb-aside .r-role { font-size: 11.2px; font-weight: 700; color: var(--r-accent); margin-top: 4px; line-height: 1.3; }
.sb-sec-h { font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.12em; color: rgba(255,255,255,0.62); border-bottom: 1px solid rgba(255,255,255,0.16); padding-bottom: 4px; margin-bottom: 6px; }
.sb-contact-item { font-size: 10.6px; color: rgba(255,255,255,0.9); line-height: 1.45; margin-bottom: 4px; word-break: break-word; }
.sb-pill { display: inline-block; font-size: 9.8px; font-weight: 700; padding: 3px 7px; border-radius: 5px; background: rgba(255,255,255,0.12); color: #FFFFFF; border: 1px solid rgba(255,255,255,0.18); }
.sb-edu-title { font-size: 11.2px; font-weight: 700; color: #FFFFFF; line-height: 1.25; }
.sb-edu-sub { font-size: 10.2px; color: rgba(255,255,255,0.75); line-height: 1.3; margin-top: 2px; }
.sb-main { padding: 30px 30px; background: #FFFFFF; color: #0F172A; }
.sb-main .r-sec-title { font-size: 11.6px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.09em; color: #0F172A; border-bottom: 2px solid var(--r-accent); padding-bottom: 3px; margin-top: 12px; margin-bottom: 8px; }
.sb-main .r-sec-title:first-child { margin-top: 0; }
.tl-entry { position: relative; padding-left: 14px; border-left: 2px solid #E2E8F0; margin-bottom: 11px; }
.tl-entry::before { content: ''; position: absolute; left: -5px; top: 4px; width: 8px; height: 8px; border-radius: 50%; background: var(--r-accent); }
"""

_SR_BASE_CSS = """
.sr-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; }
.sr-banner { padding: 24px 34px 20px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 16px; }
.sr-banner .r-name { font-family: var(--display); font-size: 27px; font-weight: 800; color: #FFFFFF; line-height: 1.08; }
.sr-banner .r-role { font-size: 12.2px; font-weight: 700; color: #93C5FD; margin-top: 3px; }
.sr-banner .r-contact { font-size: 10.6px; color: rgba(255,255,255,0.85); margin-top: 7px; }
.sr-body { flex: 1; display: grid; grid-template-columns: 1fr 248px; }
.sr-left { padding: 22px 26px 24px 32px; background: #FFFFFF; }
.sr-right { padding: 22px 22px; background: #F8FAFC; border-left: 1px solid #E2E8F0; display: flex; flex-direction: column; gap: 14px; }
.sr-left .r-sec-title, .sr-right .r-sec-title { font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.09em; color: var(--r-accent); border-bottom: 1.5px solid var(--r-accent); padding-bottom: 2px; margin-top: 10px; margin-bottom: 7px; }
.sr-left .r-sec-title:first-child, .sr-right .r-sec-title:first-child { margin-top: 0; }
.kpi-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 3.5px solid var(--r-accent); border-radius: 7px; padding: 7px 10px; font-size: 11px; font-weight: 700; color: #0F172A; box-shadow: 0 2px 6px rgba(15,23,42,0.04); }
"""

_FB_BASE_CSS = """
.fb-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; }
.fb-body { padding: 18px 38px 26px; flex: 1; display: flex; flex-direction: column; }
.fb-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 6px; }
"""

SEED_PRO_TEMPLATES = [
    ("silicon", "Silicon Navy", "Silicon Navy", "sidebar-left", "#0284c7", "Full-bleed dark navy sidebar + timeline rail",
     _SB_BASE_CSS + ".a4-sheet.tpl-silicon .sb-aside { background: #0F172A; } .a4-sheet.tpl-silicon .sb-aside .r-role { color: #38BDF8; }", 1, 1),
    ("emerald", "Forest Executive", "Forest Exec", "sidebar-left", "#059669", "Deep emerald sidebar + monogram & skill pills",
     _SB_BASE_CSS + ".a4-sheet.tpl-emerald .sb-aside { background: #064E3B; } .a4-sheet.tpl-emerald .sb-aside .r-role { color: #6EE7B7; }", 1, 2),
    ("studio", "Obsidian Noir", "Obsidian Noir", "sidebar-left", "#e11d48", "Matte black sidebar with crimson vertical stripe",
     _SB_BASE_CSS + ".a4-sheet.tpl-studio .sb-aside { background: #111113; border-right: 4px solid var(--r-accent); } .a4-sheet.tpl-studio .sb-aside .r-role { color: #FDA4AF; }", 1, 3),
    ("mckinsey", "McKinsey Partner", "McKinsey", "sidebar-right", "#1d4ed8", "Dark masthead + 3 stacked KPI metric cards",
     _SR_BASE_CSS + ".a4-sheet.tpl-mckinsey .sr-banner { background: #0F172A; border-bottom: 4px solid var(--r-accent); }", 1, 4),
    ("startup", "Startup Product", "Startup Teal", "sidebar-right", "#0f766e", "Gradient banner + soft-mint right skill panel",
     _SR_BASE_CSS + ".a4-sheet.tpl-startup .sr-banner { background: linear-gradient(135deg, #0F766E 0%, #0F172A 100%); } .a4-sheet.tpl-startup .sr-banner .r-role { color: #5EEAD4; } .a4-sheet.tpl-startup .sr-right { background: #F0FDFA; border-left-color: #CCFBF1; }", 1, 5),
    ("ivy", "Harvard Ivy Gold", "Ivy Gold", "fullbleed", "#b45309", "Champagne Playfair masthead + 2-col footer grid",
     _FB_BASE_CSS + ".a4-sheet.tpl-ivy .fb-head { background: #FBF7EE; padding: 24px 38px 16px; text-align: center; border-top: 6px solid var(--r-accent); border-bottom: 3px double var(--r-accent); } .a4-sheet.tpl-ivy .r-name { font-family: 'Playfair Display', Georgia, serif; font-size: 31px; font-weight: 800; color: #1C1917; letter-spacing: 0.01em; } .a4-sheet.tpl-ivy .r-role { font-size: 11.4px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.14em; color: var(--r-accent); margin-top: 4px; } .a4-sheet.tpl-ivy .r-contact { justify-content: center; font-size: 10.8px; color: #44403C; margin-top: 6px; } .a4-sheet.tpl-ivy .r-sec-title { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--r-accent); border-bottom: 1.5px solid var(--r-accent); padding-bottom: 2px; margin-top: 10px; margin-bottom: 6px; }", 1, 6),
    ("faang", "FAANG Systems Dev", "FAANG Dev", "fullbleed", "#4f46e5", "Dark terminal banner + JetBrains Mono skill pills",
     _FB_BASE_CSS + ".a4-sheet.tpl-faang .fb-head { background: #0B1120; color: #FFFFFF; padding: 24px 38px 18px; border-bottom: 4px solid var(--r-accent); } .a4-sheet.tpl-faang .r-name { font-family: 'JetBrains Mono', monospace; font-size: 27px; font-weight: 700; color: #FFFFFF; } .a4-sheet.tpl-faang .r-role { display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: 11.2px; font-weight: 700; color: #A5B4FC; background: rgba(99,102,241,0.18); border: 1px solid rgba(165,180,252,0.35); padding: 3px 10px; border-radius: 5px; margin-top: 5px; } .a4-sheet.tpl-faang .r-contact { font-family: 'JetBrains Mono', monospace; font-size: 10.2px; color: #CBD5E1; margin-top: 8px; } .a4-sheet.tpl-faang .r-sec-title { font-family: 'JetBrains Mono', monospace; font-size: 11.4px; font-weight: 700; text-transform: uppercase; color: var(--r-accent); border-bottom: 1px dashed #CBD5E1; padding-bottom: 2px; margin-top: 10px; margin-bottom: 6px; } .a4-sheet.tpl-faang .r-sec-title::before { content: '> '; opacity: 0.7; } .a4-sheet.tpl-faang .r-pill { font-family: 'JetBrains Mono', monospace; font-size: 9.8px; background: #EEF2FF; color: #312E81; border-color: #C7D2FE; }", 1, 7),
    ("swiss", "Swiss Grid Pro", "Swiss Grid", "fullbleed", "#dc2626", "Full-height crimson spine + Bauhaus typography",
     _FB_BASE_CSS + ".a4-sheet.tpl-swiss { border-left: 16px solid var(--r-accent); } .a4-sheet.tpl-swiss .fb-head { padding: 24px 34px 12px; border-bottom: 2px solid #0F172A; } .a4-sheet.tpl-swiss .fb-body { padding: 14px 34px 24px; } .a4-sheet.tpl-swiss .r-name { font-family: 'Bricolage Grotesque', sans-serif; font-size: 32px; font-weight: 800; color: #0F172A; line-height: 1.0; letter-spacing: -0.03em; } .a4-sheet.tpl-swiss .r-role { font-size: 12.2px; font-weight: 800; color: var(--r-accent); margin-top: 4px; text-transform: uppercase; letter-spacing: 0.08em; } .a4-sheet.tpl-swiss .r-contact { font-size: 10.8px; color: #334155; margin-top: 6px; } .a4-sheet.tpl-swiss .r-sec-title { font-family: 'Bricolage Grotesque', sans-serif; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #0F172A; border-top: 2px solid #0F172A; padding-top: 4px; margin-top: 10px; margin-bottom: 5px; }", 1, 8),
    ("oxford", "Oxford Prestige", "Oxford Frame", "fullbleed", "#7c2d12", "Double-framed editorial crest + ivory masthead",
     _FB_BASE_CSS + ".a4-sheet.tpl-oxford { padding: 14px; background: #FFFFFF; } .ox-frame { border: 2px solid var(--r-accent); padding: 4px; min-height: 1094px; display: flex; flex-direction: column; } .ox-inner { border: 1px solid #D6D3D1; flex: 1; display: flex; flex-direction: column; } .a4-sheet.tpl-oxford .fb-head { background: #FAF8F5; padding: 18px 28px 14px; text-align: center; border-bottom: 1.5px solid var(--r-accent); } .a4-sheet.tpl-oxford .fb-body { padding: 14px 28px 18px; } .a4-sheet.tpl-oxford .r-name { font-family: 'Playfair Display', Georgia, serif; font-size: 28px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #1C1917; } .a4-sheet.tpl-oxford .r-role { font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 13px; font-weight: 600; color: var(--r-accent); margin-top: 2px; } .a4-sheet.tpl-oxford .r-contact { justify-content: center; font-size: 10.5px; color: #44403C; margin-top: 6px; } .a4-sheet.tpl-oxford .r-sec-title { font-family: 'Playfair Display', Georgia, serif; font-size: 12.2px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; color: var(--r-accent); border-bottom: 1px solid #A8A29E; padding-bottom: 2px; margin-top: 9px; margin-bottom: 5px; }", 1, 9),
    ("wallstreet", "Wall Street Quant", "Wall Street", "fullbleed", "#0f172a", "Split IB header + executive KPI metric band",
     _FB_BASE_CSS + ".a4-sheet.tpl-wallstreet .fb-head { background: #F8FAFC; border-top: 6px solid var(--r-accent); border-bottom: 2px solid #0F172A; padding: 20px 36px 14px; display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 12px; } .a4-sheet.tpl-wallstreet .fb-body { padding: 14px 36px 22px; } .a4-sheet.tpl-wallstreet .r-name { font-family: 'Source Serif 4', Georgia, serif; font-size: 27px; font-weight: 700; color: #0F172A; line-height: 1.05; } .a4-sheet.tpl-wallstreet .r-role { font-size: 11.6px; font-weight: 700; color: var(--r-accent); margin-top: 3px; } .a4-sheet.tpl-wallstreet .r-contact { max-width: 280px; justify-content: flex-end; text-align: right; font-size: 10.2px; line-height: 1.38; color: #1E293B; } .ws-kpi-band { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 6px; padding: 6px 10px; background: #F1F5F9; border-radius: 5px; } .ws-kpi-band div { font-size: 10.6px; font-weight: 700; color: #0F172A; text-align: center; } .a4-sheet.tpl-wallstreet .r-sec-title { font-family: 'Source Serif 4', Georgia, serif; font-size: 11.8px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: #0F172A; border-bottom: 1.5px solid #0F172A; padding-bottom: 2px; margin-top: 8px; margin-bottom: 5px; }", 1, 10),
]

SEED_PRO_CODES = [f"AGPRO-7417-{i:02d}" for i in range(1, 11)]

_BIO_ORNATE_BASE = """
.bio-ornate-outer { position: relative; min-height: 1122px; width: 100%; padding: 18px; display: flex; flex-direction: column; }
.bio-ornate-inner { position: relative; flex: 1; border: 2px solid var(--r-accent); border-radius: 6px; padding: 6px; display: flex; flex-direction: column; }
.bio-ornate-body { position: relative; flex: 1; border: 1px solid rgba(180,83,9,0.45); padding: 20px 28px 18px; display: flex; flex-direction: column; gap: 11px; }
.bio-corner { position: absolute; width: 42px; height: 42px; color: var(--r-accent); opacity: 0.78; pointer-events: none; }
.bio-corner.tl { top: 4px; left: 4px; }
.bio-corner.tr { top: 4px; right: 4px; transform: scaleX(-1); }
.bio-corner.bl { bottom: 4px; left: 4px; transform: scaleY(-1); }
.bio-corner.br { bottom: 4px; right: 4px; transform: scale(-1, -1); }
.bio-hero-row { display: flex; justify-content: space-between; align-items: center; gap: 18px; border-bottom: 1.5px solid rgba(180,83,9,0.32); padding-bottom: 12px; }
.bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.bio-sec-card { background: rgba(255,255,255,0.72); border: 1px solid rgba(180,83,9,0.22); border-radius: 8px; padding: 10px 13px; }
.bio-contact-band { margin-top: auto; background: rgba(180,83,9,0.08); border: 1px solid rgba(180,83,9,0.32); border-radius: 8px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
"""

_BIO_MH_BASE = """
.bio-mh-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; background: #FFFDF9; }
.bio-mh-top { padding: 22px 34px 18px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 18px; }
.bio-mh-body { flex: 1; padding: 18px 34px 20px; display: flex; flex-direction: column; gap: 12px; }
.bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.bio-sec-card { background: #FFFFFF; border: 1px solid #E7E5E4; border-left: 3.5px solid var(--r-accent); border-radius: 8px; padding: 10px 14px; }
.bio-contact-band { margin-top: auto; background: #FAF5F0; border: 1px solid #E7E5E4; border-top: 2px solid var(--r-accent); border-radius: 8px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
"""

_BIO_SB_BASE = """
.bio-sb-grid { display: grid; grid-template-columns: 266px 1fr; min-height: 1122px; width: 100%; }
.bio-sb-aside { padding: 26px 20px; color: #F8FAFC; display: flex; flex-direction: column; gap: 14px; }
.bio-sb-main { padding: 26px 30px; background: #FFFDF9; color: #1C1917; display: flex; flex-direction: column; gap: 12px; }
.bio-sb-h { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.12em; color: #FDE68A; border-bottom: 1px solid rgba(255,255,255,0.2); padding-bottom: 4px; margin-bottom: 7px; }
.bio-sb-row { font-size: 11px; line-height: 1.42; color: rgba(255,255,255,0.92); margin-bottom: 5px; }
.bio-sb-row strong { color: #FDE68A; font-weight: 700; display: block; font-size: 9.6px; text-transform: uppercase; letter-spacing: 0.05em; }
"""

SEED_BIODATA_PRO_TEMPLATES = [
    ("royal-mandala", "Royal Gold Mandala", "Gold Mandala", "framed-ornate", "#b45309", "Double champagne-gold filigree border with sacred crest",
     _BIO_ORNATE_BASE + ".a4-sheet.tpl-royal-mandala .bio-ornate-outer { background: linear-gradient(180deg, #FFFDF7 0%, #FEF8EA 100%); } .a4-sheet.tpl-royal-mandala .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #451A03; line-height: 1.1; } .a4-sheet.tpl-royal-mandala .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: var(--r-accent); text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid rgba(180,83,9,0.4); padding-bottom: 3px; margin-bottom: 7px; }", 1, 1),
    ("udaipur-maroon", "Udaipur Velvet Maroon", "Udaipur Maroon", "framed-ornate", "#7c1d2e", "Rajputana crimson & gold double-framed heirloom design",
     _BIO_ORNATE_BASE + ".a4-sheet.tpl-udaipur-maroon .bio-ornate-outer { background: #FFFBF8; border: 8px solid #7C1D2E; } .a4-sheet.tpl-udaipur-maroon .bio-ornate-body { border-color: rgba(124,29,46,0.4); } .a4-sheet.tpl-udaipur-maroon .bio-sec-card { background: #FFFFFF; border-color: rgba(124,29,46,0.18); border-top: 3px solid var(--r-accent); } .a4-sheet.tpl-udaipur-maroon .bio-contact-band { background: #7C1D2E; color: #FFF8F0; border: none; } .a4-sheet.tpl-udaipur-maroon .bio-contact-band .b-val, .a4-sheet.tpl-udaipur-maroon .bio-contact-band .b-lbl { color: #FFF8F0 !important; } .a4-sheet.tpl-udaipur-maroon .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #7C1D2E; line-height: 1.1; } .a4-sheet.tpl-udaipur-maroon .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #7C1D2E; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid rgba(124,29,46,0.35); padding-bottom: 3px; margin-bottom: 7px; }", 1, 2),
    ("pastel-floral", "Rose Petal Floral", "Rose Floral", "framed-ornate", "#be185d", "Soft blush botanical frame for modern graceful profiles",
     _BIO_ORNATE_BASE + ".a4-sheet.tpl-pastel-floral .bio-ornate-outer { background: linear-gradient(160deg, #FFF5F8 0%, #FFFDFB 50%, #FDF2F8 100%); } .a4-sheet.tpl-pastel-floral .bio-ornate-inner { border-radius: 14px; } .a4-sheet.tpl-pastel-floral .bio-ornate-body { border-style: dashed; border-color: rgba(190,24,93,0.45); border-radius: 10px; } .a4-sheet.tpl-pastel-floral .bio-sec-card { background: rgba(255,255,255,0.86); border-color: #FBCFE8; border-radius: 10px; } .a4-sheet.tpl-pastel-floral .bio-contact-band { background: #FDF2F8; border-color: #F9A8D4; border-radius: 10px; } .a4-sheet.tpl-pastel-floral .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #831843; line-height: 1.1; } .a4-sheet.tpl-pastel-floral .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #BE185D; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid #F9A8D4; padding-bottom: 3px; margin-bottom: 7px; }", 1, 3),
    ("jaipur-arch", "Jaipur Mughal Arch", "Jaipur Arch", "masthead-royal", "#881337", "Royal palace crimson masthead + portrait arch crest",
     _BIO_MH_BASE + ".a4-sheet.tpl-jaipur-arch .bio-mh-top { background: linear-gradient(135deg, #6B0F26 0%, #881337 55%, #4C0519 100%); border-bottom: 4px solid #F59E0B; } .a4-sheet.tpl-jaipur-arch .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; } .a4-sheet.tpl-jaipur-arch .b-sacred { color: #FDE68A !important; } .a4-sheet.tpl-jaipur-arch .b-sub { color: #FECDD3 !important; } .a4-sheet.tpl-jaipur-arch .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #881337; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #FDE68A; padding-bottom: 3px; margin-bottom: 7px; }", 1, 4),
    ("kashi-saffron", "Shubh Saffron Crest", "Shubh Saffron", "masthead-royal", "#c2410c", "Auspicious deep vermilion header + marigold accent border",
     _BIO_MH_BASE + ".a4-sheet.tpl-kashi-saffron .bio-mh-top { background: linear-gradient(135deg, #9A3412 0%, #C2410C 55%, #7C2D12 100%); border-bottom: 4px solid #FBBF24; } .a4-sheet.tpl-kashi-saffron .bio-sec-card { border-color: #FED7AA; } .a4-sheet.tpl-kashi-saffron .bio-contact-band { background: #FFF7ED; border-color: #FDBA74; } .a4-sheet.tpl-kashi-saffron .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; } .a4-sheet.tpl-kashi-saffron .b-sacred { color: #FEF08A !important; } .a4-sheet.tpl-kashi-saffron .b-sub { color: #FFEDD5 !important; } .a4-sheet.tpl-kashi-saffron .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #C2410C; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #FED7AA; padding-bottom: 3px; margin-bottom: 7px; }", 1, 5),
    ("peacock-palace", "Peacock Heritage", "Peacock Teal", "masthead-royal", "#0f4c5c", "Royal peacock teal masthead with antique brass highlights",
     _BIO_MH_BASE + ".a4-sheet.tpl-peacock-palace .bio-mh-top { background: linear-gradient(135deg, #0F4C5C 0%, #115E59 60%, #064E3B 100%); border-bottom: 4px solid #D97706; } .a4-sheet.tpl-peacock-palace .bio-sec-card { border-color: #CCFBF1; } .a4-sheet.tpl-peacock-palace .bio-contact-band { background: #F0FDFA; border-color: #99F6E4; } .a4-sheet.tpl-peacock-palace .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; } .a4-sheet.tpl-peacock-palace .b-sacred { color: #FDE68A !important; } .a4-sheet.tpl-peacock-palace .b-sub { color: #CCFBF1 !important; } .a4-sheet.tpl-peacock-palace .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #0F4C5C; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #99F6E4; padding-bottom: 3px; margin-bottom: 7px; }", 1, 6),
    ("emerald-nizam", "Nizam Emerald Gold", "Emerald Gold", "sidebar-royal", "#065f46", "Deep jewel emerald left panel + gold-ring portrait",
     _BIO_SB_BASE + ".a4-sheet.tpl-emerald-nizam .bio-sb-aside { background: linear-gradient(180deg, #064E3B 0%, #022C22 100%); border-right: 4px solid #D97706; } .a4-sheet.tpl-emerald-nizam .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; } .a4-sheet.tpl-emerald-nizam .b-sacred { color: #FDE68A !important; margin-bottom: 4px !important; } .a4-sheet.tpl-emerald-nizam .b-sub { color: #A7F3D0 !important; } .a4-sheet.tpl-emerald-nizam .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #065F46; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #D97706; padding-bottom: 3px; margin-bottom: 7px; }", 1, 7),
    ("midnight-sapphire", "Royal Navy & Gold", "Royal Sapphire", "sidebar-royal", "#1e3a8a", "Midnight sapphire left column + champagne gold accents",
     _BIO_SB_BASE + ".a4-sheet.tpl-midnight-sapphire .bio-sb-aside { background: linear-gradient(180deg, #0F172A 0%, #1E3A8A 100%); border-right: 4px solid #F59E0B; } .a4-sheet.tpl-midnight-sapphire .bio-sb-row strong { color: #93C5FD; } .a4-sheet.tpl-midnight-sapphire .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; } .a4-sheet.tpl-midnight-sapphire .b-sacred { color: #FCD34D !important; margin-bottom: 4px !important; } .a4-sheet.tpl-midnight-sapphire .b-sub { color: #BFDBFE !important; } .a4-sheet.tpl-midnight-sapphire .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #F59E0B; padding-bottom: 3px; margin-bottom: 7px; }", 1, 8),
    ("velvet-burgundy", "Burgundy Luxe Split", "Velvet Split", "sidebar-royal", "#6b122b", "Wine velvet sidebar + pearl cream typographic grid",
     _BIO_SB_BASE + ".a4-sheet.tpl-velvet-burgundy .bio-sb-aside { background: linear-gradient(180deg, #581024 0%, #3B0716 100%); border-right: 4px solid #D97706; } .a4-sheet.tpl-velvet-burgundy .bio-sb-row strong { color: #FECDD3; } .a4-sheet.tpl-velvet-burgundy .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; } .a4-sheet.tpl-velvet-burgundy .b-sacred { color: #FDE68A !important; margin-bottom: 4px !important; } .a4-sheet.tpl-velvet-burgundy .b-sub { color: #FECDD3 !important; } .a4-sheet.tpl-velvet-burgundy .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #6B122B; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #D97706; padding-bottom: 3px; margin-bottom: 7px; }", 1, 9),
    ("champagne-editorial", "Champagne Editorial", "Champagne Luxe", "editorial-luxe", "#92400e", "Vogue-inspired ivory magazine spread with serif elegance",
     ".bio-ed-wrap { min-height: 1122px; width: 100%; background: #FBF8F1; padding: 26px 36px; display: flex; flex-direction: column; gap: 14px; border-top: 10px solid var(--r-accent); border-bottom: 10px solid var(--r-accent); } .bio-ed-head { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 22px; padding-bottom: 14px; border-bottom: 2px solid #D6D3D1; } .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; } .bio-sec-card { background: #FFFFFF; border: 1px solid #E7E5E4; border-radius: 6px; padding: 11px 15px; } .bio-contact-band { margin-top: auto; background: #FFFFFF; border: 1.5px solid var(--r-accent); border-radius: 6px; padding: 11px 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; } .a4-sheet.tpl-champagne-editorial .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 33px; font-weight: 800; color: #1C1917; letter-spacing: -0.01em; line-height: 1.05; } .a4-sheet.tpl-champagne-editorial .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13.5px; font-weight: 800; color: #92400E; text-transform: uppercase; letter-spacing: 0.1em; border-bottom: 1.5px solid #92400E; padding-bottom: 3px; margin-bottom: 7px; }", 1, 10),
    ("banaras-silk", "Banarasi Gold Brocade", "Banarasi Silk", "framed-ornate", "#9a3412", "Warm silk-cream weave with crimson & antique gold frame",
     _BIO_ORNATE_BASE + ".bio-ornate-inner { border-color: #D97706; } .a4-sheet.tpl-banaras-silk .bio-ornate-outer { background: linear-gradient(160deg, #FFFBF0 0%, #FEF3D9 100%); border: 8px solid #9A3412; } .a4-sheet.tpl-banaras-silk .bio-ornate-body { border-width: 1.5px; border-color: rgba(154,52,18,0.48); } .a4-sheet.tpl-banaras-silk .bio-corner { color: #B45309; opacity: 0.84; } .a4-sheet.tpl-banaras-silk .bio-sec-card { background: rgba(255,255,255,0.84); border-color: #FDE68A; border-left: 3px solid #9A3412; } .a4-sheet.tpl-banaras-silk .bio-contact-band { background: linear-gradient(90deg, #7C2D12 0%, #9A3412 100%); color: #FEF3C7; border: none; } .a4-sheet.tpl-banaras-silk .bio-contact-band .b-val, .a4-sheet.tpl-banaras-silk .bio-contact-band .b-lbl, .a4-sheet.tpl-banaras-silk .bio-contact-band .b-sec-h { color: #FEF3C7 !important; border-color: rgba(254,243,199,0.35); } .a4-sheet.tpl-banaras-silk .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #7C2D12; line-height: 1.1; } .a4-sheet.tpl-banaras-silk .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #9A3412; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #F59E0B; padding-bottom: 3px; margin-bottom: 7px; }", 1, 11),
    ("jodhpur-royal", "Jodhpur Royal Indigo", "Jodhpur Indigo", "masthead-royal", "#1e40af", "Rajwada cobalt-indigo masthead + antique brass border",
     _BIO_MH_BASE + ".a4-sheet.tpl-jodhpur-royal .bio-mh-wrap { background: #FAFBFD; } .a4-sheet.tpl-jodhpur-royal .bio-mh-top { background: linear-gradient(135deg, #1E3A8A 0%, #1E40AF 55%, #172554 100%); border-bottom: 4px solid #F59E0B; } .a4-sheet.tpl-jodhpur-royal .bio-sec-card { border-color: #DBEAFE; } .a4-sheet.tpl-jodhpur-royal .bio-contact-band { background: #EFF6FF; border-color: #BFDBFE; border-top: 2px solid #1E40AF; } .a4-sheet.tpl-jodhpur-royal .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; } .a4-sheet.tpl-jodhpur-royal .b-sacred { color: #FDE68A !important; } .a4-sheet.tpl-jodhpur-royal .b-sub { color: #DBEAFE !important; } .a4-sheet.tpl-jodhpur-royal .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #1E40AF; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #BFDBFE; padding-bottom: 3px; margin-bottom: 7px; }", 1, 12),
    ("mysore-sandal", "Mysore Sandalwood Gold", "Mysore Sandal", "editorial-luxe", "#78350f", "Warm sandalwood ivory editorial spread with bronze serif trim",
     ".bio-ed-wrap { min-height: 1122px; width: 100%; background: #FAF3E8; padding: 26px 36px; display: flex; flex-direction: column; gap: 14px; border-top: 10px solid #78350F; border-bottom: 10px solid #78350F; } .bio-ed-head { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 22px; padding-bottom: 14px; border-bottom: 2px solid #D97706; } .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; } .bio-sec-card { background: #FFFDF9; border: 1px solid #E7D8C0; border-radius: 6px; padding: 11px 15px; } .bio-contact-band { margin-top: auto; background: #FFFDF9; border: 1.5px solid #78350F; border-radius: 6px; padding: 11px 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; } .a4-sheet.tpl-mysore-sandal .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 33px; font-weight: 800; color: #451A03; letter-spacing: -0.01em; line-height: 1.05; } .a4-sheet.tpl-mysore-sandal .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13.5px; font-weight: 800; color: #78350F; text-transform: uppercase; letter-spacing: 0.1em; border-bottom: 1.5px solid #B45309; padding-bottom: 3px; margin-bottom: 7px; }", 1, 13),
    ("lotus-blush", "Lotus Ivory & Sage", "Lotus Sage", "framed-ornate", "#047857", "Botanical sage-emerald filigree frame on pearl ivory",
     _BIO_ORNATE_BASE + ".a4-sheet.tpl-lotus-blush .bio-ornate-outer { background: linear-gradient(160deg, #F2FBF7 0%, #FFFDFB 50%, #ECFDF5 100%); } .a4-sheet.tpl-lotus-blush .bio-ornate-inner { border-radius: 14px; } .a4-sheet.tpl-lotus-blush .bio-ornate-body { border-style: dashed; border-color: rgba(4,120,87,0.45); border-radius: 10px; } .a4-sheet.tpl-lotus-blush .bio-sec-card { background: rgba(255,255,255,0.9); border-color: #A7F3D0; border-radius: 10px; } .a4-sheet.tpl-lotus-blush .bio-contact-band { background: #ECFDF5; border-color: #6EE7B7; border-radius: 10px; } .a4-sheet.tpl-lotus-blush .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #064E3B; line-height: 1.1; } .a4-sheet.tpl-lotus-blush .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #047857; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid #6EE7B7; padding-bottom: 3px; margin-bottom: 7px; }", 1, 14),
    ("obsidian-gold", "Black Tie Gold Foil", "Black Tie Gold", "sidebar-royal", "#a16207", "Matte obsidian charcoal sidebar + 24k gold trim",
     _BIO_SB_BASE + ".a4-sheet.tpl-obsidian-gold .bio-sb-aside { background: linear-gradient(180deg, #111113 0%, #27272A 100%); border-right: 4px solid #F59E0B; } .a4-sheet.tpl-obsidian-gold .bio-sb-h { color: #FBBF24; border-bottom-color: rgba(251,191,36,0.28); } .a4-sheet.tpl-obsidian-gold .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; } .a4-sheet.tpl-obsidian-gold .b-sacred { color: #FBBF24 !important; margin-bottom: 4px !important; } .a4-sheet.tpl-obsidian-gold .b-sub { color: #FDE68A !important; } .a4-sheet.tpl-obsidian-gold .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #92400E; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #F59E0B; padding-bottom: 3px; margin-bottom: 7px; }", 1, 15),
    ("taj-pearl", "Taj Mahal Pearl Arch", "Taj Pearl", "masthead-royal", "#6d28d9", "Deep royal plum-amethyst masthead + champagne pearl frame",
     _BIO_MH_BASE + ".a4-sheet.tpl-taj-pearl .bio-mh-wrap { background: #FDFBFF; } .a4-sheet.tpl-taj-pearl .bio-mh-top { background: linear-gradient(135deg, #3B0764 0%, #581C87 60%, #4C1D95 100%); border-bottom: 4px solid #F59E0B; } .a4-sheet.tpl-taj-pearl .bio-sec-card { border-color: #E9D5FF; } .a4-sheet.tpl-taj-pearl .bio-contact-band { background: #FAF5FF; border-color: #D8B4FE; border-top: 2px solid #6D28D9; } .a4-sheet.tpl-taj-pearl .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; } .a4-sheet.tpl-taj-pearl .b-sacred { color: #FDE68A !important; } .a4-sheet.tpl-taj-pearl .b-sub { color: #E9D5FF !important; } .a4-sheet.tpl-taj-pearl .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #6D28D9; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #D8B4FE; padding-bottom: 3px; margin-bottom: 7px; }", 1, 16),
]

SEED_BIODATA_PRO_CODES = [f"AGBIO-7417-{i:02d}" for i in range(1, 11)]

SEED_INVITE_PRO_TEMPLATES = [
    (
        "royal-barat",
        "Royal Baraat Gold",
        "Baraat Gold",
        "arch-royal",
        "#7C1D2E",
        "Double gold palace frame with crimson filigree & mandala header",
        """.invite-sheet.tpl-royal-barat { background: linear-gradient(170deg, #FFFDF7 0%, #FEF6E4 100%); color: #1C1917; }
.invite-sheet.tpl-royal-barat .inv-outer { border: 6px solid #B45309; border-radius: 18px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-royal-barat .inv-inner { border: 1.5px solid rgba(124,29,46,0.45); border-radius: 12px; padding: 26px 24px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-royal-barat .inv-corner { color: #B45309; }
.invite-sheet.tpl-royal-barat .inv-sacred { font-size: 13.5px; font-weight: 800; color: #B45309; letter-spacing: 0.08em; }
.invite-sheet.tpl-royal-barat .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #7C1D2E; }
.invite-sheet.tpl-royal-barat .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #7C1D2E; line-height: 1.12; }
.invite-sheet.tpl-royal-barat .inv-card-box { background: rgba(255,255,255,0.85); border: 1px solid #E7D5B0; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-royal-barat .inv-itin-row { background: #FDF2F4; border: 1px solid #F3D1D8; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#FFFDF7","bg2":"#FEF6E4","border":"#B45309","innerBorder":"#7C1D2E","accent":"#7C1D2E","text":"#1C1917","muted":"#57534E","sacred":"#B45309","pillBg":"#FDF2F4","dark":False,"style":"arch-royal"}),
        1,
        1,
    ),
    (
        "jaipur-jharokha",
        "Jaipur Palace Jharokha",
        "Jaipur Jharokha",
        "palace-frame",
        "#881337",
        "Regal Rajputana rose-crimson arch crown + antique gold crest",
        """.invite-sheet.tpl-jaipur-jharokha { background: #FFFBF8; color: #1C1917; padding: 0 !important; overflow: hidden; }
.invite-sheet.tpl-jaipur-jharokha .inv-palace-top { background: linear-gradient(135deg, #6B0F26 0%, #881337 58%, #4C0519 100%); color: #FFFFFF; padding: 26px 26px 22px; text-align: center; border-bottom: 5px solid #D97706; }
.invite-sheet.tpl-jaipur-jharokha .inv-sacred { font-size: 13.5px; font-weight: 800; color: #FDE68A; letter-spacing: 0.08em; margin-bottom: 6px; }
.invite-sheet.tpl-jaipur-jharokha .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #FECDD3; }
.invite-sheet.tpl-jaipur-jharokha .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FFFFFF; line-height: 1.12; margin-top: 4px; }
.invite-sheet.tpl-jaipur-jharokha .inv-palace-body { padding: 20px 26px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 13px; flex: 1; justify-content: space-between; }
.invite-sheet.tpl-jaipur-jharokha .inv-card-box { background: #FFFFFF; border: 1px solid #F3D1D8; border-top: 3px solid #881337; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-jaipur-jharokha .inv-itin-row { background: #FFF1F2; border: 1px solid #FECDD3; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#FFFBF8","bg2":"#FCE7F3","headerBg":"#881337","headerText":"#FFFFFF","border":"#D97706","innerBorder":"#881337","accent":"#881337","text":"#1C1917","muted":"#6B7280","sacred":"#FDE68A","pillBg":"#FFF1F2","dark":False,"style":"palace-frame"}),
        1,
        2,
    ),
    (
        "banarasi-crimson",
        "Banarasi Brocade Silk",
        "Banarasi Silk",
        "brocade-double",
        "#991B1B",
        "Heritage warm silk weave bordered in sindoor red & 24k brass",
        """.invite-sheet.tpl-banarasi-crimson { background: linear-gradient(160deg, #FFFBF0 0%, #FEF3C7 100%); color: #451A03; }
.invite-sheet.tpl-banarasi-crimson .inv-outer { border: 8px solid #991B1B; border-radius: 14px; padding: 7px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-banarasi-crimson .inv-inner { border: 2px solid #D97706; border-radius: 8px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-banarasi-crimson .inv-corner { color: #991B1B; }
.invite-sheet.tpl-banarasi-crimson .inv-sacred { font-size: 13.5px; font-weight: 800; color: #B45309; }
.invite-sheet.tpl-banarasi-crimson .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #991B1B; }
.invite-sheet.tpl-banarasi-crimson .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-weight: 800; color: #7F1D1D; line-height: 1.12; }
.invite-sheet.tpl-banarasi-crimson .inv-card-box { background: rgba(255,255,255,0.86); border: 1.5px solid #FCD34D; border-radius: 10px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-banarasi-crimson .inv-itin-row { background: #FEF3C7; border: 1px solid #F59E0B; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#FFFBF0","bg2":"#FEF3C7","border":"#991B1B","innerBorder":"#D97706","accent":"#991B1B","text":"#451A03","muted":"#78350F","sacred":"#B45309","pillBg":"#FEF3C7","dark":False,"style":"brocade-double"}),
        1,
        3,
    ),
    (
        "emerald-nikah",
        "Emerald Nizam Nikah",
        "Emerald Nikah",
        "arch-royal",
        "#064E3B",
        "Jewel-emerald sanctuary with warm champagne gold calligraphy accents",
        """.invite-sheet.tpl-emerald-nikah { background: linear-gradient(175deg, #F7FCF9 0%, #ECFDF5 100%); color: #064E3B; }
.invite-sheet.tpl-emerald-nikah .inv-outer { border: 6px solid #064E3B; border-radius: 20px; padding: 7px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-emerald-nikah .inv-inner { border: 1.5px solid #D97706; border-radius: 14px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-emerald-nikah .inv-corner { color: #D97706; }
.invite-sheet.tpl-emerald-nikah .inv-sacred { font-size: 14px; font-weight: 800; color: #B45309; }
.invite-sheet.tpl-emerald-nikah .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #065F46; }
.invite-sheet.tpl-emerald-nikah .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-weight: 800; color: #064E3B; line-height: 1.12; }
.invite-sheet.tpl-emerald-nikah .inv-card-box { background: rgba(255,255,255,0.92); border: 1px solid #A7F3D0; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-emerald-nikah .inv-itin-row { background: #ECFDF5; border: 1px solid #6EE7B7; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#F7FCF9","bg2":"#ECFDF5","headerBg":"#064E3B","headerText":"#FFFFFF","border":"#064E3B","innerBorder":"#D97706","accent":"#064E3B","text":"#064E3B","muted":"#374151","sacred":"#B45309","pillBg":"#ECFDF5","dark":False,"style":"arch-royal"}),
        1,
        4,
    ),
    (
        "pastel-peony",
        "Pastel Peony Blush",
        "Pastel Peony",
        "floral-editorial",
        "#9D174D",
        "Romantic rose-blush botanical suite for modern engagements & weddings",
        """.invite-sheet.tpl-pastel-peony { background: linear-gradient(160deg, #FFF5F8 0%, #FFFFFF 55%, #FDF2F8 100%); color: #500724; }
.invite-sheet.tpl-pastel-peony .inv-outer { border: 3px solid #F472B6; border-radius: 24px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-pastel-peony .inv-inner { border: 1.5px dashed #DB2777; border-radius: 18px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-pastel-peony .inv-corner { color: #DB2777; }
.invite-sheet.tpl-pastel-peony .inv-sacred { font-size: 13px; font-weight: 800; color: #BE185D; }
.invite-sheet.tpl-pastel-peony .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #9D174D; }
.invite-sheet.tpl-pastel-peony .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-style: italic; font-weight: 700; color: #831843; line-height: 1.12; }
.invite-sheet.tpl-pastel-peony .inv-card-box { background: rgba(255,255,255,0.92); border: 1px solid #FBCFE8; border-radius: 14px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-pastel-peony .inv-itin-row { background: #FCE7F3; border: 1px solid #F9A8D4; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#FFF5F8","bg2":"#FDF2F8","border":"#DB2777","innerBorder":"#F472B6","accent":"#9D174D","text":"#500724","muted":"#831843","sacred":"#BE185D","pillBg":"#FCE7F3","dark":False,"style":"floral-editorial"}),
        1,
        5,
    ),
    (
        "midnight-gala",
        "Midnight Starlight Gala",
        "Midnight Gala",
        "dark-luxury",
        "#0F172A",
        "Evening cocktail & reception card in deep midnight navy & gold foil",
        """.invite-sheet.tpl-midnight-gala { background: radial-gradient(circle at 50% 18%, #1E293B 0%, #090D16 100%); color: #F8FAFC; }
.invite-sheet.tpl-midnight-gala .inv-outer { border: 3px solid #F59E0B; border-radius: 20px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-midnight-gala .inv-inner { border: 1px solid rgba(251,191,36,0.45); border-radius: 14px; padding: 26px 24px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-midnight-gala .inv-corner { color: #FBBF24; }
.invite-sheet.tpl-midnight-gala .inv-sacred { font-size: 13px; font-weight: 800; color: #FCD34D; }
.invite-sheet.tpl-midnight-gala .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.2em; text-transform: uppercase; color: #93C5FD; }
.invite-sheet.tpl-midnight-gala .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FDE68A; line-height: 1.12; }
.invite-sheet.tpl-midnight-gala .inv-muted { color: #CBD5E1 !important; }
.invite-sheet.tpl-midnight-gala .inv-card-box { background: rgba(255,255,255,0.06); border: 1px solid rgba(251,191,36,0.35); border-radius: 12px; padding: 12px 16px; width: 100%; color: #F8FAFC; }
.invite-sheet.tpl-midnight-gala .inv-itin-row { background: rgba(255,255,255,0.07); border: 1px solid rgba(251,191,36,0.28); border-radius: 9px; padding: 7px 11px; color: #F8FAFC; }""",
        json.dumps({"bg1":"#0B1120","bg2":"#1E293B","border":"#F59E0B","innerBorder":"#FCD34D","accent":"#FBBF24","text":"#F8FAFC","muted":"#CBD5E1","sacred":"#FCD34D","pillBg":"rgba(255,255,255,0.08)","dark":True,"style":"dark-luxury"}),
        1,
        6,
    ),
    (
        "haldi-sunburst",
        "Marigold Haldi Sunburst",
        "Haldi Sunburst",
        "festive-arch",
        "#B45309",
        "Vibrant turmeric marigold canopy card for Haldi & Sangeet mornings",
        """.invite-sheet.tpl-haldi-sunburst { background: linear-gradient(170deg, #FFFBEB 0%, #FEF3C7 100%); color: #451A03; padding: 0 !important; overflow: hidden; }
.invite-sheet.tpl-haldi-sunburst .inv-palace-top { background: linear-gradient(135deg, #D97706 0%, #F59E0B 60%, #B45309 100%); color: #FFFFFF; padding: 24px 26px 20px; text-align: center; border-bottom: 5px solid #7C2D12; }
.invite-sheet.tpl-haldi-sunburst .inv-sacred { font-size: 13.5px; font-weight: 800; color: #FEF08A; margin-bottom: 5px; }
.invite-sheet.tpl-haldi-sunburst .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #FFFBEB; }
.invite-sheet.tpl-haldi-sunburst .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FFFFFF; line-height: 1.12; margin-top: 4px; }
.invite-sheet.tpl-haldi-sunburst .inv-palace-body { padding: 20px 26px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 13px; flex: 1; justify-content: space-between; }
.invite-sheet.tpl-haldi-sunburst .inv-card-box { background: rgba(255,255,255,0.9); border: 1.5px solid #FBBF24; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-haldi-sunburst .inv-itin-row { background: #FEF3C7; border: 1px solid #F59E0B; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#FFFBEB","bg2":"#FEF3C7","headerBg":"#D97706","headerText":"#FFFFFF","border":"#B45309","innerBorder":"#F59E0B","accent":"#B45309","text":"#451A03","muted":"#78350F","sacred":"#FEF08A","pillBg":"#FEF3C7","dark":False,"style":"festive-arch"}),
        1,
        7,
    ),
    (
        "mehendi-botanical",
        "Mehendi Botanical Grove",
        "Mehendi Grove",
        "floral-editorial",
        "#166534",
        "Leafy garden sage & henna green motif tailored for Mehendi celebrations",
        """.invite-sheet.tpl-mehendi-botanical { background: linear-gradient(170deg, #F4FBF6 0%, #DCFCE7 100%); color: #14532D; }
.invite-sheet.tpl-mehendi-botanical .inv-outer { border: 4px solid #166534; border-radius: 22px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-mehendi-botanical .inv-inner { border: 1.5px dashed #15803D; border-radius: 16px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-mehendi-botanical .inv-corner { color: #15803D; }
.invite-sheet.tpl-mehendi-botanical .inv-sacred { font-size: 13px; font-weight: 800; color: #15803D; }
.invite-sheet.tpl-mehendi-botanical .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #166534; }
.invite-sheet.tpl-mehendi-botanical .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-weight: 800; color: #14532D; line-height: 1.12; }
.invite-sheet.tpl-mehendi-botanical .inv-card-box { background: rgba(255,255,255,0.92); border: 1px solid #86EFAC; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-mehendi-botanical .inv-itin-row { background: #DCFCE7; border: 1px solid #4ADE80; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#F4FBF6","bg2":"#DCFCE7","border":"#166534","innerBorder":"#15803D","accent":"#166534","text":"#14532D","muted":"#3F6212","sacred":"#15803D","pillBg":"#DCFCE7","dark":False,"style":"floral-editorial"}),
        1,
        8,
    ),
    (
        "griha-pravesh-gold",
        "Griha Pravesh Kalash",
        "Griha Pravesh",
        "palace-frame",
        "#C2410C",
        "Auspicious vermilion & brass Kalash palette for housewarmings & pujas",
        """.invite-sheet.tpl-griha-pravesh-gold { background: #FFF9F2; color: #431407; padding: 0 !important; overflow: hidden; }
.invite-sheet.tpl-griha-pravesh-gold .inv-palace-top { background: linear-gradient(135deg, #9A3412 0%, #C2410C 58%, #7C2D12 100%); color: #FFFFFF; padding: 24px 26px 20px; text-align: center; border-bottom: 5px solid #F59E0B; }
.invite-sheet.tpl-griha-pravesh-gold .inv-sacred { font-size: 13.5px; font-weight: 800; color: #FDE68A; margin-bottom: 5px; }
.invite-sheet.tpl-griha-pravesh-gold .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #FED7AA; }
.invite-sheet.tpl-griha-pravesh-gold .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 34px; font-weight: 800; color: #FFFFFF; line-height: 1.12; margin-top: 4px; }
.invite-sheet.tpl-griha-pravesh-gold .inv-palace-body { padding: 20px 26px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 13px; flex: 1; justify-content: space-between; }
.invite-sheet.tpl-griha-pravesh-gold .inv-card-box { background: #FFFFFF; border: 1px solid #FDBA74; border-top: 3px solid #C2410C; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-griha-pravesh-gold .inv-itin-row { background: #FFEDD5; border: 1px solid #FDBA74; border-radius: 9px; padding: 7px 11px; }""",
        json.dumps({"bg1":"#FFF9F2","bg2":"#FFEDD5","headerBg":"#C2410C","headerText":"#FFFFFF","border":"#D97706","innerBorder":"#C2410C","accent":"#C2410C","text":"#431407","muted":"#7C2D12","sacred":"#FDE68A","pillBg":"#FFEDD5","dark":False,"style":"palace-frame"}),
        1,
        9,
    ),
    (
        "velvet-reception",
        "Velvet Burgundy Gala",
        "Velvet Gala",
        "dark-luxury",
        "#4C0519",
        "Opulent wine-velvet backdrop with luminous rose-gold reception typography",
        """.invite-sheet.tpl-velvet-reception { background: radial-gradient(circle at 50% 20%, #6B0F26 0%, #2D0614 100%); color: #FFF8F1; }
.invite-sheet.tpl-velvet-reception .inv-outer { border: 4px solid #F59E0B; border-radius: 18px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-velvet-reception .inv-inner { border: 1px solid rgba(253,230,138,0.45); border-radius: 12px; padding: 26px 24px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-velvet-reception .inv-corner { color: #FBBF24; }
.invite-sheet.tpl-velvet-reception .inv-sacred { font-size: 13px; font-weight: 800; color: #FDE68A; }
.invite-sheet.tpl-velvet-reception .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.2em; text-transform: uppercase; color: #FBCFE8; }
.invite-sheet.tpl-velvet-reception .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FDE68A; line-height: 1.12; }
.invite-sheet.tpl-velvet-reception .inv-muted { color: #FCE7F3 !important; }
.invite-sheet.tpl-velvet-reception .inv-card-box { background: rgba(255,255,255,0.07); border: 1px solid rgba(253,230,138,0.34); border-radius: 12px; padding: 12px 16px; width: 100%; color: #FFF8F1; }
.invite-sheet.tpl-velvet-reception .inv-itin-row { background: rgba(255,255,255,0.08); border: 1px solid rgba(253,230,138,0.28); border-radius: 9px; padding: 7px 11px; color: #FFF8F1; }""",
        json.dumps({"bg1":"#2D0614","bg2":"#4C0519","border":"#F59E0B","innerBorder":"#FDE68A","accent":"#FBBF24","text":"#FFF8F1","muted":"#FBCFE8","sacred":"#FDE68A","pillBg":"rgba(255,255,255,0.08)","dark":True,"style":"dark-luxury"}),
        1,
        10,
    ),
]

SEED_INVITE_PRO_CODES = [f"AGINV-7417-{i:02d}" for i in range(1, 11)]

SEED_INVOICE_PRO_TEMPLATES = [
    (
        "exec-navy-gold",
        "Executive Navy & Gold",
        "Navy Gold",
        "banner-pro",
        "#1E3A8A",
        "Commanding navy corporate masthead with 24k gold trim & stamp seal",
        """.inv-sheet.tpl-exec-navy-gold { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-exec-navy-gold .inv-ban-head { background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%); color: #FFFFFF; border-bottom: 5px solid #D97706; }
.inv-sheet.tpl-exec-navy-gold .inv-doc-type { color: #FDE68A; }
.inv-sheet.tpl-exec-navy-gold .inv-table th { background: #EFF6FF; color: #1E3A8A; border-bottom-color: #93C5FD; }
.inv-sheet.tpl-exec-navy-gold .inv-grand-row { border-top-color: #1E3A8A; color: #1E3A8A; }
.inv-sheet.tpl-exec-navy-gold .inv-stamp { border-color: #1E3A8A; color: #1E3A8A; }""",
        1,
        1,
    ),
    (
        "obsidian-agency",
        "Obsidian Studio Pro",
        "Obsidian Agency",
        "banner-pro",
        "#0F172A",
        "Sleek agency charcoal banner built for UI studios, developers & SaaS",
        """.inv-sheet.tpl-obsidian-agency { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-obsidian-agency .inv-ban-head { background: linear-gradient(135deg, #090D16 0%, #1E293B 100%); color: #F8FAFC; border-bottom: 4px solid #38BDF8; }
.inv-sheet.tpl-obsidian-agency .inv-doc-type { color: #38BDF8; }
.inv-sheet.tpl-obsidian-agency .inv-table th { background: #F1F5F9; color: #0F172A; border-bottom-color: #0F172A; }
.inv-sheet.tpl-obsidian-agency .inv-grand-row { border-top-color: #0F172A; color: #0F172A; }
.inv-sheet.tpl-obsidian-agency .inv-stamp { border-color: #0284C7; color: #0284C7; }""",
        1,
        2,
    ),
    (
        "royal-emerald-ca",
        "Emerald Advisory CA",
        "Emerald CA",
        "sidebar-pro",
        "#064E3B",
        "Refined deep-emerald sidebar layout trusted by CAs & consultants",
        """.inv-sheet.tpl-royal-emerald-ca { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-royal-emerald-ca .inv-sb-aside { background: linear-gradient(180deg, #064E3B 0%, #022C22 100%); color: #ECFDF5; border-right: 4px solid #D97706; }
.inv-sheet.tpl-royal-emerald-ca .inv-sb-kicker { color: #A7F3D0; }
.inv-sheet.tpl-royal-emerald-ca .inv-doc-type { color: #064E3B; }
.inv-sheet.tpl-royal-emerald-ca .inv-table th { background: #ECFDF5; color: #064E3B; border-bottom-color: #6EE7B7; }
.inv-sheet.tpl-royal-emerald-ca .inv-grand-row { border-top-color: #064E3B; color: #064E3B; }
.inv-sheet.tpl-royal-emerald-ca .inv-stamp { border-color: #065F46; color: #065F46; }""",
        1,
        3,
    ),
    (
        "terracotta-craft",
        "Terracotta Boutique",
        "Terracotta",
        "editorial-pro",
        "#9A3412",
        "Warm sandstone & terracotta editorial sheet for photographers & studios",
        """.inv-sheet.tpl-terracotta-craft { background: #FFFDF9; border-top: 10px solid #9A3412; border-bottom: 8px solid #D97706; }
.inv-sheet.tpl-terracotta-craft .inv-doc-type { color: #9A3412; }
.inv-sheet.tpl-terracotta-craft .inv-parties { background: #FFF7ED; border-color: #FDBA74; }
.inv-sheet.tpl-terracotta-craft .inv-table th { background: #FFEDD5; color: #9A3412; border-bottom-color: #FB923C; }
.inv-sheet.tpl-terracotta-craft .inv-grand-row { border-top-color: #9A3412; color: #9A3412; }
.inv-sheet.tpl-terracotta-craft .inv-stamp { border-color: #9A3412; color: #9A3412; }""",
        1,
        4,
    ),
    (
        "swiss-architect",
        "Swiss Architectural Grid",
        "Swiss Grid",
        "editorial-pro",
        "#18181B",
        "Monochrome architectural typography with crisp double borders & tabular totals",
        """.inv-sheet.tpl-swiss-architect { background: #FFFFFF; border-top: 12px solid #18181B; border-bottom: 4px solid #18181B; }
.inv-sheet.tpl-swiss-architect .inv-doc-type { color: #18181B; letter-spacing: 0.14em; }
.inv-sheet.tpl-swiss-architect .inv-parties { background: #FAFAFA; border: 1.5px solid #D4D4D8; border-radius: 4px; }
.inv-sheet.tpl-swiss-architect .inv-table th { background: #18181B; color: #FFFFFF; border-bottom-color: #18181B; }
.inv-sheet.tpl-swiss-architect .inv-grand-row { border-top-color: #18181B; color: #18181B; }
.inv-sheet.tpl-swiss-architect .inv-stamp { border-color: #18181B; color: #18181B; }""",
        1,
        5,
    ),
    (
        "sapphire-gst",
        "Sapphire GST Corporate",
        "Sapphire GST",
        "banner-pro",
        "#1D4ED8",
        "Clean B2B royal blue masthead engineered for GST Tax Invoices",
        """.inv-sheet.tpl-sapphire-gst { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-sapphire-gst .inv-ban-head { background: linear-gradient(135deg, #1E40AF 0%, #2563EB 100%); color: #FFFFFF; border-bottom: 4px solid #93C5FD; }
.inv-sheet.tpl-sapphire-gst .inv-doc-type { color: #FFFFFF; }
.inv-sheet.tpl-sapphire-gst .inv-table th { background: #EFF6FF; color: #1D4ED8; border-bottom-color: #60A5FA; }
.inv-sheet.tpl-sapphire-gst .inv-grand-row { border-top-color: #1D4ED8; color: #1D4ED8; }
.inv-sheet.tpl-sapphire-gst .inv-stamp { border-color: #1D4ED8; color: #1D4ED8; }""",
        1,
        6,
    ),
    (
        "burgundy-prestige",
        "Burgundy Prestige",
        "Burgundy",
        "sidebar-pro",
        "#7C1D2E",
        "Velvet wine left column + champagne gold totals for luxury vendors",
        """.inv-sheet.tpl-burgundy-prestige { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-burgundy-prestige .inv-sb-aside { background: linear-gradient(180deg, #7C1D2E 0%, #4C0519 100%); color: #FFF1F2; border-right: 4px solid #F59E0B; }
.inv-sheet.tpl-burgundy-prestige .inv-sb-kicker { color: #FDE68A; }
.inv-sheet.tpl-burgundy-prestige .inv-doc-type { color: #7C1D2E; }
.inv-sheet.tpl-burgundy-prestige .inv-table th { background: #FDF2F4; color: #7C1D2E; border-bottom-color: #F3D1D8; }
.inv-sheet.tpl-burgundy-prestige .inv-grand-row { border-top-color: #7C1D2E; color: #7C1D2E; }
.inv-sheet.tpl-burgundy-prestige .inv-stamp { border-color: #7C1D2E; color: #7C1D2E; }""",
        1,
        7,
    ),
    (
        "teal-tech",
        "Teal SaaS & Dev",
        "Teal Dev",
        "banner-pro",
        "#0F766E",
        "Modern oceanic teal header tailored for software agencies & freelancers",
        """.inv-sheet.tpl-teal-tech { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-teal-tech .inv-ban-head { background: linear-gradient(135deg, #115E59 0%, #0D9488 100%); color: #FFFFFF; border-bottom: 4px solid #5EEAD4; }
.inv-sheet.tpl-teal-tech .inv-doc-type { color: #CCFBF1; }
.inv-sheet.tpl-teal-tech .inv-table th { background: #F0FDFA; color: #0F766E; border-bottom-color: #5EEAD4; }
.inv-sheet.tpl-teal-tech .inv-grand-row { border-top-color: #0F766E; color: #0F766E; }
.inv-sheet.tpl-teal-tech .inv-stamp { border-color: #0F766E; color: #0F766E; }""",
        1,
        8,
    ),
    (
        "champagne-studio",
        "Champagne Editorial",
        "Champagne",
        "editorial-pro",
        "#92400E",
        "Warm ivory magazine bill framed with bronze rules for wedding & event pros",
        """.inv-sheet.tpl-champagne-studio { background: #FBF8F1; border-top: 10px solid #92400E; border-bottom: 10px solid #92400E; }
.inv-sheet.tpl-champagne-studio .inv-doc-type { color: #92400E; }
.inv-sheet.tpl-champagne-studio .inv-parties { background: #FFFFFF; border-color: #E7D5B0; }
.inv-sheet.tpl-champagne-studio .inv-table th { background: #FEF3C7; color: #92400E; border-bottom-color: #D97706; }
.inv-sheet.tpl-champagne-studio .inv-grand-row { border-top-color: #92400E; color: #92400E; }
.inv-sheet.tpl-champagne-studio .inv-stamp { border-color: #B45309; color: #B45309; }""",
        1,
        9,
    ),
    (
        "carbon-gold-vip",
        "Carbon & 24K Gold",
        "Carbon Gold",
        "sidebar-pro",
        "#A16207",
        "Matte black sidebar with crisp 24K gold accents for premium retainers",
        """.inv-sheet.tpl-carbon-gold-vip { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-carbon-gold-vip .inv-sb-aside { background: linear-gradient(180deg, #111827 0%, #030712 100%); color: #F9FAFB; border-right: 4px solid #F59E0B; }
.inv-sheet.tpl-carbon-gold-vip .inv-sb-kicker { color: #FBBF24; }
.inv-sheet.tpl-carbon-gold-vip .inv-doc-type { color: #A16207; }
.inv-sheet.tpl-carbon-gold-vip .inv-table th { background: #FEFCE8; color: #854D0E; border-bottom-color: #FDE047; }
.inv-sheet.tpl-carbon-gold-vip .inv-grand-row { border-top-color: #A16207; color: #854D0E; }
.inv-sheet.tpl-carbon-gold-vip .inv-stamp { border-color: #A16207; color: #A16207; }""",
        1,
        10,
    ),
]

SEED_INVOICE_PRO_CODES = [f"AGBILL-7417-{i:02d}" for i in range(1, 11)]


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

        CREATE TABLE IF NOT EXISTS resume_pro_templates (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            short_name TEXT NOT NULL,
            layout TEXT NOT NULL,
            accent TEXT NOT NULL,
            role_hint TEXT NOT NULL,
            css TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            sort_order INTEGER NOT NULL DEFAULT 10
        );

        CREATE TABLE IF NOT EXISTS resume_pro_codes (
            code TEXT PRIMARY KEY,
            buyer_name TEXT NOT NULL DEFAULT '',
            buyer_phone TEXT NOT NULL DEFAULT '7417174025',
            max_uses INTEGER NOT NULL DEFAULT 2,
            used_count INTEGER NOT NULL DEFAULT 0,
            device_fingerprints TEXT NOT NULL DEFAULT '[]',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_used_at DATETIME
        );

        CREATE TABLE IF NOT EXISTS biodata_pro_templates (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            short_name TEXT NOT NULL,
            layout TEXT NOT NULL,
            accent TEXT NOT NULL,
            role_hint TEXT NOT NULL,
            css TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            sort_order INTEGER NOT NULL DEFAULT 10
        );

        CREATE TABLE IF NOT EXISTS biodata_pro_codes (
            code TEXT PRIMARY KEY,
            buyer_name TEXT NOT NULL DEFAULT '',
            buyer_phone TEXT NOT NULL DEFAULT '7417174025',
            max_uses INTEGER NOT NULL DEFAULT 2,
            used_count INTEGER NOT NULL DEFAULT 0,
            device_fingerprints TEXT NOT NULL DEFAULT '[]',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_used_at DATETIME
        );

        CREATE TABLE IF NOT EXISTS invite_pro_templates (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            short_name TEXT NOT NULL,
            layout TEXT NOT NULL,
            accent TEXT NOT NULL,
            role_hint TEXT NOT NULL,
            css TEXT NOT NULL,
            theme_json TEXT NOT NULL DEFAULT '{}',
            is_active INTEGER NOT NULL DEFAULT 1,
            sort_order INTEGER NOT NULL DEFAULT 10
        );

        CREATE TABLE IF NOT EXISTS invite_pro_codes (
            code TEXT PRIMARY KEY,
            buyer_name TEXT NOT NULL DEFAULT '',
            buyer_phone TEXT NOT NULL DEFAULT '7417174025',
            max_uses INTEGER NOT NULL DEFAULT 2,
            used_count INTEGER NOT NULL DEFAULT 0,
            device_fingerprints TEXT NOT NULL DEFAULT '[]',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_used_at DATETIME
        );

        CREATE TABLE IF NOT EXISTS invoice_pro_templates (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            short_name TEXT NOT NULL,
            layout TEXT NOT NULL,
            accent TEXT NOT NULL,
            role_hint TEXT NOT NULL,
            css TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            sort_order INTEGER NOT NULL DEFAULT 10
        );

        CREATE TABLE IF NOT EXISTS invoice_pro_codes (
            code TEXT PRIMARY KEY,
            buyer_name TEXT NOT NULL DEFAULT '',
            buyer_phone TEXT NOT NULL DEFAULT '7417174025',
            max_uses INTEGER NOT NULL DEFAULT 2,
            used_count INTEGER NOT NULL DEFAULT 0,
            device_fingerprints TEXT NOT NULL DEFAULT '[]',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_used_at DATETIME
        );

        CREATE TABLE IF NOT EXISTS user_sites (
            slug TEXT PRIMARY KEY,
            pin_hash TEXT NOT NULL,
            owner_phone TEXT NOT NULL DEFAULT '',
            payload_json TEXT NOT NULL DEFAULT '{}',
            plan_status TEXT NOT NULL DEFAULT 'trial',
            active_features_json TEXT NOT NULL DEFAULT '[]',
            monthly_price INTEGER NOT NULL DEFAULT 99,
            trial_ends_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            view_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS site_plan_codes (
            code TEXT PRIMARY KEY,
            target_slug TEXT,
            features_json TEXT NOT NULL DEFAULT '[]',
            duration_days INTEGER NOT NULL DEFAULT 30,
            max_uses INTEGER NOT NULL DEFAULT 1,
            used_count INTEGER NOT NULL DEFAULT 0,
            redeemed_slug TEXT,
            redeemed_at TEXT,
            note TEXT NOT NULL DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS site_leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_slug TEXT NOT NULL,
            visitor_name TEXT NOT NULL,
            visitor_phone TEXT NOT NULL,
            message TEXT NOT NULL DEFAULT '',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    for row in SEED_PRO_TEMPLATES:
        cur.execute(
            """
            INSERT INTO resume_pro_templates (id, name, short_name, layout, accent, role_hint, css, is_active, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                short_name=excluded.short_name,
                layout=excluded.layout,
                accent=excluded.accent,
                role_hint=excluded.role_hint,
                css=excluded.css,
                is_active=excluded.is_active,
                sort_order=excluded.sort_order
            """,
            row,
        )

    for idx, c in enumerate(SEED_PRO_CODES, start=1):
        cur.execute(
            "INSERT OR IGNORE INTO resume_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES (?, ?, '7417174025', 2, 1)",
            (c, f"Batch 1 Slot {idx}"),
        )

    for row in SEED_BIODATA_PRO_TEMPLATES:
        cur.execute(
            """
            INSERT INTO biodata_pro_templates (id, name, short_name, layout, accent, role_hint, css, is_active, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                short_name=excluded.short_name,
                layout=excluded.layout,
                accent=excluded.accent,
                role_hint=excluded.role_hint,
                css=excluded.css,
                is_active=excluded.is_active,
                sort_order=excluded.sort_order
            """,
            row,
        )

    for idx, c in enumerate(SEED_BIODATA_PRO_CODES, start=1):
        cur.execute(
            "INSERT OR IGNORE INTO biodata_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES (?, ?, '7417174025', 2, 1)",
            (c, f"Biodata Slot {idx}"),
        )

    for row in SEED_INVITE_PRO_TEMPLATES:
        cur.execute(
            """
            INSERT INTO invite_pro_templates (id, name, short_name, layout, accent, role_hint, css, theme_json, is_active, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                short_name=excluded.short_name,
                layout=excluded.layout,
                accent=excluded.accent,
                role_hint=excluded.role_hint,
                css=excluded.css,
                theme_json=excluded.theme_json,
                is_active=excluded.is_active,
                sort_order=excluded.sort_order
            """,
            row,
        )

    for idx, c in enumerate(SEED_INVITE_PRO_CODES, start=1):
        cur.execute(
            "INSERT OR IGNORE INTO invite_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES (?, ?, '7417174025', 2, 1)",
            (c, f"Invite Slot {idx}"),
        )

    for row in SEED_INVOICE_PRO_TEMPLATES:
        cur.execute(
            """
            INSERT INTO invoice_pro_templates (id, name, short_name, layout, accent, role_hint, css, is_active, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                short_name=excluded.short_name,
                layout=excluded.layout,
                accent=excluded.accent,
                role_hint=excluded.role_hint,
                css=excluded.css,
                is_active=excluded.is_active,
                sort_order=excluded.sort_order
            """,
            row,
        )

    for idx, c in enumerate(SEED_INVOICE_PRO_CODES, start=1):
        cur.execute(
            "INSERT OR IGNORE INTO invoice_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES (?, ?, '7417174025', 2, 1)",
            (c, f"Invoice Slot {idx}"),
        )

    cur.execute(
        """
        INSERT OR IGNORE INTO site_plan_codes (code, target_slug, features_json, duration_days, max_uses, note)
        VALUES ('SITE-DEMO-FULL30', NULL, ?, 30, 50, 'Local demo 30-day Full Power Pack')
        """,
        (json.dumps(["upi_qr", "catalog", "lead_form", "pro_brand"]),),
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


def _esc_html(val) -> str:
    return html.escape(str(val or ""), quote=True)


def _safe_photo(raw) -> str:
    s = str(raw or "").strip()
    if re.fullmatch(r"data:image/(?:jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,220000}", s, re.I):
        return s
    return ""


def _initials(name: str) -> str:
    parts = [p for p in str(name or "AS").strip().split() if p]
    first = parts[0][0] if parts else "A"
    second = parts[1][0] if len(parts) > 1 else (parts[0][1] if parts and len(parts[0]) > 1 else "S")
    return (first + second).upper()


def build_pro_resume_html(tpl_id: str, layout: str, raw_data: dict) -> str:
    d = raw_data if isinstance(raw_data, dict) else {}
    initials = _initials(d.get("name", "AS"))
    safe_photo = _safe_photo(d.get("photo", ""))
    avatar_html = (
        f'<img class="r-avatar" src="{safe_photo}" alt="{_esc_html(d.get("name"))}" />'
        if safe_photo
        else f'<div class="r-monogram">{_esc_html(initials)}</div>'
    )

    exp_list = d.get("exp") if isinstance(d.get("exp"), list) else []
    proj_list = d.get("proj") if isinstance(d.get("proj"), list) else []
    edu_list = d.get("edu") if isinstance(d.get("edu"), list) else []
    ach_list = [str(a).strip() for a in (d.get("achievements") if isinstance(d.get("achievements"), list) else []) if str(a or "").strip()]

    exp_parts = []
    for e in exp_list:
        if not isinstance(e, dict):
            continue
        bullets = [str(b).strip() for b in (e.get("bullets") or []) if str(b or "").strip()]
        cls = "tl-entry" if layout == "sidebar-left" else "r-entry"
        ul_html = f'<ul class="r-ul">{"".join(f"<li>{_esc_html(b)}</li>" for b in bullets)}</ul>' if bullets else ""
        exp_parts.append(
            f'<div class="{cls}">'
            f'<div class="r-entry-top"><span class="r-entry-title">{_esc_html(e.get("title"))}</span><span class="r-entry-date">{_esc_html(e.get("dates"))}</span></div>'
            f'<div class="r-entry-top"><span class="r-entry-sub">{_esc_html(e.get("org"))}</span><span class="r-entry-date">{_esc_html(e.get("loc"))}</span></div>'
            f"{ul_html}</div>"
        )
    exp_html = "".join(exp_parts)

    proj_parts = []
    for p in proj_list:
        if not isinstance(p, dict):
            continue
        bullets = [str(b).strip() for b in (p.get("bullets") or []) if str(b or "").strip()]
        stack = f' <span style="font-weight:500;color:#475569">| {_esc_html(p.get("stack"))}</span>' if p.get("stack") else ""
        ul_html = f'<ul class="r-ul">{"".join(f"<li>{_esc_html(b)}</li>" for b in bullets)}</ul>' if bullets else ""
        proj_parts.append(
            f'<div class="r-entry">'
            f'<div class="r-entry-top"><span class="r-entry-title">{_esc_html(p.get("title"))}{stack}</span><span class="r-entry-date">{_esc_html(p.get("dates"))}</span></div>'
            f"{ul_html}</div>"
        )
    proj_html = "".join(proj_parts)

    edu_html = "".join(
        f'<div class="r-entry">'
        f'<div class="r-entry-top"><span class="r-entry-title">{_esc_html(ed.get("school"))}</span><span class="r-entry-date">{_esc_html(ed.get("dates"))}</span></div>'
        f'<div class="r-entry-top"><span class="r-entry-sub">{_esc_html(ed.get("degree"))}</span><span class="r-entry-date">{_esc_html(ed.get("score"))}</span></div>'
        f"</div>"
        for ed in edu_list
        if isinstance(ed, dict)
    )

    ach_html = f'<ul class="r-ul">{"".join(f"<li>{_esc_html(a)}</li>" for a in ach_list)}</ul>' if ach_list else ""
    hl_items = [s.strip() for s in str(d.get("highlights") or "").split(",") if s.strip()][:3]
    all_skills = [
        s.strip()
        for field in ("skills1", "skills2", "skills3")
        for s in str(d.get(field) or "").split(",")
        if s.strip()
    ]
    skill_pills_dark = "".join(f'<span class="sb-pill">{_esc_html(s)}</span>' for s in all_skills)
    skill_pills_light = "".join(f'<span class="r-pill">{_esc_html(s)}</span>' for s in all_skills)
    skill_lines_html = "".join(
        [
            f'<div class="r-skill-line"><strong>Languages &amp; Core:</strong> {_esc_html(d.get("skills1"))}</div>' if d.get("skills1") else "",
            f'<div class="r-skill-line"><strong>Frameworks &amp; Tech:</strong> {_esc_html(d.get("skills2"))}</div>' if d.get("skills2") else "",
            f'<div class="r-skill-line"><strong>Tools &amp; Cloud:</strong> {_esc_html(d.get("skills3"))}</div>' if d.get("skills3") else "",
        ]
    )

    contacts_inline = " • ".join(
        [
            x
            for x in [
                f'📞 {_esc_html(d.get("phone"))}' if d.get("phone") else "",
                f'<a href="mailto:{_esc_html(d.get("email"))}">{_esc_html(d.get("email"))}</a>' if d.get("email") else "",
                _esc_html(d.get("city")) if d.get("city") else "",
                _esc_html(d.get("linkedin")) if d.get("linkedin") else "",
                _esc_html(d.get("portfolio")) if d.get("portfolio") else "",
            ]
            if x
        ]
    )
    summary_html = f'<p class="r-summary">{_esc_html(d.get("summary"))}</p>' if d.get("showSummary") and str(d.get("summary") or "").strip() else ""

    if layout == "sidebar-left":
        contact_block = "".join(
            [
                f'<div class="sb-contact-item">📞 {_esc_html(d.get("phone"))}</div>' if d.get("phone") else "",
                f'<div class="sb-contact-item">✉️ {_esc_html(d.get("email"))}</div>' if d.get("email") else "",
                f'<div class="sb-contact-item">📍 {_esc_html(d.get("city"))}</div>' if d.get("city") else "",
                f'<div class="sb-contact-item">🔗 {_esc_html(d.get("linkedin"))}</div>' if d.get("linkedin") else "",
                f'<div class="sb-contact-item">💻 {_esc_html(d.get("portfolio"))}</div>' if d.get("portfolio") else "",
            ]
        )
        sb_edu = "".join(
            f'<div style="margin-bottom:8px"><div class="sb-edu-title">{_esc_html(ed.get("school"))}</div><div class="sb-edu-sub">{_esc_html(ed.get("degree"))}</div><div class="sb-edu-sub">{_esc_html(ed.get("dates"))} • {_esc_html(ed.get("score"))}</div></div>'
            for ed in edu_list
            if isinstance(ed, dict)
        )
        sb_ach = "".join(f'<div class="sb-edu-sub" style="margin-bottom:4px">• {_esc_html(a)}</div>' for a in ach_list)
        role_div = f'<div class="r-role">{_esc_html(d.get("role"))}</div>' if d.get("role") else ""
        sb_skills = f'<div><div class="sb-sec-h">Skills</div><div class="r-pill-wrap">{skill_pills_dark}</div></div>' if all_skills else ""
        sb_edu_blk = f'<div><div class="sb-sec-h">Education</div>{sb_edu}</div>' if sb_edu else ""
        sb_ach_blk = f'<div><div class="sb-sec-h">Achievements</div>{sb_ach}</div>' if sb_ach else ""
        sec_prof = f'<section><h2 class="r-sec-title">Profile</h2>{summary_html}</section>' if summary_html else ""
        sec_exp = f'<section><h2 class="r-sec-title">Experience</h2>{exp_html}</section>' if exp_html else ""
        sec_proj = f'<section><h2 class="r-sec-title">Key Projects</h2>{proj_html}</section>' if proj_html else ""
        return (
            '<div class="sb-grid"><aside class="sb-aside">'
            f'<div>{avatar_html}<h1 class="r-name">{_esc_html(d.get("name") or "Your Full Name")}</h1>{role_div}</div>'
            f'<div><div class="sb-sec-h">Contact</div>{contact_block}</div>'
            f"{sb_skills}{sb_edu_blk}{sb_ach_blk}"
            f'</aside><div class="sb-main">{sec_prof}{sec_exp}{sec_proj}</div></div>'
        )

    if layout == "sidebar-right":
        kpi_cards = "".join(f'<div class="kpi-card">✦ {_esc_html(h)}</div>' for h in hl_items)
        small_avatar = (
            f'<img class="r-avatar" style="margin:0;width:68px;height:68px" src="{safe_photo}" alt="{_esc_html(d.get("name"))}" />'
            if safe_photo
            else f'<div class="r-monogram" style="margin:0;width:60px;height:60px;font-size:20px">{_esc_html(initials)}</div>'
        )
        role_div = f'<div class="r-role">{_esc_html(d.get("role"))}</div>' if d.get("role") else ""
        c_div = f'<div class="r-contact">{contacts_inline}</div>' if contacts_inline else ""
        sec_sum = f'<section><h2 class="r-sec-title">Executive Summary</h2>{summary_html}</section>' if summary_html else ""
        sec_exp = f'<section><h2 class="r-sec-title">Experience</h2>{exp_html}</section>' if exp_html else ""
        sec_proj = f'<section><h2 class="r-sec-title">Projects</h2>{proj_html}</section>' if proj_html else ""
        blk_kpi = f'<div><h2 class="r-sec-title">Key Impact</h2><div style="display:flex;flex-direction:column;gap:6px">{kpi_cards}</div></div>' if kpi_cards else ""
        blk_sk = f'<div><h2 class="r-sec-title">Core Skills</h2><div class="r-pill-wrap">{skill_pills_light}</div></div>' if all_skills else ""
        blk_edu = f'<div><h2 class="r-sec-title">Education</h2>{edu_html}</div>' if edu_html else ""
        blk_ach = f'<div><h2 class="r-sec-title">Achievements</h2>{ach_html}</div>' if ach_html else ""
        return (
            '<div class="sr-wrap"><header class="sr-banner"><div>'
            f'<h1 class="r-name">{_esc_html(d.get("name") or "Your Full Name")}</h1>{role_div}{c_div}'
            f"</div>{small_avatar}</header>"
            f'<div class="sr-body"><div class="sr-left">{sec_sum}{sec_exp}{sec_proj}</div>'
            f'<aside class="sr-right">{blk_kpi}{blk_sk}{blk_edu}{blk_ach}</aside></div></div>'
        )

    role_div = f'<div class="r-role">{_esc_html(d.get("role"))}</div>' if d.get("role") else ""
    c_left = f'<div class="r-contact">{contacts_inline}</div>' if tpl_id != "wallstreet" and contacts_inline else ""
    c_right = f'<div class="r-contact">{contacts_inline}</div>' if tpl_id == "wallstreet" and contacts_inline else ""
    header_tag = (
        '<header class="fb-head"><div>'
        f'<h1 class="r-name">{_esc_html(d.get("name") or "Your Full Name")}</h1>{role_div}{c_left}'
        f"</div>{c_right}</header>"
    )
    kpi_band = (
        f'<div class="ws-kpi-band">{"".join(f"<div>✦ {_esc_html(h)}</div>" for h in hl_items)}</div>'
        if tpl_id == "wallstreet" and hl_items
        else ""
    )
    skills_inner = f'<div class="r-pill-wrap">{skill_pills_light}</div>' if tpl_id in ("faang", "swiss") else skill_lines_html
    sec_sum = f'<section><h2 class="r-sec-title">Summary</h2>{summary_html}</section>' if summary_html else ""
    sec_exp = f'<section><h2 class="r-sec-title">Experience</h2>{exp_html}</section>' if exp_html else ""
    sec_proj = f'<section><h2 class="r-sec-title">Projects</h2>{proj_html}</section>' if proj_html else ""
    sec_edu = f'<section><h2 class="r-sec-title">Education</h2>{edu_html}</section>' if edu_html else ""
    sec_ach = f'<section><h2 class="r-sec-title">Achievements</h2>{ach_html}</section>' if ach_html else ""
    sec_sk = f'<section><h2 class="r-sec-title">Technical Skills</h2>{skills_inner}</section>' if all_skills else ""
    body_inner = (
        f'<div class="fb-body">{kpi_band}{sec_sum}{sec_exp}{sec_proj}'
        f'<div class="fb-2col"><div>{sec_edu}{sec_ach}</div><div>{sec_sk}</div></div></div>'
    )
    if tpl_id == "oxford":
        return f'<div class="ox-frame"><div class="ox-inner">{header_tag}{body_inner}</div></div>'
    return f'<div class="fb-wrap">{header_tag}{body_inner}</div>'


_BIO_SACRED = {
    "ganesh": "॥ श्री गणेशाय नमः ॥",
    "om": "ॐ श्री परमात्मने नमः",
    "bismillah": "﷽ Bismillah-ir-Rahman-ir-Rahim",
    "ikonkar": "ੴ ਸਤਿ ਨਾਮੁ ॥",
    "cross": "✝ With God’s Grace & Family Blessings",
    "neutral": "✦ FAMILY & MARRIAGE BIODATA ✦",
}

_BIO_CORNER_SVG = (
    '<svg class="bio-corner __POS__" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M4 4H46M4 4V46M4 4C18 4 22 18 14 26C9 31 4 26 4 20M12 12H32M12 12V32M22 4C22 14 14 22 4 22" '
    'stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
    '<circle cx="14" cy="14" r="2.6" fill="currentColor"/><circle cx="38" cy="10" r="1.8" fill="currentColor"/><circle cx="10" cy="38" r="1.8" fill="currentColor"/>'
    "</svg>"
)


def _bio_kv(pairs) -> str:
    parts = []
    for k, v in pairs:
        if str(v or "").strip():
            parts.append(f'<div class="b-kv"><span class="b-lbl">{_esc_html(k)}</span><span class="b-val">{_esc_html(v)}</span></div>')
    return "".join(parts)


def _safe_bio_photo(raw) -> str:
    s = str(raw or "").strip()
    if re.fullmatch(r"data:image/(?:jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}", s, re.I):
        return s
    return ""


_BIO_I18N = {
    "en": {
        "neutralSacred": "✦ FAMILY & MARRIAGE BIODATA ✦",
        "personal": "Personal Details", "career": "Education & Career", "family": "Family Background",
        "about": "About & Lifestyle", "expectations": "Partner Preference", "contact": "Contact & Residence",
        "fullName": "Full Name", "dobTime": "Date & Time", "dob": "Date of Birth", "birthTimePlace": "Birth Time & Place",
        "ageHeight": "Age / Height", "relCaste": "Religion / Caste", "gotraManglik": "Gotra / Manglik",
        "dietComp": "Complexion / Diet", "languages": "Languages",
        "degree": "Highest Degree", "college": "College / Institute", "role": "Profession / Role",
        "company": "Organization", "income": "Annual Income", "workCity": "Work Location",
        "father": "Father's Name", "mother": "Mother's Name", "siblings": "Siblings",
        "maternal": "Maternal (Nana/Mama)", "familyType": "Family Type / Values", "hometown": "Native / Hometown",
        "contactPerson": "Contact Person", "phone": "Mobile / WhatsApp", "email": "Email", "address": "Residence Address",
        "atWord": "at", "defaultName": "Candidate Name", "sideProfile": "Personal Profile", "sideContact": "Family Contact",
    },
    "hi": {
        "neutralSacred": "✦ पारिवारिक एवं विवाह परिचय पत्र ✦",
        "personal": "व्यक्तिगत विवरण", "career": "शिक्षा एवं करियर", "family": "पारिवारिक विवरण",
        "about": "परिचय एवं जीवनशैली", "expectations": "जीवनसाथी की अपेक्षाएँ", "contact": "संपर्क एवं निवास",
        "fullName": "पूरा नाम", "dobTime": "जन्म तिथि एवं समय", "dob": "जन्म तिथि", "birthTimePlace": "जन्म समय एवं स्थान",
        "ageHeight": "आयु / कद", "relCaste": "धर्म / जाति", "gotraManglik": "गोत्र / मांगलिक",
        "dietComp": "रंग / खान-पान", "languages": "भाषाएँ",
        "degree": "उच्चतम शिक्षा", "college": "कॉलेज / संस्थान", "role": "व्यवसाय / पद",
        "company": "संस्थान / कंपनी", "income": "वार्षिक आय", "workCity": "कार्यस्थल",
        "father": "पिता का नाम", "mother": "माता का नाम", "siblings": "भाई-बहन",
        "maternal": "ननिहाल पक्ष", "familyType": "पारिवारिक मूल्य", "hometown": "मूल निवास",
        "contactPerson": "संपर्क व्यक्ति", "phone": "मोबाइल / व्हाट्सएप", "email": "ईमेल", "address": "निवास पता",
        "atWord": "बजे", "defaultName": "प्रत्याशी का नाम", "sideProfile": "व्यक्तिगत परिचय", "sideContact": "पारिवारिक संपर्क",
    },
}


def build_pro_biodata_html(tpl_id: str, layout: str, raw_data: dict) -> str:
    d = raw_data if isinstance(raw_data, dict) else {}
    L = _BIO_I18N["hi" if d.get("lang") == "hi" else "en"]
    sacred_key = d.get("sacred") if d.get("sacred") in _BIO_SACRED else "ganesh"
    sacred_line = L["neutralSacred"] if sacred_key == "neutral" else _BIO_SACRED[sacred_key]
    shape = d.get("photoShape") if d.get("photoShape") in ("circle", "arch", "rounded") else "arch"
    initials = _initials(d.get("fullName") or "AS")
    safe_photo = _safe_bio_photo(d.get("photo", ""))
    portrait_html = (
        f'<img class="b-photo shape-{shape}" src="{safe_photo}" alt="{_esc_html(d.get("fullName"))}" />'
        if safe_photo
        else f'<div class="b-monogram shape-{shape}">{_esc_html(initials)}</div>'
    )

    dob_comb = " • ".join([x for x in [d.get("dob"), f'{L["atWord"]} {d.get("birthTime")}' if d.get("birthTime") else "", d.get("birthPlace")] if x])
    personal_html = _bio_kv(
        [
            (L["fullName"], d.get("fullName")),
            (L["dobTime"], dob_comb),
            (L["ageHeight"], " • ".join([x for x in [d.get("age"), d.get("height")] if x])),
            (L["relCaste"], " • ".join([x for x in [d.get("religion"), d.get("caste")] if x])),
            (L["gotraManglik"], " • ".join([x for x in [d.get("gotra"), d.get("manglik")] if x])),
            (L["dietComp"], " • ".join([x for x in [d.get("complexion"), d.get("diet")] if x])),
            (L["languages"], d.get("languages")),
        ]
    )
    career_html = _bio_kv(
        [
            (L["degree"], d.get("education")),
            (L["college"], d.get("college")),
            (L["role"], d.get("occupation")),
            (L["company"], d.get("company")),
            (L["income"], d.get("income")),
            (L["workCity"], d.get("workCity")),
        ]
    )
    f_str = " ".join([x for x in [d.get("fatherName"), f'({d.get("fatherOcc")})' if d.get("fatherOcc") else ""] if x])
    m_str = " ".join([x for x in [d.get("motherName"), f'({d.get("motherOcc")})' if d.get("motherOcc") else ""] if x])
    family_html = _bio_kv(
        [
            (L["father"], f_str),
            (L["mother"], m_str),
            (L["siblings"], d.get("siblings")),
            (L["maternal"], d.get("maternal")),
            (L["familyType"], d.get("familyType")),
            (L["hometown"], d.get("hometown")),
        ]
    )
    contact_html = _bio_kv(
        [
            (L["contactPerson"], d.get("contactPerson")),
            (L["phone"], d.get("phone")),
            (L["email"], d.get("email")),
            (L["address"], d.get("address")),
        ]
    )
    about_txt = str(d.get("about") or "").strip()
    partner_txt = str(d.get("expectations") or "").strip()
    sub_line = " • ".join([x for x in [d.get("occupation"), d.get("workCity") or d.get("hometown")] if x])

    if layout == "sidebar-royal":
        vitals_rows = "".join(
            f'<div class="bio-sb-row"><strong>{_esc_html(k)}</strong>{_esc_html(v)}</div>'
            for k, v in [
                (L["dob"], d.get("dob")),
                (L["birthTimePlace"], ", ".join([x for x in [d.get("birthTime"), d.get("birthPlace")] if x])),
                (L["ageHeight"], " • ".join([x for x in [d.get("age"), d.get("height")] if x])),
                (L["relCaste"], " • ".join([x for x in [d.get("religion"), d.get("caste")] if x])),
                (L["gotraManglik"], " • ".join([x for x in [d.get("gotra"), d.get("manglik")] if x])),
                (L["dietComp"], " • ".join([x for x in [d.get("diet"), d.get("complexion")] if x])),
                (L["languages"], d.get("languages")),
            ]
            if str(v or "").strip()
        )
        contact_rows = "".join(
            f'<div class="bio-sb-row"><strong>{_esc_html(k)}</strong>{_esc_html(v)}</div>'
            for k, v in [
                (L["contactPerson"], d.get("contactPerson")),
                (L["phone"], d.get("phone")),
                (L["email"], d.get("email")),
                (L["address"], d.get("address")),
            ]
            if str(v or "").strip()
        )
        sub_div = f'<div class="b-sub" style="text-align:center">{_esc_html(sub_line)}</div>' if sub_line else ""
        sb_v = f'<div><div class="bio-sb-h">{_esc_html(L["sideProfile"])}</div>{vitals_rows}</div>' if vitals_rows else ""
        sb_c = f'<div><div class="bio-sb-h">{_esc_html(L["sideContact"])}</div>{contact_rows}</div>' if contact_rows else ""
        sec_car = f'<section><h2 class="b-sec-h">{_esc_html(L["career"])}</h2>{career_html}</section>' if career_html else ""
        sec_fam = f'<section><h2 class="b-sec-h">{_esc_html(L["family"])}</h2>{family_html}</section>' if family_html else ""
        sec_abt = f'<section><h2 class="b-sec-h">{_esc_html(L["about"])}</h2><p class="b-about">{_esc_html(about_txt)}</p></section>' if about_txt else ""
        sec_prt = f'<section><h2 class="b-sec-h">{_esc_html(L["expectations"])}</h2><p class="b-about">{_esc_html(partner_txt)}</p></section>' if partner_txt else ""
        return (
            '<div class="bio-sb-grid"><aside class="bio-sb-aside">'
            '<div style="display:flex;flex-direction:column;align-items:center;text-align:center;gap:8px">'
            f'{portrait_html}<div class="b-sacred" style="text-align:center">{_esc_html(sacred_line)}</div>'
            f'<h1 class="b-name" style="text-align:center">{_esc_html(d.get("fullName") or L["defaultName"])}</h1>{sub_div}'
            f"</div>{sb_v}{sb_c}</aside>"
            f'<div class="bio-sb-main">{sec_car}{sec_fam}{sec_abt}{sec_prt}</div></div>'
        )

    sub_el = f'<div class="b-sub">{_esc_html(sub_line)}</div>' if sub_line else ""
    about_card = f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["about"])}</h2><p class="b-about">{_esc_html(about_txt)}</p></div>' if about_txt else ""
    partner_card = f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["expectations"])}</h2><p class="b-about">{_esc_html(partner_txt)}</p></div>' if partner_txt else ""
    extra_row = f'<div class="bio-2col">{about_card}{partner_card}</div>' if (about_txt or partner_txt) else ""
    contact_band = (
        f'<div class="bio-contact-band"><div style="width:100%"><h2 class="b-sec-h" style="margin-bottom:5px">{_esc_html(L["contact"])}</h2><div class="bio-2col">{contact_html}</div></div></div>'
        if contact_html
        else ""
    )

    if layout == "masthead-royal":
        return (
            '<div class="bio-mh-wrap"><header class="bio-mh-top"><div style="flex:1">'
            f'<div class="b-sacred">{_esc_html(sacred_line)}</div>'
            f'<h1 class="b-name">{_esc_html(d.get("fullName") or L["defaultName"])}</h1>{sub_el}'
            f"</div>{portrait_html}</header>"
            '<div class="bio-mh-body"><div class="bio-2col">'
            f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["personal"])}</h2>{personal_html}</div>'
            f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["career"])}</h2>{career_html}</div></div>'
            f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["family"])}</h2>{family_html}</div>'
            f"{extra_row}{contact_band}</div></div>"
        )

    if layout == "editorial-luxe":
        sub_ed = f'<div class="b-sub" style="color:#57534E;margin-top:4px">{_esc_html(sub_line)}</div>' if sub_line else ""
        return (
            '<div class="bio-ed-wrap"><header class="bio-ed-head"><div>'
            f'<div class="b-sacred" style="color:var(--r-accent)">{_esc_html(sacred_line)}</div>'
            f'<h1 class="b-name">{_esc_html(d.get("fullName") or L["defaultName"])}</h1>{sub_ed}'
            f"</div>{portrait_html}</header>"
            '<div class="bio-2col">'
            f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["personal"])}</h2>{personal_html}</div>'
            f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["career"])}</h2>{career_html}</div></div>'
            f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["family"])}</h2>{family_html}</div>'
            f"{extra_row}{contact_band}</div>"
        )

    corners = "".join(_BIO_CORNER_SVG.replace("__POS__", pos) for pos in ("tl", "tr", "bl", "br"))
    meta_bits = " • ".join([x for x in [d.get("dob"), d.get("age"), d.get("height")] if x])
    meta_div = f'<div style="font-size:11.2px;font-weight:600;color:#44403C;margin-top:6px">{_esc_html(meta_bits)}</div>' if meta_bits else ""
    sub_orn = f'<div class="b-sub" style="color:#57534E;margin-top:3px">{_esc_html(sub_line)}</div>' if sub_line else ""
    return (
        '<div class="bio-ornate-outer"><div class="bio-ornate-inner"><div class="bio-ornate-body">'
        f'{corners}<div class="b-sacred" style="text-align:center;color:var(--r-accent)">{_esc_html(sacred_line)}</div>'
        '<div class="bio-hero-row"><div style="flex:1">'
        f'<h1 class="b-name">{_esc_html(d.get("fullName") or L["defaultName"])}</h1>{sub_orn}{meta_div}'
        f"</div>{portrait_html}</div>"
        '<div class="bio-2col">'
        f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["personal"])}</h2>{personal_html}</div>'
        f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["career"])}</h2>{career_html}</div></div>'
        f'<div class="bio-sec-card"><h2 class="b-sec-h">{_esc_html(L["family"])}</h2>{family_html}</div>'
        f"{extra_row}{contact_band}</div></div></div>"
    )


def build_pro_invite_html(tpl_id: str, layout: str, raw_data: dict) -> str:
    d = raw_data if isinstance(raw_data, dict) else {}
    sacred_headers = {
        "ganesh": "॥ श्री गणेशाय नमः ॥",
        "om": "ॐ श्री परमात्मने नमः",
        "bismillah": "﷽ Bismillah-ir-Rahman-ir-Rahim",
        "ikonkar": "ੴ ਸਤਿ ਨਾਮੁ ॥",
        "cross": "✝ With God’s Grace & Family Blessings",
        "neutral": "✦ CORDIAL INVITATION ✦",
    }
    is_hi = d.get("lang") == "hi"
    sacred_key = d.get("sacred") if d.get("sacred") in sacred_headers else "ganesh"
    sacred_line = "✦ सादर निमंत्रण ✦" if (is_hi and sacred_key == "neutral") else sacred_headers[sacred_key]
    shape = d.get("photoShape") if d.get("photoShape") in ("circle", "arch", "rounded") else "arch"

    raw_names = str(d.get("names") or "Aarav & Ananya").strip()
    parts = [p for p in raw_names.replace("&", " ").split() if p]
    initials = (((parts[0][0] if parts else "A") + (parts[1][0] if len(parts) > 1 else (parts[0][1] if parts and len(parts[0]) > 1 else "A"))).upper())

    raw_photo = str(d.get("photo") or "").strip()
    if re.fullmatch(r"data:image/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}", raw_photo, re.I):
        portrait_html = f'<img class="inv-photo shape-{shape}" src="{raw_photo}" alt="{html.escape(raw_names, True)}" />'
    else:
        portrait_html = f'<div class="inv-monogram shape-{shape}">{html.escape(initials)}</div>'

    kicker = html.escape(str(d.get("eventType") or ("शुभ विवाह निमंत्रण" if is_hi else "Wedding Invitation")))
    host_line = html.escape(str(d.get("hostLine") or "Together with their families, joyfully invite you"))
    names = html.escape(raw_names or "Aarav & Ananya")
    sub_note = html.escape(str(d.get("subNote") or "Request the honour of your gracious presence & blessings"))
    date_text = html.escape(str(d.get("dateText") or "Sunday, 14th December 2026"))
    time_text = html.escape(str(d.get("timeText") or "7:00 PM Onwards"))
    venue_name = html.escape(str(d.get("venueName") or "The Grand Taj Courtyard"))
    venue_addr = html.escape(str(d.get("venueAddr") or "Civil Lines, Jaipur, Rajasthan"))
    rsvp_text = html.escape(str(d.get("rsvp") or ""))
    family_sign = html.escape(str(d.get("familySign") or ""))

    events = d.get("events") if isinstance(d.get("events"), list) else []
    itin_rows = []
    for ev in events[:3]:
        if isinstance(ev, dict) and (str(ev.get("name") or "").strip() or str(ev.get("when") or "").strip()):
            itin_rows.append(
                f'<div class="inv-itin-row"><strong>{html.escape(str(ev.get("name") or ""))}</strong>'
                f'<span>{html.escape(str(ev.get("when") or ""))}</span></div>'
            )
    itin_html = f'<div class="inv-itin-list">{"".join(itin_rows)}</div>' if itin_rows else ""

    show_qr = d.get("showQr") is not False
    raw_map_url = str(d.get("mapUrl") or "").strip()
    if re.match(r"^https?://", raw_map_url, re.I):
        map_url = raw_map_url[:320]
    else:
        q = ", ".join([x for x in (str(d.get("venueName") or "").strip(), str(d.get("venueAddr") or "").strip()) if x])
        map_url = f"https://maps.google.com/?q={urllib.parse.quote(q)}" if q else ""

    qr_cap_title = "📍 मैप के लिए स्कैन करें" if is_hi else "📍 SCAN FOR VENUE MAP"
    qr_cap_sub = "गूगल मैप्स लोकेशन" if is_hi else "Google Maps Directions"
    rsvp_lbl = "संपर्क:" if is_hi else "RSVP:"
    qr_block = (
        f'<div class="inv-qr-box"><div class="inv-qr-mount" data-qr-url="{html.escape(map_url, True)}"></div>'
        f'<div class="inv-qr-cap"><strong>{qr_cap_title}</strong><span>{qr_cap_sub}</span></div></div>'
        if (show_qr and map_url)
        else ""
    )

    body_block = f"""
      {portrait_html}
      <p class="inv-host inv-muted">{host_line}</p>
      <p class="inv-sub inv-muted">{sub_note}</p>
      <div class="inv-card-box">
        <div class="inv-date-line">{date_text} • {time_text}</div>
        <div class="inv-venue-name">{venue_name}</div>
        <div class="inv-venue-addr inv-muted">{venue_addr}</div>
      </div>
      {itin_html}
      <div class="inv-footer-row">
        <div class="inv-rsvp-col">
          {f'<div class="inv-rsvp">{rsvp_lbl} <strong>{rsvp_text}</strong></div>' if rsvp_text else ''}
          {f'<div class="inv-sign inv-muted">{family_sign}</div>' if family_sign else ''}
        </div>
        {qr_block}
      </div>
    """

    if layout in ("palace-frame", "festive-arch"):
        return f"""
          <div class="inv-palace-top">
            <div class="inv-sacred">{html.escape(sacred_line)}</div>
            <div class="inv-kicker">{kicker}</div>
            <h1 class="inv-names">{names}</h1>
          </div>
          <div class="inv-palace-body">{body_block}</div>
        """

    corner_svg = (
        '<svg class="inv-corner __POS__" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M4 4H46M4 4V46M4 4C18 4 22 18 14 26C9 31 4 26 4 20M12 12H32M12 12V32M22 4C22 14 14 22 4 22" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
        '<circle cx="14" cy="14" r="2.6" fill="currentColor"/><circle cx="38" cy="10" r="1.8" fill="currentColor"/><circle cx="10" cy="38" r="1.8" fill="currentColor"/>'
        '</svg>'
    )
    corners = "".join(corner_svg.replace("__POS__", pos) for pos in ("tl", "tr", "bl", "br"))
    return f"""
      <div class="inv-outer">
        <div class="inv-inner">
          {corners}
          <div class="inv-head-stack">
            <div class="inv-sacred">{html.escape(sacred_line)}</div>
            <div class="inv-kicker">{kicker}</div>
            <h1 class="inv-names">{names}</h1>
          </div>
          {body_block}
        </div>
      </div>
    """


def _redeem_pro_unified(code: str, device_id: str, rpc_name: str, codes_table: str, tpl_table: str, has_theme: bool = False) -> dict:
    v_code = str(code or "").strip().upper()
    v_dev = str(device_id or "").strip()[:80]
    if len(v_code) < 6 or len(v_dev) < 6:
        return {"ok": False, "error": "Enter a valid Unlock Code"}

    conn = get_conn()
    cur = conn.cursor()
    rec = cur.execute(f"SELECT * FROM {codes_table} WHERE code = ?", (v_code,)).fetchone()
    if not rec:
        conn.close()
        return {"ok": False, "error": "Invalid Unlock Code. Check your WhatsApp reply from 7417174025."}
    if not rec["is_active"]:
        conn.close()
        return {"ok": False, "error": "This Unlock Code has been revoked."}

    fps = json.loads(rec["device_fingerprints"] or "[]")
    if v_dev in fps:
        new_used = int(rec["used_count"])
        cur.execute(f"UPDATE {codes_table} SET last_used_at = CURRENT_TIMESTAMP WHERE code = ?", (v_code,))
    else:
        if int(rec["used_count"]) >= int(rec["max_uses"]):
            conn.close()
            return {"ok": False, "error": "Device limit reached for this code. WhatsApp 7417174025 for help."}
        new_used = int(rec["used_count"]) + 1
        fps.append(v_dev)
        cur.execute(
            f"UPDATE {codes_table} SET used_count = ?, device_fingerprints = ?, last_used_at = CURRENT_TIMESTAMP WHERE code = ?",
            (new_used, json.dumps(fps), v_code),
        )
    conn.commit()

    cols = "id, name, short_name, layout, accent, role_hint, css" + (", theme_json" if has_theme else "")
    rows = cur.execute(
        f"SELECT {cols} FROM {tpl_table} WHERE is_active = 1 ORDER BY sort_order"
    ).fetchall()
    conn.close()

    tpls = []
    for r in rows:
        item = {"id": r["id"], "name": r["name"], "short": r["short_name"], "layout": r["layout"], "accent": r["accent"], "role": r["role_hint"], "css": r["css"]}
        if has_theme:
            item["theme"] = json.loads(r["theme_json"] or "{}")
        tpls.append(item)
    return {"ok": True, "uses_left": max(0, int(rec["max_uses"]) - new_used), "max_uses": int(rec["max_uses"]), "templates": tpls}


def redeem_resume_pro(code: str, device_id: str) -> dict:
    return _redeem_pro_unified(code, device_id, "redeem_resume_pro_code", "resume_pro_codes", "resume_pro_templates")


def redeem_biodata_pro(code: str, device_id: str) -> dict:
    return _redeem_pro_unified(code, device_id, "redeem_biodata_pro_code", "biodata_pro_codes", "biodata_pro_templates")


def _fmt_inr(n: float) -> str:
    val = round(float(n or 0), 2)
    whole, dec = f"{val:.2f}".split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        whole = ",".join(reversed(groups)) + "," + last3
    return f"₹{whole}.{dec}"


def _num_to_indian_words(amount: float) -> str:
    num = int(round(max(0.0, float(amount or 0))))
    if num == 0:
        return "Rupees Zero Only"
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    def two(n: int) -> str:
        if n == 0:
            return ""
        if n < 20:
            return ones[n]
        return tens[n // 10] + (f" {ones[n % 10]}" if n % 10 else "")
    def three(n: int) -> str:
        if n == 0:
            return ""
        h, rem = n // 100, n % 100
        return ((ones[h] + " Hundred" + (" " if rem else "")) if h else "") + two(rem)
    crore = num // 10000000
    lakh = (num % 10000000) // 100000
    thousand = (num % 100000) // 1000
    rest = num % 1000
    parts = []
    if crore:
        parts.append(three(crore) + " Crore")
    if lakh:
        parts.append(two(lakh) + " Lakh")
    if thousand:
        parts.append(two(thousand) + " Thousand")
    if rest:
        parts.append(three(rest))
    return "Rupees " + " ".join(parts) + " Only"


def build_pro_invoice_html(tpl_id: str, layout: str, raw_data: dict) -> str:
    d = raw_data if isinstance(raw_data, dict) else {}
    doc_type = html.escape(str(d.get("docType") or "INVOICE"))
    inv_num = html.escape(str(d.get("invNum") or "INV-2026-042"))
    inv_date = html.escape(str(d.get("invDate") or "09 Dec 2026"))
    due_date = html.escape(str(d.get("dueDate") or "Upon Receipt"))
    biz_name = html.escape(str(d.get("bizName") or "Your Business Studio"))
    biz_gstin = html.escape(str(d.get("bizGstin") or ""))
    biz_addr = html.escape(str(d.get("bizAddr") or ""))
    biz_phone = html.escape(str(d.get("bizPhone") or ""))
    upi_id = str(d.get("upiId") or "").strip()
    bank_details = html.escape(str(d.get("bankDetails") or ""))
    client_name = html.escape(str(d.get("clientName") or "Client Name"))
    client_gstin = html.escape(str(d.get("clientGstin") or ""))
    client_addr = html.escape(str(d.get("clientAddr") or ""))
    notes = html.escape(str(d.get("notes") or "Thank you for your business!"))
    stamp_text = html.escape(str(d.get("stampText") or "VERIFIED\nAUTHORIZED"))

    def safe_img(raw: str) -> str:
        s = str(raw or "").strip()
        return s if re.fullmatch(r"data:image/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]{1,280000}", s, re.I) else ""

    logo_src = safe_img(d.get("logo") or "")
    sig_src = safe_img(d.get("signature") or "")
    custom_qr_src = safe_img(d.get("customQr") or "")

    raw_items = d.get("items") if isinstance(d.get("items"), list) else []
    subtotal = 0.0
    rows_html = []
    for it in raw_items[:8]:
        if isinstance(it, dict) and str(it.get("desc") or "").strip():
            qty = max(0.0, float(it.get("qty") or 0))
            rate = max(0.0, float(it.get("rate") or 0))
            amt = qty * rate
            subtotal += amt
            q_disp = str(int(qty)) if qty == int(qty) else f"{qty:g}"
            rows_html.append(
                f'<tr><td><strong>{html.escape(str(it.get("desc")))}</strong></td>'
                f'<td class="num">{html.escape(str(it.get("hsn") or "—"))}</td>'
                f'<td class="num">{q_disp}</td>'
                f'<td class="num">{_fmt_inr(rate)}</td>'
                f'<td class="num"><strong>{_fmt_inr(amt)}</strong></td></tr>'
            )

    disc_val = max(0.0, float(d.get("discountVal") or 0))
    disc_amt = (subtotal * min(100.0, disc_val) / 100.0) if d.get("discountType") == "pct" else min(subtotal, disc_val)
    taxable = max(0.0, subtotal - disc_amt)

    tm = str(d.get("taxMode") or "0").lower()
    tax_map = {"cgst_5": ("cgst", 5), "cgst_12": ("cgst", 12), "cgst_18": ("cgst", 18), "18": ("cgst", 18), "cgst_28": ("cgst", 28), "igst_5": ("igst", 5), "igst_12": ("igst", 12), "igst_18": ("igst", 18), "igst18": ("igst", 18), "igst_28": ("igst", 28)}
    tax_type, tax_rate = tax_map.get(tm, ("none", 0))
    tax_amt = taxable * (tax_rate / 100.0)
    grand_total = taxable + tax_amt
    words = _num_to_indian_words(grand_total)

    qr_mode = d.get("qrMode") if d.get("qrMode") in ("auto", "upload", "none") else "auto"
    qr_block = ""
    if qr_mode == "upload" and custom_qr_src:
        qr_block = (
            f'<div class="inv-upi-box"><div class="inv-qr-frame"><img src="{custom_qr_src}" alt="Merchant QR" /></div>'
            f'<div class="inv-upi-copy"><h4>⚡ Scan &amp; Pay {_fmt_inr(grand_total)}</h4>'
            '<p>Scan Merchant QR via GPay, PhonePe, Paytm or BHIM.</p>'
            f'{f"<span class=\"inv-upi-pill\">{html.escape(upi_id)}</span>" if upi_id else ""}</div></div>'
        )
    elif qr_mode == "auto" and upi_id:
        upi_uri = (
            f"upi://pay?pa={urllib.parse.quote(upi_id)}"
            f"&pn={urllib.parse.quote(str(d.get('bizName') or 'Business'))}"
            f"&am={grand_total:.2f}&cu=INR"
            f"&tn={urllib.parse.quote(str(d.get('invNum') or 'Invoice'))}"
        )
        qr_block = (
            f'<div class="inv-upi-box"><div class="inv-qr-mount" data-qr-url="{html.escape(upi_uri, True)}"></div>'
            f'<div class="inv-upi-copy"><h4>⚡ Scan &amp; Pay Exact {_fmt_inr(grand_total)}</h4>'
            '<p>Pre-fills exact rupee amount cleanly via GPay, PhonePe, Paytm or BHIM.</p>'
            f'<span class="inv-upi-pill">{html.escape(upi_id)}</span></div></div>'
        )

    tax_rows = ""
    if tax_type == "cgst":
        half = tax_rate / 2
        h_lbl = int(half) if half == int(half) else half
        tax_rows = (
            f'<div class="inv-sum-line"><span>CGST ({h_lbl}%)</span><span>{_fmt_inr(tax_amt/2)}</span></div>'
            f'<div class="inv-sum-line"><span>SGST ({h_lbl}%)</span><span>{_fmt_inr(tax_amt/2)}</span></div>'
        )
    elif tax_type == "igst":
        tax_rows = f'<div class="inv-sum-line"><span>IGST ({tax_rate}%)</span><span>{_fmt_inr(tax_amt)}</span></div>'

    disc_line = f'<div class="inv-sum-line"><span>Discount</span><span>− {_fmt_inr(disc_amt)}</span></div>' if disc_amt > 0 else ""
    summary_html = (
        f'<div class="inv-sum-box"><div class="inv-sum-line"><span>Subtotal</span><span>{_fmt_inr(subtotal)}</span></div>'
        f'{disc_line}{tax_rows}'
        f'<div class="inv-grand-row"><span>Total Due</span><span>{_fmt_inr(grand_total)}</span></div>'
        f'<div class="inv-words">{html.escape(words)}</div></div>'
    )

    logo_html = f'<img class="inv-logo" src="{logo_src}" alt="{biz_name}" />' if logo_src else ""
    sig_img_html = f'<img class="inv-sig-img" src="{sig_src}" alt="Signature" />' if sig_src else ""
    stamp_html = f'<div class="inv-stamp">{stamp_text.replace(chr(10), "<br/>")}</div>' if stamp_text else ""

    core_body = f"""
      <div class="inv-parties">
        <div>
          <div class="inv-p-lbl">Billed To</div>
          <div class="inv-p-title">{client_name}</div>
          {f'<div class="inv-p-sub">GSTIN: <strong>{client_gstin}</strong></div>' if client_gstin else ''}
          {f'<div class="inv-p-sub">{client_addr}</div>' if client_addr else ''}
        </div>
        <div>
          <div class="inv-p-lbl">Invoice Summary</div>
          <div class="inv-p-sub"><strong>No:</strong> {inv_num}</div>
          <div class="inv-p-sub"><strong>Issued:</strong> {inv_date}</div>
          <div class="inv-p-sub"><strong>Due:</strong> {due_date}</div>
        </div>
      </div>
      <table class="inv-table">
        <thead><tr><th>Description</th><th class="num">HSN/SAC</th><th class="num">Qty</th><th class="num">Rate (₹)</th><th class="num">Amount (₹)</th></tr></thead>
        <tbody>{''.join(rows_html) if rows_html else '<tr><td colspan="5">Add line items to populate invoice</td></tr>'}</tbody>
      </table>
      <div class="inv-totals-grid">
        <div style="display:flex;flex-direction:column;gap:10px">
          {qr_block}
          {f'<div class="inv-bank-note"><strong>Bank / Settlement:</strong> {bank_details}</div>' if bank_details else ''}
        </div>
        {summary_html}
      </div>
      <div class="inv-foot">
        <div class="inv-notes"><strong>Notes &amp; Terms:</strong><br/>{notes}</div>
        <div class="inv-sign-wrap">{stamp_html}<div class="inv-sig-box">{sig_img_html}<div class="inv-sig-line">Authorized Signatory</div></div></div>
      </div>
    """

    meta_line = " • ".join([x for x in (f"GSTIN: {biz_gstin}" if biz_gstin else "", biz_phone, biz_addr) if x])

    if layout == "sidebar-pro":
        return f"""
          <div class="inv-sb-shell">
            <aside class="inv-sb-aside">
              <div>{logo_html}<div class="inv-sb-kicker">{doc_type}</div><h1 class="inv-biz-name">{biz_name}</h1></div>
              <div class="inv-sb-meta">
                {f'<div><strong>GSTIN</strong><span>{biz_gstin}</span></div>' if biz_gstin else ''}
                {f'<div><strong>Phone</strong><span>{biz_phone}</span></div>' if biz_phone else ''}
                {f'<div><strong>Address</strong><span>{biz_addr}</span></div>' if biz_addr else ''}
                {f'<div><strong>UPI ID</strong><span>{html.escape(upi_id)}</span></div>' if upi_id else ''}
              </div>
              <div class="inv-sb-total-card"><span>AMOUNT DUE</span><strong>{_fmt_inr(grand_total)}</strong></div>
            </aside>
            <div class="inv-sb-main">
              <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1.5px solid #E2E8F0;padding-bottom:10px">
                <div class="inv-doc-type">{doc_type}</div>
                <div class="inv-doc-num">#{inv_num} • {inv_date}</div>
              </div>
              {core_body}
            </div>
          </div>"""

    if layout == "editorial-pro":
        return f"""
          <div class="inv-ed-shell">
            <header class="inv-ed-head">
              <div style="display:flex;align-items:center;gap:14px">{logo_html}<div><h1 class="inv-biz-name">{biz_name}</h1><div class="inv-biz-meta">{meta_line}</div></div></div>
              <div style="text-align:right"><div class="inv-doc-type">{doc_type}</div><div class="inv-doc-num">#{inv_num} • {inv_date}</div></div>
            </header>
            {core_body}
          </div>"""

    return f"""
      <div class="inv-ban-shell">
        <header class="inv-ban-head">
          <div style="display:flex;align-items:center;gap:14px">{logo_html}<div><h1 class="inv-biz-name">{biz_name}</h1><div class="inv-biz-meta">{meta_line}</div></div></div>
          <div style="text-align:right"><div class="inv-doc-type">{doc_type}</div><div class="inv-doc-num">#{inv_num} • {inv_date}</div></div>
        </header>
        <div class="inv-ban-body">{core_body}</div>
      </div>"""


def redeem_invite_pro(code: str, device_id: str) -> dict:
    return _redeem_pro_unified(code, device_id, "redeem_invite_pro_code", "invite_pro_codes", "invite_pro_templates", has_theme=True)


def redeem_invoice_pro(code: str, device_id: str) -> dict:
    return _redeem_pro_unified(code, device_id, "redeem_invoice_pro_code", "invoice_pro_codes", "invoice_pro_templates")


RESERVED_SITE_SLUGS = {
    "www", "api", "app", "admin", "mail", "blog", "shop", "sites", "card",
    "biodata", "invite", "invoice", "resume", "passport", "pdf", "carousel",
    "software", "letter", "ask", "cosmos", "auragravity", "s", "a", "l",
    "cdn", "assets", "static", "support", "help", "status", "billing",
}

SITE_FREE_THEMES = {
    "ivory": {
        "bg": "#FAF8F4", "surface": "#FFFFFF", "surface2": "#F4F0E8", "fg": "#1C1917", "muted": "#57534E",
        "accent": "#B45309", "soft": "#FEF3C7", "border": "#E7DEC8", "navBg": "rgba(255, 253, 248, 0.94)",
        "heroBg": "linear-gradient(135deg, #1C1917 0%, #3E2C22 100%)", "heroFg": "#FFFFFF",
        "font": "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", "isDark": False,
    },
    "slate": {
        "bg": "#F4F8FF", "surface": "#FFFFFF", "surface2": "#EFF6FF", "fg": "#0F172A", "muted": "#475569",
        "accent": "#2563EB", "soft": "#DBEAFE", "border": "#DCE7FA", "navBg": "rgba(255, 255, 255, 0.94)",
        "heroBg": "linear-gradient(135deg, #1D4ED8 0%, #2563EB 52%, #0EA5E9 100%)", "heroFg": "#FFFFFF",
        "font": "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", "isDark": False,
    },
    "emerald": {
        "bg": "#F3FAF7", "surface": "#FFFFFF", "surface2": "#ECFDF5", "fg": "#064E3B", "muted": "#374151",
        "accent": "#059669", "soft": "#D1FAE5", "border": "#A7F3D0", "navBg": "rgba(255, 255, 255, 0.94)",
        "heroBg": "linear-gradient(135deg, #022C22 0%, #065F46 100%)", "heroFg": "#FFFFFF",
        "font": "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", "isDark": False,
    },
    "sunset": {
        "bg": "#FFF9F5", "surface": "#FFFFFF", "surface2": "#FFF1E8", "fg": "#291507", "muted": "#6D4C3D",
        "accent": "#EA580C", "soft": "#FFEDD5", "border": "#FED7AA", "navBg": "rgba(255, 250, 245, 0.94)",
        "heroBg": "linear-gradient(135deg, #431407 0%, #9A3412 100%)", "heroFg": "#FFFBEB",
        "font": "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", "isDark": False,
    },
    "minimal": {
        "bg": "#F5F5F7", "surface": "#FFFFFF", "surface2": "#F5F5F7", "fg": "#111113", "muted": "#6E6E73",
        "accent": "#111113", "soft": "#ECECEE", "border": "rgba(17, 17, 19, 0.09)", "navBg": "rgba(255, 255, 255, 0.92)",
        "heroBg": "linear-gradient(135deg, #09090B 0%, #1F1F23 100%)", "heroFg": "#FFFFFF",
        "font": "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", "isDark": False,
    },
}

SITE_PRO_THEMES = {
    "obsidian": {
        "bg": "#09090B", "surface": "#141418", "surface2": "#1C1C22", "fg": "#FAFAFA", "muted": "#A1A1AA",
        "accent": "#F59E0B", "soft": "rgba(245, 158, 11, 0.16)", "border": "#27272A", "navBg": "rgba(9, 9, 11, 0.92)",
        "heroBg": "linear-gradient(135deg, #09090B 0%, #231C12 58%, #32240E 100%)", "heroFg": "#FFFFFF",
        "font": "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", "isDark": True,
    },
    "marble": {
        "bg": "#FAF6F7", "surface": "#FFFFFF", "surface2": "#FFF1F2", "fg": "#271219", "muted": "#6B4F57",
        "accent": "#9F1239", "soft": "#FFE4E6", "border": "#F3D4DA", "navBg": "rgba(255, 250, 251, 0.94)",
        "heroBg": "linear-gradient(135deg, #4C0519 0%, #881337 100%)", "heroFg": "#FFF1F2",
        "font": "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", "isDark": False,
    },
    "sapphire": {
        "bg": "#0B1120", "surface": "#111C33", "surface2": "#172542", "fg": "#F8FAFC", "muted": "#94A3B8",
        "accent": "#38BDF8", "soft": "rgba(56, 189, 248, 0.16)", "border": "#1E293B", "navBg": "rgba(11, 17, 32, 0.92)",
        "heroBg": "linear-gradient(135deg, #090D16 0%, #172554 100%)", "heroFg": "#FFFFFF",
        "font": "'Plus Jakarta Sans', 'Noto Sans Devanagari', sans-serif", "isDark": True,
    },
    "saffron": {
        "bg": "#FFFBF2", "surface": "#FFFFFF", "surface2": "#FFF7ED", "fg": "#291507", "muted": "#6D4C3D",
        "accent": "#C2410C", "soft": "#FFEDD5", "border": "#FED7AA", "navBg": "rgba(255, 251, 242, 0.94)",
        "heroBg": "linear-gradient(135deg, #7C2D12 0%, #C2410C 100%)", "heroFg": "#FFFBEB",
        "font": "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", "isDark": False,
    },
    "rose": {
        "bg": "#FFF5F7", "surface": "#FFFFFF", "surface2": "#FCE7F3", "fg": "#3B0726", "muted": "#7A3E5D",
        "accent": "#DB2777", "soft": "#FBCFE8", "border": "#FBCFE8", "navBg": "rgba(255, 245, 247, 0.94)",
        "heroBg": "linear-gradient(135deg, #500724 0%, #9D174D 100%)", "heroFg": "#FFF1F2",
        "font": "'Playfair Display', 'Noto Sans Devanagari', Georgia, serif", "isDark": False,
    },
}


def _sanitize_site_slug(raw: str) -> str:
    s = re.sub(r"[^a-z0-9-]", "", str(raw or "").strip().lower()).strip("-")
    return s[:32]


def _site_pin_hash(slug: str, pin: str) -> str:
    return hashlib.sha256(f"{slug}:{str(pin or '').strip()}".encode("utf-8")).hexdigest()


def _sanitize_site_img(raw: str, max_len: int = 280000) -> str:
    s = str(raw or "").strip()
    if len(s) <= max_len and re.match(r"^data:image/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]+$", s, re.I):
        return s
    return ""


def _sanitize_site_payload(raw: dict) -> dict:
    p = raw if isinstance(raw, dict) else {}
    valid_themes = set(SITE_FREE_THEMES) | set(SITE_PRO_THEMES)
    theme = str(p.get("theme") or "ivory").strip().lower()
    if theme not in valid_themes:
        theme = "ivory"
    lang = "hi" if p.get("lang") == "hi" else "en"
    raw_svcs = p.get("services") if isinstance(p.get("services"), list) else []
    services = []
    for s in raw_svcs[:8]:
        if not isinstance(s, dict):
            continue
        title = str(s.get("title") or "").strip()[:90]
        if not title:
            continue
        services.append({
            "title": title,
            "price": str(s.get("price") or "").strip()[:32],
            "photo": _sanitize_site_img(s.get("photo") or "", 120000),
        })
    return {
        "lang": lang,
        "theme": theme,
        "biz": str(p.get("biz") or "").strip()[:90],
        "name": str(p.get("name") or "").strip()[:70],
        "role": str(p.get("role") or "").strip()[:90],
        "city": str(p.get("city") or "").strip()[:80],
        "tag": str(p.get("tag") or "").strip()[:160],
        "about": str(p.get("about") or "").strip()[:420],
        "phone": str(p.get("phone") or "").strip()[:24],
        "wa": str(p.get("wa") or "").strip()[:24],
        "email": str(p.get("email") or "").strip()[:90],
        "hours": str(p.get("hours") or "").strip()[:60],
        "upi": str(p.get("upi") or "").strip()[:70],
        "insta": str(p.get("insta") or "").strip()[:60],
        "mapUrl": str(p.get("mapUrl") or "").strip()[:300],
        "photoData": _sanitize_site_img(p.get("photoData") or "", 280000),
        "bannerData": _sanitize_site_img(p.get("bannerData") or "", 360000),
        "selectedFeatures": [
            str(f) for f in (p.get("selectedFeatures") if isinstance(p.get("selectedFeatures"), list) else [])
            if str(f) in {"upi_qr", "catalog", "lead_form", "pro_brand"}
        ],
        "services": services,
        "reviews": [
            {
                "name": str(r.get("name") or "").strip()[:60],
                "role": str(r.get("role") or "").strip()[:70],
                "rating": max(1, min(5, int(r.get("rating") or 5))),
                "text": str(r.get("text") or "").strip()[:240],
            }
            for r in (p.get("reviews") if isinstance(p.get("reviews"), list) else [])[:6]
            if isinstance(r, dict) and str(r.get("name") or "").strip() and str(r.get("text") or "").strip()
        ],
    }


def _iso_days_left(expires_iso: str) -> tuple[bool, int]:
    try:
        dt = datetime.fromisoformat(str(expires_iso).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        diff = (dt - now).total_seconds()
        return (diff <= 0, max(0, math.ceil(diff / 86400.0)))
    except Exception:
        return (False, 7)


def site_check_slug(slug: str) -> dict:
    s = _sanitize_site_slug(slug)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,31}", s):
        return {"ok": True, "available": False, "reserved": False, "reason": "Use 3–32 lowercase letters, numbers, or hyphens."}
    if s in RESERVED_SITE_SLUGS:
        return {"ok": True, "available": False, "reserved": True, "reason": "This link name is reserved by AuraGravity."}
    conn = get_conn()
    row = conn.execute("SELECT 1 FROM user_sites WHERE slug = ?", (s,)).fetchone()
    conn.close()
    if row:
        return {"ok": True, "available": False, "reserved": False, "reason": "Already claimed — enter Owner PIN to edit."}
    return {"ok": True, "available": True, "reserved": False, "reason": "Available!"}


def site_publish_or_update(slug: str, pin: str, owner_phone: str, payload: dict, monthly_price: int) -> dict:
    s = _sanitize_site_slug(slug)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,31}", s) or s in RESERVED_SITE_SLUGS:
        return {"ok": False, "error": "Invalid or reserved website link name."}
    pin_clean = str(pin or "").strip()
    if len(pin_clean) < 4 or len(pin_clean) > 16:
        return {"ok": False, "error": "Choose an Owner PIN (4 to 16 characters) so only you can edit."}
    ph = _site_pin_hash(s, pin_clean)
    clean_payload = _sanitize_site_payload(payload)
    price = max(99, min(int(monthly_price or 99), 9999))
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    exp_iso = (now + timedelta(days=7)).isoformat()

    conn = get_conn()
    row = conn.execute("SELECT * FROM user_sites WHERE slug = ?", (s,)).fetchone()
    if not row:
        conn.execute(
            """
            INSERT INTO user_sites (
                slug, pin_hash, owner_phone, payload_json, plan_status, active_features_json,
                monthly_price, trial_ends_at, expires_at, view_count, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'trial', '[]', ?, ?, ?, 0, ?, ?)
            """,
            (s, ph, str(owner_phone or "")[:24], json.dumps(clean_payload), price, exp_iso, exp_iso, now_iso, now_iso),
        )
        conn.commit()
        conn.close()
        return {
            "ok": True, "created": True, "slug": s, "plan_status": "trial",
            "active_features": [], "expires_at": exp_iso, "days_left": 7,
        }

    if row["pin_hash"] != ph:
        conn.close()
        return {"ok": False, "error": "Link already owned — incorrect Owner PIN."}

    new_phone = str(owner_phone or "").strip()[:24] or row["owner_phone"]
    conn.execute(
        "UPDATE user_sites SET owner_phone = ?, payload_json = ?, monthly_price = ?, updated_at = ? WHERE slug = ?",
        (new_phone, json.dumps(clean_payload), price, now_iso, s),
    )
    conn.commit()
    active_feats = json.loads(row["active_features_json"] or "[]")
    exp_cur = row["expires_at"]
    plan_st = row["plan_status"]
    conn.close()
    _, days_left = _iso_days_left(exp_cur)
    return {
        "ok": True, "created": False, "slug": s, "plan_status": plan_st,
        "active_features": active_feats, "expires_at": exp_cur, "days_left": days_left,
    }


def site_get_public(slug: str) -> dict:
    s = _sanitize_site_slug(slug)
    if not s:
        return {"ok": True, "found": False, "slug": s}
    conn = get_conn()
    row = conn.execute("SELECT * FROM user_sites WHERE slug = ?", (s,)).fetchone()
    if not row:
        conn.close()
        return {"ok": True, "found": False, "slug": s}
    new_views = int(row["view_count"] or 0) + 1
    conn.execute("UPDATE user_sites SET view_count = ? WHERE slug = ?", (new_views, s))
    conn.commit()
    payload = json.loads(row["payload_json"] or "{}")
    feats = json.loads(row["active_features_json"] or "[]")
    exp = row["expires_at"]
    plan_st = row["plan_status"]
    conn.close()
    expired, days_left = _iso_days_left(exp)
    if plan_st == "paused":
        expired = True
    return {
        "ok": True, "found": True, "slug": s, "payload": payload,
        "plan_status": plan_st, "active_features": feats,
        "expires_at": exp, "is_expired": expired, "days_left": days_left,
        "view_count": new_views,
    }


def site_get_owner(slug: str, pin: str) -> dict:
    s = _sanitize_site_slug(slug)
    ph = _site_pin_hash(s, pin)
    conn = get_conn()
    row = conn.execute("SELECT * FROM user_sites WHERE slug = ?", (s,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "Website link not found."}
    if row["pin_hash"] != ph:
        conn.close()
        return {"ok": False, "error": "Incorrect Owner PIN."}
    leads_rows = conn.execute(
        "SELECT id, visitor_name, visitor_phone, message, created_at FROM site_leads WHERE site_slug = ? ORDER BY id DESC LIMIT 50",
        (s,),
    ).fetchall()
    conn.close()
    exp = row["expires_at"]
    expired, days_left = _iso_days_left(exp)
    if row["plan_status"] == "paused":
        expired = True
    return {
        "ok": True,
        "slug": s,
        "owner_phone": row["owner_phone"] or "",
        "payload": json.loads(row["payload_json"] or "{}"),
        "plan_status": row["plan_status"],
        "active_features": json.loads(row["active_features_json"] or "[]"),
        "monthly_price": int(row["monthly_price"] or 99),
        "expires_at": exp,
        "is_expired": expired,
        "days_left": days_left,
        "view_count": int(row["view_count"] or 0),
        "leads": [dict(r) for r in leads_rows],
    }


def site_submit_lead(slug: str, name: str, phone: str, message: str) -> dict:
    s = _sanitize_site_slug(slug)
    v_name = str(name or "").strip()[:100]
    v_phone = str(phone or "").strip()[:32]
    v_msg = str(message or "").strip()[:500]
    if len(v_name) < 2 or len(v_phone) < 6:
        return {"ok": False, "error": "Enter your name and phone number."}
    conn = get_conn()
    row = conn.execute("SELECT plan_status, active_features_json, expires_at FROM user_sites WHERE slug = ?", (s,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "Website not found."}
    expired, _ = _iso_days_left(row["expires_at"])
    if expired or row["plan_status"] == "paused":
        conn.close()
        return {"ok": False, "error": "Website subscription is currently paused."}
    feats = set(json.loads(row["active_features_json"] or "[]"))
    if "lead_form" not in feats and row["plan_status"] != "trial":
        conn.close()
        return {"ok": False, "error": "Lead Form add-on is not enabled for this website."}
    conn.execute(
        "INSERT INTO site_leads (site_slug, visitor_name, visitor_phone, message) VALUES (?, ?, ?, ?)",
        (s, v_name, v_phone, v_msg),
    )
    conn.commit()
    conn.close()
    return {"ok": True}


def site_redeem_code(slug: str, pin: str, code: str) -> dict:
    s = _sanitize_site_slug(slug)
    c = str(code or "").strip().upper()
    ph = _site_pin_hash(s, pin)
    conn = get_conn()
    site_row = conn.execute("SELECT * FROM user_sites WHERE slug = ?", (s,)).fetchone()
    if not site_row:
        conn.close()
        return {"ok": False, "error": "Publish your website first before activating a plan."}
    if site_row["pin_hash"] != ph:
        conn.close()
        return {"ok": False, "error": "Incorrect Owner PIN."}
    plan_row = conn.execute("SELECT * FROM site_plan_codes WHERE code = ?", (c,)).fetchone()
    if not plan_row:
        conn.close()
        return {"ok": False, "error": "Invalid Plan Activation Code."}
    if int(plan_row["used_count"] or 0) >= int(plan_row["max_uses"] or 1):
        conn.close()
        return {"ok": False, "error": "This activation code has already been used."}
    if plan_row["target_slug"] and _sanitize_site_slug(plan_row["target_slug"]) != s:
        conn.close()
        return {"ok": False, "error": "This code is issued for a different website link."}

    cur_feats = json.loads(site_row["active_features_json"] or "[]")
    new_feats = json.loads(plan_row["features_json"] or "[]")
    merged = list(dict.fromkeys([f for f in (cur_feats + new_feats) if f]))

    now = datetime.now(timezone.utc)
    try:
        cur_exp = datetime.fromisoformat(str(site_row["expires_at"]).replace("Z", "+00:00"))
        if cur_exp.tzinfo is None:
            cur_exp = cur_exp.replace(tzinfo=timezone.utc)
    except Exception:
        cur_exp = now
    base_dt = cur_exp if cur_exp > now else now
    dur_days = max(1, int(plan_row["duration_days"] or 30))
    next_exp_iso = (base_dt + timedelta(days=dur_days)).isoformat()

    conn.execute(
        "UPDATE user_sites SET plan_status = 'active', active_features_json = ?, expires_at = ?, updated_at = ? WHERE slug = ?",
        (json.dumps(merged), next_exp_iso, now.isoformat(), s),
    )
    conn.execute(
        "UPDATE site_plan_codes SET used_count = used_count + 1, redeemed_slug = ?, redeemed_at = ? WHERE code = ?",
        (s, now.isoformat(), c),
    )
    conn.commit()
    conn.close()
    _, days_left = _iso_days_left(next_exp_iso)
    return {
        "ok": True, "slug": s, "plan_status": "active",
        "active_features": merged, "expires_at": next_exp_iso, "days_left": days_left,
    }


def build_site_status_html(title: str, eyebrow: str, heading: str, desc: str, cta_text: str, cta_href: str, sec_text: str = "", sec_href: str = "") -> str:
    sec_html = f'<a class="sub" href="{html.escape(sec_href, quote=True)}">{html.escape(sec_text)}</a>' if sec_text else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{html.escape(title)}</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;700;800&family=Playfair+Display:wght@700;800&display=swap" rel="stylesheet" />
<style>*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:20px;background:#F6F4EF;color:#171717;font-family:'Plus Jakarta Sans',system-ui,sans-serif}}.box{{max-width:480px;width:100%;background:#fff;border:1px solid #E5DFD3;border-radius:24px;padding:30px 24px;text-align:center;box-shadow:0 24px 60px rgba(17,24,39,0.08)}}.pill{{display:inline-block;padding:5px 12px;border-radius:999px;background:#FFEDD5;color:#9A3412;border:1px solid #FDBA74;font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase}}h1{{font-family:'Playfair Display',Georgia,serif;font-size:28px;margin:14px 0 10px;line-height:1.18}}p{{color:#57534E;font-size:14.5px;line-height:1.55;margin:0 0 20px}}.btn{{display:inline-block;width:100%;padding:13px 18px;border-radius:999px;background:linear-gradient(135deg,#C2410C,#9A3412);color:#fff;text-decoration:none;font-weight:800;font-size:14.5px}}.sub{{display:inline-block;margin-top:12px;color:#57534E;font-size:13px;font-weight:700;text-decoration:underline}}</style>
</head><body><main class="box"><span class="pill">{html.escape(eyebrow)}</span><h1>{html.escape(heading)}</h1><p>{html.escape(desc)}</p><a class="btn" href="{html.escape(cta_href, quote=True)}">{html.escape(cta_text)}</a>{sec_html}</main></body></html>"""


def build_live_site_html(site: dict) -> str:
    slug = _sanitize_site_slug(site.get("slug") or "") or "aurasite"
    p = site.get("payload") if isinstance(site.get("payload"), dict) else {}
    feats = set(site.get("active_features") or [])
    is_trial = str(site.get("plan_status") or "") == "trial" and not bool(site.get("is_expired"))
    raw_sel = p.get("selectedFeatures") if isinstance(p.get("selectedFeatures"), list) and p.get("selectedFeatures") else ["upi_qr", "catalog", "lead_form"]
    trial_feats = set(str(f) for f in raw_sel)

    has_catalog = ("catalog" in feats) or (is_trial and "catalog" in trial_feats)
    has_upi = ("upi_qr" in feats) or (is_trial and "upi_qr" in trial_feats)
    has_lead = ("lead_form" in feats) or (is_trial and "lead_form" in trial_feats)
    allow_pro_theme = ("pro_brand" in feats) or is_trial
    hide_branding = str(site.get("plan_status") or "") == "active" and ("pro_brand" in feats)

    req_theme = str(p.get("theme") or "ivory").lower()
    if allow_pro_theme:
        theme = SITE_PRO_THEMES.get(req_theme) or SITE_FREE_THEMES.get(req_theme) or SITE_FREE_THEMES["ivory"]
    else:
        theme = SITE_FREE_THEMES.get(req_theme) or SITE_FREE_THEMES["ivory"]

    is_hi = p.get("lang") == "hi"
    biz = str(p.get("biz") or "").strip() or slug.upper()
    name = str(p.get("name") or "").strip() or biz
    role = str(p.get("role") or "").strip()
    city = str(p.get("city") or "").strip() or "India"
    tag = str(p.get("tag") or "").strip()
    about_custom = str(p.get("about") or "").strip()
    phone = str(p.get("phone") or "").strip()
    wa_raw = str(p.get("wa") or phone).strip()
    wa_digits = re.sub(r"[^0-9]", "", wa_raw)
    wa_num = ("91" + wa_digits) if len(wa_digits) == 10 else wa_digits
    email = str(p.get("email") or "").strip()
    hours = str(p.get("hours") or "").strip() or ("सोम–शनि • 10–8 बजे" if is_hi else "Mon–Sat • 10 AM – 8 PM")
    upi = str(p.get("upi") or "").strip()
    insta = str(p.get("insta") or "").strip()
    live_url = f"https://auragravity.in/{slug}"
    display_host = f"auragravity.in/{slug}"
    map_dest = str(p.get("mapUrl") or "").strip() or (
        "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(", ".join(x for x in (biz, city) if x))
    )

    city_paren = f" ({city})" if city else ""
    city_in = f" in {city}" if city else ""
    leader_hi = f"{name}{f' — {role}' if role else ''} के नेतृत्व में " if name != biz else ""
    leader_en = f"Led by {name}{f' ({role})' if role else ''}, we" if name != biz else "We"

    if is_hi:
        t = {
            "verified": "✓ सत्यापित बिजनेस वेबसाइट", "navAbout": "परिचय", "navSrv": "सेवाएं", "navPay": "UPI भुगतान", "navContact": "संपर्क",
            "call": "कॉल करें", "wa": "व्हाट्सऐप",
            "map": "लोकेशन", "vcf": "सेव कॉन्टैक्ट", "copyLink": "लिंक कॉपी करें",
            "visitLbl": "हमारा स्थान", "openMaps": "गूगल मैप्स खोलें →",
            "hoursLbl": "खुलने का समय", "hoursSub": "कॉल व व्हाट्सऐप सहायता उपलब्ध",
            "deskLbl": "सीधा संपर्क डेस्क", "aboutKicker": "हमारे बारे में", "aboutTitle": f"{biz} के बारे में",
            "aboutAuto": f"{biz}{city_paren} में आपका स्वागत है। {leader_hi}हम अपने ग्राहकों को विश्वसनीय, समयबद्ध और उच्च-गुणवत्ता वाली सेवाएं प्रदान करने के लिए समर्पित हैं। किसी भी जानकारी, रेट या अपॉइंटमेंट के लिए सीधे कॉल या व्हाट्सऐप करें।",
            "specHead": "प्रमुख विशेषताएं एवं सेवाएं",
            "specFallback": ["प्रमाणित व विश्वसनीय सेवा", "तुरंत व्हाट्सऐप व कॉल सहायता", "पारदर्शी एवं उचित मूल्य"],
            "srvHead": "प्रमुख सेवाएं एवं प्रोडक्ट्स",
            "tapEnq": "व्हाट्सऐप पूछताछ", "enqBtn": "पूछें →", "revHead": "ग्राहकों के अनुभव और रिव्यू", "revSub": "5.0 ★ सत्यापित रेटिंग", "payQr": "स्कैन व भुगतान (UPI)",
            "payAppBtn": "UPI ऐप से भुगतान", "copyUpi": "UPI कॉपी करें",
            "callNow": "कॉल करें", "waNow": "व्हाट्सऐप",
            "leadHead": "फ्री कॉल-बैक / पूछताछ फॉर्म",
            "leadName": "आपका नाम", "leadPhone": "मोबाइल / व्हाट्सऐप नंबर",
            "leadMsg": "आपको क्या जानकारी चाहिए?", "leadBtn": "व्हाट्सऐप पर भेजें →",
            "leadOk": "✅ व्हाट्सऐप खुल रहा है — अपनी पूछताछ भेजें!",
            "contactHead": "संपर्क, पता और डायरेक्शन", "shareHead": "डिजिटल वेबसाइट कार्ड शेयर करें",
            "shareQr": "स्कैन करके वेबसाइट खोलें", "waShare": "व्हाट्सऐप पर भेजें",
            "viral": "<strong>AuraGravity.in</strong> द्वारा संचालित • ₹99/माह से अपनी वेबसाइट बनाएं →",
            "swLead": "बड़ा बिजनेस सॉफ्टवेयर या CRM/ERP चाहिए? → AuraGravity Software देखें",
            "customSite": "✨ अपनी पसंद के अनुसार कस्टम वेबसाइट डिज़ाइन कराएं (अतिरिक्त शुल्क लागू) → व्हाट्सऐप करें",
        }
    else:
        t = {
            "verified": "Verified Business Website", "navAbout": "About", "navSrv": "Services", "navPay": "UPI Pay", "navContact": "Contact",
            "call": "Call", "wa": "WhatsApp",
            "map": "Directions", "vcf": "Save Contact", "copyLink": "Copy Link",
            "visitLbl": "Visit Us", "openMaps": "Open Google Maps →",
            "hoursLbl": "Business Hours", "hoursSub": "Direct Call & WhatsApp Support",
            "deskLbl": "Direct Contact Desk", "aboutKicker": "Overview", "aboutTitle": f"About {biz}",
            "aboutAuto": f"Welcome to {biz}{city_in}. {leader_en} deliver dependable quality, transparent pricing, and responsive customer support. Reach out directly via Call, WhatsApp, or visit us for tailored assistance.",
            "specHead": "Key Highlights & Focus",
            "specFallback": ["Trusted Quality & Transparent Pricing", "Direct WhatsApp & Call Assistance", "Personalized Local Service"],
            "srvHead": "Products & Services",
            "tapEnq": "Tap to WhatsApp", "enqBtn": "Enquire →", "revHead": "Client Reviews & Testimonials", "revSub": "5.0 ★ Verified Rating", "payQr": "Scan & Pay (UPI)",
            "payAppBtn": "Pay via UPI App", "copyUpi": "Copy UPI ID",
            "callNow": "Call Now", "waNow": "WhatsApp",
            "leadHead": "Request a Callback / Inquiry",
            "leadName": "Your Name", "leadPhone": "Phone / WhatsApp Number",
            "leadMsg": "How can we help you?", "leadBtn": "Send Inquiry on WhatsApp →",
            "leadOk": "✅ Opening WhatsApp with your inquiry details!",
            "contactHead": "Visit Us & Direct Contact", "shareHead": "Share & Save Digital Card",
            "shareQr": "Scan to open on phone", "waShare": "Share on WhatsApp",
            "viral": "Built on <strong>AuraGravity.in</strong> • Launch your site from ₹99/mo →",
            "swLead": "Need Showroom POS, CRM or ERP? → Explore AuraGravity Software",
            "customSite": "✨ Want custom design, layout or extra pages? Custom Tailoring Available (Extra Charges Apply) → WhatsApp Team",
        }

    raw_specs = [x.strip() for x in re.split(r"[•|,]+", tag) if len(x.strip()) >= 2][:4]
    specialties = raw_specs if raw_specs else t["specFallback"]
    about_copy = about_custom or t["aboutAuto"]

    parts = [x for x in (biz or name).split() if x]
    initials_txt = ((parts[0][0] + (parts[1][0] if len(parts) > 1 else "")) if parts else "AG").upper()
    photo = _sanitize_site_img(p.get("photoData") or "", 280000)
    banner_data = _sanitize_site_img(p.get("bannerData") or "", 360000)
    avatar_html = f'<img src="{photo}" alt="{html.escape(biz, quote=True)}" />' if photo else html.escape(initials_txt)

    ico = {
        "phone": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
        "wa": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>',
        "map": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
        "clock": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
        "user": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M15 8h2"/><path d="M15 12h2"/><path d="M7 16h10"/></svg>',
        "copy": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
        "lock": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
        "check": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
        "mail": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>',
        "insta": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1"/></svg>',
        "zap": '<svg class="ico-s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    }

    services = p.get("services") if isinstance(p.get("services"), list) else []
    catalog_html = ""
    if has_catalog and services:
        items_html = []
        for s_item in services[:8]:
            if not isinstance(s_item, dict):
                continue
            title_s = str(s_item.get("title") or "").strip()
            if not title_s:
                continue
            price_s = str(s_item.get("price") or "").strip()
            s_photo = _sanitize_site_img(s_item.get("photo") or "", 120000)
            s_media_html = f'<div class="srv-media"><img src="{s_photo}" alt="{html.escape(title_s, quote=True)}" loading="lazy" /></div>' if s_photo else ""
            wa_msg = f'Hi, I am interested in "{title_s}"' + (f" ({price_s})" if price_s else "") + f" via {live_url}"
            wa_href = f"https://wa.me/{wa_num}?text={urllib.parse.quote(wa_msg)}" if wa_num else "#"
            items_html.append(
                f'<div class="srv-item">{s_media_html}<div class="srv-body"><div>'
                f'<div class="srv-title">{html.escape(title_s)}</div>'
                + (f'<div class="srv-price">{html.escape(price_s)}</div>' if price_s else "")
                + '</div>'
                + (f'<a class="srv-btn" target="_blank" rel="noopener" href="{html.escape(wa_href, quote=True)}">{html.escape(t["enqBtn"])}</a>' if wa_num else "")
                + '</div></div>'
            )
        if items_html:
            catalog_html = (
                f'<section class="card-sec" id="secCatalog"><div class="sec-h"><span>{html.escape(t["srvHead"])}</span>'
                f'<span class="sec-sub">{html.escape(t["tapEnq"])}</span></div><div class="srv-list">{"".join(items_html)}</div></section>'
            )

    upi_uri = f"upi://pay?pa={urllib.parse.quote(upi)}&pn={urllib.parse.quote(biz)}&cu=INR"
    upi_html = ""
    if has_upi and upi:
        upi_html = (
            f'<section class="qr-card" id="secUpiQr"><div class="qr-title">{html.escape(t["payQr"])}</div>'
            f'<div class="qr-svg" data-qr="{html.escape(upi_uri, quote=True)}"></div>'
            f'<div class="qr-meta">{html.escape(upi)}</div>'
            f'<div class="qr-actions">'
            f'<a class="qr-btn primary" id="payUpiAppBtn" href="{html.escape(upi_uri, quote=True)}">{html.escape(t["payAppBtn"])}</a>'
            f'<button type="button" class="qr-btn" id="copyUpiBtn" data-upi="{html.escape(upi, quote=True)}">{html.escape(t["copyUpi"])}</button>'
            f'</div></section>'
        )

    share_html = (
        f'<section class="qr-card" id="secShareQr"><div class="qr-title">{html.escape(t["shareQr"])}</div>'
        f'<div class="qr-svg" data-qr="{html.escape(live_url, quote=True)}"></div>'
        f'<div class="qr-meta">{html.escape(slug)}.auragravity.in</div>'
        f'<a class="qr-btn" target="_blank" rel="noopener" href="https://wa.me/?text={urllib.parse.quote(biz + " — " + live_url)}">{html.escape(t["waShare"])}</a></section>'
    )

    raw_revs = p.get("reviews") if isinstance(p.get("reviews"), list) else []
    clean_revs = [
        {
            "name": str(r.get("name") or "").strip()[:60],
            "role": str(r.get("role") or "").strip()[:70],
            "rating": max(1, min(5, int(r.get("rating") or 5))),
            "text": str(r.get("text") or "").strip()[:240],
        }
        for r in raw_revs[:6]
        if isinstance(r, dict) and str(r.get("name") or "").strip() and str(r.get("text") or "").strip()
    ]
    if not clean_revs:
        clean_revs = (
            [
                {"name": "रोहित शर्मा", "role": city, "rating": 5, "text": f"{biz} की सेवा और क्वालिटी बहुत शानदार है। समय पर काम और पूरा सहयोग मिला।"},
                {"name": "अमित गुप्ता", "role": city, "rating": 5, "text": "बहुत ही प्रोफेशनल टीम और सही रेट। सीधे व्हाट्सऐप पर तुरंत जवाब मिलता है।"},
                {"name": "नेहा वर्मा", "role": city, "rating": 5, "text": "काम की गुणवत्ता और पारदर्शिता के लिए 100% भरोसेमंद। सभी को सलाह दूँगी।"},
            ]
            if is_hi
            else [
                {"name": "Rohit Sharma", "role": city, "rating": 5, "text": f"Outstanding experience with {biz}. Professional guidance, timely delivery, and transparent pricing."},
                {"name": "Amit Gupta", "role": city, "rating": 5, "text": "Very responsive team on WhatsApp and phone. Everything was handled smoothly from start to finish."},
                {"name": "Neha Verma", "role": city, "rating": 5, "text": f"Highly recommended in {city} for quality work and honest service."},
            ]
        )
    rev_cards_html = "".join(
        f'<article class="rev-card"><div class="rev-stars">{"★" * rv["rating"]}{"☆" * (5 - rv["rating"])}</div>'
        f'<p class="rev-quote">“{html.escape(rv["text"])}”</p>'
        f'<div class="rev-author"><strong>{html.escape(rv["name"])}</strong>'
        + (f'<span>{html.escape(rv["role"])}</span>' if rv["role"] else "")
        + "</div></article>"
        for rv in clean_revs
    )
    reviews_html = (
        f'<section class="card-sec" id="secReviews"><div class="sec-h"><span>{html.escape(t["revHead"])}</span>'
        f'<span class="sec-sub">{html.escape(t["revSub"])}</span></div><div class="rev-grid">{rev_cards_html}</div></section>'
    )

    lead_html = ""
    if has_lead:
        lead_html = (
            f'<section class="card-sec" id="secLeadForm"><div class="sec-h"><span>{html.escape(t["leadHead"])}</span></div>'
            f'<form id="visitorLeadForm" class="lead-form">'
            f'<input type="text" id="leadName" required placeholder="{html.escape(t["leadName"], quote=True)}" />'
            f'<input type="tel" id="leadPhone" required placeholder="{html.escape(t["leadPhone"], quote=True)}" />'
            f'<textarea id="leadMsg" rows="2" placeholder="{html.escape(t["leadMsg"], quote=True)}"></textarea>'
            f'<button type="submit" class="lead-submit" id="leadSubmitBtn">{html.escape(t["leadBtn"])}</button>'
            f'<div id="leadStatus" class="lead-status hidden"></div></form></section>'
        )

    custom_quote_msg = (
        f"नमस्ते AuraGravity टीम, मैं अपनी वेबसाइट ({display_host}) को कस्टम डिज़ाइन और फीचर्स के साथ बनवाना चाहता/चाहती हूँ। कृपया एक्स्ट्रा चार्ज की जानकारी दें।"
        if is_hi
        else f"Hi AuraGravity team, I want to customize my website ({display_host}) with custom design/features. Please share extra charge details."
    )
    custom_quote_href = "https://wa.me/917417174025?text=" + urllib.parse.quote(custom_quote_msg)
    days_left_val = max(0, int(site.get("days_left") if site.get("days_left") is not None else 7))
    if is_trial:
        t_pill = "लाइव डेमो" if is_hi else "LIVE DEMO"
        t_head = "7-दिन का फ्री ट्रायल चालू है" if is_hi else "7-Day Full-Feature Free Trial"
        t_days_lbl = "दिन शेष" if is_hi else "days left"
        t_desc = "सभी फीचर्स लाइव दिख रहे हैं।" if is_hi else "All selected add-ons & themes unlocked."
        t_cta = "प्लान एक्टिवेट / कस्टमाइज़ करें →" if is_hi else "Activate Plan / Custom Design →"
        trial_banner_html = (
            f'<div class="trial-demo-bar" id="trialDemoBanner">'
            f'<span class="trial-tag">{t_pill}</span>'
            f'<span><strong>{t_head}</strong> ({days_left_val} {t_days_lbl}) — {t_desc}</span>'
            f'<a class="trial-cta" href="/sites?manage={urllib.parse.quote(slug)}">{t_cta}</a></div>'
        )
    else:
        trial_banner_html = ""

    banner_overlay = (
        "linear-gradient(95deg, rgba(9,9,11,0.86) 0%, rgba(9,9,11,0.48) 56%, rgba(9,9,11,0.28) 100%)"
        if theme.get("isDark")
        else (
            "linear-gradient(95deg, rgba(29,78,216,0.78) 0%, rgba(37,99,235,0.48) 55%, rgba(14,165,233,0.68) 100%)"
            if req_theme == "slate"
            else "linear-gradient(95deg, rgba(28,25,23,0.72) 0%, rgba(28,25,23,0.32) 55%, rgba(28,25,23,0.12) 100%)"
        )
    )
    hero_class = "hero hero-has-banner" if banner_data else "hero"
    hero_style = (
        f' style="background: {banner_overlay}, url(\'{banner_data}\') center/cover no-repeat; color: #FFFFFF;"'
        if banner_data
        else ""
    )

    branding_html = "" if hide_branding else (
        f'<div class="brand-strip" id="siteBrandingFooter">'
        f'<a class="viral-pill" href="/sites", "/architect", "/boq", "/vastu", "/qr", "/kundli">{t["viral"]}</a>'
        f'<a class="sw-pill" href="/software">{html.escape(t["swLead"])}</a>'
        f'<a class="custom-pill" target="_blank" rel="noopener" href="{html.escape(custom_quote_href, quote=True)}">{html.escape(t["customSite"])}</a></div>'
    )

    vcf_meta = {
        "fn": name or biz, "org": biz, "title": role, "tel": phone,
        "email": email, "url": live_url, "adr": city, "slug": slug,
    }
    person_line = " • ".join(x for x in (name, role) if x)
    tel_href = ("tel:" + phone.replace(" ", "")) if phone else "#"
    wa_direct_href = (f"https://wa.me/{wa_num}?text={urllib.parse.quote('Hi, visiting ' + live_url)}") if wa_num else "#"
    has_addon_grid = bool((has_upi and upi) or has_lead)
    both_addons = bool((has_upi and upi) and has_lead)
    addon_cols = "0.85fr 1.15fr" if both_addons else "minmax(0, 620px)"
    addon_justify = "stretch" if both_addons else "center"
    dark_shadow = "0.35" if theme.get("isDark") else "0.06"
    card_shadow = "0.28" if theme.get("isDark") else "0.04"
    wa_dock_bg = "rgba(22,163,74,0.18)" if theme.get("isDark") else "#ECFDF5"
    wa_dock_bd = "rgba(34,197,94,0.4)" if theme.get("isDark") else "#A7F3D0"
    wa_dock_fg = "#4ADE80" if theme.get("isDark") else "#065F46"

    specs_html = "".join(
        f'<div class="spec-card"><div class="spec-num">0{i + 1}</div><div class="spec-txt">{html.escape(sp)}</div></div>'
        for i, sp in enumerate(specialties)
    )
    leader_html = (
        f'<div class="leader-chip"><div class="leader-dot">{html.escape(initials_txt)}</div><div>'
        f'<div style="font-size:13px;font-weight:800;color:var(--fg)">{html.escape(name)}</div>'
        + (f'<div style="font-size:11.5px;font-weight:600;color:var(--muted)">{html.escape(role)}</div>' if role else "")
        + "</div></div>"
    ) if (name or role) else ""

    return f"""<!doctype html>
<html lang="{'hi' if is_hi else 'en'}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="{theme['accent']}" />
  <title>{html.escape(biz)} — {html.escape(city)} | {html.escape(display_host)}</title>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&family=Playfair+Display:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {{ --bg:{theme['bg']}; --surface:{theme['surface']}; --surface2:{theme['surface2']}; --fg:{theme['fg']}; --muted:{theme['muted']}; --accent:{theme['accent']}; --soft:{theme['soft']}; --border:{theme['border']}; --nav-bg:{theme['navBg']}; --hero-bg:{theme['heroBg']}; --hero-fg:{theme['heroFg']}; --head-font:{theme['font']}; }}
    * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
    html {{ scroll-behavior: smooth; }}
    html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--fg); font-family: 'Plus Jakarta Sans', 'Noto Sans Devanagari', system-ui, sans-serif; overflow-x: hidden; }}
    body {{ padding-top: 60px; }}
    a {{ color: inherit; text-decoration: none; }}
    a, button, input, textarea {{ touch-action: manipulation; }}
    .desktop-nav {{ display: block; position: fixed; top: 0; left: 0; right: 0; z-index: 60; background: var(--nav-bg); backdrop-filter: blur(12px); border-bottom: 1px solid var(--border); }}
    .dnav-inner {{ max-width: 1140px; margin: 0 auto; padding: 10px 14px; display: flex; align-items: center; justify-content: space-between; gap: 12px; }}
    .dnav-brand {{ display: inline-flex; align-items: center; gap: 10px; font-weight: 800; font-size: 14.5px; color: var(--fg); min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .dnav-logo {{ width: 36px; height: 36px; border-radius: 10px; background: var(--hero-bg); color: var(--hero-fg); border: 1px solid var(--border); display: grid; place-items: center; font-size: 13px; font-weight: 800; overflow: hidden; flex-shrink: 0; }}
    .dnav-logo img {{ width: 100%; height: 100%; object-fit: cover; background: #fff; }}
    .dnav-links {{ display: none; align-items: center; gap: 22px; font-size: 13.5px; font-weight: 700; color: var(--muted); }}
    .dnav-links a:hover {{ color: var(--accent); }}
    .dnav-ctas {{ display: flex; align-items: center; gap: 8px; flex-shrink: 0; }}
    .dnav-ctas .dnav-btn:not(.wa) {{ display: none; }}
    .ico-s {{ width: 15px; height: 15px; flex-shrink: 0; display: inline-block; vertical-align: middle; }}
    .dnav-btn {{ display: inline-flex; align-items: center; gap: 6px; padding: 8px 14px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); font-size: 12.5px; font-weight: 800; color: var(--fg); cursor: pointer; white-space: nowrap; }}
    .dnav-btn.wa {{ background: #15803D; color: #fff; border-color: #15803D; }}
    .hero {{ position: relative; overflow: hidden; background: var(--hero-bg); color: var(--hero-fg); padding: 32px 18px 34px; }}
    .hero::before {{ content: ''; position: absolute; inset: 0; pointer-events: none; background: radial-gradient(circle at 80% 18%, rgba(255,255,255,0.16) 0%, transparent 52%), radial-gradient(circle at 12% 85%, rgba(255,255,255,0.08) 0%, transparent 45%); }}
    .hero-inner {{ position: relative; max-width: 1140px; margin: 0 auto; text-align: center; }}
    .hero-side-card, .desktop-hero-ctas {{ display: none; }}
    .verified {{ display: inline-flex; align-items: center; gap: 6px; font-size: 10.5px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.28); padding: 5px 12px; border-radius: 999px; margin-bottom: 14px; }}
    .avatar {{ width: 92px; height: 92px; border-radius: 22px; margin: 0 auto 14px; border: 2.5px solid rgba(255,255,255,0.75); background: rgba(255,255,255,0.12); display: grid; place-items: center; font-family: var(--head-font); font-size: 30px; font-weight: 800; overflow: hidden; box-shadow: 0 14px 32px rgba(0,0,0,0.28); }}
    .avatar img {{ width: 100%; height: 100%; object-fit: cover; background: #fff; }}
    h1 {{ margin: 0; font-family: var(--head-font); font-size: clamp(24px, 4.4vw, 44px); font-weight: 800; line-height: 1.12; letter-spacing: -0.02em; overflow-wrap: anywhere; }}
    .person {{ margin-top: 8px; font-size: 14.5px; font-weight: 700; opacity: 0.94; overflow-wrap: anywhere; }}
    .tagline {{ margin-top: 8px; font-size: 14px; opacity: 0.86; line-height: 1.55; max-width: 640px; overflow-wrap: anywhere; }}
    .chips {{ margin-top: 16px; display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; font-size: 12px; font-weight: 700; }}
    .chips span {{ display: inline-flex; align-items: center; gap: 5px; background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.18); padding: 5px 12px; border-radius: 999px; max-width: 100%; overflow-wrap: anywhere; }}
    .hero-has-banner .hero-side-card {{ display: none !important; }}
    .hero-has-banner .dh-btn:not(.wa), .hero-has-banner .hero-copy-btn {{ color: #FFFFFF; border-color: rgba(255,255,255,0.36); background: rgba(15,23,42,0.28); }}
    .trial-demo-bar {{ background: var(--accent); color: #FFFFFF; padding: 8px 16px; display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px; font-size: 12px; font-weight: 600; text-align: center; border-bottom: 1px solid rgba(255,255,255,0.2); }}
    .trial-tag {{ padding: 2px 8px; border-radius: 999px; font-size: 10px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.28); color: #FFFFFF; }}
    .trial-cta {{ background: #FFFFFF; color: var(--accent); padding: 4px 12px; border-radius: 999px; font-size: 11.5px; font-weight: 800; white-space: nowrap; }}
    .custom-pill {{ display: inline-block; padding: 6px 12px; border-radius: 999px; border: 1px dashed var(--accent); background: var(--surface); color: var(--accent); font-size: 11.5px; font-weight: 800; }}
    .highlights-wrap {{ max-width: 1140px; margin: -18px auto 0; padding: 0 16px; position: relative; z-index: 10; }}
    .highlights-strip {{ display: grid; grid-template-columns: 1fr; gap: 10px; }}
    .hl-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 14px 16px; display: flex; align-items: flex-start; gap: 12px; box-shadow: 0 10px 28px rgba(0,0,0,{dark_shadow}); }}
    .hl-ico {{ width: 40px; height: 40px; border-radius: 12px; background: var(--soft); color: var(--accent); display: grid; place-items: center; font-size: 18px; flex-shrink: 0; }}
    .hl-lbl {{ font-size: 11px; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }}
    .hl-val {{ font-size: 14px; font-weight: 800; color: var(--fg); margin-top: 2px; overflow-wrap: anywhere; }}
    .hl-sub {{ font-size: 12px; font-weight: 700; color: var(--accent); margin-top: 3px; display: inline-block; }}
    .site-container {{ max-width: 1140px; margin: 0 auto; padding: 18px 16px 32px; display: flex; flex-direction: column; gap: 18px; }}
    .dock {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }}
    .dock-btn {{ min-height: 44px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 10px 4px; font-size: 11px; font-weight: 800; color: var(--fg); cursor: pointer; text-align: center; }}
    .dock-btn.wa {{ background: {wa_dock_bg}; border-color: {wa_dock_bd}; color: {wa_dock_fg}; }}
    .dock-btn .ico {{ font-size: 17px; }}
    .card-sec {{ background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 18px; display: flex; flex-direction: column; gap: 14px; box-shadow: 0 8px 26px rgba(0,0,0,{card_shadow}); }}
    .sec-h {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: .08em; color: var(--accent); }}
    .sec-sub {{ font-size: 11px; color: var(--muted); text-transform: none; letter-spacing: 0; font-weight: 700; }}
    .about-grid {{ display: grid; grid-template-columns: 1fr; gap: 18px; }}
    .about-title {{ margin: 0; font-family: var(--head-font); font-size: clamp(20px, 3vw, 26px); font-weight: 800; color: var(--fg); line-height: 1.2; }}
    .about-copy {{ margin: 8px 0 0; font-size: 14.5px; line-height: 1.68; color: var(--muted); overflow-wrap: anywhere; }}
    .leader-chip {{ margin-top: 14px; display: inline-flex; align-items: center; gap: 10px; background: var(--surface2); border: 1px solid var(--border); border-radius: 12px; padding: 8px 12px; }}
    .leader-dot {{ width: 32px; height: 32px; border-radius: 9px; background: var(--hero-bg); color: var(--hero-fg); display: grid; place-items: center; font-size: 12px; font-weight: 800; flex-shrink: 0; }}
    .specs-list {{ display: flex; flex-direction: column; gap: 10px; }}
    .spec-card {{ background: var(--surface2); border: 1px solid var(--border); border-radius: 14px; padding: 12px 14px; display: flex; align-items: center; gap: 12px; }}
    .spec-num {{ width: 30px; height: 30px; border-radius: 9px; background: var(--soft); color: var(--accent); display: grid; place-items: center; font-size: 12px; font-weight: 800; flex-shrink: 0; }}
    .spec-txt {{ font-size: 13.5px; font-weight: 700; color: var(--fg); line-height: 1.35; overflow-wrap: anywhere; }}
    .srv-list {{ display: grid; grid-template-columns: 1fr; gap: 12px; }}
    .srv-item {{ display: flex; flex-direction: column; justify-content: space-between; gap: 12px; padding: 14px; border-radius: 16px; background: var(--surface2); border: 1px solid var(--border); }}
    .srv-media {{ width: 100%; aspect-ratio: 16 / 10; border-radius: 11px; overflow: hidden; background: var(--surface2); border: 1px solid var(--border); }}
    .srv-media img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .srv-body {{ display: flex; flex-direction: column; justify-content: space-between; gap: 10px; flex: 1; }}
    .srv-title {{ font-size: 14.5px; font-weight: 800; color: var(--fg); line-height: 1.35; overflow-wrap: anywhere; }}
    .srv-price {{ font-size: 13px; font-weight: 800; color: var(--accent); margin-top: 4px; }}
    .srv-btn {{ width: 100%; min-height: 44px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 9px 14px; border-radius: 11px; background: var(--accent); color: #fff; font-size: 12.5px; font-weight: 800; white-space: nowrap; }}
    .rev-grid {{ display: grid; grid-template-columns: 1fr; gap: 12px; }}
    .rev-card {{ background: var(--surface2); border: 1px solid var(--border); border-radius: 16px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }}
    .rev-stars {{ color: #F59E0B; font-size: 14px; letter-spacing: 2px; line-height: 1; }}
    .rev-quote {{ margin: 0; font-size: 13.5px; line-height: 1.55; color: var(--fg); overflow-wrap: anywhere; }}
    .rev-author {{ display: flex; flex-direction: column; gap: 2px; font-size: 12.5px; }}
    .rev-author strong {{ color: var(--fg); font-weight: 800; }}
    .rev-author span {{ color: var(--muted); font-size: 11.5px; font-weight: 600; }}
    .addon-grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
    .qr-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 18px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 9px; box-shadow: 0 8px 26px rgba(0,0,0,{card_shadow}); }}
    .qr-title {{ font-size: 13px; font-weight: 800; color: var(--fg); }}
    .qr-svg svg {{ width: 118px; height: 118px; border: 1px solid #E2E8F0; border-radius: 12px; padding: 5px; background: #fff; display: block; }}
    .qr-meta {{ font-size: 11.5px; color: var(--muted); font-weight: 700; word-break: break-all; }}
    .qr-actions {{ display: flex; flex-direction: column; gap: 7px; width: 100%; max-width: 260px; }}
    .qr-btn {{ min-height: 44px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; width: 100%; border: 1px solid var(--border); background: var(--surface2); color: var(--fg); border-radius: 11px; padding: 9px 14px; font-size: 12.5px; font-weight: 800; cursor: pointer; }}
    .qr-btn.primary {{ background: var(--accent); color: #fff; border-color: transparent; }}
    .lead-form {{ display: flex; flex-direction: column; gap: 10px; }}
    .lead-form input, .lead-form textarea {{ width: 100%; border: 1px solid var(--border); background: var(--surface2); color: var(--fg); border-radius: 11px; padding: 11px 13px; font-family: inherit; font-size: 14px; font-weight: 600; }}
    .lead-submit {{ min-height: 44px; border: none; border-radius: 11px; padding: 12px; background: var(--accent); color: #fff; font-family: inherit; font-size: 14px; font-weight: 800; cursor: pointer; }}
    .lead-status {{ font-size: 12.5px; font-weight: 700; color: #166534; background: #DCFCE7; border-radius: 8px; padding: 9px 11px; }}
    .contact-grid, .contact-rows {{ display: grid; grid-template-columns: 1fr; gap: 12px; }}
    .c-row {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 12px; background: var(--surface2); border: 1px solid var(--border); border-radius: 12px; font-size: 13px; font-weight: 700; color: var(--fg); }}
    .c-row span:first-child {{ color: var(--muted); font-size: 12px; }}
    .hidden {{ display: none !important; }}
    .site-footer-meta {{ border-top: 1px solid var(--border); padding-top: 18px; display: flex; flex-direction: column; align-items: center; gap: 10px; text-align: center; font-size: 12px; color: var(--muted); font-weight: 700; }}
    .brand-strip {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }}
    .viral-pill, .sw-pill {{ display: inline-block; padding: 6px 12px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); color: var(--muted); font-size: 11.5px; font-weight: 700; }}
    .sw-pill {{ background: var(--soft); color: var(--fg); border-color: transparent; }}
    .manage-link {{ text-decoration: underline; opacity: 0.85; }}
    .mobile-sticky-bar {{ display: none; }}
    @media (min-width: 768px) {{
      body {{ padding-top: 62px; }}
      .dnav-inner {{ padding: 11px 24px; }}
      .dnav-brand {{ font-size: 15.5px; }}
      .dnav-links {{ display: flex; }}
      .dnav-ctas .dnav-btn:not(.wa) {{ display: inline-flex; }}
      .dock {{ display: none; }}
      .hero {{ padding: 48px 24px 56px; }}
      .highlights-wrap {{ margin-top: -28px; padding: 0 24px; }}
      .highlights-strip {{ grid-template-columns: repeat(3, 1fr); gap: 14px; }}
      .site-container {{ padding: 26px 24px 52px; gap: 24px; }}
      .card-sec {{ padding: 24px; }}
      .about-grid {{ grid-template-columns: 1.15fr 0.85fr; gap: 24px; align-items: start; }}
      .srv-list {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px; }}
      .srv-item {{ padding: 15px; }}
      .rev-grid {{ grid-template-columns: repeat(3, 1fr); gap: 14px; }}
      .contact-grid {{ grid-template-columns: 1.15fr 0.85fr; gap: 20px; align-items: stretch; }}
      .desktop-hero-ctas {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; justify-content: center; }}
      .dh-btn {{ min-height: 44px; padding: 10px 18px; border-radius: 999px; font-size: 13.5px; font-weight: 800; display: inline-flex; align-items: center; gap: 6px; border: 1px solid rgba(255,255,255,0.28); background: rgba(255,255,255,0.12); color: var(--hero-fg); cursor: pointer; }}
      .dh-btn.wa {{ background: #15803D; color: #fff; border-color: #15803D; }}
    }}
    @media (min-width: 900px) {{
      .hero-inner {{ display: grid; grid-template-columns: 1.28fr 0.72fr; gap: 38px; align-items: center; text-align: left; }}
      .hero-main .avatar {{ display: none; }}
      .chips, .desktop-hero-ctas {{ justify-content: flex-start; }}
      .hero-side-card {{ display: flex; flex-direction: column; align-items: center; text-align: center; gap: 11px; background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.24); border-radius: 24px; padding: 22px; backdrop-filter: blur(10px); box-shadow: 0 22px 48px rgba(0,0,0,0.25); }}
      .hero-side-qr svg {{ width: 114px; height: 114px; border-radius: 12px; padding: 5px; background: #fff; display: block; }}
      .hero-side-domain {{ display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 800; letter-spacing: .02em; background: rgba(0,0,0,0.34); padding: 6px 13px; border-radius: 999px; }}
      .hero-copy-btn {{ display: inline-flex; align-items: center; gap: 6px; border: 1px solid rgba(255,255,255,0.3); background: rgba(255,255,255,0.14); color: var(--hero-fg); border-radius: 999px; padding: 6px 14px; font-size: 11.5px; font-weight: 800; cursor: pointer; }}
      .addon-grid {{ grid-template-columns: {addon_cols}; justify-content: {addon_justify}; }}
      .site-footer-meta {{ flex-direction: row; justify-content: space-between; text-align: left; }}
    }}
    @media (max-width: 640px) {{
      .highlights-wrap {{ margin-top: -14px; }}
      .lead-form input, .lead-form textarea {{ font-size: 16px; }}
      .site-footer-meta {{ padding-bottom: 84px; }}
      .mobile-sticky-bar {{ position: fixed; left: 0; right: 0; bottom: 0; z-index: 60; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; background: var(--nav-bg); backdrop-filter: blur(12px); border-top: 1px solid var(--border); padding: 10px 12px max(10px, env(safe-area-inset-bottom)); box-shadow: 0 -8px 24px rgba(0,0,0,{dark_shadow}); }}
      .sticky-btn {{ min-height: 44px; display: flex; align-items: center; justify-content: center; gap: 6px; border-radius: 12px; font-size: 13.5px; font-weight: 800; }}
      .sticky-btn.call {{ background: var(--surface2); color: var(--fg); border: 1px solid var(--border); }}
      .sticky-btn.wa {{ background: #15803D; color: #fff; }}
    }}
    @media (max-width: 360px) {{
      .dock {{ grid-template-columns: repeat(2, 1fr); }}
    }}
  </style>
</head>
<body>
  {trial_banner_html}
  <header class="desktop-nav" id="desktopNav">
    <div class="dnav-inner">
      <a href="#top" class="dnav-brand">
        <span class="dnav-logo">{avatar_html}</span>
        <span>{html.escape(biz)}</span>
      </a>
      <nav class="dnav-links" aria-label="Section Navigation">
        <a href="#secAbout">{html.escape(t["navAbout"])}</a>
        {f'<a href="#secCatalog">{html.escape(t["navSrv"])}</a>' if (has_catalog and services) else ''}
        {f'<a href="#secUpiQr">{html.escape(t["navPay"])}</a>' if (has_upi and upi) else ''}
        <a href="{'#secLeadForm' if has_lead else '#secContact'}">{html.escape(t["navContact"])}</a>
      </nav>
      <div class="dnav-ctas">
        <a class="dnav-btn" href="{html.escape(tel_href, quote=True)}">{ico['phone']} {html.escape(t['call'])}</a>
        <a class="dnav-btn wa" target="_blank" rel="noopener" href="{html.escape(wa_direct_href, quote=True)}">{ico['wa']} {html.escape(t['wa'])}</a>
        <button type="button" class="dnav-btn save-vcf-trigger">{ico['user']} {html.escape(t['vcf'])}</button>
      </div>
    </div>
  </header>
  <section class="{hero_class}" id="top"{hero_style}>
    <div class="hero-inner">
      <div class="hero-main">
        <div class="verified">{ico['check']} {html.escape(t['verified'])}</div>
        <div class="avatar">{avatar_html}</div>
        <h1>{html.escape(biz)}</h1>
        {f'<div class="person">{html.escape(person_line)}</div>' if person_line else ''}
        {f'<div class="tagline">{html.escape(tag)}</div>' if tag else ''}
        <div class="chips">
          {f'<span>{ico["map"]} {html.escape(city)}</span>' if city else ''}
          {f'<span>{ico["clock"]} {html.escape(hours)}</span>' if hours else ''}
          {f'<span>{ico["insta"]} {html.escape(insta)}</span>' if insta else ''}
        </div>
        <div class="desktop-hero-ctas">
          <a class="dh-btn wa" target="_blank" rel="noopener" href="{html.escape(wa_direct_href, quote=True)}">{ico['wa']} {html.escape(t['wa'])}</a>
          <a class="dh-btn" href="{html.escape(tel_href, quote=True)}">{ico['phone']} {html.escape(t['call'])}</a>
          <a class="dh-btn" target="_blank" rel="noopener" href="{html.escape(map_dest, quote=True)}">{ico['map']} {html.escape(t['map'])}</a>
          <button type="button" class="dh-btn save-vcf-trigger">{ico['user']} {html.escape(t['vcf'])}</button>
        </div>
      </div>
      <aside class="hero-side-card">
        <div class="avatar" style="margin-bottom:4px">{avatar_html}</div>
        <div class="hero-side-domain">{ico['lock']} {html.escape(display_host)}</div>
        <div class="hero-side-qr" data-qr="{html.escape(live_url, quote=True)}"></div>
        <button type="button" class="hero-copy-btn copy-site-link" data-url="{html.escape(live_url, quote=True)}">{ico['copy']} {html.escape(t['copyLink'])}</button>
      </aside>
    </div>
  </section>
  <div class="highlights-wrap">
    <section class="highlights-strip" aria-label="Business Quick Highlights">
      <div class="hl-card"><div class="hl-ico">{ico['map']}</div><div><div class="hl-lbl">{html.escape(t['visitLbl'])}</div><div class="hl-val">{html.escape(city)}</div><a class="hl-sub" target="_blank" rel="noopener" href="{html.escape(map_dest, quote=True)}">{html.escape(t['openMaps'])}</a></div></div>
      <div class="hl-card"><div class="hl-ico">{ico['clock']}</div><div><div class="hl-lbl">{html.escape(t['hoursLbl'])}</div><div class="hl-val">{html.escape(hours)}</div><div class="hl-sub" style="color:var(--muted)">{html.escape(t['hoursSub'])}</div></div></div>
      <div class="hl-card"><div class="hl-ico">{ico['zap']}</div><div><div class="hl-lbl">{html.escape(t['deskLbl'])}</div><div class="hl-val">{html.escape(phone or wa_raw or live_url)}</div><div class="hl-sub" style="color:var(--muted)">{html.escape(email or insta or display_host)}</div></div></div>
    </section>
  </div>
  <main class="site-container" data-slug="{html.escape(slug, quote=True)}" data-plan="{html.escape(str(site.get('plan_status') or 'trial'), quote=True)}">
    <nav class="dock" aria-label="Quick Actions">
      <a class="dock-btn" href="{html.escape(tel_href, quote=True)}"><span class="ico">{ico['phone']}</span><span>{html.escape(t['call'])}</span></a>
      <a class="dock-btn wa" target="_blank" rel="noopener" href="{html.escape(wa_direct_href, quote=True)}"><span class="ico">{ico['wa']}</span><span>{html.escape(t['wa'])}</span></a>
      <a class="dock-btn" target="_blank" rel="noopener" href="{html.escape(map_dest, quote=True)}"><span class="ico">{ico['map']}</span><span>{html.escape(t['map'])}</span></a>
      <button type="button" class="dock-btn save-vcf-trigger" id="saveVcfBtn"><span class="ico">{ico['user']}</span><span>{html.escape(t['vcf'])}</span></button>
    </nav>
    <section class="card-sec" id="secAbout">
      <div class="about-grid">
        <div>
          <div class="sec-h"><span>{html.escape(t['aboutKicker'])}</span></div>
          <h2 class="about-title">{html.escape(t['aboutTitle'])}</h2>
          <p class="about-copy">{html.escape(about_copy)}</p>
          {leader_html}
        </div>
        <div>
          <div class="sec-h" style="margin-bottom:10px"><span>{html.escape(t['specHead'])}</span></div>
          <div class="specs-list">{specs_html}</div>
        </div>
      </div>
    </section>
    {catalog_html}
    {reviews_html}
    {f'<div class="addon-grid">{upi_html}{lead_html}</div>' if has_addon_grid else ''}
    <section class="contact-grid" id="secContact">
      <div class="card-sec">
        <div class="sec-h"><span>{html.escape(t['contactHead'])}</span></div>
        <div class="contact-rows">
          {f'<a class="c-row" href="{html.escape(tel_href, quote=True)}"><span style="display:inline-flex;align-items:center;gap:6px">{ico["phone"]} Phone</span><span>{html.escape(phone)}</span></a>' if phone else ''}
          {f'<a class="c-row" target="_blank" rel="noopener" href="{html.escape(wa_direct_href, quote=True)}"><span style="display:inline-flex;align-items:center;gap:6px">{ico["wa"]} WhatsApp</span><span>+{html.escape(wa_num)}</span></a>' if wa_num else ''}
          {f'<a class="c-row" href="mailto:{html.escape(email, quote=True)}"><span style="display:inline-flex;align-items:center;gap:6px">{ico["mail"]} Email</span><span>{html.escape(email)}</span></a>' if email else ''}
          {f'<div class="c-row"><span style="display:inline-flex;align-items:center;gap:6px">{ico["insta"]} Instagram</span><span>{html.escape(insta)}</span></div>' if insta else ''}
          <div class="c-row"><span style="display:inline-flex;align-items:center;gap:6px">{ico['map']} Location</span><span>{html.escape(city)}</span></div>
          <div class="c-row"><span style="display:inline-flex;align-items:center;gap:6px">{ico['clock']} Hours</span><span>{html.escape(hours)}</span></div>
        </div>
        <a class="qr-btn primary" target="_blank" rel="noopener" href="{html.escape(map_dest, quote=True)}">{ico['map']} {html.escape(t['openMaps'])}</a>
      </div>
      <div class="qr-card" id="secShareQr">
        <div class="qr-title">{html.escape(t['shareHead'])}</div>
        <div class="qr-svg" data-qr="{html.escape(live_url, quote=True)}"></div>
        <div class="qr-meta">{html.escape(display_host)}</div>
        <div class="qr-actions">
          <button type="button" class="qr-btn copy-site-link" data-url="{html.escape(live_url, quote=True)}">{ico['copy']} {html.escape(t['copyLink'])}</button>
          <a class="qr-btn" target="_blank" rel="noopener" href="https://wa.me/?text={urllib.parse.quote(biz + ' — ' + live_url)}">{ico['wa']} {html.escape(t['waShare'])}</a>
          <button type="button" class="qr-btn save-vcf-trigger">{ico['user']} {html.escape(t['vcf'])}</button>
        </div>
      </div>
    </section>
    <footer class="site-footer-meta">
      <div>© 2026 {html.escape(biz)}{f' • {html.escape(city)}' if city else ''}</div>
      {branding_html}
      <a class="manage-link" href="/sites?manage={urllib.parse.quote(slug)}">Owner? Edit Site or View Leads →</a>
    </footer>
  </main>
  <div class="mobile-sticky-bar" id="mobileStickyBar">
    <a class="sticky-btn call" href="{html.escape(tel_href, quote=True)}">{ico['phone']} {html.escape(t['callNow'])}</a>
    <a class="sticky-btn wa" target="_blank" rel="noopener" href="{html.escape(wa_direct_href, quote=True)}">{ico['wa']} {html.escape(t['waNow'])}</a>
  </div>
  <script>
    (function () {{
      var EXP = new Uint8Array(512), LOG = new Uint8Array(256), v = 1;
      for (var i = 0; i < 255; i++) {{ EXP[i] = v; LOG[v] = i; v <<= 1; if (v & 0x100) v ^= 0x11d; }}
      for (var i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
      var mul = function (a, b) {{ return a && b ? EXP[LOG[a] + LOG[b]] : 0; }};
      function rsPoly(ecLen) {{
        var p = [1];
        for (var i = 0; i < ecLen; i++) {{
          var np = new Array(p.length + 1).fill(0);
          for (var j = 0; j < p.length; j++) {{ np[j] ^= p[j]; np[j + 1] ^= mul(p[j], EXP[i]); }}
          p = np;
        }}
        return p;
      }}
      function rsRem(data, ecLen) {{
        var gen = rsPoly(ecLen), res = data.concat(new Array(ecLen).fill(0));
        for (var i = 0; i < data.length; i++) {{
          var c = res[i];
          if (c) for (var j = 0; j < gen.length; j++) res[i + j] ^= mul(gen[j], c);
        }}
        return res.slice(data.length);
      }}
      var VERS = [null,[1,19,7,1,[]],[2,34,10,1,[6,18]],[3,55,15,1,[6,22]],[4,80,20,1,[6,26]],[5,108,26,1,[6,30]],[6,136,18,2,[6,34]],[7,156,20,2,[6,22,38]],[8,194,24,2,[6,24,42]],[9,232,30,2,[6,26,46]],[10,274,18,4,[6,28,50]]];
      function qrSvg(text) {{
        var bytes = [].slice.call(new TextEncoder().encode(String(text || 'https://auragravity.in')));
        var vInfo = VERS[10];
        for (var i = 1; i < VERS.length; i++) {{ if (bytes.length + (i < 10 ? 2 : 3) <= VERS[i][1]) {{ vInfo = VERS[i]; break; }} }}
        var ver = vInfo[0], totalData = vInfo[1], ecPer = vInfo[2], blocks = vInfo[3], aligns = vInfo[4], size = 17 + ver * 4, bits = [];
        var pushBits = function (val, len) {{ for (var i = len - 1; i >= 0; i--) bits.push((val >> i) & 1); }};
        pushBits(4, 4);
        var maxBytes = totalData - (ver < 10 ? 2 : 3);
        pushBits(Math.min(bytes.length, maxBytes), ver < 10 ? 8 : 16);
        for (var i = 0; i < Math.min(bytes.length, maxBytes); i++) pushBits(bytes[i], 8);
        for (var i = 0; i < 4 && bits.length < totalData * 8; i++) bits.push(0);
        while (bits.length % 8 !== 0) bits.push(0);
        var pt = 0; while (bits.length < totalData * 8) {{ pushBits(pt % 2 === 0 ? 0xEC : 0x11, 8); pt++; }}
        var cw = []; for (var i = 0; i < bits.length; i += 8) {{ var b = 0; for (var k = 0; k < 8; k++) b = (b << 1) | bits[i + k]; cw.push(b); }}
        var baseLen = Math.floor(totalData / blocks), extra = totalData % blocks, dB = [], eB = [], pos = 0;
        for (var b = 0; b < blocks; b++) {{
          var blen = baseLen + (b >= blocks - extra ? 1 : 0), sl = cw.slice(pos, pos + blen); pos += blen;
          dB.push(sl); eB.push(rsRem(sl, ecPer));
        }}
        var fin = [], maxD = Math.max.apply(null, dB.map(function (d) {{ return d.length; }}));
        for (var i = 0; i < maxD; i++) dB.forEach(function (d) {{ if (i < d.length) fin.push(d[i]); }});
        for (var i = 0; i < ecPer; i++) eB.forEach(function (e) {{ if (i < e.length) fin.push(e[i]); }});
        var mat = Array.from({{ length: size }}, function () {{ return new Array(size).fill(null); }});
        var isFn = Array.from({{ length: size }}, function () {{ return new Array(size).fill(false); }});
        var setFn = function (r, c, val) {{ if (r >= 0 && r < size && c >= 0 && c < size) {{ mat[r][c] = val; isFn[r][c] = true; }} }};
        function pf(r0, c0) {{
          for (var dr = -1; dr <= 7; dr++) for (var dc = -1; dc <= 7; dc++) {{
            var rr = r0 + dr, cc = c0 + dc;
            if (rr < 0 || rr >= size || cc < 0 || cc >= size) continue;
            setFn(rr, cc, dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6 && (dr === 0 || dr === 6 || dc === 0 || dc === 6 || (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4)));
          }}
        }}
        pf(0, 0); pf(0, size - 7); pf(size - 7, 0);
        aligns.forEach(function (ar) {{ aligns.forEach(function (ac) {{
          if (mat[ar][ac] !== null) return;
          for (var dr = -2; dr <= 2; dr++) for (var dc = -2; dc <= 2; dc++) setFn(ar + dr, ac + dc, Math.abs(dr) === 2 || Math.abs(dc) === 2 || (dr === 0 && dc === 0));
        }}); }});
        for (var i = 8; i < size - 8; i++) {{ if (!isFn[6][i]) setFn(6, i, i % 2 === 0); if (!isFn[i][6]) setFn(i, 6, i % 2 === 0); }}
        setFn(size - 8, 8, true);
        for (var i = 0; i < 9; i++) {{ if (!isFn[8][i]) setFn(8, i, false); if (!isFn[i][8]) setFn(i, 8, false); }}
        for (var i = 0; i < 8; i++) {{ if (!isFn[8][size - 1 - i]) setFn(8, size - 1 - i, false); if (!isFn[size - 1 - i][8]) setFn(size - 1 - i, 8, false); }}
        if (ver >= 7) {{
          var d = ver; for (var i = 0; i < 12; i++) d = (d << 1) ^ ((d >> 11) & 1 ? 0x1f25 : 0);
          var vb = (ver << 12) | d;
          for (var i = 0; i < 18; i++) {{ var bit = ((vb >> i) & 1) === 1; setFn(Math.floor(i / 3), size - 11 + (i % 3), bit); setFn(size - 11 + (i % 3), Math.floor(i / 3), bit); }}
        }}
        var stream = []; fin.forEach(function (b) {{ for (var i = 7; i >= 0; i--) stream.push((b >> i) & 1); }});
        var idx = 0, up = true;
        for (var c = size - 1; c > 0; c -= 2) {{
          if (c === 6) c--;
          for (var step = 0; step < size; step++) {{
            var r = up ? size - 1 - step : step;
            for (var dc = 0; dc < 2; dc++) {{
              var cc = c - dc;
              if (!isFn[r][cc]) {{ var raw = idx < stream.length ? stream[idx++] : 0; mat[r][cc] = raw ^ ((r + cc) % 2 === 0 ? 1 : 0) ? true : false; }}
            }}
          }}
          up = !up;
        }}
        var fmt = 0x77c4, f1 = [[8,0],[8,1],[8,2],[8,3],[8,4],[8,5],[8,7],[8,8],[7,8],[5,8],[4,8],[3,8],[2,8],[1,8],[0,8]], f2 = [[size-1,8],[size-2,8],[size-3,8],[size-4,8],[size-5,8],[size-6,8],[size-7,8],[8,size-8],[8,size-7],[8,size-6],[8,size-5],[8,size-4],[8,size-3],[8,size-2],[8,size-1]];
        for (var i = 0; i < 15; i++) {{ var bit = ((fmt >> (14 - i)) & 1) === 1; mat[f1[i][0]][f1[i][1]] = bit; mat[f2[i][0]][f2[i][1]] = bit; }}
        var paths = '';
        for (var r = 0; r < size; r++) for (var c = 0; c < size; c++) if (mat[r][c]) paths += 'M' + (c + 2) + ',' + (r + 2) + 'h1v1h-1z';
        return '<svg viewBox="0 0 ' + (size + 4) + ' ' + (size + 4) + '" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg"><rect width="' + (size + 4) + '" height="' + (size + 4) + '" fill="#ffffff"/><path d="' + paths + '" fill="#0f172a"/></svg>';
      }}
      document.querySelectorAll('[data-qr]').forEach(function (el) {{ el.innerHTML = qrSvg(el.getAttribute('data-qr')); }});

      var vcfMeta = {json.dumps(vcf_meta)};
      document.querySelectorAll('.save-vcf-trigger').forEach(function (vcfBtn) {{
        vcfBtn.addEventListener('click', function () {{
          var vcf = ['BEGIN:VCARD','VERSION:3.0','FN:'+(vcfMeta.fn||''),'ORG:'+(vcfMeta.org||''),'TITLE:'+(vcfMeta.title||''),'TEL;TYPE=CELL:'+(vcfMeta.tel||''),'EMAIL:'+(vcfMeta.email||''),'URL:'+(vcfMeta.url||''),'ADR:;;'+(vcfMeta.adr||''),'END:VCARD'].join('\\r\\n');
          var blob = new Blob([vcf], {{ type: 'text/vcard;charset=utf-8' }});
          var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = (vcfMeta.slug || 'contact') + '.vcf'; a.click(); URL.revokeObjectURL(a.href);
        }});
      }});
      var copyBtn = document.getElementById('copyUpiBtn');
      if (copyBtn) {{
        copyBtn.addEventListener('click', async function () {{
          var u = copyBtn.getAttribute('data-upi') || '';
          try {{ await navigator.clipboard.writeText(u); }} catch (_) {{}}
          var o = copyBtn.textContent; copyBtn.textContent = '✓ ' + u; setTimeout(function () {{ copyBtn.textContent = o; }}, 1800);
        }});
      }}
      document.querySelectorAll('.copy-site-link').forEach(function (btn) {{
        btn.addEventListener('click', async function () {{
          var u = btn.getAttribute('data-url') || '';
          try {{ await navigator.clipboard.writeText(u); }} catch (_) {{}}
          var o = btn.textContent; btn.textContent = '✓ Copied!'; setTimeout(function () {{ btn.textContent = o; }}, 1800);
        }});
      }});
      var leadForm = document.getElementById('visitorLeadForm');
      if (leadForm) {{
        leadForm.addEventListener('submit', function (e) {{
          e.preventDefault();
          var vName = String(document.getElementById('leadName').value || '').trim();
          var vPhone = String(document.getElementById('leadPhone').value || '').trim();
          var vMsg = String(document.getElementById('leadMsg').value || '').trim();
          var st = document.getElementById('leadStatus');
          var waTarget = {json.dumps(wa_num)};
          if (!waTarget) {{
            st.classList.remove('hidden'); st.style.color = '#991B1B'; st.style.background = '#FEE2E2';
            st.textContent = 'Owner WhatsApp number is not configured.'; return;
          }}
          var txt = 'New Website Inquiry (' + (vcfMeta.org || vcfMeta.slug) + ')\\nName: ' + vName + '\\nPhone: ' + vPhone + (vMsg ? '\\nMessage: ' + vMsg : '') + '\\nVia: ' + (vcfMeta.url || '');
          var waUrl = 'https://wa.me/' + waTarget + '?text=' + encodeURIComponent(txt);
          st.classList.remove('hidden'); st.style.color = '#166534'; st.style.background = '#DCFCE7';
          st.textContent = {json.dumps(t['leadOk'])};
          window.location.href = waUrl;
          leadForm.reset();
        }});
      }}
    }})();
  </script>
</body>
</html>"""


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
        if parsed.path.startswith("/s/") and len(parsed.path) > 3:
            self._serve_live_site_slug(parsed.path[len("/s/"):].strip("/"))
            return
        clean_path = parsed.path.rstrip("/") or "/"
        target_html = None
        if clean_path in ("/cosmos", "/resume", "/biodata", "/invite", "/invoice", "/passport", "/pdf", "/carousel", "/software", "/ask", "/letter", "/sites", "/architect", "/boq", "/vastu", "/qr", "/kundli"):
            target_html = BASE_DIR / f"{clean_path.lstrip('/')}.html"
        elif clean_path == "/card":
            target_html = BASE_DIR / "sites.html"
        elif parsed.path.startswith(("/vs/", "/galaxy/", "/brand/")):
            target_html = BASE_DIR / "cosmos.html"
        if target_html and target_html.exists():
            raw = target_html.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
            return
        root_slug = clean_path.lstrip("/")
        if (
            "/" not in root_slug
            and re.fullmatch(r"[a-z0-9][a-z0-9-]{2,31}", root_slug)
            and root_slug not in RESERVED_SITE_SLUGS
            and not (BASE_DIR / root_slug).exists()
            and not (BASE_DIR / f"{root_slug}.html").exists()
        ):
            self._serve_live_site_slug(root_slug)
            return
        super().do_GET()

    def _serve_live_site_slug(self, raw_slug: str):
        slug = _sanitize_site_slug(raw_slug)
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,31}", slug):
            page_html = build_site_status_html(
                "Launch Your Website | AuraGravity", "AuraSites • ₹99/mo",
                "Claim Your Custom Website Link",
                "Launch your own auragravity.in/yourname website in 2 minutes with a 7-day free trial.",
                "Create Your Website Free →", "/sites", "/architect", "/boq", "/vastu", "/qr", "/kundli",
            )
            status_code = 404
        else:
            site = site_get_public(slug)
            if not site.get("found"):
                page_html = build_site_status_html(
                    f"Claim auragravity.in/{slug} | AuraSites", "Available Link",
                    f"https://auragravity.in/{slug} is Available!",
                    "Claim this custom link right now — includes 7-day free trial and starts at ₹99/mo.",
                    f"Claim auragravity.in/{slug} Free →", f"/sites?slug={urllib.parse.quote(slug)}",
                    "Explore AuraGravity.in", "/",
                )
                status_code = 404
            elif site.get("is_expired"):
                page_html = build_site_status_html(
                    f"auragravity.in/{slug} — Subscription Paused", "Monthly Plan Expired",
                    "This Website Subscription Is Paused",
                    f"If you own auragravity.in/{slug}, enter your Owner PIN and renew your monthly plan (starting ₹99/mo).",
                    "Owner? Renew Plan Now →", f"/sites?manage={urllib.parse.quote(slug)}",
                    "Back to AuraGravity.in", "/",
                )
                status_code = 402
            else:
                page_html = build_live_site_html(site)
                status_code = 200
        raw = page_html.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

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

        if parsed.path == "/api/site":
            action = str(body.get("action", "")).strip().lower()
            slug = str(body.get("slug", ""))
            if action == "check_slug":
                self._send_json(site_check_slug(slug))
                return
            if action == "publish":
                res = site_publish_or_update(
                    slug,
                    body.get("pin", ""),
                    body.get("owner_phone") or (body.get("payload") or {}).get("wa") or (body.get("payload") or {}).get("phone") or "",
                    body.get("payload") or {},
                    body.get("monthly_price") or 99,
                )
                self._send_json(res, 200 if res.get("ok") else 403)
                return
            if action == "load_owner":
                res = site_get_owner(slug, body.get("pin", ""))
                self._send_json(res, 200 if res.get("ok") else 403)
                return
            if action == "redeem_code":
                res = site_redeem_code(slug, body.get("pin", ""), body.get("code", ""))
                self._send_json(res, 200 if res.get("ok") else 403)
                return
            if action == "submit_lead":
                res = site_submit_lead(slug, body.get("name", ""), body.get("phone", ""), body.get("message", ""))
                self._send_json(res, 200 if res.get("ok") else 400)
                return
            self._send_json({"ok": False, "error": "Unknown action"}, 400)
            return

        if parsed.path in ("/api/resume-pro", "/api/biodata-pro", "/api/invite-pro", "/api/invoice-pro"):
            is_bio = parsed.path == "/api/biodata-pro"
            is_inv = parsed.path == "/api/invite-pro"
            is_bill = parsed.path == "/api/invoice-pro"
            action = str(body.get("action", "verify")).strip().lower()
            code = str(body.get("code", "")).strip().upper()
            device_id = str(body.get("device_id", "")).strip()[:80]
            res = redeem_invoice_pro(code, device_id) if is_bill else (redeem_invite_pro(code, device_id) if is_inv else (redeem_biodata_pro(code, device_id) if is_bio else redeem_resume_pro(code, device_id)))
            if not res.get("ok"):
                self._send_json({"ok": False, "error": res.get("error", "Invalid Unlock Code")}, 403)
                return

            templates = res.get("templates") or []
            if action == "render":
                tpl_id = str(body.get("tpl", "")).strip().lower()
                tpl_meta = next((t for t in templates if t.get("id") == tpl_id), None)
                if not tpl_meta:
                    self._send_json({"ok": False, "error": "Selected Pro template is not active."}, 404)
                    return
                builder = build_pro_invoice_html if is_bill else (build_pro_invite_html if is_inv else (build_pro_biodata_html if is_bio else build_pro_resume_html))
                rendered_html = builder(tpl_meta["id"], tpl_meta["layout"], body.get("data"))
                payload = {
                    "ok": True,
                    "tpl": tpl_meta["id"],
                    "layout": tpl_meta["layout"],
                    "html": rendered_html,
                    "css": tpl_meta.get("css", ""),
                    "uses_left": res.get("uses_left"),
                    "max_uses": res.get("max_uses"),
                }
                if is_inv:
                    payload["theme"] = tpl_meta.get("theme", {})
                self._send_json(payload)
                return

            combined_css = "\n".join(t.get("css", "") for t in templates)
            meta_only = [{k: v for k, v in t.items() if k != "css"} for t in templates]
            self._send_json(
                {
                    "ok": True,
                    "uses_left": res.get("uses_left"),
                    "max_uses": res.get("max_uses"),
                    "css": combined_css,
                    "templates": meta_only,
                }
            )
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
