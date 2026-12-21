import {
  buildOAuthAuthorizeUrl,
  clearStoredOAuthTokens,
  createAndStoreOAuthState,
  exchangeOAuthCode,
  extractChildParam,
  extractHaUrlParam,
  extractOAuthCallbackParams,
  getValidOAuthAccessToken,
  HAOAuthExpiredError,
  isHostedPwaOrigin,
  isSameOriginHAPwa,
  isValidHaOAuthUrl,
  loadStoredDefaultChild,
  loadStoredOAuthTargetUrl,
  loadStoredOAuthTokens,
  normalizeOrigin,
  PWA_APP_PATH,
  revokeOAuthTokens,
  saveStoredDefaultChild,
  saveStoredOAuthTargetUrl,
  verifyAndConsumeOAuthStateWithContext,
} from './ha-oauth.js';
import { HAWebSocketClient } from './ha-ws.js';

const THEME_KEY = 'school_grades_pwa_theme_v1';
const LANG_KEY = 'school_grades_pwa_lang_v1';

const TEXTS = {
  de: {
    subtitle: 'Eigenständige App (PWA)',
    desc: 'Melde dich einmalig mit deinem Home Assistant Konto an, um Noten, Stundenplan, Vorbereitung und Klausuren direkt als App zu nutzen.',
    haUrlLabel: 'Home Assistant URL',
    haUrlPlaceholder: 'https://dein-ha.example.com',
    haUrlHint: 'HTTPS-Adresse deiner Home Assistant Instanz (kein Access-Token erforderlich).',
    invalidUrl: 'Bitte gib eine gültige HTTPS-URL deiner Home Assistant Instanz ein.',
    signInBtn: 'Mit Home Assistant anmelden',
    signingIn: 'Anmeldung läuft …',
    defaultChildPill: 'Standard-Schüler: {child}',
    installBtn: 'Als App installieren',
    installIosHint: 'iPhone / iPad (Safari): Tippe auf „Teilen“ → „Zum Home-Bildschirm“.',
    installGenericHint: 'Im Browser-Menü kannst du „App installieren“ oder „Zum Startbildschirm hinzufügen“ wählen.',
    coexistHint: 'Auf dieser Domain ist die App separat von Home Assistant unter schulnoten.vs-net.uk installierbar.',
    connecting: 'Verbinde mit Home Assistant …',
    reconnecting: 'Verbindung unterbrochen – verbinde neu …',
    reconnectBtn: 'Neu verbinden',
    oauthStateInvalid: 'Anmeldesitzung abgelaufen oder ungültig. Bitte erneut anmelden.',
    oauthDenied: 'Anmeldung abgebrochen: {error}',
    wsFailed: 'Verbindung zu Home Assistant fehlgeschlagen: {error}',
    panelLoadError: 'Schulnoten-Panel konnte nicht geladen werden. Bitte Seite neu laden.',
  },
  en: {
    subtitle: 'Standalone App (PWA)',
    desc: 'Sign in once with your Home Assistant account to use grades, timetable, preparation, and exams as a standalone app.',
    haUrlLabel: 'Home Assistant URL',
    haUrlPlaceholder: 'https://your-ha.example.com',
    haUrlHint: 'HTTPS address of your Home Assistant instance (no access token required).',
    invalidUrl: 'Please enter a valid HTTPS URL for your Home Assistant instance.',
    signInBtn: 'Sign in with Home Assistant',
    signingIn: 'Signing in …',
    defaultChildPill: 'Default student: {child}',
    installBtn: 'Install app',
    installIosHint: 'iPhone / iPad (Safari): Tap “Share” → “Add to Home Screen”.',
    installGenericHint: 'Use your browser menu to select “Install app” or “Add to Home screen”.',
    coexistHint: 'On this domain the app installs separately alongside an existing Home Assistant PWA.',
    connecting: 'Connecting to Home Assistant …',
    reconnecting: 'Connection lost – reconnecting …',
    reconnectBtn: 'Reconnect',
    oauthStateInvalid: 'Sign-in state expired or invalid. Please try again.',
    oauthDenied: 'Sign-in cancelled: {error}',
    wsFailed: 'Failed to connect to Home Assistant: {error}',
    panelLoadError: 'Could not load the Schulnoten panel. Please reload the page.',
  },
};

const appEl = document.getElementById('app');

let currentLang = detectLanguage();
let currentTheme = loadTheme();
let deferredInstallPrompt = null;
let isStandalone = detectStandalone();
const isIos = detectIos();

