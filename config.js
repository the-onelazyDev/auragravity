// ============================================================================
// AURAGRAVITY DATABASE CONFIGURATION (₹0 FREE STACK)
//
// Mode 1 (Default Local Dev): Leave SUPABASE_URL empty -> automatically stores
//         everything in your local SQLite database (`auragravity.db` via server.py)!
//
// Mode 2 (Free Cloud Production on Cloudflare Pages / Vercel):
//         1. Create a free ₹0 project at https://supabase.com
//         2. Run `supabase_schema.sql` inside Supabase -> SQL Editor
//         3. Paste your Project URL & anon public key below!
// ============================================================================
window.AURAGRAVITY_CONFIG = {
  SUPABASE_URL: '',      // e.g. 'https://xyzcompany.supabase.co'
  SUPABASE_ANON_KEY: ''  // e.g. 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'
};
