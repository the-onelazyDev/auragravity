-- ============================================================================
-- AURAGRAVITY.COM — ₹0 FREE-TIER SUPABASE POSTGRESQL SCHEMA + SEED DATA
-- How to use for FREE in production:
--   1. Create a free project at https://supabase.com (₹0/month, 500MB, Unlimited API calls)
--   2. Open Supabase Dashboard -> SQL Editor -> New Query
--   3. Paste this entire file and click "RUN"
--   4. Copy your Project URL & anon public key into config.js!
-- ============================================================================

-- 1. BRANDS TABLE (Stores Top 12 VIP Orbit + 10,000+ Searchable Challenger Brands)
CREATE TABLE IF NOT EXISTS public.brands (
    id TEXT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    sym VARCHAR(16) NOT NULL DEFAULT '✦',
    cat VARCHAR(32) NOT NULL CHECK (cat IN ('tech', 'auto', 'lifestyle')),
    vip BOOLEAN NOT NULL DEFAULT FALSE,
    sponsored BOOLEAN NOT NULL DEFAULT FALSE,
    color VARCHAR(16) NOT NULL DEFAULT '#00F0FF',
    score BIGINT NOT NULL DEFAULT 7500,
    hype INT NOT NULL DEFAULT 90,
    tagline TEXT NOT NULL DEFAULT '',
    rivals TEXT[] NOT NULL DEFAULT '{}',
    moons TEXT[] NOT NULL DEFAULT '{}',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_brands_score ON public.brands (score DESC);
CREATE INDEX IF NOT EXISTS idx_brands_cat ON public.brands (cat, score DESC);

-- 2. RIVALRIES TABLE (Powers Live Battles + Programmatic Google SEO /vs/ pages)
CREATE TABLE IF NOT EXISTS public.rivalries (
    id TEXT PRIMARY KEY,
    left_id TEXT NOT NULL REFERENCES public.brands(id) ON DELETE CASCADE,
    right_id TEXT NOT NULL REFERENCES public.brands(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    slug VARCHAR(160) NOT NULL UNIQUE,
    left_votes BIGINT NOT NULL DEFAULT 1000,
    right_votes BIGINT NOT NULL DEFAULT 1000,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. SUPERNOVA CAMPAIGNS TABLE (Stores Center Sponsored Vault Drops & Lead Unlocks)
CREATE TABLE IF NOT EXISTS public.supernova_campaigns (
    id SERIAL PRIMARY KEY,
    brand_name VARCHAR(100) NOT NULL,
    sub_label VARCHAR(140) NOT NULL,
    color VARCHAR(16) NOT NULL DEFAULT '#FF5E3A',
    vault_title VARCHAR(140) NOT NULL,
    vault_offer TEXT NOT NULL,
    vault_code VARCHAR(40) NOT NULL,
    unlock_count BIGINT NOT NULL DEFAULT 14820,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. ROW LEVEL SECURITY (Safe Public Read + Controlled Atomic RPC Updates)
ALTER TABLE public.brands ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.rivalries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.supernova_campaigns ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public read brands" ON public.brands;
CREATE POLICY "Public read brands" ON public.brands FOR SELECT USING (true);

DROP POLICY IF EXISTS "Public insert challenger brands" ON public.brands;
CREATE POLICY "Public insert challenger brands" ON public.brands FOR INSERT WITH CHECK (true);

DROP POLICY IF EXISTS "Public read rivalries" ON public.rivalries;
CREATE POLICY "Public read rivalries" ON public.rivalries FOR SELECT USING (true);

DROP POLICY IF EXISTS "Public read active supernova" ON public.supernova_campaigns;
CREATE POLICY "Public read active supernova" ON public.supernova_campaigns FOR SELECT USING (is_active = true);

-- 5. ATOMIC RPC FUNCTIONS (Handles Batched Vote Pulses Without Race Conditions!)
CREATE OR REPLACE FUNCTION public.pulse_brand(target_id TEXT, delta INT DEFAULT 10)
RETURNS BIGINT
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    capped_delta INT := LEAST(GREATEST(delta, 1), 250);
    new_score BIGINT;
BEGIN
    UPDATE public.brands
    SET score = score + capped_delta,
        updated_at = NOW()
    WHERE id = target_id
    RETURNING score INTO new_score;

    RETURN COALESCE(new_score, 0);
END;
$$;

CREATE OR REPLACE FUNCTION public.vote_rivalry(rivalry_id TEXT, side TEXT, delta INT DEFAULT 25)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    capped_delta INT := LEAST(GREATEST(delta, 1), 100);
BEGIN
    IF side = 'left' THEN
        UPDATE public.rivalries SET left_votes = left_votes + capped_delta, updated_at = NOW() WHERE id = rivalry_id;
    ELSE
        UPDATE public.rivalries SET right_votes = right_votes + capped_delta, updated_at = NOW() WHERE id = rivalry_id;
    END IF;
END;
$$;

-- 6. INITIAL SEED DATA (22 Famous Global & Indian Brands + Rivalries + Active Supernova)
INSERT INTO public.brands (id, name, sym, cat, vip, sponsored, color, score, hype, tagline, rivals, moons) VALUES
('apple', 'Apple', '', 'tech', true, false, '#00F0FF', 9840, 98, 'Spatial ecosystem & flagship silicon', ARRAY['samsung','google'], ARRAY['iPhone 17 Pro','MacBook Pro M4','AirPods Pro 3','Watch Ultra 3','Vision Air']),
('samsung', 'Samsung', 'S✦', 'tech', true, false, '#5B8CFF', 9690, 95, 'Galaxy AI Ultra & foldable pioneer', ARRAY['apple','oneplus'], ARRAY['Galaxy S26 Ultra','Galaxy Z Fold 8','Galaxy Ring','Buds 3 Pro']),
('porsche', 'Porsche', '911', 'auto', true, false, '#FF2E93', 9560, 98, 'Precision engineering dream machine', ARRAY['ferrari','bmw'], ARRAY['911 GT3 RS','Taycan Turbo GT','Cayenne Coupe','Macan Electric']),
('nike', 'Nike', '✓', 'lifestyle', true, false, '#B8FF01', 9480, 96, 'Air culture & global streetwear icon', ARRAY['adidas','puma'], ARRAY['Air Jordan 1 High','Dunk Low Panda','Air Force 1','Air Max Dn']),
('zomato', 'Zomato', 'Z!', 'lifestyle', true, false, '#FF3355', 9420, 95, 'Food culture, Blinkit & District live events', ARRAY['swiggy','zepto'], ARRAY['Zomato Food','Blinkit 10-Min','District Events','Zomato Gold']),
('thar', 'Mahindra', '4×4', 'auto', true, false, '#FF7A00', 9290, 96, 'Iconic Indian SUV & EV powerhouse', ARRAY['tata','creta'], ARRAY['Thar Roxx','Scorpio-N','XUV700','BE 6e Electric','XUV 9e']),
('tesla', 'Tesla', 'T⚡', 'auto', true, false, '#E11D48', 9180, 97, 'Autonomous EVs & futuristic mobility', ARRAY['bmw','porsche'], ARRAY['Model 3 Highland','Model Y','Cybertruck','Roadster']),
('bmw', 'BMW', 'BMW', 'auto', true, false, '#38BDF8', 9090, 95, 'Ultimate driving machines & M performance', ARRAY['mercedes','porsche'], ARRAY['M4 Competition','M340i','X7 M60i','i7 Electric']),
('adidas', 'Adidas', '///', 'lifestyle', true, false, '#EAEFFF', 8960, 93, 'Originals heritage & global sport style', ARRAY['nike','puma'], ARRAY['Samba OG','Ultraboost 5','Gazelle','Predator']),
('rolex', 'Rolex', '♛', 'lifestyle', true, false, '#FFD166', 8890, 98, 'Timeless Swiss luxury horology crown', ARRAY['porsche','apple'], ARRAY['Submariner','Daytona','Datejust 41','GMT-Master II']),
('sony', 'Sony', 'PS5', 'tech', true, false, '#38B6FF', 8780, 92, 'PlayStation gaming & flagship audio king', ARRAY['apple','samsung'], ARRAY['PS5 Pro','WH-1000XM6','Alpha A7 IV','Bravia OLED']),
('google', 'Google', 'G✦', 'tech', true, false, '#00D4AA', 8710, 94, 'Gemini AI, Pixel hardware & Android', ARRAY['apple','samsung'], ARRAY['Pixel 10 Pro','Gemini AI','YouTube Premium','Pixel Watch 4']),
('tata', 'Tata Motors', 'TATA', 'auto', false, false, '#2DD4BF', 8640, 95, '5-star safety & India EV revolution', ARRAY['thar','creta'], ARRAY['Curvv EV','Harrier EV','Safari Dark','Nexon.ev','Punch']),
('mercedes', 'Mercedes', '★', 'auto', false, false, '#CBD5E1', 8590, 96, 'G-Wagon prestige & AMG luxury icons', ARRAY['bmw','porsche'], ARRAY['G-Wagon G63','AMG GT','Maybach S680','E-Class']),
('ferrari', 'Ferrari', '🐎', 'auto', false, false, '#EF4444', 8540, 99, 'Italian supercar racing legend', ARRAY['porsche','mercedes'], ARRAY['SF90 Stradale','296 GTB','Purosangue','Roma Spider']),
('creta', 'Hyundai', 'H⚡', 'auto', false, false, '#34D399', 8480, 90, 'Tech-loaded urban SUV & EV leader', ARRAY['thar','tata'], ARRAY['Creta N-Line','Ioniq 5','Verna Turbo','Creta EV']),
('swiggy', 'Swiggy', 'SWG', 'lifestyle', false, false, '#FB923C', 8420, 93, 'Food delivery, Instamart & Dineout giant', ARRAY['zomato','zepto'], ARRAY['Swiggy Food','Instamart 10-Min','Dineout','Swiggy One']),
('zepto', 'Zepto', '⚡Z', 'lifestyle', false, false, '#B042FF', 8360, 93, '10-minute hyper-speed quick commerce', ARRAY['zomato','swiggy'], ARRAY['Zepto 10-Min','Zepto Cafe','Zepto Pass','SuperSaver']),
('oneplus', 'OnePlus', '1+', 'tech', false, false, '#F87171', 8290, 91, 'Never Settle flagship speed & OxygenOS', ARRAY['samsung','apple'], ARRAY['OnePlus 14 Pro','OnePlus Open 2','Pad Pro','Buds Pro 3']),
('puma', 'Puma', '🐆', 'lifestyle', false, false, '#FACC15', 8210, 90, 'Motorsport drip & speedcat sneakers', ARRAY['nike','adidas'], ARRAY['Palermo','Speedcat OG','Nitro Velocity','Suede XL']),
('starbucks', 'Starbucks', '☕', 'lifestyle', false, false, '#22C55E', 8140, 92, 'Global coffee culture & Reserve cafes', ARRAY['zomato','swiggy'], ARRAY['Java Chip Frappe','Iced Matcha','Cold Brew','Reserve Roastery']),
('netflix', 'Netflix', 'N', 'tech', false, false, '#DC2626', 8090, 94, 'Global streaming originals & cinema', ARRAY['google','sony'], ARRAY['Originals 4K','Stranger Things','Squid Game','Live Sports'])
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.rivalries (id, left_id, right_id, question, slug, left_votes, right_votes) VALUES
('apple-vs-samsung', 'apple', 'samsung', '"Which 2026 Flagship Ecosystem Truly Wins?"', 'apple-iphone-17-pro-vs-samsung-s26-ultra', 18420, 15690),
('nike-vs-adidas', 'nike', 'adidas', '"2026 Global Sneaker & Streetwear King?"', 'nike-vs-adidas-sneaker-hype-index', 16920, 15380),
('thar-vs-tata', 'thar', 'tata', '"India’s Ultimate SUV King: Mahindra vs Tata?"', 'mahindra-thar-roxx-vs-tata-harrier-ev', 19840, 18410),
('bmw-vs-mercedes', 'bmw', 'mercedes', '"Dream German Luxury Garage: BMW M4 or G-Wagon?"', 'bmw-m4-vs-mercedes-g-wagon-2026', 14920, 14380),
('zomato-vs-swiggy', 'zomato', 'swiggy', '"India’s #1 Food & 10-Min Delivery App?"', 'zomato-blinkit-vs-swiggy-instamart-battle', 24190, 22850)
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.supernova_campaigns (brand_name, sub_label, color, vault_title, vault_offer, vault_code, unlock_count, is_active)
SELECT 'APPLE × NIKE', '18,420 Unlocked • Exclusive VIP Drop', '#00F0FF', 'APPLE × NIKE • 2026 VIP DROP', 'Priority Pass + Exclusive Member Drop Access', 'AURAGRAVITY-26', 18420, true
WHERE NOT EXISTS (SELECT 1 FROM public.supernova_campaigns WHERE is_active = true);

-- 7. SECRET LETTERS TABLE (Ultra-Short /l/<id> Links for AuraLetter)
CREATE TABLE IF NOT EXISTS public.secret_letters (
    id TEXT PRIMARY KEY,
    to_name VARCHAR(40) NOT NULL,
    from_name VARCHAR(40) NOT NULL,
    msg TEXT NOT NULL,
    theme VARCHAR(20) NOT NULL DEFAULT 'crimson',
    stamp VARCHAR(16) NOT NULL DEFAULT '❤️',
    lock_mode VARCHAR(16) NOT NULL DEFAULT 'instant',
    pass_word VARCHAR(60) NOT NULL DEFAULT '',
    pass_clue VARCHAR(120) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.secret_letters ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public insert secret letters" ON public.secret_letters;
CREATE POLICY "Public insert secret letters" ON public.secret_letters
    FOR INSERT WITH CHECK (char_length(id) BETWEEN 5 AND 16 AND char_length(msg) <= 1000);

CREATE OR REPLACE FUNCTION public.get_secret_letter(letter_id TEXT)
RETURNS SETOF public.secret_letters
LANGUAGE sql
SECURITY DEFINER
AS $$
    SELECT * FROM public.secret_letters WHERE id = letter_id LIMIT 1;
$$;

GRANT EXECUTE ON FUNCTION public.get_secret_letter(TEXT) TO anon, authenticated;

CREATE OR REPLACE FUNCTION public.count_secret_letters()
RETURNS BIGINT
LANGUAGE sql
SECURITY DEFINER
AS $$
    SELECT COUNT(*)::BIGINT FROM public.secret_letters;
$$;

GRANT EXECUTE ON FUNCTION public.count_secret_letters() TO anon, authenticated;

-- 8. ANONYMOUS 2026 CONFESSION INBOXES & MESSAGES (AuraAsk: /ask & /a/<slug>)
CREATE TABLE IF NOT EXISTS public.ask_inboxes (
    slug TEXT PRIMARY KEY,
    owner_name VARCHAR(40) NOT NULL,
    prompt TEXT NOT NULL,
    theme VARCHAR(20) NOT NULL DEFAULT 'neon',
    owner_token TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.ask_messages (
    id BIGSERIAL PRIMARY KEY,
    inbox_slug TEXT NOT NULL REFERENCES public.ask_inboxes(slug) ON DELETE CASCADE,
    mood VARCHAR(24) NOT NULL DEFAULT '👀 Honest',
    message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ask_messages_slug ON public.ask_messages (inbox_slug, created_at DESC);

ALTER TABLE public.ask_inboxes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ask_messages ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public insert ask inboxes" ON public.ask_inboxes;
CREATE POLICY "Public insert ask inboxes" ON public.ask_inboxes
    FOR INSERT WITH CHECK (char_length(slug) BETWEEN 3 AND 36 AND char_length(owner_token) >= 8);

DROP POLICY IF EXISTS "Public insert ask messages" ON public.ask_messages;
CREATE POLICY "Public insert ask messages" ON public.ask_messages
    FOR INSERT WITH CHECK (char_length(message) BETWEEN 1 AND 500);

CREATE OR REPLACE FUNCTION public.get_ask_inbox(target_slug TEXT)
RETURNS TABLE (slug TEXT, owner_name VARCHAR, prompt TEXT, theme VARCHAR, created_at TIMESTAMPTZ)
LANGUAGE sql
SECURITY DEFINER
AS $$
    SELECT slug, owner_name, prompt, theme, created_at
    FROM public.ask_inboxes
    WHERE slug = target_slug
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.get_ask_messages(target_slug TEXT, secret_token TEXT)
RETURNS SETOF public.ask_messages
LANGUAGE sql
SECURITY DEFINER
AS $$
    SELECT m.*
    FROM public.ask_messages m
    INNER JOIN public.ask_inboxes i ON i.slug = m.inbox_slug
    WHERE m.inbox_slug = target_slug AND i.owner_token = secret_token
    ORDER BY m.created_at DESC
    LIMIT 100;
$$;

CREATE OR REPLACE FUNCTION public.count_ask_messages()
RETURNS BIGINT
LANGUAGE sql
SECURITY DEFINER
AS $$
    SELECT COUNT(*)::BIGINT FROM public.ask_messages;
$$;

GRANT EXECUTE ON FUNCTION public.get_ask_inbox(TEXT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_ask_messages(TEXT, TEXT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.count_ask_messages() TO anon, authenticated;

-- ==========================================
-- 9. AURARESUME DB-MANAGED PRO TEMPLATES & CODES
-- RLS is enabled with ZERO public SELECT/INSERT/UPDATE/DELETE policies.
-- Pro CSS & buyer codes can ONLY be verified via SECURITY DEFINER RPC.
-- ==========================================
CREATE TABLE IF NOT EXISTS public.resume_pro_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    layout TEXT NOT NULL CHECK (layout IN ('sidebar-left', 'sidebar-right', 'fullbleed')),
    accent TEXT NOT NULL,
    role_hint TEXT NOT NULL,
    css TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order INT NOT NULL DEFAULT 10,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.resume_pro_codes (
    code TEXT PRIMARY KEY,
    buyer_name TEXT NOT NULL DEFAULT '',
    buyer_phone TEXT NOT NULL DEFAULT '',
    max_uses INT NOT NULL DEFAULT 2,
    used_count INT NOT NULL DEFAULT 0,
    device_fingerprints TEXT[] NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ
);

ALTER TABLE public.resume_pro_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.resume_pro_codes ENABLE ROW LEVEL SECURITY;

-- Drop any accidental permissive policies if re-run
DROP POLICY IF EXISTS "Public read resume pro templates" ON public.resume_pro_templates;
DROP POLICY IF EXISTS "Public read resume pro codes" ON public.resume_pro_codes;

INSERT INTO public.resume_pro_templates (id, name, short_name, layout, accent, role_hint, css, is_active, sort_order) VALUES
(
    'silicon',
    'Silicon Navy',
    'Silicon Navy',
    'sidebar-left',
    '#0284c7',
    'Full-bleed dark navy sidebar + timeline rail',
    $css$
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
    .a4-sheet.tpl-silicon .sb-aside { background: #0F172A; }
    .a4-sheet.tpl-silicon .sb-aside .r-role { color: #38BDF8; }
    $css$,
    TRUE,
    1
),
(
    'emerald',
    'Forest Executive',
    'Forest Exec',
    'sidebar-left',
    '#059669',
    'Deep emerald sidebar + monogram & skill pills',
    $css$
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
    .a4-sheet.tpl-emerald .sb-aside { background: #064E3B; }
    .a4-sheet.tpl-emerald .sb-aside .r-role { color: #6EE7B7; }
    $css$,
    TRUE,
    2
),
(
    'studio',
    'Obsidian Noir',
    'Obsidian Noir',
    'sidebar-left',
    '#e11d48',
    'Matte black sidebar with crimson vertical stripe',
    $css$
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
    .a4-sheet.tpl-studio .sb-aside { background: #111113; border-right: 4px solid var(--r-accent); }
    .a4-sheet.tpl-studio .sb-aside .r-role { color: #FDA4AF; }
    $css$,
    TRUE,
    3
),
(
    'mckinsey',
    'McKinsey Partner',
    'McKinsey',
    'sidebar-right',
    '#1d4ed8',
    'Dark masthead + 3 stacked KPI metric cards',
    $css$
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
    .a4-sheet.tpl-mckinsey .sr-banner { background: #0F172A; border-bottom: 4px solid var(--r-accent); }
    $css$,
    TRUE,
    4
),
(
    'startup',
    'Startup Product',
    'Startup Teal',
    'sidebar-right',
    '#0f766e',
    'Gradient banner + soft-mint right skill panel',
    $css$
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
    .a4-sheet.tpl-startup .sr-banner { background: linear-gradient(135deg, #0F766E 0%, #0F172A 100%); }
    .a4-sheet.tpl-startup .sr-banner .r-role { color: #5EEAD4; }
    .a4-sheet.tpl-startup .sr-right { background: #F0FDFA; border-left-color: #CCFBF1; }
    $css$,
    TRUE,
    5
),
(
    'ivy',
    'Harvard Ivy Gold',
    'Ivy Gold',
    'fullbleed',
    '#b45309',
    'Champagne Playfair masthead + 2-col footer grid',
    $css$
    .fb-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; }
    .fb-body { padding: 18px 38px 26px; flex: 1; display: flex; flex-direction: column; }
    .fb-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 6px; }
    .a4-sheet.tpl-ivy .fb-head { background: #FBF7EE; padding: 24px 38px 16px; text-align: center; border-top: 6px solid var(--r-accent); border-bottom: 3px double var(--r-accent); }
    .a4-sheet.tpl-ivy .r-name { font-family: 'Playfair Display', Georgia, serif; font-size: 31px; font-weight: 800; color: #1C1917; letter-spacing: 0.01em; }
    .a4-sheet.tpl-ivy .r-role { font-size: 11.4px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.14em; color: var(--r-accent); margin-top: 4px; }
    .a4-sheet.tpl-ivy .r-contact { justify-content: center; font-size: 10.8px; color: #44403C; margin-top: 6px; }
    .a4-sheet.tpl-ivy .r-sec-title { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--r-accent); border-bottom: 1.5px solid var(--r-accent); padding-bottom: 2px; margin-top: 10px; margin-bottom: 6px; }
    $css$,
    TRUE,
    6
),
(
    'faang',
    'FAANG Systems Dev',
    'FAANG Dev',
    'fullbleed',
    '#4f46e5',
    'Dark terminal banner + JetBrains Mono skill pills',
    $css$
    .fb-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; }
    .fb-body { padding: 18px 38px 26px; flex: 1; display: flex; flex-direction: column; }
    .fb-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 6px; }
    .a4-sheet.tpl-faang .fb-head { background: #0B1120; color: #FFFFFF; padding: 24px 38px 18px; border-bottom: 4px solid var(--r-accent); }
    .a4-sheet.tpl-faang .r-name { font-family: 'JetBrains Mono', monospace; font-size: 27px; font-weight: 700; color: #FFFFFF; }
    .a4-sheet.tpl-faang .r-role { display: inline-block; font-family: 'JetBrains Mono', monospace; font-size: 11.2px; font-weight: 700; color: #A5B4FC; background: rgba(99,102,241,0.18); border: 1px solid rgba(165,180,252,0.35); padding: 3px 10px; border-radius: 5px; margin-top: 5px; }
    .a4-sheet.tpl-faang .r-contact { font-family: 'JetBrains Mono', monospace; font-size: 10.2px; color: #CBD5E1; margin-top: 8px; }
    .a4-sheet.tpl-faang .r-sec-title { font-family: 'JetBrains Mono', monospace; font-size: 11.4px; font-weight: 700; text-transform: uppercase; color: var(--r-accent); border-bottom: 1px dashed #CBD5E1; padding-bottom: 2px; margin-top: 10px; margin-bottom: 6px; }
    .a4-sheet.tpl-faang .r-sec-title::before { content: '> '; opacity: 0.7; }
    .a4-sheet.tpl-faang .r-pill { font-family: 'JetBrains Mono', monospace; font-size: 9.8px; background: #EEF2FF; color: #312E81; border-color: #C7D2FE; }
    $css$,
    TRUE,
    7
),
(
    'swiss',
    'Swiss Grid Pro',
    'Swiss Grid',
    'fullbleed',
    '#dc2626',
    'Full-height crimson spine + Bauhaus typography',
    $css$
    .fb-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; }
    .fb-body { padding: 14px 34px 24px; flex: 1; display: flex; flex-direction: column; }
    .fb-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 6px; }
    .a4-sheet.tpl-swiss { border-left: 16px solid var(--r-accent); }
    .a4-sheet.tpl-swiss .fb-head { padding: 24px 34px 12px; border-bottom: 2px solid #0F172A; }
    .a4-sheet.tpl-swiss .r-name { font-family: 'Bricolage Grotesque', sans-serif; font-size: 32px; font-weight: 800; color: #0F172A; line-height: 1.0; letter-spacing: -0.03em; }
    .a4-sheet.tpl-swiss .r-role { font-size: 12.2px; font-weight: 800; color: var(--r-accent); margin-top: 4px; text-transform: uppercase; letter-spacing: 0.08em; }
    .a4-sheet.tpl-swiss .r-contact { font-size: 10.8px; color: #334155; margin-top: 6px; }
    .a4-sheet.tpl-swiss .r-sec-title { font-family: 'Bricolage Grotesque', sans-serif; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #0F172A; border-top: 2px solid #0F172A; padding-top: 4px; margin-top: 10px; margin-bottom: 5px; }
    $css$,
    TRUE,
    8
),
(
    'oxford',
    'Oxford Prestige',
    'Oxford Frame',
    'fullbleed',
    '#7c2d12',
    'Double-framed editorial crest + ivory masthead',
    $css$
    .fb-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 6px; }
    .a4-sheet.tpl-oxford { padding: 14px; background: #FFFFFF; }
    .ox-frame { border: 2px solid var(--r-accent); padding: 4px; min-height: 1094px; display: flex; flex-direction: column; }
    .ox-inner { border: 1px solid #D6D3D1; flex: 1; display: flex; flex-direction: column; }
    .a4-sheet.tpl-oxford .fb-head { background: #FAF8F5; padding: 18px 28px 14px; text-align: center; border-bottom: 1.5px solid var(--r-accent); }
    .a4-sheet.tpl-oxford .fb-body { padding: 14px 28px 18px; flex: 1; display: flex; flex-direction: column; }
    .a4-sheet.tpl-oxford .r-name { font-family: 'Playfair Display', Georgia, serif; font-size: 28px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #1C1917; }
    .a4-sheet.tpl-oxford .r-role { font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 13px; font-weight: 600; color: var(--r-accent); margin-top: 2px; }
    .a4-sheet.tpl-oxford .r-contact { justify-content: center; font-size: 10.5px; color: #44403C; margin-top: 6px; }
    .a4-sheet.tpl-oxford .r-sec-title { font-family: 'Playfair Display', Georgia, serif; font-size: 12.2px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; color: var(--r-accent); border-bottom: 1px solid #A8A29E; padding-bottom: 2px; margin-top: 9px; margin-bottom: 5px; }
    $css$,
    TRUE,
    9
),
(
    'wallstreet',
    'Wall Street Quant',
    'Wall Street',
    'fullbleed',
    '#0f172a',
    'Split IB header + executive KPI metric band',
    $css$
    .fb-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; }
    .fb-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 6px; }
    .a4-sheet.tpl-wallstreet .fb-head { background: #F8FAFC; border-top: 6px solid var(--r-accent); border-bottom: 2px solid #0F172A; padding: 20px 36px 14px; display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 12px; }
    .a4-sheet.tpl-wallstreet .fb-body { padding: 14px 36px 22px; flex: 1; display: flex; flex-direction: column; }
    .a4-sheet.tpl-wallstreet .r-name { font-family: 'Source Serif 4', Georgia, serif; font-size: 27px; font-weight: 700; color: #0F172A; line-height: 1.05; }
    .a4-sheet.tpl-wallstreet .r-role { font-size: 11.6px; font-weight: 700; color: var(--r-accent); margin-top: 3px; }
    .a4-sheet.tpl-wallstreet .r-contact { max-width: 280px; justify-content: flex-end; text-align: right; font-size: 10.2px; line-height: 1.38; color: #1E293B; }
    .ws-kpi-band { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 6px; padding: 6px 10px; background: #F1F5F9; border-radius: 5px; }
    .ws-kpi-band div { font-size: 10.6px; font-weight: 700; color: #0F172A; text-align: center; }
    .a4-sheet.tpl-wallstreet .r-sec-title { font-family: 'Source Serif 4', Georgia, serif; font-size: 11.8px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: #0F172A; border-bottom: 1.5px solid #0F172A; padding-bottom: 2px; margin-top: 8px; margin-bottom: 5px; }
    $css$,
    TRUE,
    10
)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    short_name = EXCLUDED.short_name,
    layout = EXCLUDED.layout,
    accent = EXCLUDED.accent,
    role_hint = EXCLUDED.role_hint,
    css = EXCLUDED.css,
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = NOW();

INSERT INTO public.resume_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES
    ('AGPRO-7417-01', 'Batch 1 Slot 1', '7417174025', 2, TRUE),
    ('AGPRO-7417-02', 'Batch 1 Slot 2', '7417174025', 2, TRUE),
    ('AGPRO-7417-03', 'Batch 1 Slot 3', '7417174025', 2, TRUE),
    ('AGPRO-7417-04', 'Batch 1 Slot 4', '7417174025', 2, TRUE),
    ('AGPRO-7417-05', 'Batch 1 Slot 5', '7417174025', 2, TRUE),
    ('AGPRO-7417-06', 'Batch 1 Slot 6', '7417174025', 2, TRUE),
    ('AGPRO-7417-07', 'Batch 1 Slot 7', '7417174025', 2, TRUE),
    ('AGPRO-7417-08', 'Batch 1 Slot 8', '7417174025', 2, TRUE),
    ('AGPRO-7417-09', 'Batch 1 Slot 9', '7417174025', 2, TRUE),
    ('AGPRO-7417-10', 'Batch 1 Slot 10', '7417174025', 2, TRUE)
ON CONFLICT (code) DO NOTHING;

CREATE OR REPLACE FUNCTION public.redeem_resume_pro_code(input_code TEXT, device_id TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_code TEXT := UPPER(TRIM(COALESCE(input_code, '')));
    v_dev  TEXT := LEFT(TRIM(COALESCE(device_id, '')), 80);
    v_rec  public.resume_pro_codes%ROWTYPE;
    v_new_used INT;
    v_tpls JSONB;
BEGIN
    IF char_length(v_code) < 6 OR char_length(v_dev) < 6 THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Enter a valid Unlock Code');
    END IF;

    SELECT * INTO v_rec
    FROM public.resume_pro_codes
    WHERE code = v_code
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Invalid Unlock Code. Check your WhatsApp reply from 7417174025.');
    END IF;

    IF NOT v_rec.is_active THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has been revoked.');
    END IF;

    IF v_rec.expires_at IS NOT NULL AND v_rec.expires_at < NOW() THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has expired.');
    END IF;

    IF v_dev = ANY(v_rec.device_fingerprints) THEN
        v_new_used := v_rec.used_count;
        UPDATE public.resume_pro_codes
        SET last_used_at = NOW()
        WHERE code = v_code;
    ELSE
        IF v_rec.used_count >= v_rec.max_uses THEN
            RETURN jsonb_build_object('ok', FALSE, 'error', 'Device limit reached for this code. WhatsApp 7417174025 for help.');
        END IF;
        v_new_used := v_rec.used_count + 1;
        UPDATE public.resume_pro_codes
        SET used_count = v_new_used,
            device_fingerprints = array_append(device_fingerprints, v_dev),
            last_used_at = NOW()
        WHERE code = v_code;
    END IF;

    SELECT COALESCE(
        jsonb_agg(
            jsonb_build_object(
                'id', id,
                'name', name,
                'short', short_name,
                'layout', layout,
                'accent', accent,
                'role', role_hint,
                'css', css
            ) ORDER BY sort_order
        ),
        '[]'::jsonb
    )
    INTO v_tpls
    FROM public.resume_pro_templates
    WHERE is_active = TRUE;

    RETURN jsonb_build_object(
        'ok', TRUE,
        'uses_left', GREATEST(0, v_rec.max_uses - v_new_used),
        'max_uses', v_rec.max_uses,
        'templates', v_tpls
    );
END;
$$;

GRANT EXECUTE ON FUNCTION public.redeem_resume_pro_code(TEXT, TEXT) TO anon, authenticated;

-- Admin Quick Commands (Run inside Supabase SQL Editor):
-- 1) Mint a new buyer code:
--    INSERT INTO public.resume_pro_codes (code, buyer_name, buyer_phone, max_uses) VALUES ('AGPRO-9102-A1', 'Rahul', '9876543210', 2);
-- 2) Revoke a leaked code (instantly blocks on next reload/render):
--    UPDATE public.resume_pro_codes SET is_active = FALSE WHERE code = 'AGPRO-7417-01';
-- 3) Disable a template globally:
--    UPDATE public.resume_pro_templates SET is_active = FALSE WHERE id = 'oxford';

-- ==========================================
-- 10. AURABIODATA DB-MANAGED PRO TEMPLATES & CODES
-- RLS is enabled with ZERO public SELECT/INSERT/UPDATE/DELETE policies.
-- Royal Pro CSS & buyer codes can ONLY be verified via SECURITY DEFINER RPC.
-- ==========================================
CREATE TABLE IF NOT EXISTS public.biodata_pro_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    layout TEXT NOT NULL CHECK (layout IN ('framed-ornate', 'masthead-royal', 'sidebar-royal', 'editorial-luxe')),
    accent TEXT NOT NULL,
    role_hint TEXT NOT NULL,
    css TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order INT NOT NULL DEFAULT 10,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.biodata_pro_codes (
    code TEXT PRIMARY KEY,
    buyer_name TEXT NOT NULL DEFAULT '',
    buyer_phone TEXT NOT NULL DEFAULT '',
    max_uses INT NOT NULL DEFAULT 2,
    used_count INT NOT NULL DEFAULT 0,
    device_fingerprints TEXT[] NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ
);

ALTER TABLE public.biodata_pro_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.biodata_pro_codes ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public read biodata pro templates" ON public.biodata_pro_templates;
DROP POLICY IF EXISTS "Public read biodata pro codes" ON public.biodata_pro_codes;

INSERT INTO public.biodata_pro_templates (id, name, short_name, layout, accent, role_hint, css, is_active, sort_order) VALUES
(
    'royal-mandala',
    'Royal Gold Mandala',
    'Gold Mandala',
    'framed-ornate',
    '#b45309',
    'Double champagne-gold filigree border with sacred crest',
    $css$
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
    .a4-sheet.tpl-royal-mandala .bio-ornate-outer { background: linear-gradient(180deg, #FFFDF7 0%, #FEF8EA 100%); }
    .a4-sheet.tpl-royal-mandala .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #451A03; line-height: 1.1; }
    .a4-sheet.tpl-royal-mandala .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: var(--r-accent); text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid rgba(180,83,9,0.4); padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    1
),
(
    'udaipur-maroon',
    'Udaipur Velvet Maroon',
    'Udaipur Maroon',
    'framed-ornate',
    '#7c1d2e',
    'Rajputana crimson & gold double-framed heirloom design',
    $css$
    .bio-ornate-outer { position: relative; min-height: 1122px; width: 100%; padding: 18px; display: flex; flex-direction: column; }
    .bio-ornate-inner { position: relative; flex: 1; border: 2px solid var(--r-accent); border-radius: 6px; padding: 6px; display: flex; flex-direction: column; }
    .bio-ornate-body { position: relative; flex: 1; border: 1px solid rgba(124,29,46,0.4); padding: 20px 28px 18px; display: flex; flex-direction: column; gap: 11px; }
    .bio-corner { position: absolute; width: 42px; height: 42px; color: var(--r-accent); opacity: 0.8; pointer-events: none; }
    .bio-corner.tl { top: 4px; left: 4px; }
    .bio-corner.tr { top: 4px; right: 4px; transform: scaleX(-1); }
    .bio-corner.bl { bottom: 4px; left: 4px; transform: scaleY(-1); }
    .bio-corner.br { bottom: 4px; right: 4px; transform: scale(-1, -1); }
    .bio-hero-row { display: flex; justify-content: space-between; align-items: center; gap: 18px; border-bottom: 1.5px solid rgba(124,29,46,0.3); padding-bottom: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid rgba(124,29,46,0.18); border-top: 3px solid var(--r-accent); border-radius: 8px; padding: 10px 13px; }
    .bio-contact-band { margin-top: auto; background: #7C1D2E; color: #FFF8F0; border-radius: 8px; padding: 11px 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-udaipur-maroon .bio-ornate-outer { background: #FFFBF8; border: 8px solid #7C1D2E; }
    .a4-sheet.tpl-udaipur-maroon .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #7C1D2E; line-height: 1.1; }
    .a4-sheet.tpl-udaipur-maroon .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #7C1D2E; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid rgba(124,29,46,0.35); padding-bottom: 3px; margin-bottom: 7px; }
    .a4-sheet.tpl-udaipur-maroon .bio-contact-band .b-val, .a4-sheet.tpl-udaipur-maroon .bio-contact-band .b-lbl { color: #FFF8F0 !important; }
    $css$,
    TRUE,
    2
),
(
    'pastel-floral',
    'Rose Petal Floral',
    'Rose Floral',
    'framed-ornate',
    '#be185d',
    'Soft blush botanical frame for modern graceful profiles',
    $css$
    .bio-ornate-outer { position: relative; min-height: 1122px; width: 100%; padding: 18px; display: flex; flex-direction: column; }
    .bio-ornate-inner { position: relative; flex: 1; border: 2px solid var(--r-accent); border-radius: 14px; padding: 6px; display: flex; flex-direction: column; }
    .bio-ornate-body { position: relative; flex: 1; border: 1px dashed rgba(190,24,93,0.45); border-radius: 10px; padding: 20px 28px 18px; display: flex; flex-direction: column; gap: 11px; }
    .bio-corner { position: absolute; width: 42px; height: 42px; color: var(--r-accent); opacity: 0.72; pointer-events: none; }
    .bio-corner.tl { top: 6px; left: 6px; }
    .bio-corner.tr { top: 6px; right: 6px; transform: scaleX(-1); }
    .bio-corner.bl { bottom: 6px; left: 6px; transform: scaleY(-1); }
    .bio-corner.br { bottom: 6px; right: 6px; transform: scale(-1, -1); }
    .bio-hero-row { display: flex; justify-content: space-between; align-items: center; gap: 18px; border-bottom: 1.5px solid rgba(190,24,93,0.25); padding-bottom: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: rgba(255,255,255,0.86); border: 1px solid #FBCFE8; border-radius: 10px; padding: 10px 13px; }
    .bio-contact-band { margin-top: auto; background: #FDF2F8; border: 1px solid #F9A8D4; border-radius: 10px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-pastel-floral .bio-ornate-outer { background: linear-gradient(160deg, #FFF5F8 0%, #FFFDFB 50%, #FDF2F8 100%); }
    .a4-sheet.tpl-pastel-floral .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #831843; line-height: 1.1; }
    .a4-sheet.tpl-pastel-floral .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #BE185D; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid #F9A8D4; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    3
),
(
    'jaipur-arch',
    'Jaipur Mughal Arch',
    'Jaipur Arch',
    'masthead-royal',
    '#881337',
    'Royal palace crimson masthead + portrait arch crest',
    $css$
    .bio-mh-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; background: #FFFDF9; }
    .bio-mh-top { padding: 22px 34px 18px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 18px; }
    .bio-mh-body { flex: 1; padding: 18px 34px 20px; display: flex; flex-direction: column; gap: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid #E7E5E4; border-left: 3.5px solid var(--r-accent); border-radius: 8px; padding: 10px 14px; }
    .bio-contact-band { margin-top: auto; background: #FAF5F0; border: 1px solid #E7E5E4; border-top: 2px solid var(--r-accent); border-radius: 8px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-jaipur-arch .bio-mh-top { background: linear-gradient(135deg, #6B0F26 0%, #881337 55%, #4C0519 100%); border-bottom: 4px solid #F59E0B; }
    .a4-sheet.tpl-jaipur-arch .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; }
    .a4-sheet.tpl-jaipur-arch .b-sacred { color: #FDE68A !important; }
    .a4-sheet.tpl-jaipur-arch .b-sub { color: #FECDD3 !important; }
    .a4-sheet.tpl-jaipur-arch .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #881337; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #FDE68A; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    4
),
(
    'kashi-saffron',
    'Shubh Saffron Crest',
    'Shubh Saffron',
    'masthead-royal',
    '#c2410c',
    'Auspicous deep vermilion header + marigold accent border',
    $css$
    .bio-mh-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; background: #FFFDF7; }
    .bio-mh-top { padding: 22px 34px 18px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 18px; }
    .bio-mh-body { flex: 1; padding: 18px 34px 20px; display: flex; flex-direction: column; gap: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid #FED7AA; border-left: 3.5px solid var(--r-accent); border-radius: 8px; padding: 10px 14px; }
    .bio-contact-band { margin-top: auto; background: #FFF7ED; border: 1px solid #FDBA74; border-radius: 8px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-kashi-saffron .bio-mh-top { background: linear-gradient(135deg, #9A3412 0%, #C2410C 55%, #7C2D12 100%); border-bottom: 4px solid #FBBF24; }
    .a4-sheet.tpl-kashi-saffron .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; }
    .a4-sheet.tpl-kashi-saffron .b-sacred { color: #FEF08A !important; }
    .a4-sheet.tpl-kashi-saffron .b-sub { color: #FFEDD5 !important; }
    .a4-sheet.tpl-kashi-saffron .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #C2410C; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #FED7AA; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    5
),
(
    'peacock-palace',
    'Peacock Heritage',
    'Peacock Teal',
    'masthead-royal',
    '#0f4c5c',
    'Royal peacock teal masthead with antique brass highlights',
    $css$
    .bio-mh-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; background: #FCFDFD; }
    .bio-mh-top { padding: 22px 34px 18px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 18px; }
    .bio-mh-body { flex: 1; padding: 18px 34px 20px; display: flex; flex-direction: column; gap: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid #CCFBF1; border-left: 3.5px solid var(--r-accent); border-radius: 8px; padding: 10px 14px; }
    .bio-contact-band { margin-top: auto; background: #F0FDFA; border: 1px solid #99F6E4; border-radius: 8px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-peacock-palace .bio-mh-top { background: linear-gradient(135deg, #0F4C5C 0%, #115E59 60%, #064E3B 100%); border-bottom: 4px solid #D97706; }
    .a4-sheet.tpl-peacock-palace .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; }
    .a4-sheet.tpl-peacock-palace .b-sacred { color: #FDE68A !important; }
    .a4-sheet.tpl-peacock-palace .b-sub { color: #CCFBF1 !important; }
    .a4-sheet.tpl-peacock-palace .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #0F4C5C; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #99F6E4; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    6
),
(
    'emerald-nizam',
    'Nizam Emerald Gold',
    'Emerald Gold',
    'sidebar-royal',
    '#065f46',
    'Deep jewel emerald left panel + gold-ring portrait',
    $css$
    .bio-sb-grid { display: grid; grid-template-columns: 266px 1fr; min-height: 1122px; width: 100%; }
    .bio-sb-aside { padding: 26px 20px; color: #F8FAFC; display: flex; flex-direction: column; gap: 14px; }
    .bio-sb-main { padding: 26px 30px; background: #FFFDF9; color: #1C1917; display: flex; flex-direction: column; gap: 12px; }
    .bio-sb-h { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.12em; color: #FDE68A; border-bottom: 1px solid rgba(255,255,255,0.2); padding-bottom: 4px; margin-bottom: 7px; }
    .bio-sb-row { font-size: 11px; line-height: 1.42; color: rgba(255,255,255,0.92); margin-bottom: 5px; }
    .bio-sb-row strong { color: #FDE68A; font-weight: 700; display: block; font-size: 9.6px; text-transform: uppercase; letter-spacing: 0.05em; }
    .a4-sheet.tpl-emerald-nizam .bio-sb-aside { background: linear-gradient(180deg, #064E3B 0%, #022C22 100%); border-right: 4px solid #D97706; }
    .a4-sheet.tpl-emerald-nizam .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; }
    .a4-sheet.tpl-emerald-nizam .b-sacred { color: #FDE68A !important; text-align: left !important; margin-bottom: 4px !important; }
    .a4-sheet.tpl-emerald-nizam .b-sub { color: #A7F3D0 !important; text-align: left !important; }
    .a4-sheet.tpl-emerald-nizam .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #065F46; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #D97706; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    7
),
(
    'midnight-sapphire',
    'Royal Navy & Gold',
    'Royal Sapphire',
    'sidebar-royal',
    '#1e3a8a',
    'Midnight sapphire left column + champagne gold accents',
    $css$
    .bio-sb-grid { display: grid; grid-template-columns: 266px 1fr; min-height: 1122px; width: 100%; }
    .bio-sb-aside { padding: 26px 20px; color: #F8FAFC; display: flex; flex-direction: column; gap: 14px; }
    .bio-sb-main { padding: 26px 30px; background: #FFFFFF; color: #0F172A; display: flex; flex-direction: column; gap: 12px; }
    .bio-sb-h { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.12em; color: #FCD34D; border-bottom: 1px solid rgba(255,255,255,0.2); padding-bottom: 4px; margin-bottom: 7px; }
    .bio-sb-row { font-size: 11px; line-height: 1.42; color: rgba(255,255,255,0.92); margin-bottom: 5px; }
    .bio-sb-row strong { color: #93C5FD; font-weight: 700; display: block; font-size: 9.6px; text-transform: uppercase; letter-spacing: 0.05em; }
    .a4-sheet.tpl-midnight-sapphire .bio-sb-aside { background: linear-gradient(180deg, #0F172A 0%, #1E3A8A 100%); border-right: 4px solid #F59E0B; }
    .a4-sheet.tpl-midnight-sapphire .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; }
    .a4-sheet.tpl-midnight-sapphire .b-sacred { color: #FCD34D !important; text-align: left !important; margin-bottom: 4px !important; }
    .a4-sheet.tpl-midnight-sapphire .b-sub { color: #BFDBFE !important; text-align: left !important; }
    .a4-sheet.tpl-midnight-sapphire .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #F59E0B; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    8
),
(
    'velvet-burgundy',
    'Burgundy Luxe Split',
    'Velvet Split',
    'sidebar-royal',
    '#6b122b',
    'Wine velvet sidebar + pearl cream typographic grid',
    $css$
    .bio-sb-grid { display: grid; grid-template-columns: 266px 1fr; min-height: 1122px; width: 100%; }
    .bio-sb-aside { padding: 26px 20px; color: #F8FAFC; display: flex; flex-direction: column; gap: 14px; }
    .bio-sb-main { padding: 26px 30px; background: #FFFDF9; color: #1C1917; display: flex; flex-direction: column; gap: 12px; }
    .bio-sb-h { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.12em; color: #FDE68A; border-bottom: 1px solid rgba(255,255,255,0.2); padding-bottom: 4px; margin-bottom: 7px; }
    .bio-sb-row { font-size: 11px; line-height: 1.42; color: rgba(255,255,255,0.92); margin-bottom: 5px; }
    .bio-sb-row strong { color: #FECDD3; font-weight: 700; display: block; font-size: 9.6px; text-transform: uppercase; letter-spacing: 0.05em; }
    .a4-sheet.tpl-velvet-burgundy .bio-sb-aside { background: linear-gradient(180deg, #581024 0%, #3B0716 100%); border-right: 4px solid #D97706; }
    .a4-sheet.tpl-velvet-burgundy .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; }
    .a4-sheet.tpl-velvet-burgundy .b-sacred { color: #FDE68A !important; text-align: left !important; margin-bottom: 4px !important; }
    .a4-sheet.tpl-velvet-burgundy .b-sub { color: #FECDD3 !important; text-align: left !important; }
    .a4-sheet.tpl-velvet-burgundy .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #6B122B; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #D97706; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    9
),
(
    'champagne-editorial',
    'Champagne Editorial',
    'Champagne Luxe',
    'editorial-luxe',
    '#92400e',
    'Vogue-inspired ivory magazine spread with serif elegance',
    $css$
    .bio-ed-wrap { min-height: 1122px; width: 100%; background: #FBF8F1; padding: 26px 36px; display: flex; flex-direction: column; gap: 14px; border-top: 10px solid var(--r-accent); border-bottom: 10px solid var(--r-accent); }
    .bio-ed-head { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 22px; padding-bottom: 14px; border-bottom: 2px solid #D6D3D1; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid #E7E5E4; border-radius: 6px; padding: 11px 15px; }
    .bio-contact-band { margin-top: auto; background: #FFFFFF; border: 1.5px solid var(--r-accent); border-radius: 6px; padding: 11px 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-champagne-editorial .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 33px; font-weight: 800; color: #1C1917; letter-spacing: -0.01em; line-height: 1.05; }
    .a4-sheet.tpl-champagne-editorial .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13.5px; font-weight: 800; color: #92400E; text-transform: uppercase; letter-spacing: 0.1em; border-bottom: 1.5px solid #92400E; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    10
),
(
    'banaras-silk',
    'Banarasi Gold Brocade',
    'Banarasi Silk',
    'framed-ornate',
    '#9a3412',
    'Warm silk-cream weave with crimson & antique gold frame',
    $css$
    .bio-ornate-outer { position: relative; min-height: 1122px; width: 100%; padding: 18px; display: flex; flex-direction: column; }
    .bio-ornate-inner { position: relative; flex: 1; border: 2px solid #D97706; border-radius: 6px; padding: 6px; display: flex; flex-direction: column; }
    .bio-ornate-body { position: relative; flex: 1; border: 1.5px solid rgba(154,52,18,0.48); padding: 20px 28px 18px; display: flex; flex-direction: column; gap: 11px; }
    .bio-corner { position: absolute; width: 42px; height: 42px; color: #B45309; opacity: 0.84; pointer-events: none; }
    .bio-corner.tl { top: 4px; left: 4px; }
    .bio-corner.tr { top: 4px; right: 4px; transform: scaleX(-1); }
    .bio-corner.bl { bottom: 4px; left: 4px; transform: scaleY(-1); }
    .bio-corner.br { bottom: 4px; right: 4px; transform: scale(-1, -1); }
    .bio-hero-row { display: flex; justify-content: space-between; align-items: center; gap: 18px; border-bottom: 1.5px solid rgba(180,83,9,0.38); padding-bottom: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: rgba(255,255,255,0.84); border: 1px solid #FDE68A; border-left: 3px solid #9A3412; border-radius: 8px; padding: 10px 13px; }
    .bio-contact-band { margin-top: auto; background: linear-gradient(90deg, #7C2D12 0%, #9A3412 100%); color: #FEF3C7; border-radius: 8px; padding: 11px 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-banaras-silk .bio-ornate-outer { background: linear-gradient(160deg, #FFFBF0 0%, #FEF3D9 100%); border: 8px solid #9A3412; }
    .a4-sheet.tpl-banaras-silk .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #7C2D12; line-height: 1.1; }
    .a4-sheet.tpl-banaras-silk .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #9A3412; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #F59E0B; padding-bottom: 3px; margin-bottom: 7px; }
    .a4-sheet.tpl-banaras-silk .bio-contact-band .b-val, .a4-sheet.tpl-banaras-silk .bio-contact-band .b-lbl, .a4-sheet.tpl-banaras-silk .bio-contact-band .b-sec-h { color: #FEF3C7 !important; border-color: rgba(254,243,199,0.35); }
    $css$,
    TRUE,
    11
),
(
    'jodhpur-royal',
    'Jodhpur Royal Indigo',
    'Jodhpur Indigo',
    'masthead-royal',
    '#1e40af',
    'Rajwada cobalt-indigo masthead + antique brass border',
    $css$
    .bio-mh-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; background: #FAFBFD; }
    .bio-mh-top { padding: 22px 34px 18px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 18px; }
    .bio-mh-body { flex: 1; padding: 18px 34px 20px; display: flex; flex-direction: column; gap: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid #DBEAFE; border-left: 3.5px solid var(--r-accent); border-radius: 8px; padding: 10px 14px; }
    .bio-contact-band { margin-top: auto; background: #EFF6FF; border: 1px solid #BFDBFE; border-top: 2px solid #1E40AF; border-radius: 8px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-jodhpur-royal .bio-mh-top { background: linear-gradient(135deg, #1E3A8A 0%, #1E40AF 55%, #172554 100%); border-bottom: 4px solid #F59E0B; }
    .a4-sheet.tpl-jodhpur-royal .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; }
    .a4-sheet.tpl-jodhpur-royal .b-sacred { color: #FDE68A !important; }
    .a4-sheet.tpl-jodhpur-royal .b-sub { color: #DBEAFE !important; }
    .a4-sheet.tpl-jodhpur-royal .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #1E40AF; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #BFDBFE; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    12
),
(
    'mysore-sandal',
    'Mysore Sandalwood Gold',
    'Mysore Sandal',
    'editorial-luxe',
    '#78350f',
    'Warm sandalwood ivory editorial spread with bronze serif trim',
    $css$
    .bio-ed-wrap { min-height: 1122px; width: 100%; background: #FAF3E8; padding: 26px 36px; display: flex; flex-direction: column; gap: 14px; border-top: 10px solid #78350F; border-bottom: 10px solid #78350F; }
    .bio-ed-head { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 22px; padding-bottom: 14px; border-bottom: 2px solid #D97706; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
    .bio-sec-card { background: #FFFDF9; border: 1px solid #E7D8C0; border-radius: 6px; padding: 11px 15px; }
    .bio-contact-band { margin-top: auto; background: #FFFDF9; border: 1.5px solid #78350F; border-radius: 6px; padding: 11px 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-mysore-sandal .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 33px; font-weight: 800; color: #451A03; letter-spacing: -0.01em; line-height: 1.05; }
    .a4-sheet.tpl-mysore-sandal .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13.5px; font-weight: 800; color: #78350F; text-transform: uppercase; letter-spacing: 0.1em; border-bottom: 1.5px solid #B45309; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    13
),
(
    'lotus-blush',
    'Lotus Ivory & Sage',
    'Lotus Sage',
    'framed-ornate',
    '#047857',
    'Botanical sage-emerald filigree frame on pearl ivory',
    $css$
    .bio-ornate-outer { position: relative; min-height: 1122px; width: 100%; padding: 18px; display: flex; flex-direction: column; }
    .bio-ornate-inner { position: relative; flex: 1; border: 2px solid var(--r-accent); border-radius: 14px; padding: 6px; display: flex; flex-direction: column; }
    .bio-ornate-body { position: relative; flex: 1; border: 1px dashed rgba(4,120,87,0.45); border-radius: 10px; padding: 20px 28px 18px; display: flex; flex-direction: column; gap: 11px; }
    .bio-corner { position: absolute; width: 42px; height: 42px; color: var(--r-accent); opacity: 0.76; pointer-events: none; }
    .bio-corner.tl { top: 6px; left: 6px; }
    .bio-corner.tr { top: 6px; right: 6px; transform: scaleX(-1); }
    .bio-corner.bl { bottom: 6px; left: 6px; transform: scaleY(-1); }
    .bio-corner.br { bottom: 6px; right: 6px; transform: scale(-1, -1); }
    .bio-hero-row { display: flex; justify-content: space-between; align-items: center; gap: 18px; border-bottom: 1.5px solid rgba(4,120,87,0.25); padding-bottom: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: rgba(255,255,255,0.9); border: 1px solid #A7F3D0; border-radius: 10px; padding: 10px 13px; }
    .bio-contact-band { margin-top: auto; background: #ECFDF5; border: 1px solid #6EE7B7; border-radius: 10px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-lotus-blush .bio-ornate-outer { background: linear-gradient(160deg, #F2FBF7 0%, #FFFDFB 50%, #ECFDF5 100%); }
    .a4-sheet.tpl-lotus-blush .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 29px; font-weight: 800; color: #064E3B; line-height: 1.1; }
    .a4-sheet.tpl-lotus-blush .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #047857; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid #6EE7B7; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    14
),
(
    'obsidian-gold',
    'Black Tie Gold Foil',
    'Black Tie Gold',
    'sidebar-royal',
    '#a16207',
    'Matte obsidian charcoal sidebar + 24k gold trim',
    $css$
    .bio-sb-grid { display: grid; grid-template-columns: 266px 1fr; min-height: 1122px; width: 100%; }
    .bio-sb-aside { padding: 26px 20px; color: #F8FAFC; display: flex; flex-direction: column; gap: 14px; }
    .bio-sb-main { padding: 26px 30px; background: #FFFDF9; color: #18181B; display: flex; flex-direction: column; gap: 12px; }
    .bio-sb-h { font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.12em; color: #FBBF24; border-bottom: 1px solid rgba(251,191,36,0.28); padding-bottom: 4px; margin-bottom: 7px; }
    .bio-sb-row { font-size: 11px; line-height: 1.42; color: rgba(255,255,255,0.92); margin-bottom: 5px; }
    .bio-sb-row strong { color: #FDE68A; font-weight: 700; display: block; font-size: 9.6px; text-transform: uppercase; letter-spacing: 0.05em; }
    .a4-sheet.tpl-obsidian-gold .bio-sb-aside { background: linear-gradient(180deg, #111113 0%, #27272A 100%); border-right: 4px solid #F59E0B; }
    .a4-sheet.tpl-obsidian-gold .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 24px; font-weight: 800; color: #FFFFFF; line-height: 1.12; }
    .a4-sheet.tpl-obsidian-gold .b-sacred { color: #FBBF24 !important; margin-bottom: 4px !important; }
    .a4-sheet.tpl-obsidian-gold .b-sub { color: #FDE68A !important; }
    .a4-sheet.tpl-obsidian-gold .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #92400E; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 2px solid #F59E0B; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    15
),
(
    'taj-pearl',
    'Taj Mahal Pearl Arch',
    'Taj Pearl',
    'masthead-royal',
    '#6d28d9',
    'Deep royal plum-amethyst masthead + champagne pearl frame',
    $css$
    .bio-mh-wrap { display: flex; flex-direction: column; min-height: 1122px; width: 100%; background: #FDFBFF; }
    .bio-mh-top { padding: 22px 34px 18px; color: #FFFFFF; display: flex; justify-content: space-between; align-items: center; gap: 18px; }
    .bio-mh-body { flex: 1; padding: 18px 34px 20px; display: flex; flex-direction: column; gap: 12px; }
    .bio-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .bio-sec-card { background: #FFFFFF; border: 1px solid #E9D5FF; border-left: 3.5px solid var(--r-accent); border-radius: 8px; padding: 10px 14px; }
    .bio-contact-band { margin-top: auto; background: #FAF5FF; border: 1px solid #D8B4FE; border-top: 2px solid #6D28D9; border-radius: 8px; padding: 10px 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
    .a4-sheet.tpl-taj-pearl .bio-mh-top { background: linear-gradient(135deg, #3B0764 0%, #581C87 60%, #4C1D95 100%); border-bottom: 4px solid #F59E0B; }
    .a4-sheet.tpl-taj-pearl .b-name { font-family: 'Playfair Display', Georgia, serif; font-size: 30px; font-weight: 800; color: #FFFFFF; }
    .a4-sheet.tpl-taj-pearl .b-sacred { color: #FDE68A !important; }
    .a4-sheet.tpl-taj-pearl .b-sub { color: #E9D5FF !important; }
    .a4-sheet.tpl-taj-pearl .b-sec-h { font-family: 'Playfair Display', Georgia, serif; font-size: 13px; font-weight: 800; color: #6D28D9; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1.5px solid #D8B4FE; padding-bottom: 3px; margin-bottom: 7px; }
    $css$,
    TRUE,
    16
)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    short_name = EXCLUDED.short_name,
    layout = EXCLUDED.layout,
    accent = EXCLUDED.accent,
    role_hint = EXCLUDED.role_hint,
    css = EXCLUDED.css,
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = NOW();

INSERT INTO public.biodata_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES
    ('AGBIO-7417-01', 'Biodata Slot 1', '7417174025', 2, TRUE),
    ('AGBIO-7417-02', 'Biodata Slot 2', '7417174025', 2, TRUE),
    ('AGBIO-7417-03', 'Biodata Slot 3', '7417174025', 2, TRUE),
    ('AGBIO-7417-04', 'Biodata Slot 4', '7417174025', 2, TRUE),
    ('AGBIO-7417-05', 'Biodata Slot 5', '7417174025', 2, TRUE),
    ('AGBIO-7417-06', 'Biodata Slot 6', '7417174025', 2, TRUE),
    ('AGBIO-7417-07', 'Biodata Slot 7', '7417174025', 2, TRUE),
    ('AGBIO-7417-08', 'Biodata Slot 8', '7417174025', 2, TRUE),
    ('AGBIO-7417-09', 'Biodata Slot 9', '7417174025', 2, TRUE),
    ('AGBIO-7417-10', 'Biodata Slot 10', '7417174025', 2, TRUE)
ON CONFLICT (code) DO NOTHING;

CREATE OR REPLACE FUNCTION public.redeem_biodata_pro_code(input_code TEXT, device_id TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_code TEXT := UPPER(TRIM(COALESCE(input_code, '')));
    v_dev  TEXT := LEFT(TRIM(COALESCE(device_id, '')), 80);
    v_rec  public.biodata_pro_codes%ROWTYPE;
    v_new_used INT;
    v_tpls JSONB;
BEGIN
    IF char_length(v_code) < 6 OR char_length(v_dev) < 6 THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Enter a valid Unlock Code');
    END IF;

    SELECT * INTO v_rec
    FROM public.biodata_pro_codes
    WHERE code = v_code
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Invalid Unlock Code. Check your WhatsApp reply from 7417174025.');
    END IF;

    IF NOT v_rec.is_active THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has been revoked.');
    END IF;

    IF v_rec.expires_at IS NOT NULL AND v_rec.expires_at < NOW() THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has expired.');
    END IF;

    IF v_dev = ANY(v_rec.device_fingerprints) THEN
        v_new_used := v_rec.used_count;
        UPDATE public.biodata_pro_codes
        SET last_used_at = NOW()
        WHERE code = v_code;
    ELSE
        IF v_rec.used_count >= v_rec.max_uses THEN
            RETURN jsonb_build_object('ok', FALSE, 'error', 'Device limit reached for this code. WhatsApp 7417174025 for help.');
        END IF;
        v_new_used := v_rec.used_count + 1;
        UPDATE public.biodata_pro_codes
        SET used_count = v_new_used,
            device_fingerprints = array_append(device_fingerprints, v_dev),
            last_used_at = NOW()
        WHERE code = v_code;
    END IF;

    SELECT COALESCE(
        jsonb_agg(
            jsonb_build_object(
                'id', id,
                'name', name,
                'short', short_name,
                'layout', layout,
                'accent', accent,
                'role', role_hint,
                'css', css
            ) ORDER BY sort_order
        ),
        '[]'::jsonb
    )
    INTO v_tpls
    FROM public.biodata_pro_templates
    WHERE is_active = TRUE;

    RETURN jsonb_build_object(
        'ok', TRUE,
        'uses_left', GREATEST(0, v_rec.max_uses - v_new_used),
        'max_uses', v_rec.max_uses,
        'templates', v_tpls
    );
END;
$$;

GRANT EXECUTE ON FUNCTION public.redeem_biodata_pro_code(TEXT, TEXT) TO anon, authenticated;

-- Admin Quick Commands for AuraBiodata:
-- 1) Mint a new buyer code:
--    INSERT INTO public.biodata_pro_codes (code, buyer_name, buyer_phone, max_uses) VALUES ('AGBIO-9102-A1', 'Priya Family', '9876543210', 2);
-- 2) Revoke a leaked code:
--    UPDATE public.biodata_pro_codes SET is_active = FALSE WHERE code = 'AGBIO-7417-01';
-- 3) Disable a template globally:
--    UPDATE public.biodata_pro_templates SET is_active = FALSE WHERE id = 'pastel-floral';

-- =========================================================================
-- AURAINVITE PRO (DB-Gated E-Invite Templates & Unlock Codes for /invite)
-- Run this snippet in Supabase Dashboard -> SQL Editor
-- =========================================================================

CREATE TABLE IF NOT EXISTS public.invite_pro_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    layout TEXT NOT NULL,
    accent TEXT NOT NULL,
    role_hint TEXT NOT NULL,
    css TEXT NOT NULL,
    theme_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    sort_order INT NOT NULL DEFAULT 10,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.invite_pro_codes (
    code TEXT PRIMARY KEY,
    buyer_name TEXT NOT NULL DEFAULT '',
    buyer_phone TEXT NOT NULL DEFAULT '7417174025',
    max_uses INT NOT NULL DEFAULT 2,
    used_count INT NOT NULL DEFAULT 0,
    device_fingerprints TEXT[] NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ NULL
);

ALTER TABLE public.invite_pro_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.invite_pro_codes ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.invite_pro_templates FROM anon, authenticated;
REVOKE ALL ON public.invite_pro_codes FROM anon, authenticated;

INSERT INTO public.invite_pro_templates (id, name, short_name, layout, accent, role_hint, css, theme_json, sort_order, is_active) VALUES
('royal-barat', 'Royal Baraat Gold', 'Baraat Gold', 'arch-royal', '#7C1D2E', 'Double gold palace frame with crimson filigree & mandala header',
$$.invite-sheet.tpl-royal-barat { background: linear-gradient(170deg, #FFFDF7 0%, #FEF6E4 100%); color: #1C1917; }
.invite-sheet.tpl-royal-barat .inv-outer { border: 6px solid #B45309; border-radius: 18px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-royal-barat .inv-inner { border: 1.5px solid rgba(124,29,46,0.45); border-radius: 12px; padding: 26px 24px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-royal-barat .inv-corner { color: #B45309; }
.invite-sheet.tpl-royal-barat .inv-sacred { font-size: 13.5px; font-weight: 800; color: #B45309; letter-spacing: 0.08em; }
.invite-sheet.tpl-royal-barat .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #7C1D2E; }
.invite-sheet.tpl-royal-barat .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #7C1D2E; line-height: 1.12; }
.invite-sheet.tpl-royal-barat .inv-card-box { background: rgba(255,255,255,0.85); border: 1px solid #E7D5B0; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-royal-barat .inv-itin-row { background: #FDF2F4; border: 1px solid #F3D1D8; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#FFFDF7","bg2":"#FEF6E4","border":"#B45309","innerBorder":"#7C1D2E","accent":"#7C1D2E","text":"#1C1917","muted":"#57534E","sacred":"#B45309","pillBg":"#FDF2F4","dark":false,"style":"arch-royal"}'::jsonb, 1, TRUE),

('jaipur-jharokha', 'Jaipur Palace Jharokha', 'Jaipur Jharokha', 'palace-frame', '#881337', 'Regal Rajputana rose-crimson arch crown + antique gold crest',
$$.invite-sheet.tpl-jaipur-jharokha { background: #FFFBF8; color: #1C1917; padding: 0 !important; overflow: hidden; }
.invite-sheet.tpl-jaipur-jharokha .inv-palace-top { background: linear-gradient(135deg, #6B0F26 0%, #881337 58%, #4C0519 100%); color: #FFFFFF; padding: 26px 26px 22px; text-align: center; border-bottom: 5px solid #D97706; }
.invite-sheet.tpl-jaipur-jharokha .inv-sacred { font-size: 13.5px; font-weight: 800; color: #FDE68A; letter-spacing: 0.08em; margin-bottom: 6px; }
.invite-sheet.tpl-jaipur-jharokha .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #FECDD3; }
.invite-sheet.tpl-jaipur-jharokha .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FFFFFF; line-height: 1.12; margin-top: 4px; }
.invite-sheet.tpl-jaipur-jharokha .inv-palace-body { padding: 20px 26px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 13px; flex: 1; justify-content: space-between; }
.invite-sheet.tpl-jaipur-jharokha .inv-card-box { background: #FFFFFF; border: 1px solid #F3D1D8; border-top: 3px solid #881337; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-jaipur-jharokha .inv-itin-row { background: #FFF1F2; border: 1px solid #FECDD3; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#FFFBF8","bg2":"#FCE7F3","headerBg":"#881337","headerText":"#FFFFFF","border":"#D97706","innerBorder":"#881337","accent":"#881337","text":"#1C1917","muted":"#6B7280","sacred":"#FDE68A","pillBg":"#FFF1F2","dark":false,"style":"palace-frame"}'::jsonb, 2, TRUE),

('banarasi-crimson', 'Banarasi Brocade Silk', 'Banarasi Silk', 'brocade-double', '#991B1B', 'Heritage warm silk weave bordered in sindoor red & 24k brass',
$$.invite-sheet.tpl-banarasi-crimson { background: linear-gradient(160deg, #FFFBF0 0%, #FEF3C7 100%); color: #451A03; }
.invite-sheet.tpl-banarasi-crimson .inv-outer { border: 8px solid #991B1B; border-radius: 14px; padding: 7px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-banarasi-crimson .inv-inner { border: 2px solid #D97706; border-radius: 8px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-banarasi-crimson .inv-corner { color: #991B1B; }
.invite-sheet.tpl-banarasi-crimson .inv-sacred { font-size: 13.5px; font-weight: 800; color: #B45309; }
.invite-sheet.tpl-banarasi-crimson .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #991B1B; }
.invite-sheet.tpl-banarasi-crimson .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-weight: 800; color: #7F1D1D; line-height: 1.12; }
.invite-sheet.tpl-banarasi-crimson .inv-card-box { background: rgba(255,255,255,0.86); border: 1.5px solid #FCD34D; border-radius: 10px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-banarasi-crimson .inv-itin-row { background: #FEF3C7; border: 1px solid #F59E0B; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#FFFBF0","bg2":"#FEF3C7","border":"#991B1B","innerBorder":"#D97706","accent":"#991B1B","text":"#451A03","muted":"#78350F","sacred":"#B45309","pillBg":"#FEF3C7","dark":false,"style":"brocade-double"}'::jsonb, 3, TRUE),

('emerald-nikah', 'Emerald Nizam Nikah', 'Emerald Nikah', 'arch-royal', '#064E3B', 'Jewel-emerald sanctuary with warm champagne gold calligraphy accents',
$$.invite-sheet.tpl-emerald-nikah { background: linear-gradient(175deg, #F7FCF9 0%, #ECFDF5 100%); color: #064E3B; }
.invite-sheet.tpl-emerald-nikah .inv-outer { border: 6px solid #064E3B; border-radius: 20px; padding: 7px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-emerald-nikah .inv-inner { border: 1.5px solid #D97706; border-radius: 14px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-emerald-nikah .inv-corner { color: #D97706; }
.invite-sheet.tpl-emerald-nikah .inv-sacred { font-size: 14px; font-weight: 800; color: #B45309; }
.invite-sheet.tpl-emerald-nikah .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #065F46; }
.invite-sheet.tpl-emerald-nikah .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-weight: 800; color: #064E3B; line-height: 1.12; }
.invite-sheet.tpl-emerald-nikah .inv-card-box { background: rgba(255,255,255,0.92); border: 1px solid #A7F3D0; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-emerald-nikah .inv-itin-row { background: #ECFDF5; border: 1px solid #6EE7B7; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#F7FCF9","bg2":"#ECFDF5","headerBg":"#064E3B","headerText":"#FFFFFF","border":"#064E3B","innerBorder":"#D97706","accent":"#064E3B","text":"#064E3B","muted":"#374151","sacred":"#B45309","pillBg":"#ECFDF5","dark":false,"style":"arch-royal"}'::jsonb, 4, TRUE),

('pastel-peony', 'Pastel Peony Blush', 'Pastel Peony', 'floral-editorial', '#9D174D', 'Romantic rose-blush botanical suite for modern engagements & weddings',
$$.invite-sheet.tpl-pastel-peony { background: linear-gradient(160deg, #FFF5F8 0%, #FFFFFF 55%, #FDF2F8 100%); color: #500724; }
.invite-sheet.tpl-pastel-peony .inv-outer { border: 3px solid #F472B6; border-radius: 24px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-pastel-peony .inv-inner { border: 1.5px dashed #DB2777; border-radius: 18px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-pastel-peony .inv-corner { color: #DB2777; }
.invite-sheet.tpl-pastel-peony .inv-sacred { font-size: 13px; font-weight: 800; color: #BE185D; }
.invite-sheet.tpl-pastel-peony .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #9D174D; }
.invite-sheet.tpl-pastel-peony .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-style: italic; font-weight: 700; color: #831843; line-height: 1.12; }
.invite-sheet.tpl-pastel-peony .inv-card-box { background: rgba(255,255,255,0.92); border: 1px solid #FBCFE8; border-radius: 14px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-pastel-peony .inv-itin-row { background: #FCE7F3; border: 1px solid #F9A8D4; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#FFF5F8","bg2":"#FDF2F8","border":"#DB2777","innerBorder":"#F472B6","accent":"#9D174D","text":"#500724","muted":"#831843","sacred":"#BE185D","pillBg":"#FCE7F3","dark":false,"style":"floral-editorial"}'::jsonb, 5, TRUE),

('midnight-gala', 'Midnight Starlight Gala', 'Midnight Gala', 'dark-luxury', '#0F172A', 'Evening cocktail & reception card in deep midnight navy & gold foil',
$$.invite-sheet.tpl-midnight-gala { background: radial-gradient(circle at 50% 18%, #1E293B 0%, #090D16 100%); color: #F8FAFC; }
.invite-sheet.tpl-midnight-gala .inv-outer { border: 3px solid #F59E0B; border-radius: 20px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-midnight-gala .inv-inner { border: 1px solid rgba(251,191,36,0.45); border-radius: 14px; padding: 26px 24px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-midnight-gala .inv-corner { color: #FBBF24; }
.invite-sheet.tpl-midnight-gala .inv-sacred { font-size: 13px; font-weight: 800; color: #FCD34D; }
.invite-sheet.tpl-midnight-gala .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.2em; text-transform: uppercase; color: #93C5FD; }
.invite-sheet.tpl-midnight-gala .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FDE68A; line-height: 1.12; }
.invite-sheet.tpl-midnight-gala .inv-muted { color: #CBD5E1 !important; }
.invite-sheet.tpl-midnight-gala .inv-card-box { background: rgba(255,255,255,0.06); border: 1px solid rgba(251,191,36,0.35); border-radius: 12px; padding: 12px 16px; width: 100%; color: #F8FAFC; }
.invite-sheet.tpl-midnight-gala .inv-itin-row { background: rgba(255,255,255,0.07); border: 1px solid rgba(251,191,36,0.28); border-radius: 9px; padding: 7px 11px; color: #F8FAFC; }$$,
'{"bg1":"#0B1120","bg2":"#1E293B","border":"#F59E0B","innerBorder":"#FCD34D","accent":"#FBBF24","text":"#F8FAFC","muted":"#CBD5E1","sacred":"#FCD34D","pillBg":"rgba(255,255,255,0.08)","dark":true,"style":"dark-luxury"}'::jsonb, 6, TRUE),

('haldi-sunburst', 'Marigold Haldi Sunburst', 'Haldi Sunburst', 'festive-arch', '#B45309', 'Vibrant turmeric marigold canopy card for Haldi & Sangeet mornings',
$$.invite-sheet.tpl-haldi-sunburst { background: linear-gradient(170deg, #FFFBEB 0%, #FEF3C7 100%); color: #451A03; padding: 0 !important; overflow: hidden; }
.invite-sheet.tpl-haldi-sunburst .inv-palace-top { background: linear-gradient(135deg, #D97706 0%, #F59E0B 60%, #B45309 100%); color: #FFFFFF; padding: 24px 26px 20px; text-align: center; border-bottom: 5px solid #7C2D12; }
.invite-sheet.tpl-haldi-sunburst .inv-sacred { font-size: 13.5px; font-weight: 800; color: #FEF08A; margin-bottom: 5px; }
.invite-sheet.tpl-haldi-sunburst .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #FFFBEB; }
.invite-sheet.tpl-haldi-sunburst .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FFFFFF; line-height: 1.12; margin-top: 4px; }
.invite-sheet.tpl-haldi-sunburst .inv-palace-body { padding: 20px 26px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 13px; flex: 1; justify-content: space-between; }
.invite-sheet.tpl-haldi-sunburst .inv-card-box { background: rgba(255,255,255,0.9); border: 1.5px solid #FBBF24; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-haldi-sunburst .inv-itin-row { background: #FEF3C7; border: 1px solid #F59E0B; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#FFFBEB","bg2":"#FEF3C7","headerBg":"#D97706","headerText":"#FFFFFF","border":"#B45309","innerBorder":"#F59E0B","accent":"#B45309","text":"#451A03","muted":"#78350F","sacred":"#FEF08A","pillBg":"#FEF3C7","dark":false,"style":"festive-arch"}'::jsonb, 7, TRUE),

('mehendi-botanical', 'Mehendi Botanical Grove', 'Mehendi Grove', 'floral-editorial', '#166534', 'Leafy garden sage & henna green motif tailored for Mehendi celebrations',
$$.invite-sheet.tpl-mehendi-botanical { background: linear-gradient(170deg, #F4FBF6 0%, #DCFCE7 100%); color: #14532D; }
.invite-sheet.tpl-mehendi-botanical .inv-outer { border: 4px solid #166534; border-radius: 22px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-mehendi-botanical .inv-inner { border: 1.5px dashed #15803D; border-radius: 16px; padding: 24px 22px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-mehendi-botanical .inv-corner { color: #15803D; }
.invite-sheet.tpl-mehendi-botanical .inv-sacred { font-size: 13px; font-weight: 800; color: #15803D; }
.invite-sheet.tpl-mehendi-botanical .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #166534; }
.invite-sheet.tpl-mehendi-botanical .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 35px; font-weight: 800; color: #14532D; line-height: 1.12; }
.invite-sheet.tpl-mehendi-botanical .inv-card-box { background: rgba(255,255,255,0.92); border: 1px solid #86EFAC; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-mehendi-botanical .inv-itin-row { background: #DCFCE7; border: 1px solid #4ADE80; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#F4FBF6","bg2":"#DCFCE7","border":"#166534","innerBorder":"#15803D","accent":"#166534","text":"#14532D","muted":"#3F6212","sacred":"#15803D","pillBg":"#DCFCE7","dark":false,"style":"floral-editorial"}'::jsonb, 8, TRUE),

('griha-pravesh-gold', 'Griha Pravesh Kalash', 'Griha Pravesh', 'palace-frame', '#C2410C', 'Auspicious vermilion & brass Kalash palette for housewarmings & pujas',
$$.invite-sheet.tpl-griha-pravesh-gold { background: #FFF9F2; color: #431407; padding: 0 !important; overflow: hidden; }
.invite-sheet.tpl-griha-pravesh-gold .inv-palace-top { background: linear-gradient(135deg, #9A3412 0%, #C2410C 58%, #7C2D12 100%); color: #FFFFFF; padding: 24px 26px 20px; text-align: center; border-bottom: 5px solid #F59E0B; }
.invite-sheet.tpl-griha-pravesh-gold .inv-sacred { font-size: 13.5px; font-weight: 800; color: #FDE68A; margin-bottom: 5px; }
.invite-sheet.tpl-griha-pravesh-gold .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.18em; text-transform: uppercase; color: #FED7AA; }
.invite-sheet.tpl-griha-pravesh-gold .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 34px; font-weight: 800; color: #FFFFFF; line-height: 1.12; margin-top: 4px; }
.invite-sheet.tpl-griha-pravesh-gold .inv-palace-body { padding: 20px 26px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 13px; flex: 1; justify-content: space-between; }
.invite-sheet.tpl-griha-pravesh-gold .inv-card-box { background: #FFFFFF; border: 1px solid #FDBA74; border-top: 3px solid #C2410C; border-radius: 12px; padding: 12px 16px; width: 100%; }
.invite-sheet.tpl-griha-pravesh-gold .inv-itin-row { background: #FFEDD5; border: 1px solid #FDBA74; border-radius: 9px; padding: 7px 11px; }$$,
'{"bg1":"#FFF9F2","bg2":"#FFEDD5","headerBg":"#C2410C","headerText":"#FFFFFF","border":"#D97706","innerBorder":"#C2410C","accent":"#C2410C","text":"#431407","muted":"#7C2D12","sacred":"#FDE68A","pillBg":"#FFEDD5","dark":false,"style":"palace-frame"}'::jsonb, 9, TRUE),

('velvet-reception', 'Velvet Burgundy Gala', 'Velvet Gala', 'dark-luxury', '#4C0519', 'Opulent wine-velvet backdrop with luminous rose-gold reception typography',
$$.invite-sheet.tpl-velvet-reception { background: radial-gradient(circle at 50% 20%, #6B0F26 0%, #2D0614 100%); color: #FFF8F1; }
.invite-sheet.tpl-velvet-reception .inv-outer { border: 4px solid #F59E0B; border-radius: 18px; padding: 8px; min-height: 760px; display: flex; flex-direction: column; position: relative; }
.invite-sheet.tpl-velvet-reception .inv-inner { border: 1px solid rgba(253,230,138,0.45); border-radius: 12px; padding: 26px 24px; flex: 1; display: flex; flex-direction: column; align-items: center; text-align: center; justify-content: space-between; position: relative; }
.invite-sheet.tpl-velvet-reception .inv-corner { color: #FBBF24; }
.invite-sheet.tpl-velvet-reception .inv-sacred { font-size: 13px; font-weight: 800; color: #FDE68A; }
.invite-sheet.tpl-velvet-reception .inv-kicker { font-size: 10.5px; font-weight: 800; letter-spacing: 0.2em; text-transform: uppercase; color: #FBCFE8; }
.invite-sheet.tpl-velvet-reception .inv-names { font-family: 'Playfair Display', Georgia, serif; font-size: 36px; font-weight: 800; color: #FDE68A; line-height: 1.12; }
.invite-sheet.tpl-velvet-reception .inv-muted { color: #FCE7F3 !important; }
.invite-sheet.tpl-velvet-reception .inv-card-box { background: rgba(255,255,255,0.07); border: 1px solid rgba(253,230,138,0.34); border-radius: 12px; padding: 12px 16px; width: 100%; color: #FFF8F1; }
.invite-sheet.tpl-velvet-reception .inv-itin-row { background: rgba(255,255,255,0.08); border: 1px solid rgba(253,230,138,0.28); border-radius: 9px; padding: 7px 11px; color: #FFF8F1; }$$,
'{"bg1":"#2D0614","bg2":"#4C0519","border":"#F59E0B","innerBorder":"#FDE68A","accent":"#FBBF24","text":"#FFF8F1","muted":"#FBCFE8","sacred":"#FDE68A","pillBg":"rgba(255,255,255,0.08)","dark":true,"style":"dark-luxury"}'::jsonb, 10, TRUE)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    short_name = EXCLUDED.short_name,
    layout = EXCLUDED.layout,
    accent = EXCLUDED.accent,
    role_hint = EXCLUDED.role_hint,
    css = EXCLUDED.css,
    theme_json = EXCLUDED.theme_json,
    sort_order = EXCLUDED.sort_order,
    is_active = EXCLUDED.is_active;

INSERT INTO public.invite_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES
('AGINV-7417-01', 'Invite Slot 1', '7417174025', 2, TRUE),
('AGINV-7417-02', 'Invite Slot 2', '7417174025', 2, TRUE),
('AGINV-7417-03', 'Invite Slot 3', '7417174025', 2, TRUE),
('AGINV-7417-04', 'Invite Slot 4', '7417174025', 2, TRUE),
('AGINV-7417-05', 'Invite Slot 5', '7417174025', 2, TRUE),
('AGINV-7417-06', 'Invite Slot 6', '7417174025', 2, TRUE),
('AGINV-7417-07', 'Invite Slot 7', '7417174025', 2, TRUE),
('AGINV-7417-08', 'Invite Slot 8', '7417174025', 2, TRUE),
('AGINV-7417-09', 'Invite Slot 9', '7417174025', 2, TRUE),
('AGINV-7417-10', 'Invite Slot 10', '7417174025', 2, TRUE)
ON CONFLICT (code) DO NOTHING;

CREATE OR REPLACE FUNCTION public.redeem_invite_pro_code(
    input_code TEXT,
    device_id TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_code TEXT := UPPER(TRIM(COALESCE(input_code, '')));
    v_dev  TEXT := LEFT(TRIM(COALESCE(device_id, '')), 80);
    v_rec  public.invite_pro_codes%ROWTYPE;
    v_new_used INT;
    v_tpls JSONB;
BEGIN
    IF char_length(v_code) < 6 OR char_length(v_dev) < 6 THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Enter a valid Unlock Code');
    END IF;

    SELECT * INTO v_rec
    FROM public.invite_pro_codes
    WHERE code = v_code
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Invalid Unlock Code. Check your WhatsApp reply from 7417174025.');
    END IF;

    IF NOT v_rec.is_active THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has been revoked.');
    END IF;

    IF v_rec.expires_at IS NOT NULL AND v_rec.expires_at < NOW() THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has expired.');
    END IF;

    IF v_dev = ANY(v_rec.device_fingerprints) THEN
        v_new_used := v_rec.used_count;
        UPDATE public.invite_pro_codes
        SET last_used_at = NOW()
        WHERE code = v_code;
    ELSE
        IF v_rec.used_count >= v_rec.max_uses THEN
            RETURN jsonb_build_object('ok', FALSE, 'error', 'Device limit reached for this code. WhatsApp 7417174025 for help.');
        END IF;
        v_new_used := v_rec.used_count + 1;
        UPDATE public.invite_pro_codes
        SET used_count = v_new_used,
            device_fingerprints = array_append(device_fingerprints, v_dev),
            last_used_at = NOW()
        WHERE code = v_code;
    END IF;

    SELECT COALESCE(
        jsonb_agg(
            jsonb_build_object(
                'id', id,
                'name', name,
                'short', short_name,
                'layout', layout,
                'accent', accent,
                'role', role_hint,
                'css', css,
                'theme', theme_json
            ) ORDER BY sort_order
        ),
        '[]'::jsonb
    )
    INTO v_tpls
    FROM public.invite_pro_templates
    WHERE is_active = TRUE;

    RETURN jsonb_build_object(
        'ok', TRUE,
        'uses_left', GREATEST(0, v_rec.max_uses - v_new_used),
        'max_uses', v_rec.max_uses,
        'templates', v_tpls
    );
END;
$$;

GRANT EXECUTE ON FUNCTION public.redeem_invite_pro_code(TEXT, TEXT) TO anon, authenticated;


-- =========================================================================
-- AURAINVOICE PRO (DB-Gated Invoice/GST Templates & Unlock Codes for /invoice)
-- Run this snippet in Supabase Dashboard -> SQL Editor
-- =========================================================================

CREATE TABLE IF NOT EXISTS public.invoice_pro_templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    layout TEXT NOT NULL,
    accent TEXT NOT NULL,
    role_hint TEXT NOT NULL,
    css TEXT NOT NULL,
    sort_order INT NOT NULL DEFAULT 10,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.invoice_pro_codes (
    code TEXT PRIMARY KEY,
    buyer_name TEXT NOT NULL DEFAULT '',
    buyer_phone TEXT NOT NULL DEFAULT '7417174025',
    max_uses INT NOT NULL DEFAULT 2,
    used_count INT NOT NULL DEFAULT 0,
    device_fingerprints TEXT[] NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ NULL
);

ALTER TABLE public.invoice_pro_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.invoice_pro_codes ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.invoice_pro_templates FROM anon, authenticated;
REVOKE ALL ON public.invoice_pro_codes FROM anon, authenticated;

INSERT INTO public.invoice_pro_templates (id, name, short_name, layout, accent, role_hint, css, sort_order, is_active) VALUES
('exec-navy-gold', 'Executive Navy & Gold', 'Navy Gold', 'banner-pro', '#1E3A8A', 'Commanding navy corporate masthead with 24k gold trim & stamp seal',
$$.inv-sheet.tpl-exec-navy-gold { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-exec-navy-gold .inv-ban-head { background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%); color: #FFFFFF; border-bottom: 5px solid #D97706; }
.inv-sheet.tpl-exec-navy-gold .inv-doc-type { color: #FDE68A; }
.inv-sheet.tpl-exec-navy-gold .inv-table th { background: #EFF6FF; color: #1E3A8A; border-bottom-color: #93C5FD; }
.inv-sheet.tpl-exec-navy-gold .inv-grand-row { border-top-color: #1E3A8A; color: #1E3A8A; }
.inv-sheet.tpl-exec-navy-gold .inv-stamp { border-color: #1E3A8A; color: #1E3A8A; }$$, 1, TRUE),

('obsidian-agency', 'Obsidian Studio Pro', 'Obsidian Agency', 'banner-pro', '#0F172A', 'Sleek agency charcoal banner built for UI studios, developers & SaaS',
$$.inv-sheet.tpl-obsidian-agency { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-obsidian-agency .inv-ban-head { background: linear-gradient(135deg, #090D16 0%, #1E293B 100%); color: #F8FAFC; border-bottom: 4px solid #38BDF8; }
.inv-sheet.tpl-obsidian-agency .inv-doc-type { color: #38BDF8; }
.inv-sheet.tpl-obsidian-agency .inv-table th { background: #F1F5F9; color: #0F172A; border-bottom-color: #0F172A; }
.inv-sheet.tpl-obsidian-agency .inv-grand-row { border-top-color: #0F172A; color: #0F172A; }
.inv-sheet.tpl-obsidian-agency .inv-stamp { border-color: #0284C7; color: #0284C7; }$$, 2, TRUE),

('royal-emerald-ca', 'Emerald Advisory CA', 'Emerald CA', 'sidebar-pro', '#064E3B', 'Refined deep-emerald sidebar layout trusted by CAs & consultants',
$$.inv-sheet.tpl-royal-emerald-ca { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-royal-emerald-ca .inv-sb-aside { background: linear-gradient(180deg, #064E3B 0%, #022C22 100%); color: #ECFDF5; border-right: 4px solid #D97706; }
.inv-sheet.tpl-royal-emerald-ca .inv-sb-kicker { color: #A7F3D0; }
.inv-sheet.tpl-royal-emerald-ca .inv-doc-type { color: #064E3B; }
.inv-sheet.tpl-royal-emerald-ca .inv-table th { background: #ECFDF5; color: #064E3B; border-bottom-color: #6EE7B7; }
.inv-sheet.tpl-royal-emerald-ca .inv-grand-row { border-top-color: #064E3B; color: #064E3B; }
.inv-sheet.tpl-royal-emerald-ca .inv-stamp { border-color: #065F46; color: #065F46; }$$, 3, TRUE),

('terracotta-craft', 'Terracotta Boutique', 'Terracotta', 'editorial-pro', '#9A3412', 'Warm sandstone & terracotta editorial sheet for photographers & studios',
$$.inv-sheet.tpl-terracotta-craft { background: #FFFDF9; border-top: 10px solid #9A3412; border-bottom: 8px solid #D97706; }
.inv-sheet.tpl-terracotta-craft .inv-doc-type { color: #9A3412; }
.inv-sheet.tpl-terracotta-craft .inv-parties { background: #FFF7ED; border-color: #FDBA74; }
.inv-sheet.tpl-terracotta-craft .inv-table th { background: #FFEDD5; color: #9A3412; border-bottom-color: #FB923C; }
.inv-sheet.tpl-terracotta-craft .inv-grand-row { border-top-color: #9A3412; color: #9A3412; }
.inv-sheet.tpl-terracotta-craft .inv-stamp { border-color: #9A3412; color: #9A3412; }$$, 4, TRUE),

('swiss-architect', 'Swiss Architectural Grid', 'Swiss Grid', 'editorial-pro', '#18181B', 'Monochrome architectural typography with crisp double borders & tabular totals',
$$.inv-sheet.tpl-swiss-architect { background: #FFFFFF; border-top: 12px solid #18181B; border-bottom: 4px solid #18181B; }
.inv-sheet.tpl-swiss-architect .inv-doc-type { color: #18181B; letter-spacing: 0.14em; }
.inv-sheet.tpl-swiss-architect .inv-parties { background: #FAFAFA; border: 1.5px solid #D4D4D8; border-radius: 4px; }
.inv-sheet.tpl-swiss-architect .inv-table th { background: #18181B; color: #FFFFFF; border-bottom-color: #18181B; }
.inv-sheet.tpl-swiss-architect .inv-grand-row { border-top-color: #18181B; color: #18181B; }
.inv-sheet.tpl-swiss-architect .inv-stamp { border-color: #18181B; color: #18181B; }$$, 5, TRUE),

('sapphire-gst', 'Sapphire GST Corporate', 'Sapphire GST', 'banner-pro', '#1D4ED8', 'Clean B2B royal blue masthead engineered for GST Tax Invoices',
$$.inv-sheet.tpl-sapphire-gst { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-sapphire-gst .inv-ban-head { background: linear-gradient(135deg, #1E40AF 0%, #2563EB 100%); color: #FFFFFF; border-bottom: 4px solid #93C5FD; }
.inv-sheet.tpl-sapphire-gst .inv-doc-type { color: #FFFFFF; }
.inv-sheet.tpl-sapphire-gst .inv-table th { background: #EFF6FF; color: #1D4ED8; border-bottom-color: #60A5FA; }
.inv-sheet.tpl-sapphire-gst .inv-grand-row { border-top-color: #1D4ED8; color: #1D4ED8; }
.inv-sheet.tpl-sapphire-gst .inv-stamp { border-color: #1D4ED8; color: #1D4ED8; }$$, 6, TRUE),

('burgundy-prestige', 'Burgundy Prestige', 'Burgundy', 'sidebar-pro', '#7C1D2E', 'Velvet wine left column + champagne gold totals for luxury vendors',
$$.inv-sheet.tpl-burgundy-prestige { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-burgundy-prestige .inv-sb-aside { background: linear-gradient(180deg, #7C1D2E 0%, #4C0519 100%); color: #FFF1F2; border-right: 4px solid #F59E0B; }
.inv-sheet.tpl-burgundy-prestige .inv-sb-kicker { color: #FDE68A; }
.inv-sheet.tpl-burgundy-prestige .inv-doc-type { color: #7C1D2E; }
.inv-sheet.tpl-burgundy-prestige .inv-table th { background: #FDF2F4; color: #7C1D2E; border-bottom-color: #F3D1D8; }
.inv-sheet.tpl-burgundy-prestige .inv-grand-row { border-top-color: #7C1D2E; color: #7C1D2E; }
.inv-sheet.tpl-burgundy-prestige .inv-stamp { border-color: #7C1D2E; color: #7C1D2E; }$$, 7, TRUE),

('teal-tech', 'Teal SaaS & Dev', 'Teal Dev', 'banner-pro', '#0F766E', 'Modern oceanic teal header tailored for software agencies & freelancers',
$$.inv-sheet.tpl-teal-tech { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-teal-tech .inv-ban-head { background: linear-gradient(135deg, #115E59 0%, #0D9488 100%); color: #FFFFFF; border-bottom: 4px solid #5EEAD4; }
.inv-sheet.tpl-teal-tech .inv-doc-type { color: #CCFBF1; }
.inv-sheet.tpl-teal-tech .inv-table th { background: #F0FDFA; color: #0F766E; border-bottom-color: #5EEAD4; }
.inv-sheet.tpl-teal-tech .inv-grand-row { border-top-color: #0F766E; color: #0F766E; }
.inv-sheet.tpl-teal-tech .inv-stamp { border-color: #0F766E; color: #0F766E; }$$, 8, TRUE),

('champagne-studio', 'Champagne Editorial', 'Champagne', 'editorial-pro', '#92400E', 'Warm ivory magazine bill framed with bronze rules for wedding & event pros',
$$.inv-sheet.tpl-champagne-studio { background: #FBF8F1; border-top: 10px solid #92400E; border-bottom: 10px solid #92400E; }
.inv-sheet.tpl-champagne-studio .inv-doc-type { color: #92400E; }
.inv-sheet.tpl-champagne-studio .inv-parties { background: #FFFFFF; border-color: #E7D5B0; }
.inv-sheet.tpl-champagne-studio .inv-table th { background: #FEF3C7; color: #92400E; border-bottom-color: #D97706; }
.inv-sheet.tpl-champagne-studio .inv-grand-row { border-top-color: #92400E; color: #92400E; }
.inv-sheet.tpl-champagne-studio .inv-stamp { border-color: #B45309; color: #B45309; }$$, 9, TRUE),

('carbon-gold-vip', 'Carbon & 24K Gold', 'Carbon Gold', 'sidebar-pro', '#A16207', 'Matte black sidebar with crisp 24K gold accents for premium retainers',
$$.inv-sheet.tpl-carbon-gold-vip { padding: 0 !important; background: #FFFFFF; }
.inv-sheet.tpl-carbon-gold-vip .inv-sb-aside { background: linear-gradient(180deg, #111827 0%, #030712 100%); color: #F9FAFB; border-right: 4px solid #F59E0B; }
.inv-sheet.tpl-carbon-gold-vip .inv-sb-kicker { color: #FBBF24; }
.inv-sheet.tpl-carbon-gold-vip .inv-doc-type { color: #A16207; }
.inv-sheet.tpl-carbon-gold-vip .inv-table th { background: #FEFCE8; color: #854D0E; border-bottom-color: #FDE047; }
.inv-sheet.tpl-carbon-gold-vip .inv-grand-row { border-top-color: #A16207; color: #854D0E; }
.inv-sheet.tpl-carbon-gold-vip .inv-stamp { border-color: #A16207; color: #A16207; }$$, 10, TRUE)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    short_name = EXCLUDED.short_name,
    layout = EXCLUDED.layout,
    accent = EXCLUDED.accent,
    role_hint = EXCLUDED.role_hint,
    css = EXCLUDED.css,
    sort_order = EXCLUDED.sort_order,
    is_active = EXCLUDED.is_active;

INSERT INTO public.invoice_pro_codes (code, buyer_name, buyer_phone, max_uses, is_active) VALUES
('AGBILL-7417-01', 'Invoice Slot 1', '7417174025', 2, TRUE),
('AGBILL-7417-02', 'Invoice Slot 2', '7417174025', 2, TRUE),
('AGBILL-7417-03', 'Invoice Slot 3', '7417174025', 2, TRUE),
('AGBILL-7417-04', 'Invoice Slot 4', '7417174025', 2, TRUE),
('AGBILL-7417-05', 'Invoice Slot 5', '7417174025', 2, TRUE),
('AGBILL-7417-06', 'Invoice Slot 6', '7417174025', 2, TRUE),
('AGBILL-7417-07', 'Invoice Slot 7', '7417174025', 2, TRUE),
('AGBILL-7417-08', 'Invoice Slot 8', '7417174025', 2, TRUE),
('AGBILL-7417-09', 'Invoice Slot 9', '7417174025', 2, TRUE),
('AGBILL-7417-10', 'Invoice Slot 10', '7417174025', 2, TRUE)
ON CONFLICT (code) DO NOTHING;

CREATE OR REPLACE FUNCTION public.redeem_invoice_pro_code(
    input_code TEXT,
    device_id TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    v_code TEXT := UPPER(TRIM(COALESCE(input_code, '')));
    v_dev  TEXT := LEFT(TRIM(COALESCE(device_id, '')), 80);
    v_rec  public.invoice_pro_codes%ROWTYPE;
    v_new_used INT;
    v_tpls JSONB;
BEGIN
    IF char_length(v_code) < 6 OR char_length(v_dev) < 6 THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Enter a valid Unlock Code');
    END IF;

    SELECT * INTO v_rec
    FROM public.invoice_pro_codes
    WHERE code = v_code
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'Invalid Unlock Code. Check your WhatsApp reply from 7417174025.');
    END IF;

    IF NOT v_rec.is_active THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has been revoked.');
    END IF;

    IF v_rec.expires_at IS NOT NULL AND v_rec.expires_at < NOW() THEN
        RETURN jsonb_build_object('ok', FALSE, 'error', 'This Unlock Code has expired.');
    END IF;

    IF v_dev = ANY(v_rec.device_fingerprints) THEN
        v_new_used := v_rec.used_count;
        UPDATE public.invoice_pro_codes
        SET last_used_at = NOW()
        WHERE code = v_code;
    ELSE
        IF v_rec.used_count >= v_rec.max_uses THEN
            RETURN jsonb_build_object('ok', FALSE, 'error', 'Device limit reached for this code. WhatsApp 7417174025 for help.');
        END IF;
        v_new_used := v_rec.used_count + 1;
        UPDATE public.invoice_pro_codes
        SET used_count = v_new_used,
            device_fingerprints = array_append(device_fingerprints, v_dev),
            last_used_at = NOW()
        WHERE code = v_code;
    END IF;

    SELECT COALESCE(
        jsonb_agg(
            jsonb_build_object(
                'id', id,
                'name', name,
                'short', short_name,
                'layout', layout,
                'accent', accent,
                'role', role_hint,
                'css', css
            ) ORDER BY sort_order
        ),
        '[]'::jsonb
    )
    INTO v_tpls
    FROM public.invoice_pro_templates
    WHERE is_active = TRUE;

    RETURN jsonb_build_object(
        'ok', TRUE,
        'uses_left', GREATEST(0, v_rec.max_uses - v_new_used),
        'max_uses', v_rec.max_uses,
        'templates', v_tpls
    );
END;
$$;

GRANT EXECUTE ON FUNCTION public.redeem_invoice_pro_code(TEXT, TEXT) TO anon, authenticated;