let wsClient = null;
let unsubscribeStates = null;
let statesMap = {};
let haConfig = {};
let haBaseUrl = '';
let panelEl = null;
let reconnectBannerEl = null;
let authError = '';
let authBusy = false;
let reconnecting = false;

applyTheme(currentTheme);
registerServiceWorker();
setupInstallListeners();
setupLifecycleListeners();

void bootstrap();

function detectLanguage() {
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === 'de' || saved === 'en') return saved;
  } catch {
    // ignore
  }
  const nav = (navigator.language || 'de').toLowerCase();
  return nav.startsWith('de') ? 'de' : 'en';
}

function setLanguage(lang) {
  currentLang = lang === 'en' ? 'en' : 'de';
  try {
    localStorage.setItem(LANG_KEY, currentLang);
  } catch {
    // ignore
  }
  if (!panelEl) {
    renderSignInScreen();
  }
}

function t(key, params = {}) {
  const dict = TEXTS[currentLang] || TEXTS.de;
  let str = dict[key] || TEXTS.de[key] || key;
  for (const [k, v] of Object.entries(params)) {
    str = str.replace(new RegExp(`\\{${k}\\}`, 'g'), String(v));
  }
  return str;
}

function loadTheme() {
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === 'light' || saved === 'dark' || saved === 'auto') return saved;
  } catch {
    // ignore
  }
  return 'auto';
}

function applyTheme(theme) {
  currentTheme = theme === 'light' || theme === 'dark' ? theme : 'auto';
  try {
    localStorage.setItem(THEME_KEY, currentTheme);
  } catch {
    // ignore
  }
  if (currentTheme === 'auto') {
    document.documentElement.removeAttribute('data-theme');
  } else {
    document.documentElement.setAttribute('data-theme', currentTheme);
  }
}

function detectStandalone() {
  const nav = window.navigator;
  const mediaStandalone =
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(display-mode: standalone)').matches;
  return Boolean(mediaStandalone || nav.standalone === true);
}

function detectIos() {
  const ua = navigator.userAgent || '';
  return (
    /iPad|iPhone|iPod/i.test(ua) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
  );
}

function registerServiceWorker() {
  if (!('serviceWorker' in navigator)) return;
  let isTopLevel = false;
  try {
    isTopLevel = window.top === window.self;
  } catch {
    isTopLevel = false;
  }
  if (!isTopLevel) return;

  const inHaPwa = isSameOriginHAPwa();
  const swUrl = inHaPwa ? `${PWA_APP_PATH}/sw.js` : './sw.js';
  const swScope = inHaPwa ? `${PWA_APP_PATH}/` : './';
  const ownSwAbsoluteUrl = new URL(swUrl, window.location.href).href;
  let hadOwnController = Boolean(
    navigator.serviceWorker.controller?.scriptURL === ownSwAbsoluteUrl,
  );
  let refreshing = false;

  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!hadOwnController) {
      hadOwnController = true;
      return;
    }
    if (new URLSearchParams(window.location.search).has('code')) {
      return;
    }
    if (refreshing) return;
    refreshing = true;
    window.location.reload();
  });

  const doRegister = () => {
    navigator.serviceWorker.register(swUrl, { scope: swScope }).catch(() => undefined);
  };

  if (document.readyState === 'complete') {
    doRegister();
  } else {
    window.addEventListener('load', doRegister, { once: true });
  }
}

function setupInstallListeners() {
  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault();
    deferredInstallPrompt = event;
    if (!panelEl) renderSignInScreen();
    else if (panelEl.render) panelEl.render();
  });

  window.addEventListener('appinstalled', () => {
    deferredInstallPrompt = null;
    isStandalone = true;
    if (!panelEl) renderSignInScreen();
    else if (panelEl.render) panelEl.render();
  });

  const mq =
    typeof window.matchMedia === 'function'
      ? window.matchMedia('(display-mode: standalone)')
      : null;
  mq?.addEventListener?.('change', () => {
    isStandalone = detectStandalone();
    if (panelEl && panelEl.render) panelEl.render();
  });
}

async function promptInstall() {
  if (!deferredInstallPrompt) return false;
  await deferredInstallPrompt.prompt();
  const choice = await deferredInstallPrompt.userChoice;
  deferredInstallPrompt = null;
  if (choice && choice.outcome === 'accepted') {
    isStandalone = true;
    return true;
  }
  return false;
}

