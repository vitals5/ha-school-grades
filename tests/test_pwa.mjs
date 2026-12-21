import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  buildHostedPwaLaunchUrl,
  buildOAuthAuthorizeUrl,
  clearStoredDefaultChild,
  clearStoredOAuthTokens,
  createAndStoreOAuthState,
  DEFAULT_CHILD_KEY,
  exchangeOAuthCode,
  extractChildParam,
  extractHaUrlParam,
  getOAuthRedirectUri,
  HAOAuthExpiredError,
  isHostedPwaOrigin,
  isSameOriginHAPwa,
  loadStoredDefaultChild,
  loadStoredOAuthTokens,
  refreshOAuthTokens,
  resolvePwaInstallUrl,
  resolveTokenEndpoints,
  saveStoredDefaultChild,
  verifyAndConsumeOAuthStateWithContext,
} from '../custom_components/school_grades/frontend/pwa/ha-oauth.js';
import {
  HAWebSocketClient,
  httpUrlToWsUrl,
} from '../custom_components/school_grades/frontend/pwa/ha-ws.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PANEL_PATH = path.resolve(
  __dirname,
  '..',
  'custom_components',
  'school_grades',
  'frontend',
  'school-grades-panel.js',
);

function createMemoryStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
    clear: () => map.clear(),
  };
}

function resetStorages() {
  globalThis.localStorage = createMemoryStorage();
  globalThis.sessionStorage = createMemoryStorage();
}

test('ha-oauth origin detection and URL helpers', () => {
  resetStorages();
  assert.equal(isHostedPwaOrigin('https://schulnoten.vs-net.uk'), true);
  assert.equal(isHostedPwaOrigin('https://vitals5.github.io'), true);
  assert.equal(isHostedPwaOrigin('https://evil.example.com'), false);
  assert.equal(isHostedPwaOrigin('http://schulnoten.vs-net.uk'), false);

  assert.equal(isSameOriginHAPwa('/schulnoten-app'), true);
  assert.equal(isSameOriginHAPwa('/schulnoten-app/'), true);
  assert.equal(isSameOriginHAPwa('/schulnoten-app/index.html'), true);
  assert.equal(isSameOriginHAPwa('/schulnoten'), false);
  assert.equal(isSameOriginHAPwa('/'), false);

  assert.equal(extractHaUrlParam('?ha=https%3A%2F%2Fha.example.com%2Ffoo'), 'https://ha.example.com');
  assert.equal(extractHaUrlParam('?ha=http://evil.example.com'), null);
  assert.equal(extractHaUrlParam('?ha=http://localhost:8123'), 'http://localhost:8123');
  assert.equal(extractChildParam('?ha=https://ha.example.com&child=Richard'), 'Richard');
  assert.equal(extractChildParam('?child=%20%20'), null);

  assert.equal(
    buildHostedPwaLaunchUrl('https://ha.example.com/'),
    'https://schulnoten.vs-net.uk/?ha=https%3A%2F%2Fha.example.com',
  );
  assert.equal(
    buildHostedPwaLaunchUrl('https://ha.example.com', 'Nicole'),
    'https://schulnoten.vs-net.uk/?ha=https%3A%2F%2Fha.example.com&child=Nicole',
  );

  const installHttps = resolvePwaInstallUrl({
    currentOrigin: 'http://192.168.1.10:8123',
    externalUrl: 'https://ha.example.com',
    childName: 'Richard',
  });
  assert.equal(installHttps.isHttps, true);
  assert.equal(installHttps.usedExternalUrl, true);
  assert.equal(installHttps.url, 'https://ha.example.com/schulnoten-app/?child=Richard');

  const installInsecure = resolvePwaInstallUrl({
    currentOrigin: 'http://192.168.1.10:8123',
    externalUrl: null,
  });
  assert.equal(installInsecure.isHttps, false);
  assert.equal(installInsecure.usedExternalUrl, false);

  assert.equal(
    getOAuthRedirectUri('https://ha.example.com', '/schulnoten-app/'),
    'https://ha.example.com/schulnoten-app/',
  );
  assert.equal(
    getOAuthRedirectUri('https://vitals5.github.io', '/ha-school-grades/'),
    'https://vitals5.github.io/ha-school-grades/',
  );
  assert.equal(
    getOAuthRedirectUri('https://schulnoten.vs-net.uk', '/'),
    'https://schulnoten.vs-net.uk/',
  );

  assert.deepEqual(
    resolveTokenEndpoints('https://ha.example.com', 'https://ha.example.com'),
    ['https://ha.example.com/auth/token'],
  );
  assert.deepEqual(
    resolveTokenEndpoints('https://ha.example.com', 'https://schulnoten.vs-net.uk'),
    ['https://ha.example.com/schulnoten-app/oauth/token', 'https://ha.example.com/auth/token'],
  );
});

