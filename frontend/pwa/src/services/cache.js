/**
 * Small, user-scoped response cache.
 *
 * Rules:
 *  - Only successful GET responses are cached.
 *  - Entries expire (default 60s) and are stored per browser session, so
 *    closing the tab clears them.
 *  - The cache key is prefixed by the authenticated user id, so one account's
 *    cached data is never served to another account on a shared device.
 *  - Nothing sensitive is persisted to localStorage.
 */

const memory = new Map();
const STORAGE_PREFIX = 'sc_cache:';
const DEFAULT_TTL_MS = 60_000;

function storage() {
  try {
    if (typeof sessionStorage !== 'undefined') return sessionStorage;
  } catch {
    /* storage disabled */
  }
  return null;
}

export function cacheKey(userId, url, params) {
  const query = params ? JSON.stringify(params) : '';
  return `${userId || 'anon'}::${url}::${query}`;
}

export function setCached(key, value, ttlMs = DEFAULT_TTL_MS) {
  const entry = { value, expiresAt: Date.now() + ttlMs };
  memory.set(key, entry);
  const store = storage();
  if (store) {
    try {
      store.setItem(STORAGE_PREFIX + key, JSON.stringify(entry));
    } catch {
      /* quota or privacy mode — memory cache still works */
    }
  }
  return entry;
}

export function getCached(key) {
  let entry = memory.get(key);
  if (!entry) {
    const store = storage();
    if (store) {
      try {
        const raw = store.getItem(STORAGE_PREFIX + key);
        if (raw) entry = JSON.parse(raw);
      } catch {
        entry = null;
      }
    }
  }
  if (!entry) return null;
  if (typeof entry.expiresAt !== 'number' || entry.expiresAt < Date.now()) {
    clearCached(key);
    return null;
  }
  return entry.value;
}

export function clearCached(prefix = '') {
  for (const key of [...memory.keys()]) {
    if (!prefix || key.startsWith(prefix)) memory.delete(key);
  }
  const store = storage();
  if (!store) return;
  try {
    for (let index = store.length - 1; index >= 0; index -= 1) {
      const key = store.key(index);
      if (key && key.startsWith(STORAGE_PREFIX + prefix)) {
        store.removeItem(key);
      }
    }
  } catch {
    /* ignore */
  }
}

export const CACHE_TTL_MS = DEFAULT_TTL_MS;