function setupLifecycleListeners() {
  const tryResume = () => {
    if (panelEl && haBaseUrl && (!wsClient || !wsClient.isConnected()) && !reconnecting) {
      void reconnectAndSync();
    }
  };
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      tryResume();
    }
  });
  window.addEventListener('online', tryResume);
}

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function renderLoading(message) {
  panelEl = null;
  reconnectBannerEl = null;
  appEl.innerHTML = `
    <div class="pwa-loading-shell">
      <div class="pwa-spinner" aria-hidden="true"></div>
      <div>${escapeHtml(message || t('connecting'))}</div>
    </div>
  `;
}

function renderSignInScreen() {
  panelEl = null;
  reconnectBannerEl = null;
  const hosted = isHostedPwaOrigin();
  const sameOrigin = isSameOriginHAPwa();
  const storedTarget = loadStoredOAuthTargetUrl();
  const defaultChild = loadStoredDefaultChild();
  const canInstall = Boolean(deferredInstallPrompt) && !isStandalone;

  appEl.innerHTML = `
    <div class="pwa-auth-shell">
      <div class="pwa-auth-card">
        <div class="pwa-auth-header">
          <div class="pwa-brand">
            <img src="./favicon.svg" alt="Schulnoten" />
            <div>
              <h1>Schulnoten</h1>
              <p>${escapeHtml(t('subtitle'))}</p>
            </div>
          </div>
          <div class="pwa-lang-toggle" role="group" aria-label="Language">
            <button type="button" data-lang="de" class="${currentLang === 'de' ? 'active' : ''}">DE</button>
            <button type="button" data-lang="en" class="${currentLang === 'en' ? 'active' : ''}">EN</button>
          </div>
        </div>

        <p class="pwa-auth-desc">${escapeHtml(t('desc'))}</p>

        ${
          defaultChild
            ? `<div class="pwa-default-child-pill">👤 ${escapeHtml(t('defaultChildPill', { child: defaultChild }))}</div>`
            : ''
        }

        <form id="pwa-login-form" class="pwa-form">
          ${
            hosted
              ? `
            <div class="pwa-field">
              <label for="pwa-ha-url">${escapeHtml(t('haUrlLabel'))}</label>
              <input
                id="pwa-ha-url"
                type="url"
                required
                value="${escapeHtml(storedTarget)}"
                placeholder="${escapeHtml(t('haUrlPlaceholder'))}"
                autocomplete="url"
              />
              <p class="pwa-hint">${escapeHtml(t('haUrlHint'))}</p>
            </div>
          `
              : ''
          }

          ${authError ? `<div class="pwa-error-box">${escapeHtml(authError)}</div>` : ''}

          <button type="submit" id="pwa-login-btn" class="pwa-btn-primary" ${authBusy ? 'disabled' : ''}>
            ${escapeHtml(authBusy ? t('signingIn') : t('signInBtn'))}
          </button>
        </form>

        ${
          !isStandalone
            ? `
          <div class="pwa-install-section">
            ${
              canInstall
                ? `<button type="button" id="pwa-install-btn" class="pwa-btn-secondary">⬇️ ${escapeHtml(t('installBtn'))}</button>`
                : `<p>${escapeHtml(isIos ? t('installIosHint') : t('installGenericHint'))}</p>`
            }
            ${sameOrigin && !isIos ? `<p>${escapeHtml(t('coexistHint'))}</p>` : ''}
          </div>
        `
            : ''
        }
      </div>
    </div>
  `;

  appEl.querySelectorAll('.pwa-lang-toggle button').forEach((btn) => {
    btn.addEventListener('click', () => setLanguage(btn.dataset.lang));
  });

  const installBtn = appEl.querySelector('#pwa-install-btn');
  if (installBtn) {
    installBtn.addEventListener('click', async () => {
      await promptInstall();
      renderSignInScreen();
    });
  }

  const form = appEl.querySelector('#pwa-login-form');
  if (form) {
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      let targetUrl = normalizeOrigin(window.location.origin);
      if (hosted) {
        const input = appEl.querySelector('#pwa-ha-url');
        targetUrl = normalizeOrigin(input ? input.value : '');
        if (!isValidHaOAuthUrl(targetUrl)) {
          authError = t('invalidUrl');
          renderSignInScreen();
          return;
        }
        saveStoredOAuthTargetUrl(targetUrl);
      }
      authError = '';
      authBusy = true;
      renderSignInScreen();
      const state = createAndStoreOAuthState(targetUrl);
      const authorizeUrl = buildOAuthAuthorizeUrl(
        targetUrl,
        state,
        window.location.origin,
        window.location.pathname,
      );
      window.location.assign(authorizeUrl);
    });
  }
}