test('ha-oauth default child storage and state verification', () => {
  resetStorages();
  assert.equal(loadStoredDefaultChild(), '');
  saveStoredDefaultChild('Nicole');
  assert.equal(loadStoredDefaultChild(), 'Nicole');
  assert.equal(globalThis.localStorage.getItem(DEFAULT_CHILD_KEY), 'Nicole');
  clearStoredDefaultChild();
  assert.equal(loadStoredDefaultChild(), '');

  const state = createAndStoreOAuthState('https://ha.example.com');
  const authUrl = buildOAuthAuthorizeUrl(
    'https://ha.example.com',
    state,
    'https://schulnoten.vs-net.uk',
    '/',
  );
  assert.ok(authUrl.startsWith('https://ha.example.com/auth/authorize?'));
  assert.ok(authUrl.includes(encodeURIComponent('https://schulnoten.vs-net.uk/')));

  const bad = verifyAndConsumeOAuthStateWithContext('wrong-state');
  assert.equal(bad.valid, false);
  // Consumed after first verification attempt (replay protection)
  const replay = verifyAndConsumeOAuthStateWithContext(state);
  assert.equal(replay.valid, false);

  const state2 = createAndStoreOAuthState('https://ha.example.com');
  const ok = verifyAndConsumeOAuthStateWithContext(state2);
  assert.equal(ok.valid, true);
  assert.equal(ok.haBaseUrl, 'https://ha.example.com');
});

