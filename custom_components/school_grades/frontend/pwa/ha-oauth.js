export const OAUTH_TOKEN_KEY = 'school_grades_ha_oauth_v1';
export const OAUTH_STATE_KEY = 'school_grades_ha_oauth_state_v1';
export const OAUTH_TARGET_URL_KEY = 'school_grades_ha_oauth_target_v1';
export const DEFAULT_CHILD_KEY = 'school_grades_default_child_v1';
export const PWA_APP_PATH = '/schulnoten-app';
export const PWA_OAUTH_TOKEN_PATH = '/schulnoten-app/oauth/token';
export const OFFICIAL_PWA_BASE_URL = 'https://schulnoten.vs-net.uk/';
export const HOSTED_PWA_ORIGINS = Object.freeze([
  'https://schulnoten.vs-net.uk',
  'https://vitals5.github.io',
]);

const STATE_TTL_MS = 10 * 60 * 1000;
const DEFAULT_TOKEN_BUFFER_MS = 60_000;
const PAGES_SUBPATH = '/ha-school-grades';

export class HAOAuthExpiredError extends Error {
  constructor(message = 'Home Assistant session expired. Please sign in again.') {
    super(message);
    this.name = 'HAOAuthExpiredError';
  }
}

const inFlightRefreshes = new Map();

function safeLocalStorage() {
  try {
    return typeof localStorage !== 'undefined' ? localStorage : null;
  } catch {
    return null;
  }
}

function safeSessionStorage() {
  try {
    return typeof sessionStorage !== 'undefined' ? sessionStorage : null;
  } catch {
    return null;
  }
}

export function normalizeOrigin(origin) {
  const raw =
    origin !== undefined
      ? String(origin)
      : typeof window !== 'undefined'
        ? window.location.origin
        : '';
  return raw.trim().replace(/\/+$/, '');
}

export function isSameOriginHAPwa(pathname) {
  const path =
    pathname !== undefined
      ? String(pathname)
      : typeof window !== 'undefined'
        ? window.location.pathname
        : '';
  return path === PWA_APP_PATH || path.startsWith(`${PWA_APP_PATH}/`);
}

export function isHostedPwaOrigin(origin) {
  const norm = normalizeOrigin(origin).toLowerCase();
  return HOSTED_PWA_ORIGINS.includes(norm);
}

export function isOAuthPwaApp(origin, pathname) {
  return isSameOriginHAPwa(pathname) || isHostedPwaOrigin(origin);
}

export function isValidHaOAuthUrl(raw) {
  const trimmed = String(raw || '').trim();
  if (!trimmed) return false;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === 'https:') return Boolean(parsed.hostname);
    if (parsed.protocol === 'http:') {
      return (
        parsed.hostname === 'localhost' ||
        parsed.hostname === '127.0.0.1' ||
        parsed.hostname === '[::1]'
      );
    }
    return false;
  } catch {
    return false;
  }
}

export function extractHaUrlParam(search) {
  const raw = new URLSearchParams(search || '').get('ha');
  if (!raw) return null;
  const trimmed = raw.trim();
  if (!isValidHaOAuthUrl(trimmed)) return null;
  try {
    return normalizeOrigin(new URL(trimmed).origin);
  } catch {
    return null;
  }
}

export function extractChildParam(search) {
  const raw = new URLSearchParams(search || '').get('child');
  if (!raw) return null;
  const trimmed = raw.trim();
  return trimmed || null;
}

export function loadStoredDefaultChild() {
  try {
    const raw = safeLocalStorage()?.getItem(DEFAULT_CHILD_KEY);
    return raw ? String(raw).trim() : '';
  } catch {
    return '';
  }
}

export function saveStoredDefaultChild(childName) {
  const clean = String(childName || '').trim();
  if (!clean) {
    clearStoredDefaultChild();
    return;
  }
  try {
    safeLocalStorage()?.setItem(DEFAULT_CHILD_KEY, clean);
  } catch {
    // ignore storage errors
  }
}

export function clearStoredDefaultChild() {
  try {
    safeLocalStorage()?.removeItem(DEFAULT_CHILD_KEY);
  } catch {
    // ignore storage errors
  }
}

export function loadStoredOAuthTargetUrl() {
  const raw = safeLocalStorage()?.getItem(OAUTH_TARGET_URL_KEY);
  if (!raw) return '';
  return isValidHaOAuthUrl(raw) ? normalizeOrigin(raw) : '';
}