function showReconnectBanner(visible) {
  if (!panelEl) return;
  if (visible) {
    if (!reconnectBannerEl) {
      reconnectBannerEl = document.createElement('div');
      reconnectBannerEl.className = 'pwa-reconnect-banner';
      reconnectBannerEl.innerHTML = `
        <span>${escapeHtml(t('reconnecting'))}</span>
        <button type="button" id="pwa-reconnect-now">${escapeHtml(t('reconnectBtn'))}</button>
      `;
      reconnectBannerEl.querySelector('#pwa-reconnect-now')?.addEventListener('click', () => {
        void reconnectAndSync();
      });
      appEl.insertBefore(reconnectBannerEl, appEl.firstChild);
    }
  } else if (reconnectBannerEl) {
    reconnectBannerEl.remove();
    reconnectBannerEl = null;
  }
}

async function waitForPanelDefinition() {
  if (customElements.get('school-grades-panel')) {
    return;
  }
  await Promise.race([
    customElements.whenDefined('school-grades-panel'),
    new Promise((_, reject) =>
      setTimeout(() => reject(new Error('school-grades-panel timeout')), 8000),
    ),
  ]);
}

function buildHassAdapter() {
  const lang = haConfig.language || currentLang || 'de';
  return {
    states: statesMap,
    language: lang,
    locale: { language: lang },
    config: haConfig,
    callWS: (msg) => wsClient.sendCommand(msg),
    callService: async (domain, service, serviceData = {}, target) => {
      const payload = {
        type: 'call_service',
        domain,
        service,
        service_data: serviceData,
      };
      if (target) payload.target = target;
      return wsClient.sendCommand(payload);
    },
  };
}

function pushHassToPanel() {
  if (!panelEl) return;
  panelEl.hass = buildHassAdapter();
}

function createPwaBridge() {
  return {
    isStandalonePwa: true,
    haBaseUrl,
    isHosted: isHostedPwaOrigin(),
    isSameOrigin: isSameOriginHAPwa(),
    isStandalone: () => isStandalone,
    isIos: () => isIos,
    canPromptInstall: () => Boolean(deferredInstallPrompt) && !isStandalone,
    promptInstall: async () => {
      const ok = await promptInstall();
      if (panelEl && panelEl.render) panelEl.render();
      return ok;
    },
    getTheme: () => currentTheme,
    setTheme: (theme) => {
      applyTheme(theme);
      if (panelEl && panelEl.render) panelEl.render();
    },
    reconnect: () => reconnectAndSync(),
    logout: async () => {
      await handleLogout();
    },
  };
}

async function loadInitialStatesAndSubscribe() {
  if (unsubscribeStates) {
    unsubscribeStates();
    unsubscribeStates = null;
  }

  const [cfg, rawStates] = await Promise.all([
    wsClient.sendCommand({ type: 'get_config' }).catch(() => ({})),
    wsClient.sendCommand({ type: 'get_states' }),
  ]);

  haConfig = cfg && typeof cfg === 'object' ? cfg : {};
  const nextStates = {};
  if (Array.isArray(rawStates)) {
    for (const st of rawStates) {
      if (st && st.entity_id) {
        nextStates[st.entity_id] = st;
      }
    }
  }
  statesMap = nextStates;

  unsubscribeStates = await wsClient.subscribeEvents('state_changed', (event) => {
    const data = event && event.data;
    if (!data || !data.entity_id) return;
    if (data.new_state) {
      statesMap = { ...statesMap, [data.entity_id]: data.new_state };
    } else {
      const clone = { ...statesMap };
      delete clone[data.entity_id];
      statesMap = clone;
    }
    pushHassToPanel();
  });
}

