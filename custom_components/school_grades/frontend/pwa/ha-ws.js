export class HAWebSocketError extends Error {
  constructor(code, message) {
    super(message);
    this.name = 'HAWebSocketError';
    this.code = code;
  }
}

export function httpUrlToWsUrl(baseUrl) {
  const clean = String(baseUrl || '').trim().replace(/\/+$/, '');
  if (clean.startsWith('https://')) {
    return `wss://${clean.slice('https://'.length)}/api/websocket`;
  }
  if (clean.startsWith('http://')) {
    return `ws://${clean.slice('http://'.length)}/api/websocket`;
  }
  return `wss://${clean}/api/websocket`;
}

export class HAWebSocketClient {
  constructor(options) {
    this.baseUrl = options.baseUrl;
    this.accessToken = options.accessToken || '';
    this.getAccessToken = options.getAccessToken;
    this.createWebSocket = options.createWebSocket ?? ((url) => new WebSocket(url));
    this.timeoutMs = options.timeoutMs ?? 12_000;
    this.onDisconnect = options.onDisconnect;
    this.ws = null;
    this.connectPromise = null;
    this.nextId = 1;
    this.pending = new Map();
    this.eventListeners = new Map();
    this._manualClose = false;
  }

  isConnected() {
    return Boolean(this.ws && this.ws.readyState === 1);
  }

  _cleanupSocket(err, notifyDisconnect = false) {
    const failure = err ?? new HAWebSocketError('ws_closed', 'WebSocket disconnected');
    for (const [, req] of this.pending) {
      clearTimeout(req.timer);
      req.reject(failure);
    }
    this.pending.clear();
    this.eventListeners.clear();
    const hadSocket = Boolean(this.ws);
    this.ws = null;
    this.connectPromise = null;
    if (notifyDisconnect && hadSocket && !this._manualClose && typeof this.onDisconnect === 'function') {
      try {
        this.onDisconnect(failure);
      } catch {
        // ignore listener errors
      }
    }
  }

  async ensureConnected() {
    if (this.isConnected()) {
      return;
    }
    this._manualClose = false;
    try {
      await this._connectOnce(false);
    } catch (err) {
      if (err instanceof HAWebSocketError && err.code === 'auth_invalid' && this.getAccessToken) {
        await this._connectOnce(true);
        return;
      }
      throw err;
    }
  }