export function saveStoredOAuthTargetUrl(baseUrl) {
  const norm = normalizeOrigin(baseUrl);
  if (!norm || !isValidHaOAuthUrl(norm)) return;
  safeLocalStorage()?.setItem(OAUTH_TARGET_URL_KEY, norm);
}

export function clearStoredOAuthTargetUrl() {
  safeLocalStorage()?.removeItem(OAUTH_TARGET_URL_KEY);
}

export function buildHostedPwaLaunchUrl(
  haBaseUrl,
  childName = '',
  hostedBaseUrl = OFFICIAL_PWA_BASE_URL,
) {
  const cleanHost = hostedBaseUrl.endsWith('/') ? hostedBaseUrl : `${hostedBaseUrl}/`;
  const cleanHa = normalizeOrigin(haBaseUrl);
  const cleanChild = String(childName || '').trim();
  const params = [];
  if (cleanHa) params.push(`ha=${encodeURIComponent(cleanHa)}`);
  if (cleanChild) params.push(`child=${encodeURIComponent(cleanChild)}`);
  return params.length > 0 ? `${cleanHost}?${params.join('&')}` : cleanHost;
}

function isSecurePwaOrigin(origin) {
  if (/^https:\/\//i.test(origin)) return true;
  return /^http:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/i.test(origin);
}

export function resolvePwaInstallUrl(options = {}) {
  const current = normalizeOrigin(options.currentOrigin);
  const external = options.externalUrl ? normalizeOrigin(options.externalUrl) : '';
  const cleanChild = String(options.childName || '').trim();
  const qs = cleanChild ? `?child=${encodeURIComponent(cleanChild)}` : '';

  if (current && isSecurePwaOrigin(current)) {
    return {
      url: `${current}${PWA_APP_PATH}/${qs}`,
      haOrigin: current,
      isHttps: true,
      usedExternalUrl: false,
    };
  }
  if (external && isSecurePwaOrigin(external)) {
    return {
      url: `${external}${PWA_APP_PATH}/${qs}`,
      haOrigin: external,
      isHttps: true,
      usedExternalUrl: true,
    };
  }
  return {
    url: current ? `${current}${PWA_APP_PATH}/${qs}` : `${PWA_APP_PATH}/${qs}`,
    haOrigin: current || '',
    isHttps: false,
    usedExternalUrl: false,
  };
}

export function getOAuthClientId(origin) {
  return `${normalizeOrigin(origin)}/`;
}

export function getOAuthRedirectUri(origin, pathname) {
  const base = normalizeOrigin(origin);
  const effectivePath =
    pathname !== undefined
      ? String(pathname)
      : typeof window !== 'undefined'
        ? window.location.pathname
        : origin !== undefined
          ? PWA_APP_PATH
          : '/';

  if (effectivePath === PWA_APP_PATH || effectivePath.startsWith(`${PWA_APP_PATH}/`)) {
    return `${base}${PWA_APP_PATH}/`;
  }
  if (effectivePath === PAGES_SUBPATH || effectivePath.startsWith(`${PAGES_SUBPATH}/`)) {
    return `${base}${PAGES_SUBPATH}/`;
  }
  return `${base}/`;
}

export function loadStoredOAuthTokens(expectedOrigin) {
  const raw = safeLocalStorage()?.getItem(OAUTH_TOKEN_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw);
    if (
      !parsed ||
      typeof parsed.baseUrl !== 'string' ||
      typeof parsed.clientId !== 'string' ||
      typeof parsed.accessToken !== 'string' ||
      typeof parsed.refreshToken !== 'string' ||
      typeof parsed.expiresAtMs !== 'number' ||
      !parsed.accessToken ||
      !parsed.refreshToken
    ) {
      return null;
    }
    const baseUrl = normalizeOrigin(parsed.baseUrl);
    if (expectedOrigin && baseUrl !== normalizeOrigin(expectedOrigin)) {
      return null;
    }
    return {
      baseUrl,
      clientId: parsed.clientId,
      accessToken: parsed.accessToken,
      refreshToken: parsed.refreshToken,
      expiresAtMs: parsed.expiresAtMs,
    };
  } catch {
    return null;
  }
}

export function saveStoredOAuthTokens(tokens) {
  safeLocalStorage()?.setItem(OAUTH_TOKEN_KEY, JSON.stringify(tokens));
}

