import test from 'node:test'
import assert from 'node:assert/strict'
import { cacheKey, clearCached, getCached, setCached } from './cache.js'

test('cache keys are scoped per user', () => {
  const a = cacheKey('user-a', '/app/assessments', { page: 1 })
  const b = cacheKey('user-b', '/app/assessments', { page: 1 })
  assert.notEqual(a, b)
  assert.match(a, /^user-a::/)
})

test('values round-trip', () => {
  const key = cacheKey('u1', '/x')
  setCached(key, { ok: true })
  assert.deepEqual(getCached(key), { ok: true })
  clearCached()
  assert.equal(getCached(key), null)
})

test('expired entries are not served', async () => {
  const key = cacheKey('u1', '/expiring')
  setCached(key, { value: 1 }, 5)
  await new Promise((resolve) => setTimeout(resolve, 20))
  assert.equal(getCached(key), null)
})

test('clearing by prefix removes only matching users', () => {
  const a = cacheKey('user-a', '/a')
  const b = cacheKey('user-b', '/b')
  setCached(a, 1)
  setCached(b, 2)
  clearCached('user-a::')
  assert.equal(getCached(a), null)
  assert.equal(getCached(b), 2)
  clearCached()
})

test('an account switch cannot read the previous account cache', () => {
  const first = cacheKey('student-1', '/app/notifications')
  const second = cacheKey('student-2', '/app/notifications')
  setCached(first, { secret: 'first-account' })
  assert.equal(getCached(second), null)
  clearCached('student-1::')
  assert.equal(getCached(first), null)
  clearCached()
})