test('ha-oauth exchange, 404 fallback, refresh deduplication, and expiry', async () => {
  resetStorages();
  const calledUrls = [];
  const tokens = await exchangeOAuthCode({
    origin: 'https://ha.example.com',
    code: 'abc123',
    clientOrigin: 'https://schulnoten.vs-net.uk',
    fetchFn: async (url) => {
      calledUrls.push(url);
      if (url.endsWith('/schulnoten-app/oauth/token')) {
        return new Response('Not found', { status: 404 });
      }
      return new Response(
        JSON.stringify({ access_token: 'acc-1', refresh_token: 'ref-1', expires_in: 1800 }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    },
  });
  assert.deepEqual(calledUrls, [
    'https://ha.example.com/schulnoten-app/oauth/token',
    'https://ha.example.com/auth/token',
  ]);
  assert.equal(tokens.accessToken, 'acc-1');
  assert.equal(loadStoredOAuthTokens('https://ha.example.com')?.refreshToken, 'ref-1');

  // Concurrent refresh deduplication
  let refreshCalls = 0;
  const fetchRefresh = async () => {
    refreshCalls += 1;
    await new Promise((r) => setTimeout(r, 15));
    return new Response(
      JSON.stringify({ access_token: 'acc-2', expires_in: 1800 }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    );
  };
  const [r1, r2] = await Promise.all([
    refreshOAuthTokens({
      tokens,
      clientOrigin: 'https://schulnoten.vs-net.uk',
      fetchFn: fetchRefresh,
    }),
    refreshOAuthTokens({
      tokens,
      clientOrigin: 'https://schulnoten.vs-net.uk',
      fetchFn: fetchRefresh,
    }),
  ]);
  assert.equal(refreshCalls, 1);
  assert.equal(r1.accessToken, 'acc-2');
  assert.equal(r2.accessToken, 'acc-2');

  // 401 clears stored tokens and throws HAOAuthExpiredError
  await assert.rejects(
    () =>
      refreshOAuthTokens({
        tokens: r1,
        clientOrigin: 'https://schulnoten.vs-net.uk',
        fetchFn: async () => new Response('Unauthorized', { status: 401 }),
      }),
    HAOAuthExpiredError,
  );
  assert.equal(loadStoredOAuthTokens('https://ha.example.com'), null);
  clearStoredOAuthTokens();
});

test('ha-ws handshake, commands, events, and auto-refresh on auth_invalid', async () => {
  assert.equal(httpUrlToWsUrl('https://ha.example.com/'), 'wss://ha.example.com/api/websocket');
  assert.equal(httpUrlToWsUrl('http://localhost:8123'), 'ws://localhost:8123/api/websocket');

  const sockets = [];
  let tokenAttempts = 0;

  class FakeWebSocket {
    constructor(url) {
      this.url = url;
      this.readyState = 1;
      this.sent = [];
      sockets.push(this);
      setTimeout(() => {
        this.onmessage?.({ data: JSON.stringify({ type: 'auth_required' }) });
      }, 0);
    }
    send(raw) {
      const msg = JSON.parse(raw);
      this.sent.push(msg);
      if (msg.type === 'auth') {
        if (msg.access_token === 'stale-token') {
          setTimeout(() => {
            this.onmessage?.({ data: JSON.stringify({ type: 'auth_invalid', message: 'Invalid token' }) });
          }, 0);
        } else {
          setTimeout(() => {
            this.onmessage?.({ data: JSON.stringify({ type: 'auth_ok' }) });
          }, 0);
        }
      } else if (msg.type === 'subscribe_events') {
        setTimeout(() => {
          this.onmessage?.({ data: JSON.stringify({ id: msg.id, type: 'result', success: true, result: null }) });
          this.onmessage?.({ data: JSON.stringify({ id: msg.id, type: 'event', event: { data: { entity_id: 'sensor.test' } } }) });
        }, 0);
      } else if (msg.type === 'get_config') {
        setTimeout(() => {
          this.onmessage?.({ data: JSON.stringify({ id: msg.id, type: 'result', success: true, result: { language: 'de' } }) });
        }, 0);
      } else if (msg.type === 'unsubscribe_events') {
        setTimeout(() => {
          this.onmessage?.({ data: JSON.stringify({ id: msg.id, type: 'result', success: true, result: null }) });
        }, 0);
      }
    }
    close() {
      this.readyState = 3;
      this.onclose?.();
    }
  }

  const client = new HAWebSocketClient({
    baseUrl: 'https://ha.example.com',
    accessToken: 'stale-token',
    getAccessToken: async (forceRefresh) => {
      tokenAttempts += 1;
      return forceRefresh ? 'fresh-token' : 'stale-token';
    },
    createWebSocket: (url) => new FakeWebSocket(url),
  });

  const cfg = await client.sendCommand({ type: 'get_config' });
  assert.deepEqual(cfg, { language: 'de' });
  assert.equal(tokenAttempts, 2);
  assert.equal(sockets.length, 2);
  assert.equal(client.isConnected(), true);

  let receivedEvent = null;
  const unsub = await client.subscribeEvents('state_changed', (ev) => {
    receivedEvent = ev;
  });
  await new Promise((r) => setTimeout(r, 15));
  assert.equal(receivedEvent?.data?.entity_id, 'sensor.test');
  unsub();
  client.close();
  assert.equal(client.isConnected(), false);
});

test('school-grades-panel default child priority, standalone chrome hiding, and pwa tab rendering', () => {
  resetStorages();
  let PanelClass;
  const listeners = new Map();

  globalThis.HTMLElement = class {
    attachShadow() {
      this.shadowRoot = {
        innerHTML: '',
        querySelector: () => null,
        querySelectorAll: (sel) => {
          if (sel === '.child-tabs .tab-btn[data-child]') {
            return listeners.get('tabs') || [];
          }
          return [];
        },
      };
      return this.shadowRoot;
    }
  };
  globalThis.customElements = {
    define: (_tag, cls) => {
      PanelClass = cls;
    },
  };
  globalThis.window = {
    location: {
      origin: 'https://ha.example.com',
      pathname: '/schulnoten',
      search: '',
      href: 'https://ha.example.com/schulnoten',
    },
    history: { length: 1, back: () => {} },
  };
  Object.defineProperty(globalThis, 'navigator', {
    value: { userAgent: 'Mozilla/5.0' },
    configurable: true,
  });

  const code = fs.readFileSync(PANEL_PATH, 'utf8');
  // eslint-disable-next-line no-eval
  eval(code);

  const mockHass = {
    language: 'de',
    config: { external_url: 'https://ha.example.com' },
    states: {
      'sensor.richard_gesamtdurchschnitt': {
        state: '2.0',
        attributes: {
          kind_name: 'Richard',
          country: 'DE',
          subjects_summary: { Mathematik: 2.0 },
          timetable: { slots: [], schedule: {} },
        },
      },
      'sensor.nicole_gesamtdurchschnitt': {
        state: '1.7',
        attributes: {
          kind_name: 'Nicole',
          country: 'DE',
          subjects_summary: { Deutsch: 1.7 },
          timetable: { slots: [], schedule: {} },
        },
      },
    },
    callWS: async () => [],
  };

  // 1. Saved localStorage default wins over childNames[0] (case-insensitive)
  globalThis.localStorage.setItem(DEFAULT_CHILD_KEY, 'nicole');
  const p1 = new PanelClass();
  p1.hass = mockHass;
  assert.equal(p1._selectedChild, 'Nicole');
  // Switching tab must NOT overwrite saved default child
  p1._selectedChild = 'Richard';
  assert.equal(globalThis.localStorage.getItem(DEFAULT_CHILD_KEY), 'nicole');
  // Header buttons visible in normal HA sidebar panel
  assert.ok(p1.shadowRoot.innerHTML.includes('id="menu-toggle-btn"'));
  assert.ok(p1.shadowRoot.innerHTML.includes('id="header-back-btn"'));

  // 2. Deleted default child falls back to first existing child
  globalThis.localStorage.setItem(DEFAULT_CHILD_KEY, 'NichtVorhanden');
  const p2 = new PanelClass();
  p2.hass = mockHass;
  assert.equal(p2._selectedChild, 'Richard');

  // 3. URL ?child= takes priority over localStorage default
  globalThis.localStorage.setItem(DEFAULT_CHILD_KEY, 'Richard');
  globalThis.window.location.search = '?child=nicole';
  const p3 = new PanelClass();
  p3.hass = mockHass;
  assert.equal(p3._selectedChild, 'Nicole');

  // 4. HA Panel Settings -> PWA tab renders launch URL with ?ha= and ?child=
  p3._showSettingsModal = true;
  p3._settingsTab = 'pwa';
  p3.render();
  assert.ok(p3.shadowRoot.innerHTML.includes('settings-tab-btn-pwa'));
  assert.ok(p3.shadowRoot.innerHTML.includes('settings-pwa-default-child-select'));
  assert.ok(p3.shadowRoot.innerHTML.includes('https://schulnoten.vs-net.uk/?ha=https%3A%2F%2Fha.example.com&amp;child=Nicole'));

  // 5. Standalone PWA mode hides menu/back buttons and renders connection + install + theme cards
  globalThis.window.location.search = '';
  const p4 = new PanelClass();
  p4.pwaBridge = {
    isStandalonePwa: true,
    haBaseUrl: 'https://ha.example.com',
    isStandalone: () => false,
    isIos: () => false,
    canPromptInstall: () => true,
    getTheme: () => 'dark',
    setTheme: () => {},
    reconnect: () => {},
    logout: async () => {},
  };
  p4.hass = mockHass;
  assert.ok(!p4.shadowRoot.innerHTML.includes('id="menu-toggle-btn"'));
  assert.ok(!p4.shadowRoot.innerHTML.includes('id="header-back-btn"'));
  p4._showSettingsModal = true;
  p4._settingsTab = 'pwa';
  p4.render();
  assert.ok(p4.shadowRoot.innerHTML.includes('settings-pwa-reconnect-btn'));
  assert.ok(p4.shadowRoot.innerHTML.includes('settings-pwa-logout-btn'));
  assert.ok(p4.shadowRoot.innerHTML.includes('settings-pwa-install-btn'));
  assert.ok(p4.shadowRoot.innerHTML.includes('pwa-theme-btn'));
});
