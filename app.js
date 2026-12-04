(() => {
  'use strict';

  // --- PREVENT iOS SAFARI / MOBILE DOUBLE-TAP, MULTI-TAP & PINCH ZOOM ACROSS ALL SCREENS ---
  let lastTouchEnd = 0, touchStartX = 0, touchStartY = 0;
  document.addEventListener('touchstart', (e) => {
    if (e.touches.length > 1) { if (e.cancelable) e.preventDefault(); return; }
    touchStartX = e.touches[0].clientX;
    touchStartY = e.touches[0].clientY;
  }, { passive: false });
  document.addEventListener('touchmove', (e) => {
    if (e.touches.length > 1 && e.cancelable) e.preventDefault();
  }, { passive: false });
  document.addEventListener(
    'touchend',
    (e) => {
      const now = Date.now();
      const t = e.target;
      const isInput = t && t.closest && t.closest('input, textarea, select');
      if (now - lastTouchEnd <= 350 && !isInput) {
        if (e.cancelable) e.preventDefault();
        const ch = e.changedTouches && e.changedTouches[0];
        const moved = ch ? Math.hypot(ch.clientX - touchStartX, ch.clientY - touchStartY) : 99;
        const btn = t && t.id !== 'cosmosCanvas' && t.closest && t.closest('button, a, [role="button"]');
        if (moved < 12 && btn && !btn.disabled) btn.click();
      }
      lastTouchEnd = now;
    },
    { passive: false }
  );
  document.addEventListener('dblclick', (e) => {
    if (!(e.target && e.target.closest && e.target.closest('input, textarea'))) e.preventDefault();
  }, { passive: false });
  ['gesturestart', 'gesturechange', 'gestureend'].forEach((ev) =>
    document.addEventListener(ev, (e) => e.preventDefault(), { passive: false })
  );

  // --- PROCEDURAL WEB AUDIO SYNTHESIZER ---
  class TactileAudio {
    constructor() {
      this.enabled = true;
      this.ctx = null;
      this.chargeOsc = null;
      this.chargeGain = null;
    }

    init() {
      if (!this.ctx) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) this.ctx = new AudioCtx();
      }
      if (this.ctx && this.ctx.state === 'suspended') {
        this.ctx.resume();
      }
    }

    playPulse(pitchMultiplier = 1) {
      if (!this.enabled) return;
      this.init();
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(330 * pitchMultiplier, now);
      osc.frequency.exponentialRampToValueAtTime(820 * pitchMultiplier, now + 0.11);
      gain.gain.setValueAtTime(0.1, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
      osc.connect(gain).connect(this.ctx.destination);
      osc.start(now);
      osc.stop(now + 0.17);
    }

    playWarp() {
      if (!this.enabled) return;
      this.init();
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'sawtooth';
      osc.frequency.setValueAtTime(140, now);
      osc.frequency.exponentialRampToValueAtTime(920, now + 0.28);
      osc.frequency.exponentialRampToValueAtTime(260, now + 0.52);
      gain.gain.setValueAtTime(0.08, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.55);
      osc.connect(gain).connect(this.ctx.destination);
      osc.start(now);
      osc.stop(now + 0.56);
    }

    startCharge() {
      if (!this.enabled) return;
      this.init();
      if (!this.ctx || this.chargeOsc) return;
      const now = this.ctx.currentTime;
      this.chargeOsc = this.ctx.createOscillator();
      this.chargeGain = this.ctx.createGain();
      this.chargeOsc.type = 'triangle';
      oscFreqRamp(this.chargeOsc, 110, 620, now, 1.25);
      this.chargeGain.gain.setValueAtTime(0.02, now);
      this.chargeGain.gain.linearRampToValueAtTime(0.14, now + 1.1);
      this.chargeOsc.connect(this.chargeGain).connect(this.ctx.destination);
      this.chargeOsc.start(now);
    }

    stopCharge() {
      if (this.chargeOsc && this.ctx) {
        try {
          this.chargeGain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.08);
          this.chargeOsc.stop(this.ctx.currentTime + 0.09);
        } catch (_) {}
      }
      this.chargeOsc = null;
      this.chargeGain = null;
    }

    playSupernovaBoom() {
      this.stopCharge();
      if (!this.enabled) return;
      this.init();
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      [261.63, 329.63, 392.0, 523.25, 659.25].forEach((freq, idx) => {
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = idx === 0 ? 'triangle' : 'sine';
        osc.frequency.setValueAtTime(freq, now);
        gain.gain.setValueAtTime(0.09, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.85);
        osc.connect(gain).connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 0.9);
      });
    }
  }

  function oscFreqRamp(osc, f1, f2, now, dur) {
    osc.frequency.setValueAtTime(f1, now);
    osc.frequency.exponentialRampToValueAtTime(f2, now + dur);
  }

  const sfx = new TactileAudio();

  // --- MULTI-TIER BRAND CATALOG (TOP 12 VIP ORBIT + FAMOUS CHALLENGER STARS + PRODUCT MOONS) ---
  const ALL_BRANDS = [
    // TOP 12 VIP MAIN STAGE BRANDS (vip: true)
    {
      id: 'apple', name: 'Apple', sym: '', cat: 'tech', vip: true, color: '#00F0FF', score: 9840, hype: 98,
      tagline: 'Spatial ecosystem & flagship silicon', rivals: ['samsung', 'google'],
      moons: ['iPhone 17 Pro', 'MacBook Pro M4', 'AirPods Pro 3', 'Watch Ultra 3', 'Vision Air']
    },
    {
      id: 'samsung', name: 'Samsung', sym: 'S✦', cat: 'tech', vip: true, color: '#5B8CFF', score: 9690, hype: 95,
      tagline: 'Galaxy AI Ultra & foldable pioneer', rivals: ['apple', 'oneplus'],
      moons: ['Galaxy S26 Ultra', 'Galaxy Z Fold 8', 'Galaxy Ring', 'Buds 3 Pro']
    },
    {
      id: 'porsche', name: 'Porsche', sym: '911', cat: 'auto', vip: true, color: '#FF2E93', score: 9560, hype: 98,
      tagline: 'Precision engineering dream machine', rivals: ['ferrari', 'bmw'],
      moons: ['911 GT3 RS', 'Taycan Turbo GT', 'Cayenne Coupe', 'Macan Electric']
    },
    {
      id: 'nike', name: 'Nike', sym: '✓', cat: 'lifestyle', vip: true, color: '#B8FF01', score: 9480, hype: 96,
      tagline: 'Air culture & global streetwear icon', rivals: ['adidas', 'puma'],
      moons: ['Air Jordan 1 High', 'Dunk Low Panda', 'Air Force 1', 'Air Max Dn']
    },
    {
      id: 'zomato', name: 'Zomato', sym: 'Z!', cat: 'lifestyle', vip: true, color: '#FF3355', score: 9420, hype: 95,
      tagline: 'Food culture, Blinkit & District live events', rivals: ['swiggy', 'zepto'],
      moons: ['Zomato Food', 'Blinkit 10-Min', 'District Events', 'Zomato Gold']
    },
    {
      id: 'thar', name: 'Mahindra', sym: '4×4', cat: 'auto', vip: true, color: '#FF7A00', score: 9290, hype: 96,
      tagline: 'Iconic Indian SUV & EV powerhouse', rivals: ['tata', 'creta'],
      moons: ['Thar Roxx', 'Scorpio-N', 'XUV700', 'BE 6e Electric', 'XUV 9e']
    },
    {
      id: 'tesla', name: 'Tesla', sym: 'T⚡', cat: 'auto', vip: true, color: '#E11D48', score: 9180, hype: 97,
      tagline: 'Autonomous EVs & futuristic mobility', rivals: ['bmw', 'porsche'],
      moons: ['Model 3 Highland', 'Model Y', 'Cybertruck', 'Roadster']
    },
    {
      id: 'bmw', name: 'BMW', sym: 'BMW', cat: 'auto', vip: true, color: '#38BDF8', score: 9090, hype: 95,
      tagline: 'Ultimate driving machines & M performance', rivals: ['mercedes', 'porsche'],
      moons: ['M4 Competition', 'M340i', 'X7 M60i', 'i7 Electric']
    },
    {
      id: 'adidas', name: 'Adidas', sym: '///', cat: 'lifestyle', vip: true, color: '#EAEFFF', score: 8960, hype: 93,
      tagline: 'Originals heritage & global sport style', rivals: ['nike', 'puma'],
      moons: ['Samba OG', 'Ultraboost 5', 'Gazelle', 'Predator']
    },
    {
      id: 'rolex', name: 'Rolex', sym: '♛', cat: 'lifestyle', vip: true, color: '#FFD166', score: 8890, hype: 98,
      tagline: 'Timeless Swiss luxury horology crown', rivals: ['porsche', 'apple'],
      moons: ['Submariner', 'Daytona', 'Datejust 41', 'GMT-Master II']
    },
    {
      id: 'sony', name: 'Sony', sym: 'PS5', cat: 'tech', vip: true, color: '#38B6FF', score: 8780, hype: 92,
      tagline: 'PlayStation gaming & flagship audio king', rivals: ['apple', 'samsung'],
      moons: ['PS5 Pro', 'WH-1000XM6', 'Alpha A7 IV', 'Bravia OLED']
    },
    {
      id: 'google', name: 'Google', sym: 'G✦', cat: 'tech', vip: true, color: '#00D4AA', score: 8710, hype: 94,
      tagline: 'Gemini AI, Pixel hardware & Android', rivals: ['apple', 'samsung'],
      moons: ['Pixel 10 Pro', 'Gemini AI', 'YouTube Premium', 'Pixel Watch 4']
    },

    // FAMOUS CHALLENGER STARS (Rank #13+ — Discoverable via Category Zoom, Warp Search, or Fast Swipe!)
    {
      id: 'tata', name: 'Tata Motors', sym: 'TATA', cat: 'auto', vip: false, color: '#2DD4BF', score: 8640, hype: 95,
      tagline: '5-star safety & India EV revolution', rivals: ['thar', 'creta'],
      moons: ['Curvv EV', 'Harrier EV', 'Safari Dark', 'Nexon.ev', 'Punch']
    },
    {
      id: 'mercedes', name: 'Mercedes', sym: '★', cat: 'auto', vip: false, color: '#CBD5E1', score: 8590, hype: 96,
      tagline: 'G-Wagon prestige & AMG luxury icons', rivals: ['bmw', 'porsche'],
      moons: ['G-Wagon G63', 'AMG GT', 'Maybach S680', 'E-Class']
    },
    {
      id: 'ferrari', name: 'Ferrari', sym: '🐎', cat: 'auto', vip: false, color: '#EF4444', score: 8540, hype: 99,
      tagline: 'Italian supercar racing legend', rivals: ['porsche', 'mercedes'],
      moons: ['SF90 Stradale', '296 GTB', 'Purosangue', 'Roma Spider']
    },
    {
      id: 'creta', name: 'Hyundai', sym: 'H⚡', cat: 'auto', vip: false, color: '#34D399', score: 8480, hype: 90,
      tagline: 'Tech-loaded urban SUV & EV leader', rivals: ['thar', 'tata'],
      moons: ['Creta N-Line', 'Ioniq 5', 'Verna Turbo', 'Creta EV']
    },
    {
      id: 'swiggy', name: 'Swiggy', sym: 'SWG', cat: 'lifestyle', vip: false, color: '#FB923C', score: 8420, hype: 93,
      tagline: 'Food delivery, Instamart & Dineout giant', rivals: ['zomato', 'zepto'],
      moons: ['Swiggy Food', 'Instamart 10-Min', 'Dineout', 'Swiggy One']
    },
    {
      id: 'zepto', name: 'Zepto', sym: '⚡Z', cat: 'lifestyle', vip: false, color: '#B042FF', score: 8360, hype: 93,
      tagline: '10-minute hyper-speed quick commerce', rivals: ['zomato', 'swiggy'],
      moons: ['Zepto 10-Min', 'Zepto Cafe', 'Zepto Pass', 'SuperSaver']
    },
    {
      id: 'oneplus', name: 'OnePlus', sym: '1+', cat: 'tech', vip: false, color: '#F87171', score: 8290, hype: 91,
      tagline: 'Never Settle flagship speed & OxygenOS', rivals: ['samsung', 'apple'],
      moons: ['OnePlus 14 Pro', 'OnePlus Open 2', 'Pad Pro', 'Buds Pro 3']
    },
    {
      id: 'puma', name: 'Puma', sym: '🐆', cat: 'lifestyle', vip: false, color: '#FACC15', score: 8210, hype: 90,
      tagline: 'Motorsport drip & speedcat sneakers', rivals: ['nike', 'adidas'],
      moons: ['Palermo', 'Speedcat OG', 'Nitro Velocity', 'Suede XL']
    },
    {
      id: 'starbucks', name: 'Starbucks', sym: '☕', cat: 'lifestyle', vip: false, color: '#22C55E', score: 8140, hype: 92,
      tagline: 'Global coffee culture & Reserve cafes', rivals: ['zomato', 'swiggy'],
      moons: ['Java Chip Frappe', 'Iced Matcha', 'Cold Brew', 'Reserve Roastery']
    },
    {
      id: 'netflix', name: 'Netflix', sym: 'N', cat: 'tech', vip: false, color: '#DC2626', score: 8090, hype: 94,
      tagline: 'Global streaming originals & cinema', rivals: ['google', 'sony'],
      moons: ['Originals 4K', 'Stranger Things', 'Squid Game', 'Live Sports']
    }
  ];

  const RIVALRIES = [
    { id: 'apple-vs-samsung', leftId: 'apple', rightId: 'samsung', question: '"Which 2026 Flagship Ecosystem Truly Wins?"', slug: 'apple-iphone-17-pro-vs-samsung-s26-ultra', leftVotes: 18420, rightVotes: 15690 },
    { id: 'nike-vs-adidas', leftId: 'nike', rightId: 'adidas', question: '"2026 Global Sneaker & Streetwear King?"', slug: 'nike-vs-adidas-sneaker-hype-index', leftVotes: 16920, rightVotes: 15380 },
    { id: 'thar-vs-tata', leftId: 'thar', rightId: 'tata', question: '"India’s Ultimate SUV King: Mahindra vs Tata?"', slug: 'mahindra-thar-roxx-vs-tata-harrier-ev', leftVotes: 19840, rightVotes: 18410 },
    { id: 'bmw-vs-mercedes', leftId: 'bmw', rightId: 'mercedes', question: '"Dream German Luxury Garage: BMW M4 or G-Wagon?"', slug: 'bmw-m4-vs-mercedes-g-wagon-2026', leftVotes: 14920, rightVotes: 14380 },
    { id: 'zomato-vs-swiggy', leftId: 'zomato', rightId: 'swiggy', question: '"India’s #1 Food & 10-Min Delivery App?"', slug: 'zomato-blinkit-vs-swiggy-instamart-battle', leftVotes: 24190, rightVotes: 22850 }
  ];

  const SWIPE_DECK = [
    { cat: 'SUPERCAR DREAM GARAGE', prompt: '"Porsche 911 GT3 RS or Ferrari SF90 — Which key are you taking?"', leftId: 'porsche', rightId: 'ferrari' },
    { cat: 'GLOBAL SNEAKER WAR', prompt: '"Air Jordan hype or Adidas Samba OG streetwear?"', leftId: 'nike', rightId: 'adidas' },
    { cat: 'INDIAN SUV TITANS', prompt: '"Mahindra Thar Roxx road presence or Tata 5-star EV tech?"', leftId: 'thar', rightId: 'tata' },
    { cat: '10-MIN DELIVERY CLASH', prompt: '"Zomato + Blinkit or Swiggy + Instamart?"', leftId: 'zomato', rightId: 'swiggy' },
    { cat: 'GERMAN LUXURY SHOWDOWN', prompt: '"Driver’s machine BMW M4 or boss-level Mercedes G-Wagon?"', leftId: 'bmw', rightId: 'mercedes' },
    { cat: 'FLAGSHIP TECH BATTLE', prompt: '"Apple iPhone ecosystem or Samsung Galaxy AI Ultra?"', leftId: 'apple', rightId: 'samsung' }
  ];

  // --- CANVAS & MULTI-ZOOM STATE ---
  const canvas = document.getElementById('cosmosCanvas');
  const ctx = canvas.getContext('2d');
  let W = window.innerWidth;
  let H = window.innerHeight;
  let dpr = Math.min(window.devicePixelRatio || 1, 2);

  // Zoom Modes: 'cosmos' (Level 1 Top 12 or Level 2 Category Galaxy) | 'brand' (Level 3 Product Moons inside a Brand!)
  let viewMode = 'cosmos';
  let activeCategory = 'all';
  let zoomedBrand = null;

  let activeNodes = []; // Currently simulated floating orbs (either Brand Orbs or Product Moon Orbs!)
  let selectedOrb = null;
  let draggedOrb = null;
  let pointerDownPos = { x: 0, y: 0 };
  let pointerMoved = false;
  let lastClickTime = 0;
  let lastClickedId = null;
  const pointer = { x: W / 2, y: H / 2, active: false };

  // Supernova State (preserved when zooming in/out)
  const sponsorState = {
    brand: 'APPLE × NIKE',
    sub: '18,420 Unlocked • Exclusive VIP Drop',
    color: '#00F0FF',
    vaultTitle: 'APPLE × NIKE • 2026 VIP DROP',
    vaultOffer: 'Priority Pass + Exclusive Member Drop Access',
    vaultCode: 'GRAVITY-VIP-2026'
  };

  let isCharging = false;
  let chargeProgress = 0;

  // FX Arrays
  const ripples = [];
  const particles = [];
  const floatingTexts = [];
  const warpStreaks = [];
  const userVotedBrands = [];
  let activeRivalryIdx = 0;
  let swipeIdx = 0;
  let lastSwipeWinnerId = 'porsche';

  // Background Starfield (#13 to #10,000 Challenger Stars!)
  const stars = Array.from({ length: 120 }, (_, idx) => ({
    x: Math.random(),
    y: Math.random(),
    r: idx < 18 ? 2.1 : Math.random() * 1.3 + 0.4,
    alpha: idx < 18 ? 0.78 : Math.random() * 0.5 + 0.14,
    twinkle: Math.random() * Math.PI * 2,
    isChallengerStar: idx < 18
  }));

  function resize() {
    W = document.documentElement.clientWidth || window.innerWidth;
    H = (window.visualViewport ? window.visualViewport.height : window.innerHeight) || document.documentElement.clientHeight;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener('resize', resize);
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', resize);
  }
  resize();

  // --- BUILD VISIBLE ORBS FOR CURRENT ZOOM LEVEL ---
  function rebuildActiveNodes(withMeteorBrandId = null) {
    selectedOrb = null;
    document.getElementById('orbPopover').classList.add('hidden');

    const minDim = Math.min(W, H);
    const isMobile = W < 600;
    document.body.classList.toggle('is-zoomed', viewMode === 'brand' || activeCategory !== 'all');

    if (viewMode === 'cosmos') {
      // Level 1 (All -> Top 10 on mobile / Top 12 on desktop) or Level 2 (Category Galaxy)
      let list;
      if (activeCategory === 'all') {
        list = [...ALL_BRANDS]
          .filter((b) => b.vip)
          .sort((a, b) => b.score - a.score)
          .slice(0, isMobile ? 10 : 12);
      } else {
        list = [...ALL_BRANDS]
          .filter((b) => b.cat === activeCategory)
          .sort((a, b) => b.score - a.score)
          .slice(0, isMobile ? 10 : 14);
      }

      activeNodes = list.map((b, i) => {
        const angle = (Math.PI * 2 * i) / list.length - Math.PI / 2;
        const ringRatio = i % 2 === 0 ? (isMobile ? 0.34 : 0.29) : (isMobile ? 0.43 : 0.4);
        const dist = Math.max(isMobile ? 106 : 155, ringRatio * minDim);
        const isMeteor = b.id === withMeteorBrandId;

        return {
          kind: 'brand',
          refBrand: b,
          id: b.id,
          name: b.name,
          sym: b.sym,
          cat: b.cat,
          color: b.color,
          score: b.score,
          hype: b.hype,
          tagline: b.tagline,
          sponsored: Boolean(b.sponsored),
          x: isMeteor ? W - 40 : W / 2 + Math.cos(angle) * dist * (isMobile ? 0.92 : W / minDim * 0.7),
          y: isMeteor ? 70 : H * 0.53 + Math.sin(angle) * dist * (isMobile ? 1.32 : 0.85),
          vx: isMeteor ? -12 : 0,
          vy: isMeteor ? 9 : 0,
          orbitR: ringRatio,
          baseR: isMobile ? 24 : Math.min(48, 29 + (b.score - 7500) / 150),
          r: isMobile ? 24 : 33,
          pulseScale: isMeteor ? 1.5 : 1,
          orbitSpeed: i % 2 === 0 ? 0.068 : -0.052
        };
      });

      // Restore Center Supernova Core UI
      document.documentElement.style.setProperty('--supernova-color', sponsorState.color);
      document.getElementById('centerCoreBadge').textContent = isMobile ? '★ SPONSOR' : '★ TODAY’S SUPERNOVA SPONSOR';
      document.getElementById('supernovaBrandName').textContent = sponsorState.brand;
      document.getElementById('supernovaCtaText').textContent = isMobile ? 'HOLD TO CRACK' : 'HOLD TO CRACK VAULT';
      document.getElementById('supernovaSubText').textContent = isMobile ? '₹1,000 Secret Drop' : sponsorState.sub;

      // Update Breadcrumb
      const catNames = { all: '🌍 Level 1: Top VIP Orbit', tech: '📱 Tech Galaxy', auto: '🚗 Auto Galaxy', lifestyle: '👟 D2C & Apps Galaxy' };
      document.getElementById('crumbTrail').innerHTML = `
        <span class="crumb-active">${catNames[activeCategory]}</span>
        <span class="crumb-meta">• Showing ${list.length} Orbit Seats</span>
      `;
      document.getElementById('zoomOutBtn').classList.toggle('hidden', activeCategory === 'all');
      document.getElementById('dockZoomLabel').textContent = activeCategory === 'all' ? 'Level 1' : 'Level 2';
    } else if (viewMode === 'brand' && zoomedBrand) {
      // Level 3: Inside a Brand's Solar System -> Product Moons + 2 Rival Satellites!
      const moons = zoomedBrand.moons || ['Flagship Pro', 'Core Edition', 'Studio Series', 'Next-Gen Drop'];
      const moonNodes = moons.map((mName, idx) => {
        const angle = (Math.PI * 2 * idx) / moons.length - Math.PI / 2;
        const dist = Math.max(isMobile ? 108 : 165, 0.29 * minDim);
        const mScore = Math.round(zoomedBrand.score * (0.42 - idx * 0.04));
        return {
          kind: 'moon',
          parentBrand: zoomedBrand,
          id: `${zoomedBrand.id}-moon-${idx}`,
          name: mName,
          sym: `M${idx + 1}`,
          cat: zoomedBrand.cat,
          color: zoomedBrand.color,
          score: mScore,
          hype: Math.min(99, zoomedBrand.hype + (idx === 0 ? 2 : -idx)),
          tagline: `${zoomedBrand.name} Product Moon • Tap to boost product rank`,
          x: W / 2 + Math.cos(angle) * dist * (isMobile ? 0.95 : 1.12),
          y: H * 0.53 + Math.sin(angle) * dist * (isMobile ? 1.25 : 0.92),
          vx: 0,
          vy: 0,
          orbitR: 0.3,
          baseR: isMobile ? 24 : 33 - idx * 1.5,
          r: isMobile ? 24 : 32,
          pulseScale: 1.2,
          orbitSpeed: 0.00042
        };
      });

      // Add 2 Rival Challenger Satellites on Outer Ring so user can jump across brand graph!
      const rivalNodes = (zoomedBrand.rivals || [])
        .map((rid) => ALL_BRANDS.find((b) => b.id === rid))
        .filter(Boolean)
        .slice(0, 2)
        .map((rb, idx) => {
          const angle = idx === 0 ? -0.9 : Math.PI - 0.9;
          const dist = Math.max(isMobile ? 142 : 245, 0.43 * minDim);
          return {
            kind: 'rival',
            refBrand: rb,
            id: rb.id,
            name: `⚔️ ${rb.name}`,
            sym: rb.sym,
            cat: rb.cat,
            color: rb.color,
            score: rb.score,
            hype: rb.hype,
            tagline: `Direct Rival to ${zoomedBrand.name} • Double-tap to warp`,
            x: W / 2 + Math.cos(angle) * dist * (isMobile ? 0.88 : 1.25),
            y: H * 0.53 + Math.sin(angle) * dist * (isMobile ? 1.28 : 0.9),
            vx: 0,
            vy: 0,
            orbitR: 0.42,
            baseR: isMobile ? 22 : 28,
            r: isMobile ? 22 : 28,
            pulseScale: 1,
            orbitSpeed: -0.00024
          };
        });

      activeNodes = [...moonNodes, ...rivalNodes];

      // Center Core becomes the Zoomed Brand Planet!
      const rank = getBrandRank(zoomedBrand.id);
      document.documentElement.style.setProperty('--supernova-color', zoomedBrand.color);
      document.getElementById('centerCoreBadge').textContent = isMobile ? `🪐 RANK #${rank}` : `🪐 LEVEL 3 BRAND PLANET • RANK #${rank}`;
      document.getElementById('supernovaBrandName').textContent = `${zoomedBrand.sym} ${zoomedBrand.name.toUpperCase()}`;
      document.getElementById('supernovaCtaText').textContent = isMobile ? 'HOLD FOR DROP' : 'HOLD FOR BRAND DROP';
      document.getElementById('supernovaSubText').textContent = `${moons.length} Product Moons`;

      document.getElementById('crumbTrail').innerHTML = `
        <span class="crumb-meta">🌍 ›</span>
        <span class="crumb-active">🪐 ${zoomedBrand.name} (${moons.length} Moons)</span>
      `;
      document.getElementById('zoomOutBtn').classList.remove('hidden');
      document.getElementById('dockZoomLabel').textContent = 'Level 3 Moons';
    }
  }

  function getBrandRank(brandId) {
    const sorted = [...ALL_BRANDS].sort((a, b) => b.score - a.score);
    return sorted.findIndex((b) => b.id === brandId) + 1;
  }

  // --- HYPERSPACE ZOOM TRANSITIONS ---
  function triggerHyperspaceFX(color = '#00F0FF') {
    sfx.playWarp();
    for (let i = 0; i < 48; i++) {
      const ang = (Math.PI * 2 * i) / 48 + Math.random() * 0.1;
      warpStreaks.push({
        ang,
        dist: 30 + Math.random() * 80,
        len: 40 + Math.random() * 90,
        spd: 14 + Math.random() * 16,
        life: 1,
        color
      });
    }
    spawnRipple(W / 2, H / 2, color, 420);
  }

  function zoomIntoBrand(brand) {
    if (!brand) return;
    closeAllModals();
    viewMode = 'brand';
    zoomedBrand = brand;
    triggerHyperspaceFX(brand.color);
    rebuildActiveNodes();
  }

  function zoomOutToCosmos(cat = 'all') {
    viewMode = 'cosmos';
    zoomedBrand = null;
    activeCategory = cat;
    document.querySelectorAll('.cat-pill').forEach((b) => {
      b.classList.toggle('active', b.dataset.cat === cat);
    });
    triggerHyperspaceFX('#00F0FF');
    rebuildActiveNodes();
  }

  document.getElementById('zoomOutBtn').addEventListener('click', () => zoomOutToCosmos('all'));
  document.getElementById('homeLogoBtn').addEventListener('click', () => zoomOutToCosmos('all'));

  // --- INSTANT WARP SEARCH (10,000+ BRAND SCALABILITY) ---
  const searchInput = document.getElementById('warpSearchInput');
  const warpResults = document.getElementById('warpResults');

  function renderSearchResults(query) {
    const q = query.trim().toLowerCase();
    if (!q) {
      // Show featured Challenger brands waiting outside Top 12 so user sees hidden gems right away!
      const suggested = ALL_BRANDS.filter((b) => !b.vip).slice(0, 6);
      populateWarpDropdown(suggested, '✨ CHALLENGER BRANDS OUTSIDE TOP 12 (CLICK TO WARP):');
      return;
    }

    const matches = ALL_BRANDS.filter(
      (b) =>
        b.name.toLowerCase().includes(q) ||
        b.cat.toLowerCase().includes(q) ||
        b.tagline.toLowerCase().includes(q) ||
        (b.moons && b.moons.some((m) => m.toLowerCase().includes(q)))
    );

    if (matches.length === 0) {
      // Dynamic On-The-Fly Brand Creation! Proves ANY of 50,000+ brands works seamlessly!
      const cleanName = query.trim();
      warpResults.innerHTML = `
        <div class="warp-item" id="dynamicBrandCreateItem">
          <div class="warp-item-left">
            <div class="warp-sym" style="background:#00F0FF22;border:1px solid #00F0FF">✦</div>
            <div>
              <div class="warp-title">Warp to "${cleanName}" (Challenger Star #412)</div>
              <div class="warp-meta">Auto-build live Solar System &amp; Product Moons</div>
            </div>
          </div>
          <span class="warp-action-pill">☄️ Warp Now</span>
        </div>
      `;
      warpResults.classList.remove('hidden');
      document.getElementById('dynamicBrandCreateItem').addEventListener('click', () => {
        const customBrand = createOrUpdateBrand(cleanName, 'lifestyle', '#00F0FF', false);
        warpResults.classList.add('hidden');
        searchInput.value = '';
        zoomIntoBrand(customBrand);
      });
      return;
    }

    populateWarpDropdown(matches.slice(0, 7), null);
  }

  function populateWarpDropdown(items, headingText) {
    warpResults.innerHTML = headingText
      ? `<div style="font-family:var(--font-mono);font-size:0.6rem;color:#939bb8;padding:4px 10px 6px">${headingText}</div>`
      : '';

    items.forEach((b) => {
      const rank = getBrandRank(b.id);
      const row = document.createElement('div');
      row.className = 'warp-item';
      row.innerHTML = `
        <div class="warp-item-left">
          <div class="warp-sym" style="background:${b.color}25;border:1px solid ${b.color};color:#fff">${b.sym}</div>
          <div>
            <div class="warp-title">${b.name} <span style="font-size:0.68rem;color:${b.color}">#${rank}</span></div>
            <div class="warp-meta">${b.moons.slice(0, 3).join(' • ')}</div>
          </div>
        </div>
        <span class="warp-action-pill">🔭 ${b.moons.length} Moons</span>
      `;
      row.addEventListener('click', () => {
        warpResults.classList.add('hidden');
        searchInput.value = '';
        zoomIntoBrand(b);
      });
      warpResults.appendChild(row);
    });
    warpResults.classList.remove('hidden');
  }

  searchInput.addEventListener('focus', () => renderSearchResults(searchInput.value));
  searchInput.addEventListener('input', () => renderSearchResults(searchInput.value));
  searchInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      const firstItem = warpResults.querySelector('.warp-item');
      if (firstItem) firstItem.click();
    } else if (e.key === 'Escape') {
      warpResults.classList.add('hidden');
      searchInput.blur();
    }
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('#warpSearchWrap')) {
      warpResults.classList.add('hidden');
    }
  });

  window.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      searchInput.focus();
    } else if (e.key === 'Escape' && viewMode === 'brand') {
      const anyModalOpen = [...document.querySelectorAll('.overlay-backdrop')].some(
        (m) => !m.classList.contains('hidden')
      );
      if (!anyModalOpen) zoomOutToCosmos('all');
    }
  });

  function createOrUpdateBrand(name, cat, color, makeVip = true) {
    const id = name.toLowerCase().replace(/[^a-z0-9]/g, '') || 'custombrand';
    let existing = ALL_BRANDS.find((b) => b.id === id);
    if (!existing) {
      existing = {
        id,
        name,
        sym: name.slice(0, 3).toUpperCase(),
        cat,
        vip: makeVip,
        sponsored: makeVip,
        color,
        score: makeVip ? 9480 : 7620,
        hype: 96,
        tagline: 'Live Challenger Brand • Rising in Gravity Index',
        rivals: ['apple', 'thar'],
        moons: [`${name} Flagship`, `${name} Pro Pass`, `${name} Community`, `${name} 2026 Edition`]
      };
      ALL_BRANDS.push(existing);
    } else {
      existing.color = color;
      if (makeVip) {
        existing.vip = true;
        existing.sponsored = true;
        existing.score = Math.max(existing.score, 9500);
      }
    }
    if (window.AuraDB) {
      window.AuraDB.upsertBrand(existing);
    }
    return existing;
  }

  // --- HELPER FX ---
  function spawnRipple(x, y, color, maxR = 165) {
    ripples.push({ x, y, r: 16, maxR, alpha: 0.85, color });
  }

  function spawnBurst(x, y, color, count = 22) {
    for (let i = 0; i < count; i++) {
      const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.3;
      const spd = 2 + Math.random() * 6.5;
      particles.push({
        x, y,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd,
        life: 1,
        decay: 0.018 + Math.random() * 0.02,
        color,
        size: 2 + Math.random() * 3
      });
    }
  }

  function spawnFloatingText(x, y, text, color) {
    floatingTexts.push({ x, y, text, color, life: 1 });
  }

  function boostNode(node, amount = 10) {
    node.score += amount;
    node.pulseScale = 1.3;
    if (node.refBrand) {
      node.refBrand.score += amount;
    } else if (node.parentBrand) {
      node.parentBrand.score += amount;
      document.getElementById('supernovaSubText').textContent = `${node.parentBrand.score.toLocaleString()}⚡ • ${node.parentBrand.moons.length} Product Moons`;
    }

    spawnRipple(node.x, node.y, node.color, 175);
    spawnBurst(node.x, node.y, node.color, 18);
    spawnFloatingText(node.x, node.y - node.r - 8, `+${amount}⚡`, node.color);
    sfx.playPulse(0.95 + Math.random() * 0.25);

    const trackId = node.refBrand ? node.refBrand.id : node.parentBrand ? node.parentBrand.id : null;
    if (trackId && window.AuraDB) {
      window.AuraDB.queuePulse(trackId, amount);
    }
    if (trackId && !userVotedBrands.includes(trackId)) {
      userVotedBrands.push(trackId);
      updateAuraBadge();
    }
    if (selectedOrb && selectedOrb.id === node.id) {
      renderOrbPopover(node);
    }
    drawStoryPoster();
  }

  function updateAuraBadge() {
    const badge = document.getElementById('auraCountBadge');
    const count = userVotedBrands.length;
    if (count >= 3) {
      badge.textContent = 'READY ✨';
      badge.style.color = '#B8FF01';
    } else {
      badge.textContent = `${count}/3 Votes`;
    }
  }

  // --- SPACETIME GRID + COSMOS RENDER LOOP ---
  let time = 0;

  function drawSpacetimeGrid() {
    const step = 58;
    const cx = W / 2;
    const cy = H * 0.52;
    const centerPull = isCharging ? 72 + chargeProgress * 95 : viewMode === 'brand' ? 42 : 28;

    ctx.lineWidth = 1;
    ctx.strokeStyle = viewMode === 'brand' ? 'rgba(0, 240, 255, 0.095)' : 'rgba(90, 125, 255, 0.08)';

    for (let y = 0; y <= H + step; y += step) {
      ctx.beginPath();
      for (let x = 0; x <= W + step; x += 29) {
        const p = warpPoint(x, y, cx, cy, centerPull);
        if (x === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    }

    for (let x = 0; x <= W + step; x += step) {
      ctx.beginPath();
      for (let y = 0; y <= H + step; y += 29) {
        const p = warpPoint(x, y, cx, cy, centerPull);
        if (y === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    }
  }

  function warpPoint(x, y, cx, cy, centerPull) {
    let wx = x;
    let wy = y;
    const dxC = cx - x;
    const dyC = cy - y;
    const distC = Math.hypot(dxC, dyC) + 1;
    if (distC < 360) {
      const f = ((360 - distC) / 360) ** 2 * (centerPull / distC);
      wx += dxC * f;
      wy += dyC * f;
    }
    if (pointer.active) {
      const dxP = pointer.x - x;
      const dyP = pointer.y - y;
      const distP = Math.hypot(dxP, dyP) + 1;
      if (distP < 200) {
        const fp = ((200 - distP) / 200) ** 2 * (18 / distP);
        wx -= dxP * fp;
        wy -= dyP * fp;
      }
    }
    return { x: wx, y: wy };
  }

  function stepPhysics() {
    const cx = W / 2;
    const isMobile = W < 600;
    const cy = H * 0.53;
    const minKeepOut = isMobile ? 76 : 136;
    const isZoomedMobile = isMobile && (viewMode === 'brand' || activeCategory !== 'all');
    const safeTop = isMobile ? (isZoomedMobile ? 162 : 130) : 114;
    const safeBot = isMobile ? 88 : 132;

    for (let i = 0; i < activeNodes.length; i++) {
      const o = activeNodes[i];
      o.pulseScale += (1 - o.pulseScale) * 0.12;
      o.r = o.baseR * o.pulseScale;

      if (draggedOrb === o) continue;

      const dx = o.x - cx;
      const dy = (o.y - cy) / (isMobile ? 1.28 : 1);
      const dist = Math.hypot(dx, dy) || 1;
      const targetDist = Math.max(minKeepOut + o.r, o.orbitR * Math.min(W, H) * (isMobile ? 0.96 : 0.96));

      const tx = -dy / dist;
      const ty = dx / dist;
      const speedScale = o.orbitSpeed > 0.01 || o.orbitSpeed < -0.01 ? 1 : 95;
      o.vx += tx * o.orbitSpeed * speedScale + Math.cos(time * 1.3 + i) * 0.025;
      o.vy += ty * o.orbitSpeed * speedScale * (isMobile ? 1.25 : 1) + Math.sin(time * 1.5 + i) * 0.025;

      const desired = isCharging ? minKeepOut + 18 : targetDist;
      const radialForce = (desired - dist) * (isCharging ? 0.0042 : 0.0014);
      o.vx += (dx / dist) * radialForce;
      o.vy += (dy / dist) * radialForce * (isMobile ? 1.25 : 1);

      const marginX = o.r + (isMobile ? 14 : 22);
      const topBound = o.r + safeTop;
      const botBound = H - o.r - safeBot;
      if (o.x < marginX) o.vx += (marginX - o.x) * 0.055;
      if (o.x > W - marginX) o.vx -= (o.x - (W - marginX)) * 0.055;
      if (o.y < topBound) o.vy += (topBound - o.y) * 0.055;
      if (o.y > botBound) o.vy -= (o.y - botBound) * 0.055;

      const rawDist = Math.hypot(o.x - cx, o.y - cy) || 1;
      if (rawDist < minKeepOut + o.r) {
        const push = (minKeepOut + o.r - rawDist) * 0.075;
        o.vx += ((o.x - cx) / rawDist) * push;
        o.vy += ((o.y - cy) / rawDist) * push;
      }

      for (let j = i + 1; j < activeNodes.length; j++) {
        const b = activeNodes[j];
        const ox = b.x - o.x;
        const oy = b.y - o.y;
        const od = Math.hypot(ox, oy) || 1;
        const minSep = o.r + b.r + (isMobile ? 24 : 18);
        if (od < minSep) {
          const overlap = (minSep - od) * 0.045;
          const nx = ox / od;
          const ny = oy / od;
          o.vx -= nx * overlap;
          o.vy -= ny * overlap;
          b.vx += nx * overlap;
          b.vy += ny * overlap;
        }
      }

      o.vx *= 0.91;
      o.vy *= 0.91;
      o.x += o.vx;
      o.y += o.vy;
    }
  }

  function drawConnections() {
    const cx = W / 2;
    const cy = H * 0.52;

    if (viewMode === 'brand') {
      // Draw gravitational spokes from Brand Planet Center to each Product Moon!
      activeNodes.forEach((node) => {
        ctx.save();
        ctx.beginPath();
        ctx.setLineDash(node.kind === 'rival' ? [4, 7] : [3, 5]);
        ctx.lineDashOffset = -time * 24;
        ctx.strokeStyle = node.kind === 'rival' ? 'rgba(255, 46, 147, 0.32)' : node.color + '55';
        ctx.lineWidth = node.kind === 'rival' ? 1.4 : 2;
        ctx.moveTo(cx, cy);
        ctx.lineTo(node.x, node.y);
        ctx.stroke();
        ctx.restore();
      });
      return;
    }

    // In Cosmos Mode: Draw Live Rivalry Tethers
    RIVALRIES.forEach((riv, idx) => {
      const left = activeNodes.find((o) => o.id === riv.leftId);
      const right = activeNodes.find((o) => o.id === riv.rightId);
      if (!left || !right) return;

      const grad = ctx.createLinearGradient(left.x, left.y, right.x, right.y);
      grad.addColorStop(0, left.color + '88');
      grad.addColorStop(0.5, '#ffffff55');
      grad.addColorStop(1, right.color + '88');

      ctx.save();
      ctx.beginPath();
      ctx.setLineDash([6, 6]);
      ctx.lineDashOffset = -time * 28;
      ctx.strokeStyle = grad;
      ctx.lineWidth = 2;
      ctx.moveTo(left.x, left.y);
      ctx.lineTo(right.x, right.y);
      ctx.stroke();
      ctx.restore();

      const t = (Math.sin(time * 2.2 + idx) + 1) / 2;
      const px = left.x + (right.x - left.x) * t;
      const py = left.y + (right.y - left.y) * t;
      ctx.beginPath();
      ctx.fillStyle = '#fff';
      ctx.arc(px, py, 3, 0, Math.PI * 2);
      ctx.fill();

      const mx = (left.x + right.x) / 2;
      const my = (left.y + right.y) / 2;
      const overlapsCenter = Math.hypot(mx - cx, my - cy) < (W < 600 ? 92 : 118);
      const overlapsOrb = activeNodes.some((n) => Math.hypot(mx - n.x, my - n.y) < n.r + 24);
      if (overlapsCenter || overlapsOrb) return;

      const total = riv.leftVotes + riv.rightVotes;
      const lPct = Math.round((riv.leftVotes / total) * 100);

      ctx.save();
      ctx.fillStyle = 'rgba(8, 11, 22, 0.88)';
      ctx.strokeStyle = 'rgba(255,255,255,0.18)';
      ctx.lineWidth = 1;
      roundRect(ctx, mx - 28, my - 9, 56, 18, 9);
      ctx.fill();
      ctx.stroke();

      ctx.font = '600 9.5px "JetBrains Mono", monospace';
      ctx.fillStyle = '#e5ecff';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(`⚡${lPct}:${100 - lPct}`, mx, my + 0.5);
      ctx.restore();
    });
  }

  const APPLE_VECTOR_PATH = typeof Path2D !== 'undefined'
    ? new Path2D('M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.97 6.33c.64-.78 1.08-1.86.96-2.94-.93.04-2.06.62-2.72 1.4-.58.68-1.1 1.79-.96 2.84 1.04.08 2.09-.52 2.72-1.3z')
    : null;
  const APPLE_INLINE_SVG = '<svg viewBox="0 0 24 24" width="22" height="22" fill="#FFFFFF" style="display:block;margin:auto"><path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.97 6.33c.64-.78 1.08-1.86.96-2.94-.93.04-2.06.62-2.72 1.4-.58.68-1.1 1.79-.96 2.84 1.04.08 2.09-.52 2.72-1.3z"/></svg>';

  function drawNodes() {
    activeNodes.forEach((o) => {
      const isSelected = selectedOrb && selectedOrb.id === o.id;

      ctx.save();
      const halo = ctx.createRadialGradient(o.x, o.y, o.r * 0.35, o.x, o.y, o.r * 1.95);
      halo.addColorStop(0, o.color + '44');
      halo.addColorStop(1, 'transparent');
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(o.x, o.y, o.r * 1.95, 0, Math.PI * 2);
      ctx.fill();

      const bodyGrad = ctx.createRadialGradient(
        o.x - o.r * 0.32,
        o.y - o.r * 0.35,
        o.r * 0.1,
        o.x,
        o.y,
        o.r
      );
      bodyGrad.addColorStop(0, 'rgba(255, 255, 255, 0.42)');
      bodyGrad.addColorStop(0.35, o.color + '58');
      bodyGrad.addColorStop(1, 'rgba(10, 13, 26, 0.94)');

      ctx.beginPath();
      ctx.arc(o.x, o.y, o.r, 0, Math.PI * 2);
      ctx.fillStyle = bodyGrad;
      ctx.fill();

      ctx.lineWidth = isSelected ? 2.8 : o.sponsored ? 2.4 : 1.6;
      ctx.strokeStyle = isSelected ? '#ffffff' : o.sponsored ? '#FFD166' : o.color;
      ctx.stroke();

      // Sponsored Meteor Crown Tag
      if (o.sponsored) {
        ctx.font = '700 8.5px "JetBrains Mono", monospace';
        ctx.fillStyle = '#FFD166';
        ctx.textAlign = 'center';
        ctx.fillText('★ BOOSTED', o.x, o.y - o.r - 8);
      }

      ctx.fillStyle = '#ffffff';
      ctx.font = `800 ${Math.round(o.r * 0.4)}px "Syne", "Space Grotesk", sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      if (o.sym === '' && APPLE_VECTOR_PATH) {
        const iconS = (o.r * 0.62) / 24;
        ctx.save();
        ctx.translate(o.x - 12 * iconS, o.y - (o.r < 28 ? 4 : 3) - 12 * iconS);
        ctx.scale(iconS, iconS);
        ctx.fill(APPLE_VECTOR_PATH);
        ctx.restore();
      } else {
        ctx.fillText(o.sym, o.x, o.y - (o.r < 28 ? 4 : 3));
      }

      ctx.font = o.r < 28 ? '600 10px "Space Grotesk", sans-serif' : '600 11px "Space Grotesk", sans-serif';
      ctx.fillStyle = '#f2f5ff';
      ctx.fillText(o.name, o.x, o.y + o.r + 12);

      const compactScore = o.r < 28 ? `${(o.score / 1000).toFixed(1)}k⚡` : `${o.score.toLocaleString()}⚡`;
      ctx.font = o.r < 28 ? '600 8px "JetBrains Mono", monospace' : '500 9.5px "JetBrains Mono", monospace';
      ctx.fillStyle = o.color;
      ctx.fillText(compactScore, o.x, o.y + o.r * 0.42);

      ctx.restore();
    });
  }

  function drawFX() {
    // Twinkling Background Challenger Stars (#13 to #10,000)
    stars.forEach((s) => {
      const a = s.alpha * (0.62 + 0.38 * Math.sin(time * 1.8 + s.twinkle));
      ctx.fillStyle = s.isChallengerStar ? `rgba(0, 240, 255, ${a * 0.65})` : `rgba(210, 225, 255, ${a})`;
      ctx.beginPath();
      ctx.arc(s.x * W, s.y * H, s.r, 0, Math.PI * 2);
      ctx.fill();
    });

    // Hyperspace Warp Streaks
    const cx = W / 2;
    const cy = H * 0.52;
    for (let i = warpStreaks.length - 1; i >= 0; i--) {
      const ws = warpStreaks[i];
      ws.dist += ws.spd;
      ws.life -= 0.032;
      if (ws.life <= 0) {
        warpStreaks.splice(i, 1);
        continue;
      }
      ctx.save();
      ctx.globalAlpha = ws.life;
      ctx.strokeStyle = ws.color;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ws.ang) * ws.dist, cy + Math.sin(ws.ang) * ws.dist);
      ctx.lineTo(cx + Math.cos(ws.ang) * (ws.dist + ws.len), cy + Math.sin(ws.ang) * (ws.dist + ws.len));
      ctx.stroke();
      ctx.restore();
    }

    // Ripples
    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i];
      rp.r += 4.4;
      rp.alpha *= 0.94;
      ctx.save();
      ctx.beginPath();
      ctx.arc(rp.x, rp.y, rp.r, 0, Math.PI * 2);
      ctx.strokeStyle = rp.color;
      ctx.globalAlpha = rp.alpha;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.restore();
      if (rp.alpha < 0.03 || rp.r > rp.maxR) ripples.splice(i, 1);
    }

    // Particles
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i];
      p.x += p.vx;
      p.y += p.vy;
      p.vx *= 0.96;
      p.vy *= 0.96;
      p.life -= p.decay;
      if (p.life <= 0) {
        particles.splice(i, 1);
        continue;
      }
      ctx.save();
      ctx.globalAlpha = p.life;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Floating +10⚡ labels
    for (let i = floatingTexts.length - 1; i >= 0; i--) {
      const ft = floatingTexts[i];
      ft.y -= 1.2;
      ft.life -= 0.022;
      if (ft.life <= 0) {
        floatingTexts.splice(i, 1);
        continue;
      }
      ctx.save();
      ctx.globalAlpha = ft.life;
      ctx.font = '700 13px "JetBrains Mono", monospace';
      ctx.fillStyle = ft.color;
      ctx.textAlign = 'center';
      ctx.fillText(ft.text, ft.x, ft.y);
      ctx.restore();
    }
  }

  function roundRect(context, x, y, w, h, r) {
    context.beginPath();
    context.moveTo(x + r, y);
    context.arcTo(x + w, y, x + w, y + h, r);
    context.arcTo(x + w, y + h, x, y + h, r);
    context.arcTo(x, y + h, x, y, r);
    context.arcTo(x, y, x + w, y, r);
    context.closePath();
  }

  // --- SUPERNOVA HOLD LOOP ---
  const chargeBar = document.getElementById('chargeBar');
  const supernovaBtn = document.getElementById('supernovaBtn');
  const CIRCUMFERENCE = 459;

  function updateSupernovaCharge() {
    const activeColor = viewMode === 'brand' && zoomedBrand ? zoomedBrand.color : sponsorState.color;
    if (isCharging) {
      chargeProgress = Math.min(1, chargeProgress + 0.022);
      if (Math.random() > 0.4) {
        const ang = Math.random() * Math.PI * 2;
        const dist = 120 + Math.random() * 50;
        particles.push({
          x: W / 2 + Math.cos(ang) * dist,
          y: H * 0.52 + Math.sin(ang) * dist,
          vx: -Math.cos(ang) * 4.2,
          vy: -Math.sin(ang) * 4.2,
          life: 0.7,
          decay: 0.035,
          color: activeColor,
          size: 2.5
        });
      }
      if (chargeProgress >= 1) {
        isCharging = false;
        supernovaBtn.classList.remove('charging');
        chargeProgress = 0;
        triggerSupernovaUnlock();
      }
    } else if (chargeProgress > 0) {
      chargeProgress = Math.max(0, chargeProgress - 0.04);
    }
    chargeBar.style.strokeDashoffset = String(CIRCUMFERENCE * (1 - chargeProgress));
  }

  function triggerSupernovaUnlock() {
    const activeColor = viewMode === 'brand' && zoomedBrand ? zoomedBrand.color : sponsorState.color;
    if (viewMode === 'brand' && zoomedBrand) {
      document.getElementById('vaultTitle').textContent = `${zoomedBrand.name.toUpperCase()} — VIP FAN VAULT`;
      document.getElementById('vaultOffer').textContent = `Exclusive Priority Drop on ${zoomedBrand.moons[0]}`;
      document.getElementById('vaultCode').textContent = `${zoomedBrand.id.toUpperCase().slice(0, 6)}-2026`;
    } else {
      document.getElementById('vaultTitle').textContent = sponsorState.vaultTitle;
      document.getElementById('vaultOffer').textContent = sponsorState.vaultOffer;
      document.getElementById('vaultCode').textContent = sponsorState.vaultCode;
    }

    sfx.playSupernovaBoom();
    spawnRipple(W / 2, H * 0.52, activeColor, 420);
    spawnBurst(W / 2, H * 0.52, activeColor, 55);
    spawnBurst(W / 2, H * 0.52, '#FFD166', 35);
    openModal('vaultModal');
  }

  // Init Level 1 Cosmos
  rebuildActiveNodes();

  function animate() {
    time += 0.016;
    ctx.clearRect(0, 0, W, H);
    drawSpacetimeGrid();
    drawFX();
    stepPhysics();
    drawConnections();
    drawNodes();
    updateSupernovaCharge();
    requestAnimationFrame(animate);
  }
  requestAnimationFrame(animate);

  // --- CANVAS INTERACTION (SINGLE TAP = BOOST, DOUBLE TAP = ZOOM INTO PRODUCT MOONS!) ---
  function findNodeAt(x, y) {
    for (let i = activeNodes.length - 1; i >= 0; i--) {
      const o = activeNodes[i];
      if (Math.hypot(x - o.x, y - o.y) <= o.r + 8) return o;
    }
    return null;
  }

  function findRivalryMidpointAt(x, y) {
    if (viewMode !== 'cosmos') return -1;
    for (let i = 0; i < RIVALRIES.length; i++) {
      const riv = RIVALRIES[i];
      const l = activeNodes.find((o) => o.id === riv.leftId);
      const r = activeNodes.find((o) => o.id === riv.rightId);
      if (!l || !r) continue;
      const mx = (l.x + r.x) / 2;
      const my = (l.y + r.y) / 2;
      if (Math.hypot(x - mx, y - my) <= 34) return i;
    }
    return -1;
  }

  canvas.addEventListener('pointerdown', (e) => {
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    pointer.active = true;
    pointerDownPos = { x: e.clientX, y: e.clientY };
    pointerMoved = false;

    const hit = findNodeAt(e.clientX, e.clientY);
    if (hit) draggedOrb = hit;
  });

  window.addEventListener('pointermove', (e) => {
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    pointer.active = true;
    if (Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y) > 7) {
      pointerMoved = true;
    }
    if (draggedOrb) {
      draggedOrb.vx = (e.clientX - draggedOrb.x) * 0.35;
      draggedOrb.vy = (e.clientY - draggedOrb.y) * 0.35;
      draggedOrb.x = e.clientX;
      draggedOrb.y = e.clientY;
    }
  });

  window.addEventListener('pointerup', (e) => {
    if (draggedOrb && !pointerMoved) {
      const now = performance.now();
      const isDoubleTap = lastClickedId === draggedOrb.id && now - lastClickTime < 360;
      lastClickTime = now;
      lastClickedId = draggedOrb.id;

      if (isDoubleTap && draggedOrb.refBrand) {
        const targetBrand = draggedOrb.refBrand;
        draggedOrb = null;
        zoomIntoBrand(targetBrand);
        return;
      }

      selectedOrb = draggedOrb;
      boostNode(draggedOrb, 10);
      renderOrbPopover(draggedOrb);
    } else if (!draggedOrb && !pointerMoved && e.target === canvas) {
      const rivIdx = findRivalryMidpointAt(e.clientX, e.clientY);
      if (rivIdx !== -1) {
        activeRivalryIdx = rivIdx;
        renderClashModal();
        openModal('clashModal');
      } else {
        spawnRipple(e.clientX, e.clientY, 'rgba(0, 240, 255, 0.45)', 95);
      }
    }
    draggedOrb = null;
  });

  // --- SUPERNOVA HOLD ---
  function beginHold(e) {
    e.preventDefault();
    isCharging = true;
    supernovaBtn.classList.add('charging');
    sfx.startCharge();
  }

  function endHold() {
    if (isCharging && chargeProgress < 0.35) {
      chargeProgress = 0.48;
      spawnRipple(W / 2, H * 0.52, sponsorState.color, 200);
      document.getElementById('supernovaCtaText').textContent = 'KEEP HOLDING 1s! ⚡';
      setTimeout(() => {
        document.getElementById('supernovaCtaText').textContent =
          viewMode === 'brand' ? 'HOLD FOR BRAND DROP' : 'HOLD TO CRACK VAULT';
      }, 1400);
    }
    isCharging = false;
    supernovaBtn.classList.remove('charging');
    sfx.stopCharge();
  }

  supernovaBtn.addEventListener('pointerdown', beginHold);
  supernovaBtn.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  window.addEventListener('pointerup', endHold);
  supernovaBtn.addEventListener('pointercancel', endHold);

  // 3D Tilt on Vault Card
  const holoWrapper = document.getElementById('holoCardWrapper');
  const holoCard = document.getElementById('holoCard');
  const holoGlare = document.getElementById('holoGlare');

  holoWrapper.addEventListener('pointermove', (e) => {
    const rect = holoCard.getBoundingClientRect();
    const px = (e.clientX - rect.left) / rect.width;
    const py = (e.clientY - rect.top) / rect.height;
    holoCard.style.transform = `rotateX(${(0.5 - py) * 18}deg) rotateY(${(px - 0.5) * 18}deg)`;
    holoGlare.style.background = `radial-gradient(circle at ${px * 100}% ${py * 100}%, rgba(255,255,255,0.26), transparent 58%)`;
  });
  holoWrapper.addEventListener('pointerleave', () => {
    holoCard.style.transform = 'rotateX(0deg) rotateY(0deg)';
  });

  document.getElementById('copyVaultCode').addEventListener('click', (e) => {
    const code = document.getElementById('vaultCode').textContent;
    if (navigator.clipboard) navigator.clipboard.writeText(code).catch(() => {});
    e.currentTarget.textContent = 'Copied ✓';
    sfx.playPulse(1.3);
    setTimeout(() => {
      const btn = document.getElementById('copyVaultCode');
      if (btn) btn.textContent = 'Copy';
    }, 1600);
  });

  document.getElementById('claimDropBtn').addEventListener('click', () => {
    closeAllModals();
    spawnBurst(W / 2, H * 0.52, '#B8FF01', 45);
    sfx.playSupernovaBoom();
  });

  // --- POPOVER ---
  const popoverEl = document.getElementById('orbPopover');
  function renderOrbPopover(node) {
    document.getElementById('popCat').textContent = node.kind === 'moon' ? 'PRODUCT MOON' : node.cat.toUpperCase();
    document.getElementById('popRank').textContent =
      node.refBrand ? `#${getBrandRank(node.refBrand.id)} GLOBAL` : 'SOLAR ORBIT';
    document.getElementById('popName').textContent = node.name.replace('⚔️ ', '');
    document.getElementById('popTagline').textContent = node.tagline;
    document.getElementById('popScore').textContent = node.score.toLocaleString();
    document.getElementById('popHype').textContent = `${node.hype}%`;

    const zoomBtn = document.getElementById('popZoomBtn');
    if (node.refBrand) {
      zoomBtn.classList.remove('hidden');
      zoomBtn.textContent = `🔭 Zoom Inside ${node.refBrand.name} (${node.refBrand.moons.length} Moons)`;
    } else {
      zoomBtn.classList.add('hidden');
    }
    popoverEl.classList.remove('hidden');
  }

  document.getElementById('closePopover').addEventListener('click', () => {
    popoverEl.classList.add('hidden');
    selectedOrb = null;
  });

  document.getElementById('popZoomBtn').addEventListener('click', () => {
    if (selectedOrb && selectedOrb.refBrand) {
      zoomIntoBrand(selectedOrb.refBrand);
    }
  });

  document.getElementById('popBoostBtn').addEventListener('click', () => {
    if (selectedOrb) boostNode(selectedOrb, 10);
  });

  document.getElementById('popClashBtn').addEventListener('click', () => {
    renderClashModal();
    openModal('clashModal');
  });

  // --- CATEGORY GALAXY SWITCHING (LEVEL 1 <-> LEVEL 2) ---
  document.getElementById('categoryPills').addEventListener('click', (e) => {
    const btn = e.target.closest('.cat-pill');
    if (!btn) return;
    viewMode = 'cosmos';
    zoomedBrand = null;
    activeCategory = btn.dataset.cat;
    document.querySelectorAll('.cat-pill').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    triggerHyperspaceFX('#00F0FF');
    rebuildActiveNodes();
  });

  function toggleSound() {
    sfx.enabled = !sfx.enabled;
    const html = sfx.enabled
      ? '🔊 <span class="btn-mini-label">SFX</span>'
      : '🔇 <span class="btn-mini-label">OFF</span>';
    const dBtn = document.getElementById('soundToggle');
    const mBtn = document.getElementById('soundToggleMobile');
    if (dBtn) dBtn.innerHTML = html;
    if (mBtn) mBtn.innerHTML = html;
  }
  document.getElementById('soundToggle').addEventListener('click', toggleSound);
  const mobileSfxBtn = document.getElementById('soundToggleMobile');
  if (mobileSfxBtn) mobileSfxBtn.addEventListener('click', toggleSound);

  // --- MODALS & DOCK ---
  function closeAllModals() {
    document.querySelectorAll('.overlay-backdrop').forEach((m) => m.classList.add('hidden'));
    document.querySelectorAll('.dock-btn').forEach((b) => b.classList.remove('active'));
    document.getElementById('dockCosmos').classList.add('active');
  }

  function openModal(id) {
    document.querySelectorAll('.overlay-backdrop').forEach((m) => m.classList.add('hidden'));
    document.getElementById(id).classList.remove('hidden');
  }

  document.querySelectorAll('[data-close]').forEach((btn) => btn.addEventListener('click', closeAllModals));
  document.querySelectorAll('.overlay-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) closeAllModals();
    });
  });

  function setActiveDock(btn) {
    document.querySelectorAll('.dock-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    sfx.playPulse(1.15);
  }

  document.getElementById('dockCosmos').addEventListener('click', closeAllModals);

  document.getElementById('dockSwipe').addEventListener('click', (e) => {
    setActiveDock(e.currentTarget);
    renderSwipeCard();
    openModal('swipeModal');
  });

  document.getElementById('dockClash').addEventListener('click', (e) => {
    setActiveDock(e.currentTarget);
    renderClashModal();
    openModal('clashModal');
  });

  document.getElementById('dockAura').addEventListener('click', (e) => {
    setActiveDock(e.currentTarget);
    drawStoryPoster();
    openModal('auraModal');
  });

  document.getElementById('dockBrandSim').addEventListener('click', (e) => {
    setActiveDock(e.currentTarget);
    updateWhatsAppEnquiryLink();
    openModal('brandSimModal');
  });

  // --- REELS-STYLE FAST SWIPE CLASH DECK (CHALLENGER DISCOVERY) ---
  function renderSwipeCard() {
    const match = SWIPE_DECK[swipeIdx % SWIPE_DECK.length];
    const left = ALL_BRANDS.find((b) => b.id === match.leftId);
    const right = ALL_BRANDS.find((b) => b.id === match.rightId);
    lastSwipeWinnerId = left.id;

    document.getElementById('swipeCatTag').textContent = `${match.cat} • MATCH #${(swipeIdx % SWIPE_DECK.length) + 1} OF ${SWIPE_DECK.length}`;
    document.getElementById('swipePrompt').textContent = match.prompt;

    document.getElementById('swipeLeftSym').textContent = left.sym;
    document.getElementById('swipeLeftName').textContent = left.name;
    document.getElementById('swipeLeftRank').textContent = `Global Rank #${getBrandRank(left.id)} • ${left.score.toLocaleString()}⚡`;

    document.getElementById('swipeRightSym').textContent = right.sym;
    document.getElementById('swipeRightName').textContent = right.name;
    document.getElementById('swipeRightRank').textContent = `Global Rank #${getBrandRank(right.id)} • ${right.score.toLocaleString()}⚡`;
  }

  function handleSwipeVote(brandId) {
    const brand = ALL_BRANDS.find((b) => b.id === brandId);
    if (brand) {
      brand.score += 25;
      if (window.AuraDB) window.AuraDB.queuePulse(brand.id, 25);
      lastSwipeWinnerId = brand.id;
      if (!userVotedBrands.includes(brand.id)) {
        userVotedBrands.push(brand.id);
        updateAuraBadge();
      }
      sfx.playPulse(1.25);
    }
    swipeIdx++;
    renderSwipeCard();
  }

  document.getElementById('swipeLeftCard').addEventListener('click', () => {
    handleSwipeVote(SWIPE_DECK[swipeIdx % SWIPE_DECK.length].leftId);
  });
  document.getElementById('swipeRightCard').addEventListener('click', () => {
    handleSwipeVote(SWIPE_DECK[swipeIdx % SWIPE_DECK.length].rightId);
  });
  document.getElementById('skipSwipeBtn').addEventListener('click', () => {
    swipeIdx++;
    sfx.playPulse(0.9);
    renderSwipeCard();
  });
  document.getElementById('warpFromSwipeBtn').addEventListener('click', () => {
    const b = ALL_BRANDS.find((x) => x.id === lastSwipeWinnerId);
    if (b) zoomIntoBrand(b);
  });

  // --- RIVALRY CLASH ARENA + GOOGLE SEO PREVIEW ---
  function renderClashModal() {
    const tabsEl = document.getElementById('rivalryTabs');
    tabsEl.innerHTML = '';
    RIVALRIES.forEach((r, idx) => {
      const l = ALL_BRANDS.find((o) => o.id === r.leftId);
      const rt = ALL_BRANDS.find((o) => o.id === r.rightId);
      const tab = document.createElement('button');
      tab.className = `riv-tab ${idx === activeRivalryIdx ? 'active' : ''}`;
      tab.textContent = `${l.name} ⚡ ${rt.name}`;
      tab.addEventListener('click', () => {
        activeRivalryIdx = idx;
        sfx.playPulse(1.1);
        renderClashModal();
      });
      tabsEl.appendChild(tab);
    });

    const riv = RIVALRIES[activeRivalryIdx];
    const left = ALL_BRANDS.find((o) => o.id === riv.leftId);
    const right = ALL_BRANDS.find((o) => o.id === riv.rightId);
    const total = riv.leftVotes + riv.rightVotes;
    const lPct = Math.round((riv.leftVotes / total) * 100);
    const rPct = 100 - lPct;

    const lb = document.getElementById('leftBadge');
    if (left.sym === '') lb.innerHTML = APPLE_INLINE_SVG;
    else lb.textContent = left.sym;
    lb.style.background = left.color + '28';
    lb.style.border = `1.5px solid ${left.color}`;
    document.getElementById('leftName').textContent = left.name;
    document.getElementById('leftTag').textContent = left.tagline;
    document.getElementById('leftPct').textContent = `${lPct}%`;
    document.getElementById('leftVotes').textContent = `${riv.leftVotes.toLocaleString()} Pulses`;

    const rb = document.getElementById('rightBadge');
    rb.textContent = right.sym;
    rb.style.background = right.color + '28';
    rb.style.border = `1.5px solid ${right.color}`;
    document.getElementById('rightName').textContent = right.name;
    document.getElementById('rightTag').textContent = right.tagline;
    document.getElementById('rightPct').textContent = `${rPct}%`;
    document.getElementById('rightVotes').textContent = `${riv.rightVotes.toLocaleString()} Pulses`;

    document.getElementById('tugBarFill').style.width = `${lPct}%`;
    document.getElementById('tugSpark').style.left = `${lPct}%`;
    document.getElementById('clashQuestion').textContent = riv.question;
    document.getElementById('voteLeftBtn').textContent = `⚡ Boost ${left.name}`;
    document.getElementById('voteRightBtn').textContent = `⚡ Boost ${right.name}`;

    document.getElementById('seoSlug').textContent = riv.slug;
    document.getElementById('seoTitle').textContent = `${left.name} vs ${right.name} (Live 2026 Verdict) — ${total.toLocaleString()} Real Buyer Votes | AURAGRAVITY`;
    document.getElementById('seoDesc').textContent = `★★★★★ Rating: 4.9/5 (${total.toLocaleString()} votes) • Live real-time pulse: ${lPct}% choose ${left.name} vs ${rPct}% ${right.name}. Explore ${left.moons[0]} vs ${right.moons[0]} & unlock active brand drops.`;
  }

  document.getElementById('voteLeftBtn').addEventListener('click', () => {
    const riv = RIVALRIES[activeRivalryIdx];
    riv.leftVotes += 25;
    const b = ALL_BRANDS.find((x) => x.id === riv.leftId);
    if (b) {
      b.score += 15;
      if (window.AuraDB) window.AuraDB.queuePulse(b.id, 15);
    }
    if (window.AuraDB) window.AuraDB.voteRivalry(riv.id, 'left', 25);
    sfx.playPulse(1.15);
    renderClashModal();
  });

  document.getElementById('voteRightBtn').addEventListener('click', () => {
    const riv = RIVALRIES[activeRivalryIdx];
    riv.rightVotes += 25;
    const b = ALL_BRANDS.find((x) => x.id === riv.rightId);
    if (b) {
      b.score += 15;
      if (window.AuraDB) window.AuraDB.queuePulse(b.id, 15);
    }
    if (window.AuraDB) window.AuraDB.voteRivalry(riv.id, 'right', 25);
    sfx.playPulse(1.15);
    renderClashModal();
  });

  // --- INSTAGRAM 9:16 "TASTE AURA" POSTER ---
  const ARCHETYPES = [
    { title: 'CYBER-LUXE MAVERICK', rarity: 'TOP 0.7% GLOBAL TASTE AURA', c1: '#00F0FF', c2: '#FF2E93' },
    { title: 'D2C CULT HUNTER', rarity: 'TOP 1.1% EARLY ADOPTER', c1: '#B8FF01', c2: '#00B8FF' },
    { title: 'DESIGN PURIST ARCHITECT', rarity: 'TOP 0.4% AESTHETIC AURA', c1: '#FF5E3A', c2: '#FFD166' }
  ];
  let archetypeIdx = 0;

  function drawStoryPoster() {
    const sc = document.getElementById('storyCanvas');
    const sctx = sc.getContext('2d');
    const arch = ARCHETYPES[archetypeIdx % ARCHETYPES.length];

    const bg = sctx.createLinearGradient(0, 0, 540, 960);
    bg.addColorStop(0, '#070914');
    bg.addColorStop(0.5, '#10142c');
    bg.addColorStop(1, '#06070f');
    sctx.fillStyle = bg;
    sctx.fillRect(0, 0, 540, 960);

    const glow1 = sctx.createRadialGradient(270, 310, 20, 270, 310, 250);
    glow1.addColorStop(0, arch.c1 + '66');
    glow1.addColorStop(0.55, arch.c2 + '33');
    glow1.addColorStop(1, 'transparent');
    sctx.fillStyle = glow1;
    sctx.fillRect(0, 0, 540, 960);

    sctx.strokeStyle = 'rgba(255,255,255,0.18)';
    sctx.lineWidth = 2;
    roundRect(sctx, 26, 26, 488, 908, 30);
    sctx.stroke();

    sctx.fillStyle = '#00F0FF';
    sctx.font = '700 16px "JetBrains Mono", monospace';
    sctx.textAlign = 'center';
    sctx.fillText('✦ AURAGRAVITY • 2026 TASTE RECEIPT ✦', 270, 78);

    sctx.strokeStyle = arch.c1;
    sctx.lineWidth = 3;
    sctx.beginPath();
    sctx.arc(270, 285, 108, 0, Math.PI * 2);
    sctx.stroke();

    sctx.fillStyle = '#ffffff';
    sctx.font = '800 54px "Syne", sans-serif';
    sctx.fillText('98.4', 270, 294);
    sctx.font = '600 14px "JetBrains Mono", monospace';
    sctx.fillStyle = arch.c1;
    sctx.fillText('AURA GRAVITY SCORE', 270, 330);

    sctx.fillStyle = '#FFD166';
    sctx.font = '700 14px "JetBrains Mono", monospace';
    sctx.fillText(arch.rarity, 270, 466);

    sctx.fillStyle = '#ffffff';
    let titleSize = 28;
    sctx.font = `800 ${titleSize}px "Syne", "Space Grotesk", sans-serif`;
    while (sctx.measureText(arch.title).width > 432 && titleSize > 16) {
      titleSize -= 1;
      sctx.font = `800 ${titleSize}px "Syne", "Space Grotesk", sans-serif`;
    }
    sctx.fillText(arch.title, 270, 510);

    const pickedIds = userVotedBrands.length > 0 ? userVotedBrands.slice(-3) : ['apple', 'porsche', 'nike'];
    const pickedBrands = pickedIds.map((id) => ALL_BRANDS.find((o) => o.id === id)).filter(Boolean);

    sctx.font = '600 14px "JetBrains Mono", monospace';
    sctx.fillStyle = '#9aa5cc';
    sctx.fillText('MY GRAVITY POWER PICKS:', 270, 575);

    pickedBrands.forEach((po, idx) => {
      const y = 605 + idx * 68;
      sctx.fillStyle = 'rgba(255,255,255,0.07)';
      sctx.strokeStyle = po.color + '88';
      sctx.lineWidth = 1.5;
      roundRect(sctx, 66, y, 408, 54, 14);
      sctx.fill();
      sctx.stroke();

      sctx.textAlign = 'left';
      sctx.fillStyle = '#ffffff';
      sctx.font = '700 20px "Space Grotesk", sans-serif';
      sctx.fillText(`${po.sym}  ${po.name}`, 90, y + 33);

      sctx.textAlign = 'right';
      sctx.fillStyle = po.color;
      sctx.font = '700 16px "JetBrains Mono", monospace';
      sctx.fillText(`${po.score.toLocaleString()}⚡`, 452, y + 33);
    });

    sctx.textAlign = 'center';
    sctx.fillStyle = '#ffffff';
    sctx.font = '700 17px "Space Grotesk", sans-serif';
    sctx.fillText('Check Your Brand Aura → auragravity.in', 270, 868);
  }

  document.getElementById('shuffleAuraBtn').addEventListener('click', () => {
    archetypeIdx++;
    const rand = ALL_BRANDS[Math.floor(Math.random() * ALL_BRANDS.length)];
    if (!userVotedBrands.includes(rand.id)) userVotedBrands.push(rand.id);
    updateAuraBadge();
    sfx.playPulse(1.2);
    drawStoryPoster();
  });

  document.getElementById('downloadStoryBtn').addEventListener('click', () => {
    drawStoryPoster();
    const sc = document.getElementById('storyCanvas');
    sfx.playSupernovaBoom();
    if (sc.toBlob) {
      sc.toBlob(async (blob) => {
        if (!blob) return;
        const file = new File([blob], 'my-gravity-taste-aura-2026.png', { type: 'image/png' });
        if (navigator.canShare && navigator.canShare({ files: [file] })) {
          try {
            await navigator.share({ files: [file], title: 'My 2026 Brand Taste Aura' });
            return;
          } catch (_) {}
        }
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.download = 'my-gravity-taste-aura-2026.png';
        link.href = url;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 4000);
      }, 'image/png');
    } else {
      const link = document.createElement('a');
      link.download = 'my-gravity-taste-aura-2026.png';
      link.href = sc.toDataURL('image/png');
      link.click();
    }
  });

  // --- BRAND AD STUDIO (LOCAL DEMO PREVIEW ONLY + WHATSAPP ENQUIRY) ---
  let chosenSimColor = '#FF5E3A';
  function updateWhatsAppEnquiryLink() {
    const waBtn = document.getElementById('whatsappEnquiryBtn');
    if (!waBtn) return;
    const brandName = (document.getElementById('simBrandInput')?.value || 'My Brand').trim();
    const placementSel = document.getElementById('simPlacementSelect');
    const placementLabel = placementSel?.options[placementSel.selectedIndex]?.text || 'Center Supernova Vault';
    const offer = (document.getElementById('simOfferInput')?.value || '').trim();
    const code = (document.getElementById('simCodeInput')?.value || '').trim();
    const msg = `Hi AuraGravity Team! I want to advertise my brand on AuraGravity:\n• Brand: ${brandName}\n• Placement: ${placementLabel}\n• Offer: ${offer}\n• Code: ${code}`;
    waBtn.href = `https://wa.me/917417174025?text=${encodeURIComponent(msg)}`;
  }

  ['simBrandInput', 'simPlacementSelect', 'simOfferInput', 'simCodeInput'].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('input', updateWhatsAppEnquiryLink);
  });
  updateWhatsAppEnquiryLink();

  const simMobileTabs = document.getElementById('simMobileTabs');
  const simGrid = document.getElementById('simGrid');
  if (simMobileTabs && simGrid) {
    simMobileTabs.addEventListener('click', (e) => {
      const btn = e.target.closest('.sim-tab-btn');
      if (!btn) return;
      simMobileTabs.querySelectorAll('.sim-tab-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      simGrid.dataset.activeTab = btn.dataset.simTab;
      sfx.playPulse(1.1);
    });
  }

  document.getElementById('simColorSwatches').addEventListener('click', (e) => {
    const sw = e.target.closest('.swatch');
    if (!sw) return;
    document.querySelectorAll('.swatch').forEach((s) => s.classList.remove('active'));
    sw.classList.add('active');
    chosenSimColor = sw.dataset.color;
  });

  document.getElementById('brandSimForm').addEventListener('submit', (e) => {
    e.preventDefault();
    const brandName = document.getElementById('simBrandInput').value.trim() || 'CAREMYVEHICLE';
    const placement = document.getElementById('simPlacementSelect').value;
    const offer = document.getElementById('simOfferInput').value.trim() || 'Exclusive VIP Drop';
    const code = document.getElementById('simCodeInput').value.trim() || 'VIP-2026';

    closeAllModals();

    if (placement === 'meteor') {
      // Local Demo Preview Only (does not overwrite global DB)
      viewMode = 'cosmos';
      activeCategory = 'all';
      const id = brandName.toLowerCase().replace(/[^a-z0-9]/g, '') || 'demobrand';
      let demoBrand = ALL_BRANDS.find((b) => b.id === id);
      if (!demoBrand) {
        demoBrand = {
          id,
          name: brandName,
          sym: brandName.slice(0, 3).toUpperCase(),
          cat: 'auto',
          vip: true,
          sponsored: true,
          color: chosenSimColor,
          score: 9520,
          hype: 96,
          tagline: 'Demo Preview Brand • Contact on WhatsApp to Go Live',
          rivals: ['apple', 'thar'],
          moons: [`${brandName} Flagship`, `${brandName} VIP Pass`, `${brandName} 2026`]
        };
        ALL_BRANDS.push(demoBrand);
      } else {
        demoBrand.vip = true;
        demoBrand.sponsored = true;
        demoBrand.color = chosenSimColor;
        demoBrand.score = Math.max(demoBrand.score, 9520);
      }
      triggerHyperspaceFX(chosenSimColor);
      rebuildActiveNodes(demoBrand.id);
      spawnBurst(W / 2, H * 0.52, chosenSimColor, 55);
      sfx.playSupernovaBoom();
    } else {
      // Local Center Supernova Demo Preview Only
      viewMode = 'cosmos';
      sponsorState.brand = brandName.toUpperCase();
      sponsorState.sub = offer.slice(0, 32) + (offer.length > 32 ? '…' : '');
      sponsorState.color = chosenSimColor;
      sponsorState.vaultTitle = `${brandName.toUpperCase()} — DEMO PREVIEW`;
      sponsorState.vaultOffer = offer;
      sponsorState.vaultCode = code.toUpperCase();
      rebuildActiveNodes();
      spawnRipple(W / 2, H * 0.52, chosenSimColor, 440);
      spawnBurst(W / 2, H * 0.52, chosenSimColor, 55);
      sfx.playSupernovaBoom();
    }
  });

  // Filter out retired niche D2C brands if still present in remote DB
  const RETIRED_BRAND_IDS = new Set([
    'mokobara', 'nashermiles', 'comet', 'minimalist', 'atomberg',
    'nykaa', 'boat', 'zerodha', 'cred', 'nothing', 'newbalance', 'maruti'
  ]);

  // --- LIVE DATABASE HYDRATION & MULTI-DEVICE SYNC ---
  async function syncFromDatabase(isInitial = false) {
    if (!window.AuraDB) return;
    const data = await window.AuraDB.loadState();
    if (!data) return;

    if (Array.isArray(data.brands) && data.brands.length > 0) {
      data.brands.forEach((dbBrand) => {
        if (RETIRED_BRAND_IDS.has(dbBrand.id)) return;
        const local = ALL_BRANDS.find((b) => b.id === dbBrand.id);
        if (local) {
          local.score = Math.max(local.score, Number(dbBrand.score) || local.score);
          local.sponsored = Boolean(dbBrand.sponsored);
          local.color = dbBrand.color || local.color;
          if (Array.isArray(dbBrand.moons) && dbBrand.moons.length > 0) local.moons = dbBrand.moons;
        } else {
          ALL_BRANDS.push({
            id: dbBrand.id,
            name: dbBrand.name,
            sym: dbBrand.sym || dbBrand.name.slice(0, 3).toUpperCase(),
            cat: dbBrand.cat || 'lifestyle',
            vip: Boolean(dbBrand.vip),
            sponsored: Boolean(dbBrand.sponsored),
            color: dbBrand.color || '#00F0FF',
            score: Number(dbBrand.score) || 7600,
            hype: Number(dbBrand.hype) || 94,
            tagline: dbBrand.tagline || 'Live Brand in AuraGravity',
            rivals: dbBrand.rivals || ['apple', 'thar'],
            moons: dbBrand.moons || [`${dbBrand.name} Pro`]
          });
        }
      });

      // Update live scores of visible floating orbs smoothly without resetting positions!
      activeNodes.forEach((node) => {
        if (node.refBrand) {
          node.score = node.refBrand.score;
        }
      });
      if (isInitial) rebuildActiveNodes();
    }

    if (Array.isArray(data.rivalries)) {
      data.rivalries.forEach((dr) => {
        const localRiv = RIVALRIES.find((r) => r.id === dr.id);
        if (localRiv) {
          localRiv.leftVotes = Math.max(localRiv.leftVotes, Number(dr.leftVotes) || localRiv.leftVotes);
          localRiv.rightVotes = Math.max(localRiv.rightVotes, Number(dr.rightVotes) || localRiv.rightVotes);
        }
      });
    }

    if (data.supernova && data.supernova.brand && !/NOTHING|CRED/i.test(data.supernova.brand)) {
      const changed = sponsorState.brand !== data.supernova.brand || sponsorState.color !== data.supernova.color;
      Object.assign(sponsorState, data.supernova);
      if (changed && viewMode === 'cosmos') rebuildActiveNodes();
    }
  }

  syncFromDatabase(true);
  setInterval(() => syncFromDatabase(false), 6000);
})();
