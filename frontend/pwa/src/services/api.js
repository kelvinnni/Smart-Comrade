import axios from 'axios';
import { cacheKey, clearCached, getCached, setCached } from './cache';

// The canonical backend surface is versioned. In development Vite proxies
// /api/v1 to FastAPI and strips the prefix; in production VITE_API_URL points
// at the API origin.
const base = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
if (!import.meta.env.DEV && base && !base.startsWith('https://')) {
  throw new Error('VITE_API_URL must use HTTPS in production.');
}
const apiBaseUrl = `${base}/api/v1`;

const api = axios.create({
  baseURL: apiBaseUrl,
  timeout: 20_000,
  // The PWA uses bearer tokens, not cookies; never send credentials
  // cross-origin.
  withCredentials: false,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

export const IDLE_TIMEOUT_MS = 30 * 60 * 1000;
let lastActivityAt = Date.now();

export const touchActivity = () => {
  lastActivityAt = Date.now();
};

export const idleExpired = () => Date.now() - lastActivityAt > IDLE_TIMEOUT_MS;

const AUTH_PATHS = ['/auth/login', '/auth/step-up', '/auth/2fa', '/auth/register'];

function currentUserId() {
  try {
    const raw = sessionStorage.getItem('sc_user') || localStorage.getItem('sc_user');
    return raw ? JSON.parse(raw)?.id || 'anon' : 'anon';
  } catch {
    return 'anon';
  }
}

function clearSession() {
  sessionStorage.removeItem('sc_token');
  localStorage.removeItem('sc_user');
  clearCached();
}

api.interceptors.request.use(
  (config) => {
    touchActivity();
    const token = sessionStorage.getItem('sc_token');
    if (token) config.headers.Authorization = `Bearer ${token}`;

    const method = (config.method || 'get').toLowerCase();
    const isAuthCall = AUTH_PATHS.some((path) => (config.url || '').includes(path));
    if (method === 'get' && !isAuthCall) {
      const key = cacheKey(currentUserId(), config.url || '', config.params);
      config.__cacheKey = key;
      const cached = getCached(key);
      if (cached) {
        config.adapter = async () => ({
          data: cached,
          status: 200,
          statusText: 'OK (cache)',
          headers: {},
          config,
        });
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => {
    touchActivity();
    const method = (response.config?.method || 'get').toLowerCase();
    if (method === 'get' && response.status === 200 && response.config.__cacheKey) {
      const body = response.data;
      const size = typeof body === 'string' ? body.length : JSON.stringify(body || '').length;
      // Do not cache very large payloads; keep the session store small.
      if (size < 200_000) setCached(response.config.__cacheKey, body);
    } else if (method !== 'get') {
      // Any write invalidates the cached reads for this user. Without this a
      // newly created record (e.g. an academic year for another institution)
      // is hidden behind a stale list for up to the cache TTL and the retry is
      // rejected as a duplicate.
      clearCached(`${currentUserId()}::`);
    }
    return response;
  },
  (error) => {
    const url = error.config?.url || '';
    const stepUpRequired = error.response?.headers?.['x-step-up-required'];
    const sentStepUpToken = Object.keys(error.config?.headers || {}).some(
      (key) => key.toLowerCase() === 'x-step-up-token'
    );
    const isAuthChallenge =
      AUTH_PATHS.some((path) => url.includes(path)) ||
      Boolean(stepUpRequired) ||
      sentStepUpToken;

    if (error.response?.status === 401 && !isAuthChallenge) {
      // The session was revoked or expired. Clear local state exactly once
      // and let the router return the user to sign-in.
      clearSession();
      window.dispatchEvent(new CustomEvent('sc:session-expired'));
      if (!window.location.pathname.startsWith('/login')) {
        window.location.assign('/login?reason=session');
      }
    }

    // Offline / transient network failure: serve a cached GET if we have one.
    if (!error.response && error.config?.__cacheKey) {
      const cached = getCached(error.config.__cacheKey);
      if (cached) {
        return Promise.resolve({
          data: cached,
          status: 200,
          statusText: 'OK (stale cache)',
          headers: {},
          config: error.config,
        });
      }
    }
    return Promise.reject(error);
  }
);

export { clearCached };
export default api;
