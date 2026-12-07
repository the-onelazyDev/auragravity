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
