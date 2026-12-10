-- ============================================================================
-- AuraSites (/sites) — Wildcard {slug}.auragravity.in & Modular Monthly Plans
-- Run once in Supabase SQL Editor (Dashboard -> SQL Editor -> New Query)
-- ============================================================================

-- 1. TABLES (RLS locked down; all access via SECURITY DEFINER RPCs)
CREATE TABLE IF NOT EXISTS public.user_sites (
  slug TEXT PRIMARY KEY,
  pin_hash TEXT NOT NULL,
  owner_phone TEXT,
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  plan_status TEXT NOT NULL DEFAULT 'trial',
  active_features TEXT[] NOT NULL DEFAULT '{}'::text[],
  monthly_price INT NOT NULL DEFAULT 99,
  trial_ends_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '7 days'),
  expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '7 days'),
  view_count INT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.site_plan_codes (
  code TEXT PRIMARY KEY,
  target_slug TEXT,
  features TEXT[] NOT NULL DEFAULT '{}'::text[],
  duration_days INT NOT NULL DEFAULT 30,
  max_uses INT NOT NULL DEFAULT 1,
  used_count INT NOT NULL DEFAULT 0,
  redeemed_slug TEXT,
  redeemed_at TIMESTAMPTZ,
  note TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.site_leads (
  id BIGSERIAL PRIMARY KEY,
  site_slug TEXT NOT NULL REFERENCES public.user_sites(slug) ON DELETE CASCADE,
  visitor_name TEXT NOT NULL,
  visitor_phone TEXT NOT NULL,
  message TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_site_leads_slug_created
  ON public.site_leads (site_slug, created_at DESC);

ALTER TABLE public.user_sites ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.site_plan_codes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.site_leads ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.user_sites FROM anon, authenticated;
REVOKE ALL ON TABLE public.site_plan_codes FROM anon, authenticated;
REVOKE ALL ON TABLE public.site_leads FROM anon, authenticated;

-- 2. HELPER: RESERVED SLUGS
CREATE OR REPLACE FUNCTION public._is_reserved_site_slug(p_slug TEXT)
RETURNS BOOLEAN
LANGUAGE sql
IMMUTABLE
AS $$
  SELECT LOWER(TRIM(COALESCE(p_slug, ''))) = ANY (ARRAY[
    'www', 'api', 'app', 'admin', 'mail', 'blog', 'shop', 'sites', 'card',
    'biodata', 'invite', 'invoice', 'resume', 'passport', 'pdf', 'carousel',
    'software', 'letter', 'ask', 'cosmos', 'auragravity', 's', 'a', 'l',
    'cdn', 'assets', 'static', 'support', 'help', 'status', 'billing'
  ]);
$$;

-- 3. RPC: CHECK SLUG AVAILABILITY
CREATE OR REPLACE FUNCTION public.check_site_slug(p_slug TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_slug TEXT := LOWER(TRIM(COALESCE(p_slug, '')));
  v_reserved BOOLEAN;
  v_exists BOOLEAN;
BEGIN
  IF v_slug !~ '^[a-z0-9][a-z0-9-]{2,31}$' THEN
    RETURN jsonb_build_object(
      'ok', true,
      'available', false,
      'reserved', false,
      'reason', 'Use 3–32 lowercase letters, numbers, or hyphens.'
    );
  END IF;

  v_reserved := public._is_reserved_site_slug(v_slug);
  IF v_reserved THEN
    RETURN jsonb_build_object(
      'ok', true,
      'available', false,
      'reserved', true,
      'reason', 'This link name is reserved by AuraGravity.'
    );
  END IF;

  SELECT EXISTS(SELECT 1 FROM public.user_sites WHERE slug = v_slug) INTO v_exists;
  RETURN jsonb_build_object(
    'ok', true,
    'available', NOT v_exists,
    'reserved', false,
    'reason', CASE WHEN v_exists THEN 'Already claimed — enter Owner PIN to edit.' ELSE 'Available!' END
  );
END;
$$;

-- 4. RPC: PUBLISH NEW TRIAL SITE OR UPDATE EXISTING SITE (PIN-VERIFIED)
CREATE OR REPLACE FUNCTION public.publish_or_update_site(
  p_slug TEXT,
  p_pin_hash TEXT,
  p_owner_phone TEXT,
  p_payload JSONB,
  p_monthly_price INT DEFAULT 99
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_slug TEXT := LOWER(TRIM(COALESCE(p_slug, '')));
  v_row public.user_sites%ROWTYPE;
  v_price INT := GREATEST(99, LEAST(COALESCE(p_monthly_price, 99), 9999));
  v_days_left INT;
BEGIN
  IF v_slug !~ '^[a-z0-9][a-z0-9-]{2,31}$' OR public._is_reserved_site_slug(v_slug) THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Invalid or reserved website link name.');
  END IF;
  IF LENGTH(COALESCE(p_pin_hash, '')) <> 64 THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Invalid Owner PIN.');
  END IF;

  SELECT * INTO v_row FROM public.user_sites WHERE slug = v_slug;

  IF NOT FOUND THEN
    INSERT INTO public.user_sites (
      slug, pin_hash, owner_phone, payload, plan_status, active_features, monthly_price,
      trial_ends_at, expires_at, view_count, created_at, updated_at
    )
    VALUES (
      v_slug,
      p_pin_hash,
      NULLIF(TRIM(COALESCE(p_owner_phone, '')), ''),
      COALESCE(p_payload, '{}'::jsonb),
      'trial',
      '{}'::text[],
      v_price,
      NOW() + INTERVAL '7 days',
      NOW() + INTERVAL '7 days',
      0,
      NOW(),
      NOW()
    )
    RETURNING * INTO v_row;

    v_days_left := GREATEST(0, CEIL(EXTRACT(EPOCH FROM (v_row.expires_at - NOW())) / 86400.0)::INT);
    RETURN jsonb_build_object(
      'ok', true,
      'created', true,
      'slug', v_row.slug,
      'plan_status', v_row.plan_status,
      'active_features', to_jsonb(v_row.active_features),
      'expires_at', v_row.expires_at,
      'days_left', v_days_left
    );
  END IF;

  IF v_row.pin_hash <> p_pin_hash THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Link already owned — incorrect Owner PIN.');
  END IF;

  -- Strictly update content only; never let client edit active_features or expires_at
  UPDATE public.user_sites
  SET
    owner_phone = COALESCE(NULLIF(TRIM(COALESCE(p_owner_phone, '')), ''), owner_phone),
    payload = COALESCE(p_payload, payload),
    monthly_price = v_price,
    updated_at = NOW()
  WHERE slug = v_slug
  RETURNING * INTO v_row;

  v_days_left := GREATEST(0, CEIL(EXTRACT(EPOCH FROM (v_row.expires_at - NOW())) / 86400.0)::INT);
  RETURN jsonb_build_object(
    'ok', true,
    'created', false,
    'slug', v_row.slug,
    'plan_status', v_row.plan_status,
    'active_features', to_jsonb(v_row.active_features),
    'expires_at', v_row.expires_at,
    'days_left', v_days_left
  );
END;
$$;

-- 5. RPC: GET PUBLIC SITE (INCREMENTS VIEW COUNT, NEVER EXPOSES PIN HASH)
CREATE OR REPLACE FUNCTION public.get_public_site(p_slug TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_slug TEXT := LOWER(TRIM(COALESCE(p_slug, '')));
  v_row public.user_sites%ROWTYPE;
  v_expired BOOLEAN;
  v_days_left INT;
BEGIN
  UPDATE public.user_sites
  SET view_count = view_count + 1
  WHERE slug = v_slug
  RETURNING * INTO v_row;

  IF NOT FOUND THEN
    RETURN jsonb_build_object('ok', true, 'found', false, 'slug', v_slug);
  END IF;

  v_expired := (NOW() > v_row.expires_at) OR (v_row.plan_status = 'paused');
  v_days_left := GREATEST(0, CEIL(EXTRACT(EPOCH FROM (v_row.expires_at - NOW())) / 86400.0)::INT);

  RETURN jsonb_build_object(
    'ok', true,
    'found', true,
    'slug', v_row.slug,
    'payload', v_row.payload,
    'plan_status', v_row.plan_status,
    'active_features', to_jsonb(v_row.active_features),
    'expires_at', v_row.expires_at,
    'is_expired', v_expired,
    'days_left', v_days_left,
    'view_count', v_row.view_count
  );
END;
$$;

-- 6. RPC: GET OWNER SITE + LEADS INBOX (PIN-VERIFIED)
CREATE OR REPLACE FUNCTION public.get_owner_site(p_slug TEXT, p_pin_hash TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_slug TEXT := LOWER(TRIM(COALESCE(p_slug, '')));
  v_row public.user_sites%ROWTYPE;
  v_leads JSONB;
  v_days_left INT;
BEGIN
  SELECT * INTO v_row FROM public.user_sites WHERE slug = v_slug;
  IF NOT FOUND THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Website link not found.');
  END IF;
  IF v_row.pin_hash <> p_pin_hash THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Incorrect Owner PIN.');
  END IF;

  SELECT COALESCE(
    jsonb_agg(
      jsonb_build_object(
        'id', l.id,
        'visitor_name', l.visitor_name,
        'visitor_phone', l.visitor_phone,
        'message', l.message,
        'created_at', l.created_at
      )
      ORDER BY l.created_at DESC
    ),
    '[]'::jsonb
  )
  INTO v_leads
  FROM (
    SELECT id, visitor_name, visitor_phone, message, created_at
    FROM public.site_leads
    WHERE site_slug = v_slug
    ORDER BY created_at DESC
    LIMIT 50
  ) l;

  v_days_left := GREATEST(0, CEIL(EXTRACT(EPOCH FROM (v_row.expires_at - NOW())) / 86400.0)::INT);
  RETURN jsonb_build_object(
    'ok', true,
    'slug', v_row.slug,
    'owner_phone', COALESCE(v_row.owner_phone, ''),
    'payload', v_row.payload,
    'plan_status', v_row.plan_status,
    'active_features', to_jsonb(v_row.active_features),
    'monthly_price', v_row.monthly_price,
    'expires_at', v_row.expires_at,
    'is_expired', (NOW() > v_row.expires_at) OR (v_row.plan_status = 'paused'),
    'days_left', v_days_left,
    'view_count', v_row.view_count,
    'leads', v_leads
  );
END;
$$;

-- 7. RPC: SUBMIT VISITOR LEAD (GATED ON ACTIVE SITE + lead_form FEATURE)
CREATE OR REPLACE FUNCTION public.submit_site_lead(
  p_slug TEXT,
  p_name TEXT,
  p_phone TEXT,
  p_message TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_slug TEXT := LOWER(TRIM(COALESCE(p_slug, '')));
  v_row public.user_sites%ROWTYPE;
BEGIN
  IF LENGTH(TRIM(COALESCE(p_name, ''))) < 2 OR LENGTH(TRIM(COALESCE(p_phone, ''))) < 6 THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Enter your name and phone number.');
  END IF;

  SELECT * INTO v_row FROM public.user_sites WHERE slug = v_slug;
  IF NOT FOUND THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Website not found.');
  END IF;
  IF NOW() > v_row.expires_at OR v_row.plan_status = 'paused' THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Website subscription is currently paused.');
  END IF;
  IF NOT ('lead_form' = ANY(v_row.active_features) OR v_row.plan_status = 'trial') THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Lead Form add-on is not enabled for this website.');
  END IF;

  INSERT INTO public.site_leads (site_slug, visitor_name, visitor_phone, message)
  VALUES (
    v_slug,
    LEFT(TRIM(p_name), 100),
    LEFT(TRIM(p_phone), 32),
    LEFT(TRIM(COALESCE(p_message, '')), 500)
  );

  RETURN jsonb_build_object('ok', true);
END;
$$;

-- 8. RPC: REDEEM MONTHLY PLAN ACTIVATION CODE (OWNER PIN VERIFIED)
CREATE OR REPLACE FUNCTION public.redeem_site_plan_code(
  p_slug TEXT,
  p_pin_hash TEXT,
  p_code TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_slug TEXT := LOWER(TRIM(COALESCE(p_slug, '')));
  v_code TEXT := UPPER(TRIM(COALESCE(p_code, '')));
  v_site public.user_sites%ROWTYPE;
  v_plan public.site_plan_codes%ROWTYPE;
  v_merged TEXT[];
  v_days_left INT;
BEGIN
  SELECT * INTO v_site FROM public.user_sites WHERE slug = v_slug FOR UPDATE;
  IF NOT FOUND THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Publish your website first before activating a plan.');
  END IF;
  IF v_site.pin_hash <> p_pin_hash THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Incorrect Owner PIN.');
  END IF;

  SELECT * INTO v_plan FROM public.site_plan_codes WHERE code = v_code FOR UPDATE;
  IF NOT FOUND THEN
    RETURN jsonb_build_object('ok', false, 'error', 'Invalid Plan Activation Code.');
  END IF;
  IF v_plan.used_count >= v_plan.max_uses THEN
    RETURN jsonb_build_object('ok', false, 'error', 'This activation code has already been used.');
  END IF;
  IF v_plan.target_slug IS NOT NULL AND LOWER(TRIM(v_plan.target_slug)) <> v_slug THEN
    RETURN jsonb_build_object('ok', false, 'error', 'This code is issued for a different website link.');
  END IF;

  SELECT COALESCE(ARRAY_AGG(DISTINCT x), '{}'::text[])
  INTO v_merged
  FROM unnest(v_site.active_features || COALESCE(v_plan.features, '{}'::text[])) AS x
  WHERE x IS NOT NULL AND x <> '';

  UPDATE public.user_sites
  SET
    plan_status = 'active',
    active_features = v_merged,
    expires_at = GREATEST(NOW(), v_site.expires_at) + make_interval(days => GREATEST(1, v_plan.duration_days)),
    updated_at = NOW()
  WHERE slug = v_slug
  RETURNING * INTO v_site;

  UPDATE public.site_plan_codes
  SET
    used_count = used_count + 1,
    redeemed_slug = v_slug,
    redeemed_at = NOW()
  WHERE code = v_code;

  v_days_left := GREATEST(0, CEIL(EXTRACT(EPOCH FROM (v_site.expires_at - NOW())) / 86400.0)::INT);
  RETURN jsonb_build_object(
    'ok', true,
    'slug', v_site.slug,
    'plan_status', v_site.plan_status,
    'active_features', to_jsonb(v_site.active_features),
    'expires_at', v_site.expires_at,
    'days_left', v_days_left
  );
END;
$$;

GRANT EXECUTE ON FUNCTION public.check_site_slug(TEXT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.publish_or_update_site(TEXT, TEXT, TEXT, JSONB, INT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_public_site(TEXT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.get_owner_site(TEXT, TEXT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.submit_site_lead(TEXT, TEXT, TEXT, TEXT) TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.redeem_site_plan_code(TEXT, TEXT, TEXT) TO anon, authenticated;

-- ============================================================================
-- ADMIN EXAMPLES: GENERATE CUSTOMER MONTHLY PLAN CODES IN SUPABASE SQL EDITOR
-- ============================================================================
-- Base Plan (₹99/mo — Hosting + Call/WA/Maps/.vcf + Share QR, 30 days):
-- INSERT INTO public.site_plan_codes (code, target_slug, features, duration_days, note)
-- VALUES ('AURA-BASE-9901', 'sharmamotors', '{}', 30, 'Base ₹99/mo for sharmamotors');

-- Base + UPI QR + Service Catalog (₹227/mo — ₹99 + ₹49 + ₹79, 30 days):
-- INSERT INTO public.site_plan_codes (code, target_slug, features, duration_days, note)
-- VALUES ('AURA-BIZ-2271', 'sharmamotors', ARRAY['upi_qr','catalog'], 30, 'Base+UPI+Catalog ₹227/mo');

-- Full Power Pack (₹405/mo — All 4 Add-ons, 30 days):
-- INSERT INTO public.site_plan_codes (code, target_slug, features, duration_days, note)
-- VALUES ('AURA-FULL-4051', 'sharmamotors', ARRAY['upi_qr','catalog','lead_form','pro_brand'], 30, 'Full Pack 1mo');

-- 6 Months or Annual Full Pack (180 or 365 days):
-- INSERT INTO public.site_plan_codes (code, target_slug, features, duration_days, note)
-- VALUES ('AURA-YR-3651', NULL, ARRAY['upi_qr','catalog','lead_form','pro_brand'], 365, 'Annual Full Pack');