async function connectAndMount(targetBaseUrl) {
  haBaseUrl = normalizeOrigin(targetBaseUrl);
  renderLoading(t('connecting'));

  if (wsClient) {
    wsClient.close();
    wsClient = null;
  }

  wsClient = new HAWebSocketClient({
    baseUrl: haBaseUrl,
    accessToken: '',
    getAccessToken: (forceRefresh) =>
      getValidOAuthAccessToken({
        origin: haBaseUrl,
        clientOrigin: window.location.origin,
        forceRefresh: Boolean(forceRefresh),
      }),
    onDisconnect: () => {
      if (panelEl) {
        showReconnectBanner(true);
      }
    },
  });

  await loadInitialStatesAndSubscribe();
  await waitForPanelDefinition();

  appEl.innerHTML = '';
  reconnectBannerEl = null;
  panelEl = document.createElement('school-grades-panel');
  panelEl.pwaBridge = createPwaBridge();
  panelEl.hass = buildHassAdapter();
  appEl.appendChild(panelEl);
}

async function reconnectAndSync() {
  if (reconnecting || !haBaseUrl) return;
  reconnecting = true;
  showReconnectBanner(true);
  try {
    await wsClient.ensureConnected();
    await loadInitialStatesAndSubscribe();
    pushHassToPanel();
    showReconnectBanner(false);
  } catch (err) {
    if (err instanceof HAOAuthExpiredError || (err && err.code === 'auth_invalid')) {
      clearStoredOAuthTokens();
      authError = err.message || t('oauthStateInvalid');
      renderSignInScreen();
    }
  } finally {
    reconnecting = false;
  }
}

async function handleLogout() {
  if (unsubscribeStates) {
    unsubscribeStates();
    unsubscribeStates = null;
  }
  if (wsClient) {
    wsClient.close();
    wsClient = null;
  }
  const tokens = loadStoredOAuthTokens();
  await revokeOAuthTokens({
    tokens,
    clientOrigin: window.location.origin,
  });
  authError = '';
  authBusy = false;
  statesMap = {};
  haConfig = {};
  renderSignInScreen();
}

async function bootstrap() {
  const search = window.location.search || '';

  // Persist ?ha= and ?child= BEFORE any OAuth redirect so they survive the round-trip
  const haParam = extractHaUrlParam(search);
  if (haParam) {
    saveStoredOAuthTargetUrl(haParam);
  }
  const childParam = extractChildParam(search);
  if (childParam) {
    saveStoredDefaultChild(childParam);
  }

  // Handle OAuth2 callback (?code=&state=&error=)
  const cb = extractOAuthCallbackParams(search);
  if (cb.code || cb.error) {
    window.history.replaceState({}, document.title, window.location.pathname);

    if (cb.error) {
      authError = t('oauthDenied', { error: cb.error });
      renderSignInScreen();
      return;
    }

    const stateCheck = verifyAndConsumeOAuthStateWithContext(cb.state);
    if (!stateCheck.valid) {
      authError = t('oauthStateInvalid');
      renderSignInScreen();
      return;
    }

    const targetOrigin =
      stateCheck.haBaseUrl ||
      (isHostedPwaOrigin() ? loadStoredOAuthTargetUrl() : normalizeOrigin(window.location.origin));

    if (!targetOrigin) {
      authError = t('invalidUrl');
      renderSignInScreen();
      return;
    }

    renderLoading(t('connecting'));
    try {
      await exchangeOAuthCode({
        origin: targetOrigin,
        code: cb.code,
        clientOrigin: window.location.origin,
      });
      await connectAndMount(targetOrigin);
    } catch (err) {
      authError = t('wsFailed', { error: err instanceof Error ? err.message : String(err) });
      renderSignInScreen();
    }
    return;
  }

  // Clean URL if ?ha= or ?child= was captured
  if (haParam || childParam) {
    window.history.replaceState({}, document.title, window.location.pathname);
  }

  // Resume existing OAuth session if available
  const expectedOrigin = isHostedPwaOrigin()
    ? haParam || loadStoredOAuthTargetUrl() || undefined
    : normalizeOrigin(window.location.origin);
  const storedTokens = loadStoredOAuthTokens(expectedOrigin);

  if (!storedTokens) {
    renderSignInScreen();
    return;
  }

  try {
    await connectAndMount(storedTokens.baseUrl);
  } catch (err) {
    if (err instanceof HAOAuthExpiredError || (err && err.code === 'auth_invalid')) {
      clearStoredOAuthTokens();
      authError = '';
      renderSignInScreen();
      return;
    }
    if (err && err.message === 'school-grades-panel timeout') {
      authError = t('panelLoadError');
    } else {
      authError = t('wsFailed', { error: err instanceof Error ? err.message : String(err) });
    }
    renderSignInScreen();
  }
}
