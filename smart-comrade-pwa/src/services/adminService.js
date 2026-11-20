import api from './api';

/**
 * Module 014 — Super Admin API Service Layer
 * Wraps every backend super admin endpoint (admin.py, admin_roles.py, admin_platform.py).
 * All data comes from the real API — no mock data.
 */

const ADMIN = '/admin';

// ── Step-up token helpers ──────────────────────────────────────────────────

export const stepUp = async (password, code, scope) => {
  const { data } = await api.post('/auth/step-up', { password, code, scope });
  return data.step_up_token;
};

// ── Auth / user ────────────────────────────────────────────────────────────

export const getMe = () => api.get('/auth/me');

// ── Pricing — Fee schedules ────────────────────────────────────────────────

export const listFees = (params = {}) => api.get(`${ADMIN}/financial/fees`, { params });
export const getFeeHistory = (feeName, environment = 'production') =>
  api.get(`${ADMIN}/financial/fees/${encodeURIComponent(feeName)}/history`, { params: { environment } });
export const getActiveFee = (feeName, environment = 'production', at = null) =>
  api.get(`${ADMIN}/financial/fees/${encodeURIComponent(feeName)}/active`, { params: { environment, at } });
export const setFee = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/financial/fees`, payload, { headers });
};
export const reviewFee = (scheduleId, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/financial/fees/${encodeURIComponent(scheduleId)}/review`, {}, { headers });
};
export const deleteFee = (scheduleId, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/financial/fees/${encodeURIComponent(scheduleId)}`, { headers, data: { reason } });
};
export const verifyAmount = (feeName, amount, environment = 'production') =>
  api.post(`${ADMIN}/financial/fees/verify-amount`, { fee_name: feeName, amount, environment });
export const activateDueFees = () => api.post(`${ADMIN}/financial/fees/system/activate-due`);
export const reviewDueFees = () => api.post(`${ADMIN}/financial/fees/system/review-due`);

// ── Environment configuration ──────────────────────────────────────────────

export const listEnvironments = (params = {}) => api.get(`${ADMIN}/financial/environments`, { params });
export const getDueReviewEnv = () => api.get(`${ADMIN}/financial/environments/due-review`);
export const getEnvironment = (configKey, environment = 'production', decrypt = false) =>
  api.get(`${ADMIN}/financial/environments/${encodeURIComponent(configKey)}`, { params: { environment, decrypt } });
export const setEnvironment = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/financial/environments`, payload, { headers });
};
export const rotateEnvironment = (configId, newValue, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/financial/environments/${encodeURIComponent(configId)}/rotate`, { new_value: newValue, reason }, { headers });
};
export const reviewEnvironment = (configId, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/financial/environments/${encodeURIComponent(configId)}/review`, {}, { headers });
};
export const deleteEnvironment = (configId, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/financial/environments/${encodeURIComponent(configId)}`, { headers, data: { reason } });
};
export const runReviewCycle = () => api.post(`${ADMIN}/financial/environments/system/review-cycle`);
export const checkSandboxInProduction = (environment = 'production') =>
  api.post(`${ADMIN}/financial/environments/system/check-sandbox`, {}, { params: { environment } });

// ── Idempotency ────────────────────────────────────────────────────────────

export const getIdempotencyStats = (params = {}) => api.get(`${ADMIN}/financial/idempotency`, { params });
export const setIdempotencyTTL = (hours, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/financial/idempotency/ttl`, { hours }, { headers });
};
export const expireIdempotencyKey = (keyId, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/financial/idempotency/${encodeURIComponent(keyId)}`, { headers });
};
export const cleanupIdempotency = (olderThanDays = 90) =>
  api.post(`${ADMIN}/financial/idempotency/system/cleanup`, {}, { params: { older_than_days: olderThanDays } });

// ── Rollout ────────────────────────────────────────────────────────────────

export const listRollouts = (params = {}) => api.get(`${ADMIN}/rollout`, { params });
export const getEffectiveRollout = (userId = null) =>
  api.get(`${ADMIN}/rollout/effective`, { params: userId ? { user_id: userId } : {} });
export const getRegionRolloutView = () => api.get(`${ADMIN}/rollout/region-view`);
export const getRolloutHistory = (rolloutId = null) =>
  api.get(`${ADMIN}/rollout/history`, { params: rolloutId ? { rollout_id: rolloutId } : {} });
export const upsertRollout = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/rollout`, payload, { headers });
};
export const reviewRollout = (rolloutId, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/rollout/${encodeURIComponent(rolloutId)}/review`, {}, { headers });
};
export const deleteRollout = (rolloutId, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/rollout/${encodeURIComponent(rolloutId)}`, { headers, data: { reason } });
};
export const runRolloutReviewCycle = () => api.post(`${ADMIN}/rollout/system/review-cycle`);

// ── Kill switches ──────────────────────────────────────────────────────────