export function clearStoredOAuthTokens() {
  safeLocalStorage()?.removeItem(OAUTH_TOKEN_KEY);
}

export function isTokenExpiringSoon(
  tokens,
  nowMs = Date.now(),
  bufferMs = DEFAULT_TOKEN_BUFFER_MS,
) {
  return nowMs + bufferMs >= tokens.expiresAtMs;
}

function generateRandomState() {
  if (typeof crypto !== 'undefined' && typeof crypto.getRandomValues === 'function') {
    const bytes = new Uint8Array(16);
    crypto.getRandomValues(bytes);
    return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  }
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}

export function createAndStoreOAuthState(haBaseUrl) {
  const state = generateRandomState();
  const cleanHa = haBaseUrl ? normalizeOrigin(haBaseUrl) : undefined;
  const payload = JSON.stringify({
    state,
    createdAtMs: Date.now(),
    ...(cleanHa ? { haBaseUrl: cleanHa } : {}),
  });
  safeSessionStorage()?.setItem(OAUTH_STATE_KEY, payload);
  safeLocalStorage()?.setItem(OAUTH_STATE_KEY, payload);
  return state;
}

function readStoredState(storage) {
  const raw = storage?.getItem(OAUTH_STATE_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed.state === 'string' && typeof parsed.createdAtMs === 'number') {
      return {
        state: parsed.state,
        createdAtMs: parsed.createdAtMs,
        ...(typeof parsed.haBaseUrl === 'string' ? { haBaseUrl: parsed.haBaseUrl } : {}),
      };
    }
    return null;
  } catch {
    return null;
  }
}

export function verifyAndConsumeOAuthStateWithContext(receivedState, nowMs = Date.now()) {
  const sess = readStoredState(safeSessionStorage());
  const local = readStoredState(safeLocalStorage());
  safeSessionStorage()?.removeItem(OAUTH_STATE_KEY);
  safeLocalStorage()?.removeItem(OAUTH_STATE_KEY);

  const stored = sess ?? local;
  if (!stored) return { valid: false, haBaseUrl: null };
  if (nowMs - stored.createdAtMs > STATE_TTL_MS) {
    return { valid: false, haBaseUrl: null };
  }
  const valid = Boolean(receivedState && receivedState === stored.state);
  return {
    valid,
    haBaseUrl: valid && stored.haBaseUrl ? normalizeOrigin(stored.haBaseUrl) : null,
  };
}

export function verifyAndConsumeOAuthState(receivedState, nowMs = Date.now()) {
  return verifyAndConsumeOAuthStateWithContext(receivedState, nowMs).valid;
}

export function buildOAuthAuthorizeUrl(haBaseUrl, state, clientOrigin, clientPathname) {
  const haBase = normalizeOrigin(haBaseUrl);
  const effOrigin = clientOrigin ? normalizeOrigin(clientOrigin) : haBase;
  const clientId = getOAuthClientId(effOrigin);
  const redirectUri = getOAuthRedirectUri(
    effOrigin,
    clientOrigin ? (clientPathname ?? '/') : PWA_APP_PATH,
  );
  return (
    `${haBase}/auth/authorize` +
    `?response_type=code` +
    `&client_id=${encodeURIComponent(clientId)}` +
    `&redirect_uri=${encodeURIComponent(redirectUri)}` +
    `&state=${encodeURIComponent(state)}`
  );
}

export function resolveTokenEndpoints(haBaseUrl, clientOrigin) {
  const haBase = normalizeOrigin(haBaseUrl);
  const appOrigin = clientOrigin ? normalizeOrigin(clientOrigin) : '';
  if (!appOrigin || haBase === appOrigin) {
    return [`${haBase}/auth/token`];
  }
  return [`${haBase}${PWA_OAUTH_TOKEN_PATH}`, `${haBase}/auth/token`];
}

async function postTokenWithFallback(endpoints, body, fetchImpl) {
  let lastResp = null;
  for (let i = 0; i < endpoints.length; i += 1) {
    const resp = await fetchImpl(endpoints[i], {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: body.toString(),
    });
    lastResp = resp;
    if (resp.status !== 404 || i === endpoints.length - 1) {
      return resp;
    }
  }
  return lastResp;
}