  async _connectOnce(forceRefreshToken) {
    if (this.isConnected()) {
      return;
    }
    if (this.connectPromise) {
      return this.connectPromise;
    }

    this.connectPromise = new Promise((resolve, reject) => {
      const wsUrl = httpUrlToWsUrl(this.baseUrl);
      let settled = false;
      let socket;

      try {
        socket = this.createWebSocket(wsUrl);
      } catch (err) {
        this.connectPromise = null;
        reject(
          new HAWebSocketError(
            'ws_init_failed',
            err instanceof Error ? err.message : 'WebSocket initialization failed',
          ),
        );
        return;
      }

      const authTimer = setTimeout(() => {
        if (!settled) {
          settled = true;
          try {
            socket.close();
          } catch {
            // ignore
          }
          const timeoutErr = new HAWebSocketError('ws_timeout', 'WebSocket handshake timed out');
          this._cleanupSocket(timeoutErr, false);
          reject(timeoutErr);
        }
      }, this.timeoutMs);

      socket.onmessage = (event) => {
        let msg;
        try {
          msg = JSON.parse(String(event.data));
        } catch {
          return;
        }

        if (msg.type === 'auth_required') {
          void (async () => {
            try {
              const token = this.getAccessToken
                ? await this.getAccessToken(forceRefreshToken)
                : this.accessToken;
              if (token) {
                this.accessToken = token;
              }
              socket.send(
                JSON.stringify({
                  type: 'auth',
                  access_token: token,
                }),
              );
            } catch (err) {
              clearTimeout(authTimer);
              settled = true;
              const failure =
                err instanceof Error
                  ? new HAWebSocketError('auth_invalid', err.message)
                  : new HAWebSocketError('auth_invalid', 'Authentication failed');
              this._cleanupSocket(failure, false);
              try {
                socket.close();
              } catch {
                // ignore
              }
              reject(failure);
            }
          })();
          return;
        }

        if (msg.type === 'auth_ok') {
          clearTimeout(authTimer);
          this.ws = socket;
          settled = true;
          resolve();
          return;
        }

        if (msg.type === 'auth_invalid') {
          clearTimeout(authTimer);
          settled = true;
          const err = new HAWebSocketError(
            'auth_invalid',
            msg.message ?? 'WebSocket authentication failed',
          );
          try {
            socket.close();
          } catch {
            // ignore
          }
          this._cleanupSocket(err, false);
          reject(err);
          return;
        }

        if (msg.type === 'event' && typeof msg.id === 'number') {
          const listener = this.eventListeners.get(msg.id);
          if (listener) {
            try {
              listener(msg.event);
            } catch {
              // ignore listener errors
            }
          }
          return;
        }

        if (typeof msg.id === 'number') {
          const req = this.pending.get(msg.id);
          if (!req) return;
          this.pending.delete(msg.id);
          clearTimeout(req.timer);
          if (msg.success) {
            req.resolve(msg.result);
          } else {
            req.reject(
              new HAWebSocketError(
                msg.error?.code ?? 'ws_command_failed',
                msg.error?.message ?? 'WebSocket command failed',
              ),
            );
          }
        }
      };

      socket.onerror = () => {
        if (!settled) {
          clearTimeout(authTimer);
          settled = true;
          const err = new HAWebSocketError('ws_error', 'WebSocket connection failed');
          this._cleanupSocket(err, false);
          reject(err);
        }
      };

      socket.onclose = () => {
        clearTimeout(authTimer);
        const err = new HAWebSocketError('ws_closed', 'WebSocket connection closed');
        if (!settled) {
          settled = true;
          this._cleanupSocket(err, false);
          reject(err);
        } else {
          this._cleanupSocket(err, true);
        }
      };
    });

    return this.connectPromise;
  }

  async sendCommand(payload) {
    await this.ensureConnected();
    const socket = this.ws;
    if (!socket || socket.readyState !== 1) {
      throw new HAWebSocketError('ws_not_ready', 'WebSocket is not ready');
    }

    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new HAWebSocketError('ws_timeout', 'WebSocket request timed out'));
      }, this.timeoutMs);

      this.pending.set(id, { resolve, reject, timer });
      socket.send(JSON.stringify({ id, ...payload }));
    });
  }

  async subscribeEvents(eventType, cb) {
    await this.ensureConnected();
    const socket = this.ws;
    if (!socket || socket.readyState !== 1) {
      throw new HAWebSocketError('ws_not_ready', 'WebSocket is not ready');
    }

    const id = this.nextId++;
    this.eventListeners.set(id, cb);

    try {
      await new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          this.pending.delete(id);
          reject(new HAWebSocketError('ws_timeout', 'WebSocket subscribe timed out'));
        }, this.timeoutMs);

        this.pending.set(id, { resolve, reject, timer });
        socket.send(
          JSON.stringify({
            id,
            type: 'subscribe_events',
            event_type: eventType,
          }),
        );
      });
    } catch (err) {
      this.eventListeners.delete(id);
      throw err;
    }

    return () => {
      this.eventListeners.delete(id);
      if (this.isConnected()) {
        this.sendCommand({
          type: 'unsubscribe_events',
          subscription: id,
        }).catch(() => undefined);
      }
    };
  }

  close() {
    this._manualClose = true;
    if (this.ws) {
      try {
        this.ws.close();
      } catch {
        // ignore
      }
    }
    this._cleanupSocket(undefined, false);
  }
}
