/// API paths already used by the student app or present in the FastAPI router.
/// A path here is a contract name, not a guarantee that the current account is
/// permitted to use it; the backend remains authoritative.
class ApiEndpoints {
  const ApiEndpoints._();

  static const authLogin = '/auth/login';
  static const authMe = '/auth/me';
  static const authLogout = '/auth/logout';
  static const academicUnits = '/academic/units';
  static const academicInstitutions = '/academic/institutions';
  static const groups = '/groups';
  static const projects = '/projects';
  static const events = '/events';
  static const notifications = '/notifications';
  static const announcements = '/announcements';
  static const messages = '/messages';
  static const mentorshipDirectory = '/mentors';
  static const opportunities = '/opportunities';
}
