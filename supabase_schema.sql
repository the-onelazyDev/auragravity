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

-- 6. INITIAL SEED DATA (22 Top & Challenger Brands + Rivalries + Active Supernova)
INSERT INTO public.brands (id, name, sym, cat, vip, sponsored, color, score, hype, tagline, rivals, moons) VALUES
('apple', 'Apple', '', 'tech', true, false, '#00F0FF', 9840, 94, 'Spatial ecosystem & flagship silicon', ARRAY['samsung','nothing'], ARRAY['iPhone 17 Pro','MacBook Pro M4','AirPods Pro 3','Watch Ultra 3','Vision Air']),
('porsche', 'Porsche', '911', 'auto', true, false, '#FF2E93', 9560, 98, 'Precision engineering dream machine', ARRAY['thar','tata'], ARRAY['911 GT3 RS','Taycan Turbo GT','Cayenne Coupe','Macan Electric']),
('zomato', 'Zomato', 'Z!', 'lifestyle', true, false, '#FF3355', 9420, 95, 'Food culture, Blinkit & District live events', ARRAY['zepto','nykaa'], ARRAY['Zomato Food','Blinkit 10-Min','District Events','Zomato Gold','Hyperpure']),
('thar', 'Mahindra', '4×4', 'auto', true, false, '#FF7A00', 9290, 96, 'Iconic Indian SUV & EV powerhouse', ARRAY['creta','tata'], ARRAY['Thar Roxx','Scorpio-N','XUV700','BE 6e Electric','XUV 9e']),
('zepto', 'Zepto', '⚡Z', 'lifestyle', true, false, '#B042FF', 9180, 93, '10-minute hyper-speed quick commerce', ARRAY['zomato','nykaa'], ARRAY['Zepto 10-Min','Zepto Cafe','Zepto Pass','SuperSaver']),
('nike', 'Nike', '✓', 'lifestyle', true, false, '#B8FF01', 9100, 92, 'Air culture & street performance icon', ARRAY['newbalance','comet'], ARRAY['Air Jordan 1 High','Dunk Low Panda','Alphafly 3','Air Max Dn']),
('samsung', 'Samsung', 'S✦', 'tech', true, false, '#5B8CFF', 8910, 91, 'Galaxy AI Ultra & foldable pioneer', ARRAY['apple','nothing'], ARRAY['Galaxy S26 Ultra','Z Fold 7','Galaxy Ring','Buds 3 Pro']),
('newbalance', 'New Balance', 'NB', 'lifestyle', true, false, '#FFD166', 8790, 94, 'Cult dad-shoe luxury & street collabs', ARRAY['nike','comet'], ARRAY['NB 9060','NB 550','NB 1906R','NB 2002R']),
('nothing', 'Nothing', '◌', 'tech', true, false, '#FF5E3A', 8740, 95, 'Glyph interface & transparent industrial tech', ARRAY['apple','cred'], ARRAY['Phone (3a) Pro','Ear (open)','CMF Phone 2','Nothing OS 3.5']),
('creta', 'Hyundai', 'H⚡', 'auto', true, false, '#00D4AA', 8640, 89, 'Tech-loaded urban SUV & EV leader', ARRAY['thar','maruti'], ARRAY['Creta N-Line','Ioniq 5','Verna Turbo','Creta EV']),
('cred', 'CRED', '◈', 'tech', true, false, '#EAEFFF', 8520, 90, 'Design-obsessed fintech & Garage club', ARRAY['zerodha','nothing'], ARRAY['CRED Garage','CRED Mint','CRED Pay','CRED Escapes']),
('sony', 'Sony', 'PS5', 'tech', true, false, '#38B6FF', 8480, 91, 'PlayStation gaming & studio audio king', ARRAY['boat','apple'], ARRAY['PS5 Pro','WH-1000XM6','Alpha A7 IV','Pulse Explore']),
('maruti', 'Maruti Suzuki', 'MS', 'auto', false, false, '#38BDF8', 8410, 92, 'India’s #1 volume & hybrid SUV maker', ARRAY['creta','tata'], ARRAY['Grand Vitara','Fronx Turbo','Brezza','Swift ZXi+','Jimny 4×4']),
('tata', 'Tata Motors', 'TATA', 'auto', false, false, '#2DD4BF', 8390, 94, '5-star safety & India EV revolution', ARRAY['thar','maruti'], ARRAY['Curvv EV','Harrier EV','Safari Dark','Nexon.ev','Punch']),
('zerodha', 'Zerodha', 'Z◢', 'tech', false, false, '#60A5FA', 8320, 96, 'Bootstrapped fintech & investing giant', ARRAY['cred','apple'], ARRAY['Kite Trading','Coin Mutual Funds','Varsity','Sensibull']),
('nykaa', 'Nykaa', 'NYK', 'lifestyle', false, false, '#FB7185', 8190, 88, 'Beauty, luxury cosmetics & D2C house', ARRAY['minimalist','zomato'], ARRAY['Nykaa Luxe','Kay Beauty','Nykaa Cosmetics','Nykaa Man']),
('boat', 'boAt', '🎧', 'tech', false, false, '#F87171', 8050, 86, 'Mass audio, wearables & Indian youth drip', ARRAY['sony','nothing'], ARRAY['Nirvana Ion ANC','Lunar Smart Ring','Aavante Soundbar','Immortal Gaming']),
('mokobara', 'Mokobara', '🧳', 'lifestyle', false, false, '#FACC15', 7920, 95, 'Airport flex & design-first travel luggage', ARRAY['nashermiles','nike'], ARRAY['The Cabin Pro','Transit Backpack','The Check-In Lug','Work Tote']),
('minimalist', 'Minimalist', '🧪', 'lifestyle', false, false, '#A3E635', 7860, 96, 'Clinical ingredient-transparent skincare', ARRAY['nykaa','mokobara'], ARRAY['10% Niacinamide','SPF 50 Sunscreen','2% Salicylic Wash','Glycolic Toner']),
('atomberg', 'Atomberg', '🌀', 'tech', false, false, '#FBBF24', 7690, 94, 'BLDC smart appliances disrupting homes', ARRAY['sony','nothing'], ARRAY['Renesa Smart Fan','Aris Starlight','Zenova Mixer','Intellon RO']),
('comet', 'Comet', '☄️', 'lifestyle', false, false, '#FB923C', 7540, 95, 'Homegrown sneaker drops that sell out fast', ARRAY['nike','newbalance'], ARRAY['X Lows Madagascar','Aeon V2','Crater Limited','Alter Ego']),
('nashermiles', 'Nasher Miles', '✈️', 'lifestyle', false, false, '#C084FC', 6840, 85, 'Colorful hardside travel bags & Shark Tank hit', ARRAY['mokobara','comet'], ARRAY['Silicon Valley Pro','Paris Hardside','Kingston Backpack','Trooper Set'])
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.rivalries (id, left_id, right_id, question, slug, left_votes, right_votes) VALUES
('apple-vs-samsung', 'apple', 'samsung', '"Which 2026 Flagship Ecosystem Truly Wins?"', 'apple-iphone-17-pro-vs-samsung-s26-ultra', 18420, 15690),
('zomato-vs-zepto', 'zomato', 'zepto', '"India’s Ultimate Instant Craving App?"', 'zomato-blinkit-vs-zepto-10-min-battle', 24190, 22850),
('thar-vs-creta', 'thar', 'creta', '"₹20 Lakh SUV Crown: Mahindra Presence vs Hyundai Tech?"', 'mahindra-thar-roxx-vs-hyundai-creta-n-line', 19840, 16410),
('nike-vs-nb', 'nike', 'newbalance', '"2026 Sneaker Rotation King?"', 'nike-vs-new-balance-sneaker-hype-index', 14920, 14380),
('mokobara-vs-nasher', 'mokobara', 'nashermiles', '"India’s Airport Travel Flex Winner?"', 'mokobara-vs-nasher-miles-cabin-luggage-review', 9420, 6180)
ON CONFLICT (id) DO NOTHING;

INSERT INTO public.supernova_campaigns (brand_name, sub_label, color, vault_title, vault_offer, vault_code, unlock_count, is_active)
SELECT 'NOTHING × CRED', '14,820 Unlocked • ₹1,000 Drop', '#FF5E3A', 'NOTHING PHONE (3a) PRO × CRED', 'Priority Pass + Flat ₹2,500 Instant Drop Credit', 'AURAGRAVITY-26', 14820, true
WHERE NOT EXISTS (SELECT 1 FROM public.supernova_campaigns WHERE is_active = true);
