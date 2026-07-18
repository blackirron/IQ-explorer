// Loaded before app.js. Exposes window.Auth with everything the rest of
// the app needs: current session state, an access-token getter for API
// calls, and login/signup/logout actions.

let supabaseClient = null;
let currentSession = null;

async function initSupabase() {
  const res = await fetch('/api/config');
  const config = await res.json();

  if (!config.supabase_url || !config.supabase_anon_key) {
    throw new Error('Supabase is not configured on the server yet - check SUPABASE_URL and SUPABASE_ANON_KEY in .env');
  }

  supabaseClient = supabase.createClient(config.supabase_url, config.supabase_anon_key);

  const { data } = await supabaseClient.auth.getSession();
  currentSession = data.session;

  supabaseClient.auth.onAuthStateChange((_event, session) => {
    currentSession = session;
  });

  return currentSession;
}

async function signUp(email, password) {
  const { data, error } = await supabaseClient.auth.signUp({ email, password });
  if (error) throw new Error(error.message);
  currentSession = data.session;
  return data;
}

async function signIn(email, password) {
  const { data, error } = await supabaseClient.auth.signInWithPassword({ email, password });
  if (error) throw new Error(error.message);
  currentSession = data.session;
  return data;
}

async function signOut() {
  await supabaseClient.auth.signOut();
  currentSession = null;
}

function getAccessToken() {
  return currentSession ? currentSession.access_token : null;
}

function isLoggedIn() {
  return currentSession !== null;
}

async function authedFetch(url, options = {}) {
  const token = getAccessToken();
  if (!token) throw new Error('Not logged in');

  const headers = { ...(options.headers || {}), 'Authorization': `Bearer ${token}` };
  return fetch(url, { ...options, headers });
}

window.Auth = { initSupabase, signUp, signIn, signOut, getAccessToken, isLoggedIn, authedFetch };