export const listKillSwitches = () => api.get(`${ADMIN}/kill-switches`);
export const activateKillSwitch = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/kill-switches`, payload, { headers });
};
export const releaseKillSwitch = (killSwitchId, note, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/kill-switches/${encodeURIComponent(killSwitchId)}/release`, { note }, { headers });
};

// ── Encryption + secrets ───────────────────────────────────────────────────

export const listEncryptionKeys = () => api.get(`${ADMIN}/encryption/keys`);
export const rotateEncryptionKeys = (stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/encryption/rotate`, {}, { headers });
};
export const runRotationJob = () => api.post(`${ADMIN}/encryption/system/rotation-job`);
export const storeSecret = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/encryption/secrets`, payload, { headers });
};
export const getSecretStatus = (secretId) => api.get(`${ADMIN}/encryption/secrets/${encodeURIComponent(secretId)}`);
export const revealSecret = (secretId, purpose, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/encryption/secrets/${encodeURIComponent(secretId)}/reveal`, null, { headers, params: { purpose } });
};
export const revokeSecret = (secretId, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/encryption/secrets/${encodeURIComponent(secretId)}`, { headers, data: { reason } });
};

// ── Reports, exports, analytics ────────────────────────────────────────────

export const getSystemAnalytics = (days = 30) => api.get(`${ADMIN}/analytics`, { params: { days } });
export const listReports = (limit = 100) => api.get(`${ADMIN}/reports`, { params: { limit } });
export const generateReport = (payload) => api.post(`${ADMIN}/reports`, payload);
export const runScheduledReports = () => api.post(`${ADMIN}/reports/system/run-scheduled`);
export const createExport = (payload) => api.post(`${ADMIN}/exports`, payload);
export const getExportPayload = (jobId) => api.get(`${ADMIN}/exports/${encodeURIComponent(jobId)}`);

// ── Content moderation ─────────────────────────────────────────────────────

export const getModerationQueue = (params = {}) => api.get(`${ADMIN}/moderation`, { params });
export const openModerationCase = (payload) => api.post(`${ADMIN}/moderation`, payload);
export const decideModerationCase = (caseId, payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/moderation/${encodeURIComponent(caseId)}/decide`, payload, { headers });
};
export const appealModerationCase = (caseId, payload) => api.post(`${ADMIN}/moderation/${encodeURIComponent(caseId)}/appeal`, payload);
export const decideModerationAppeal = (caseId, payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/moderation/${encodeURIComponent(caseId)}/appeal/decide`, payload, { headers });
};

// ── Security incidents ─────────────────────────────────────────────────────

export const listIncidents = (params = {}) => api.get(`${ADMIN}/incidents`, { params });
export const openIncident = (payload) => api.post(`${ADMIN}/incidents`, payload);
export const advanceIncident = (incidentId, payload) => api.post(`${ADMIN}/incidents/${encodeURIComponent(incidentId)}/advance`, payload);
export const recordLessonsLearned = (incidentId, payload) => api.post(`${ADMIN}/incidents/${encodeURIComponent(incidentId)}/lessons`, payload);

// ── User management (admin.py) ─────────────────────────────────────────────

export const listInvitations = () => api.get(`${ADMIN}/invitations`);
export const createInvitation = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/invitations`, payload, { headers });
};
export const suspendUser = (userId, payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/users/${encodeURIComponent(userId)}/suspend`, payload, { headers });
};
export const reactivateUser = (userId, payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/users/${encodeURIComponent(userId)}/reactivate`, payload, { headers });
};
export const deleteUser = (userId, payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/users/${encodeURIComponent(userId)}`, { headers, data: payload });
};

// ── System config ──────────────────────────────────────────────────────────

export const listConfigs = () => api.get(`${ADMIN}/config`);
export const getConfig = (key) => api.get(`${ADMIN}/config/${encodeURIComponent(key)}`);
export const setConfig = (key, value, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.patch(`${ADMIN}/config/${encodeURIComponent(key)}`, { value, reason }, { headers });
};

// ── Audit logs ─────────────────────────────────────────────────────────────

export const listAuditLogs = (limit = 100) => api.get(`${ADMIN}/actions`, { params: { limit } });

// ── Roles & permissions (admin_roles.py) ───────────────────────────────────

export const listRoles = () => api.get(`${ADMIN}/roles`);
export const listPermissions = (category = null) => api.get(`${ADMIN}/permissions`, { params: category ? { category } : {} });
export const getUserRoles = (userId) => api.get(`${ADMIN}/users/${encodeURIComponent(userId)}/roles`);
export const getUserPermissions = (userId) => api.get(`${ADMIN}/users/${encodeURIComponent(userId)}/permissions`);
export const assignUserRole = (payload, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.post(`${ADMIN}/users/roles/assign`, payload, { headers });
};
export const revokeUserRole = (userRoleId, reason, stepUpToken) => {
  const headers = stepUpToken ? { 'X-Step-Up-Token': stepUpToken } : {};
  return api.delete(`${ADMIN}/user-roles/${encodeURIComponent(userRoleId)}`, { headers, data: reason ? { reason } : undefined });
};
