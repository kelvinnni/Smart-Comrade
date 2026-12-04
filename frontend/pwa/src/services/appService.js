import api from './api'

/* ── Authentication, registration and verification ─────────────────────── */

export const getMe = () => api.get('/auth/me')

export const registerAccount = (type, payload) =>
  api.post(`/auth/register/${type}`, payload)

export const verifyEmail = (email, otp) =>
  api.post('/auth/verify-email', { email, otp, purpose: 'registration' })

export const resendRegistrationOtp = (email) =>
  api.post('/auth/resend-otp', { email, purpose: 'registration' })

export const forgotPassword = (email) =>
  api.post('/auth/forgot-password', { email })

export const resetPassword = (token, newPassword) =>
  api.post('/auth/reset-password', { token, new_password: newPassword })

export const changePassword = (currentPassword, newPassword) =>
  api.post('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  })

export const sendPhoneOtp = (phone) =>
  api.post('/auth/send-phone-otp', { phone })

export const verifyPhone = (otp) => api.post('/auth/verify-phone', { otp })

export const getTwoFactorStatus = () => api.get('/auth/2fa/status')

export const startTwoFactorSetup = () => api.post('/auth/2fa/setup', {})

export const verifyTwoFactorSetup = (code) =>
  api.post('/auth/2fa/verify-setup', { code })

export const enableEmailTwoFactor = () => api.post('/auth/2fa/enable-email', {})
export const enableSmsTwoFactor = () => api.post('/auth/2fa/enable-sms', {})
export const disableTwoFactor = ({ password, code }) =>
  api.post('/auth/2fa/disable', { password, code })

export const listSessions = () => api.get('/auth/sessions')
export const revokeSession = (sessionId) =>
  api.delete(`/auth/sessions/${sessionId}`)
export const revokeOtherSessions = () => api.delete('/auth/sessions')

export const getNotificationPreferences = () =>
  api.get('/auth/notification-preferences')
export const updateNotificationPreferences = (payload) =>
  api.patch('/auth/notification-preferences', payload)

export const acceptInvitation = (payload) =>
  api.post('/auth/invitations/accept', payload)

export const deactivateAccount = ({ password, reason, confirm }) =>
  api.post('/auth/deactivate', { password, reason, confirm })

export const reactivateAccount = (email, password) =>
  api.post(`/auth/reactivate/${encodeURIComponent(email)}`, { password })

export const getLecturerAffiliations = () =>
  api.get('/lecturers/me/affiliations')
export const addLecturerAffiliation = (payload) => api.post('/lecturers/me/affiliations', payload)
export const endLecturerAffiliation = (id, reason) => api.delete(`/lecturers/me/affiliations/${id}`, { params: { reason } })
export const listTeachingClasses = () => api.get('/classes', { params: { mine: true, limit: 500 } })
export const createTeachingClass = (payload) => api.post('/classes', payload)
export const rescheduleTeachingClass = (id, payload) => api.patch(`/classes/${id}/reschedule`, payload)
export const cancelTeachingClass = (id, reason) => api.post(`/classes/${id}/cancel`, { reason })
export const getTeachingAttendance = (id) => api.get(`/classes/${id}/attendance/view`)

/* ── Student assessment awareness ──────────────────────────────────────── */

export const listMyAssessments = () => api.get('/me/assessments')

export const getMyAssessmentSummary = (assessmentId) =>
  api.get(`/me/assessments/${assessmentId}/summary`)

/* ── Assessment authoring and administration ───────────────────────────── */

export const listAssessments = (params = {}) =>
  api.get('/assessments', { params })

export const getAssessment = (assessmentId) =>
  api.get(`/assessments/${assessmentId}`)

export const createDirectedAssessment = (payload) =>
  api.post('/assessments/directed', payload)

export const createSystemWideAssessment = (payload) =>
  api.post('/assessments/system-wide', payload)

export const updateAssessment = (assessmentId, payload) =>
  api.patch(`/assessments/${assessmentId}`, payload)

export const publishAssessment = (assessmentId, notifyAudience = true) =>
  api.post(`/assessments/${assessmentId}/publish`, {
    notify_audience: notifyAudience,
  })

export const closeAssessment = (assessmentId) =>
  api.post(`/assessments/${assessmentId}/close`)

export const archiveAssessment = (assessmentId) =>
  api.post(`/assessments/${assessmentId}/archive`)

export const listAssessmentAudience = (assessmentId) =>
  api.get(`/assessments/${assessmentId}/audience`)

export const listAssessmentQuestions = (assessmentId) =>
  api.get(`/assessments/${assessmentId}/questions`)

export const createQuestion = (assessmentId, payload) =>
  api.post(`/assessments/${assessmentId}/questions`, payload)

export const updateQuestion = (assessmentId, questionId, payload) =>
  api.patch(`/assessments/${assessmentId}/questions/${questionId}`, payload)

export const deleteQuestion = (assessmentId, questionId) =>
  api.delete(`/assessments/${assessmentId}/questions/${questionId}`)

export const reorderQuestions = (assessmentId, orderedQuestionIds) =>
  api.post(`/assessments/${assessmentId}/questions/reorder`, orderedQuestionIds)

/* ── PWA attempt execution ─────────────────────────────────────────────── */

const PWA_HEADERS = { headers: { 'X-Client-Type': 'pwa' } }

export const startAssessmentAttempt = (assessmentId) =>
  api.post(`/assessments/${assessmentId}/attempts`, {}, PWA_HEADERS)

export const startCatalogAttempt = (assessmentId) =>
  api.post(`/assessment-catalog/${assessmentId}/start`, {}, PWA_HEADERS)

export const getAttempt = (attemptId) => api.get(`/attempts/${attemptId}`)

export const getAttemptStatus = (attemptId) =>
  api.get(`/attempts/${attemptId}/status`)

export const getAttemptQuestions = (attemptId) =>
  api.get(`/attempts/${attemptId}/questions`)

export const submitAttemptResponse = (attemptId, payload) =>
  api.post(`/attempts/${attemptId}/responses`, payload)

export const submitAttempt = (attemptId) =>
  api.post(`/attempts/${attemptId}/submit`)

/* ── Results, appeals and grading ──────────────────────────────────────── */

export const listMyResults = () => api.get('/me/results')

export const getResult = (resultId) => api.get(`/results/${resultId}`)

export const submitResultAppeal = (resultId, payload) =>
  api.post(`/results/${resultId}/appeals`, payload)

export const listMyAppeals = () => api.get('/me/appeals')

export const listPendingGrading = (assessmentId, limit = 500) =>
  api.get(`/assessments/${assessmentId}/pending-grading`, {
    params: { limit },
  })

export const gradeResponse = (responseId, payload) =>
  api.post(`/responses/${responseId}/grade`, payload)

export const autoGradeAttempt = (attemptId) =>
  api.post(`/attempts/${attemptId}/auto-grade`)

export const finaliseAttempt = (attemptId, competenceLevel = null) =>
  api.post(`/attempts/${attemptId}/finalise`, {
    competence_level: competenceLevel || undefined,
  })

export const markResultOfficial = (resultId) =>
  api.post(`/results/${resultId}/finalise`)

export const correctResult = (resultId, payload) =>
  api.post(`/results/${resultId}/correct`, payload)

export const getAssessmentAnalytics = (assessmentId) =>
  api.get(`/assessments/${assessmentId}/analytics`)

/* ── Assessment catalog ────────────────────────────────────────────────── */

export const listAssessmentCatalog = (params = {}) =>
  api.get('/assessment-catalog', { params })

export const getAssessmentCatalogEntry = (assessmentId) =>
  api.get(`/assessment-catalog/${assessmentId}`)

export const rateAssessment = (assessmentId, payload) =>
  api.post(`/assessment-catalog/${assessmentId}/rate`, payload)

/* ── Notifications ─────────────────────────────────────────────────────── */

export const listNotifications = (params = {}) =>
  api.get('/notifications', { params })

export const getNotificationCount = () => api.get('/notifications/count')

export const markNotificationsRead = (notificationIds = null) =>
  api.post('/notifications/read', { notification_ids: notificationIds })

export const dismissNotification = (notificationId) =>
  api.post(`/notifications/${notificationId}/dismiss`)

export const acknowledgeNotification = (notificationId) =>
  api.post(`/notifications/${notificationId}/acknowledge`)

/* ── External engagement, opportunities and events ─────────────────────── */

export const getExternalProfile = () => api.get('/external/me')

export const updateExternalProfile = (payload) =>
  api.patch('/external/me', payload)

export const submitExternalVerification = (documents) =>
  api.post('/external/me/verification', { documents })

export const getExternalDashboard = () => api.get('/external/me/dashboard')

export const listOpportunities = (params = {}) =>
  api.get('/opportunities', { params })

export const listOpportunitiesForMe = (limit = 20) =>
  api.get('/opportunities/for-me', { params: { limit } })

export const createOpportunity = (payload) =>
  api.post('/external/opportunities', payload)

export const listEvents = (params = {}) => api.get('/events', { params })

export const joinEvent = (eventId) => api.post(`/events/${eventId}/join`)

export const listMyEvents = () => api.get('/events/mine')

/* ── Productivity ──────────────────────────────────────────────────────── */

export const listProductivityTasks = (params = {}) =>
  api.get('/productivity/tasks', { params })

export const createProductivityTask = (payload) =>
  api.post('/productivity/tasks', payload)

export const updateProductivityTask = (taskId, payload) =>
  api.patch(`/productivity/tasks/${taskId}`, payload)

export const listTimeBlocks = () => api.get('/productivity/time-blocks')

export const createTimeBlock = (payload) =>
  api.post('/productivity/time-blocks', payload)

export const listStudySessions = () => api.get('/productivity/sessions')

export const startStudySession = (payload = {}) =>
  api.post('/productivity/sessions/start', payload)

export const endStudySession = (sessionId, payload = {}) =>
  api.post(`/productivity/sessions/${sessionId}/end`, payload)

export const getProductivityInsights = (days = 30) =>
  api.get('/productivity/insights', { params: { days } })

/* ── Mentorship ────────────────────────────────────────────────────────── */

export const listMentors = (params = {}) =>
  api.get('/mentors', { params })

export const requestMentorship = (payload) =>
  api.post('/mentorships', payload)

export const listMentorships = (params = {}) =>
  api.get('/mentorships', { params })

/* ── Projects ──────────────────────────────────────────────────────────── */

export const listProjects = (params = {}) => api.get('/projects', { params })

export const getProject = (projectId) => api.get(`/projects/${projectId}`)

export const createProject = (payload) => api.post('/projects', payload)