export function extractOAuthCallbackParams(search) {
  const params = new URLSearchParams(search || '');
  return {
    code: params.get('code'),
    state: params.get('state'),
    error: params.get('error'),
  };
}

export async function exchangeOAuthCode(options) {
  const baseUrl = normalizeOrigin(options.origin);
  const clientOrigin = options.clientOrigin ? normalizeOrigin(options.clientOrigin) : baseUrl;
  const clientId = getOAuthClientId(clientOrigin);
  const fetchImpl = options.fetchFn ?? ((input, init) => globalThis.fetch(input, init));
  const body = new URLSearchParams({
    grant_type: 'authorization_code',
    code: options.code,
    client_id: clientId,
  });

  const endpoints = resolveTokenEndpoints(baseUrl, options.clientOrigin);
  const response = await postTokenWithFallback(endpoints, body, fetchImpl);

  if (!response.ok) {
    const text = await response.text().catch(() => '');
    throw new Error(
      text
        ? `OAuth token exchange failed (HTTP ${response.status}): ${text.slice(0, 160)}`
        : `OAuth token exchange failed (HTTP ${response.status})`,
    );
  }

  const data = await response.json();
  if (!data || !data.access_token || !data.refresh_token) {
    throw new Error('Home Assistant did not return valid OAuth tokens.');
  }
  const expiresInSec =
    typeof data.expires_in === 'number' && data.expires_in > 0 ? data.expires_in : 1800;
  const tokens = {
    baseUrl,
    clientId,
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    expiresAtMs: Date.now() + expiresInSec * 1000,
  };
  saveStoredOAuthTokens(tokens);
  return tokens;
}

export async function refreshOAuthTokens(options) {
  const key = options.tokens.refreshToken;
  const existing = inFlightRefreshes.get(key);
  if (existing) return existing;

  const fetchImpl = options.fetchFn ?? ((input, init) => globalThis.fetch(input, init));
  const run = (async () => {
    const body = new URLSearchParams({
      grant_type: 'refresh_token',
      refresh_token: options.tokens.refreshToken,
      client_id: options.tokens.clientId,
    });

    const endpoints = resolveTokenEndpoints(
      options.tokens.baseUrl,
      options.clientOrigin ?? options.tokens.clientId,
    );
    const response = await postTokenWithFallback(endpoints, body, fetchImpl);

    if (response.status === 400 || response.status === 401) {
      clearStoredOAuthTokens();
      throw new HAOAuthExpiredError();
    }
    if (!response.ok) {
      throw new Error(`OAuth token refresh failed (HTTP ${response.status})`);
    }

    const data = await response.json();
    if (!data || !data.access_token) {
      clearStoredOAuthTokens();
      throw new HAOAuthExpiredError();
    }
    const expiresInSec =
      typeof data.expires_in === 'number' && data.expires_in > 0 ? data.expires_in : 1800;
    const next = {
      ...options.tokens,
      accessToken: data.access_token,
      refreshToken: data.refresh_token || options.tokens.refreshToken,
      expiresAtMs: Date.now() + expiresInSec * 1000,
    };
    saveStoredOAuthTokens(next);
    return next;
  })().finally(() => {
    inFlightRefreshes.delete(key);
  });

  inFlightRefreshes.set(key, run);
  return run;
}

export async function getValidOAuthAccessToken(options) {
  const stored = loadStoredOAuthTokens(options.origin);
  if (!stored) {
    throw new HAOAuthExpiredError();
  }
  if (!options.forceRefresh && !isTokenExpiringSoon(stored)) {
    return stored.accessToken;
  }
  const refreshed = await refreshOAuthTokens({
    tokens: stored,
    clientOrigin: options.clientOrigin,
    fetchFn: options.fetchFn,
  });
  return refreshed.accessToken;
}

export async function revokeOAuthTokens(options) {
  const fetchImpl = options.fetchFn ?? ((input, init) => globalThis.fetch(input, init));
  try {
    if (options.tokens?.refreshToken) {
      const body = new URLSearchParams({
        action: 'revoke',
        token: options.tokens.refreshToken,
      });
      const endpoints = resolveTokenEndpoints(
        options.tokens.baseUrl,
        options.clientOrigin ?? options.tokens.clientId,
      );
      await postTokenWithFallback(endpoints, body, fetchImpl).catch(() => undefined);
    }
  } finally {
    clearStoredOAuthTokens();
  }
}
