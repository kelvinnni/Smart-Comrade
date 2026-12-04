import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/api.dart';
import '../core/branding/branding_service.dart';

class AuthProvider extends ChangeNotifier {
  AuthProvider() {
    ApiClient.instance.onSessionExpired = _expired;
  }

  final ApiClient _api = ApiClient.instance;

  Map<String, dynamic>? user;
  bool booting = true;
  bool busy = false;
  String? notice;
  ThemeMode themeMode = ThemeMode.system;
  List<String> roleCodes = const [];
  List<String> permissionCodes = const [];
  bool authorizationLoaded = false;

  bool hasPermission(String code) => permissionCodes.contains(code);
  bool hasRole(String code) => roleCodes.contains(code);

  bool get isAuthenticated => user != null && _api.token != null;
  String get displayName {
    final current = user;
    if (current == null) return 'Student';
    final first = text(current['first_name']);
    final last = text(current['last_name']);
    final full = '$first $last'.trim();
    return full.isEmpty ? text(current['display_name'], 'Student') : full;
  }

  String get institutionName {
    final current = user;
    if (current == null) return '';
    final institution = current['institution'];
    if (institution is Map) return text(institution['name']);
    return text(current['institution_name']);
  }

  Future<void> boot() async {
    try {
      await _api.restoreSession();
      final prefs = await SharedPreferences.getInstance();
      themeMode = _themeFrom(prefs.getString('sc_theme'));
      if (_api.token != null) {
        try {
          final me = await _api.get('/auth/me');
          user = ApiClient.asMap(me);
          await BrandingService.saveFromAccount(user);
          await _loadAuthorization();
        } on ApiException catch (error) {
          if (error.statusCode == 401) {
            user = null;
          } else {
            final cached = prefs.getString('sc_user');
            if (cached != null) user = ApiClient.asMap(jsonDecode(cached));
          }
        }
      }
    } finally {
      booting = false;
      notifyListeners();
    }
  }

  Future<Map<String, dynamic>> login(String email, String password) async {
    busy = true;
    notice = null;
    notifyListeners();
    try {
      final data = ApiClient.asMap(
        await _api.post(
          '/auth/login',
          body: {'email': email.trim(), 'password': password},
        ),
      );
      if (data['requires_2fa'] == true) {
        notice = 'Two-factor authentication is required for this account. Complete it in the PWA or enter your code.';
        return data;
      }
      if (data['requires_admin_2fa_setup'] == true) {
        notice = 'This administrative account must finish two-factor setup in the PWA.';
        return data;
      }
      final token = text(data['access_token']);
      if (token.isEmpty) {
        throw ApiException('The server did not return a session token.');
      }
      // External accounts belong to the PWA. Do not keep a student session on
      // the device; the login screen hands the user over to the web app.
      if (data['is_external'] == true) {
        await _api.clearSession();
        user = null;
        notice = null;
        return data;
      }
      user = ApiClient.asMap(data['user']);
      await _api.setSession(token, userId: text(user?['id']));
      await BrandingService.saveFromAccount(user);
      await _loadAuthorization();
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('sc_user', jsonEncode(user));
      notice = null;
      return data;
    } on ApiException catch (error) {
      notice = error.message;
      rethrow;
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> refreshMe() async {
    try {
      user = ApiClient.asMap(await _api.get('/auth/me', cache: false));
      await BrandingService.saveFromAccount(user);
      await _loadAuthorization();
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('sc_user', jsonEncode(user));
      notifyListeners();
    } on ApiException {
      // Keep the last known profile for offline use.
    }
  }

  Future<void> logout() async {
    try {
      await _api.post('/auth/logout');
    } catch (_) {
      // Signing out locally must not depend on the network.
    }
    await _api.clearSession();
    user = null;
    notice = null;
    roleCodes = const [];
    permissionCodes = const [];
    authorizationLoaded = false;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('sc_user');
    notifyListeners();
  }

  /// "Use another account" on a shared phone: clear all private state before
  /// showing a fresh login screen.
  Future<void> switchAccount() => logout();

  void _expired() {
    user = null;
    roleCodes = const [];
    permissionCodes = const [];
    authorizationLoaded = false;
    notice = 'Your session expired. Please sign in again.';
    notifyListeners();
  }

  Future<void> _loadAuthorization() async {
    try {
      final response = ApiClient.asMap(
        await _api.get('/auth/me/roles', cache: false),
      );
      roleCodes = _stringList(response['role_codes']);
      permissionCodes = _stringList(response['permission_codes']);
      authorizationLoaded = true;
    } on ApiException {
      // A roles endpoint failure must not invent or elevate permissions.
      roleCodes = const [];
      permissionCodes = const [];
      authorizationLoaded = false;
    }
  }

  static List<String> _stringList(dynamic value) => value is List
      ? value
            .map((item) => item.toString())
            .where((item) => item.isNotEmpty)
            .toList()
      : const [];

  Future<void> setTheme(ThemeMode mode) async {
    themeMode = mode;
    notifyListeners();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('sc_theme', mode.name);
  }

  static ThemeMode _themeFrom(String? value) {
    switch (value) {
      case 'light':
        return ThemeMode.light;
      case 'dark':
        return ThemeMode.dark;
      default:
        return ThemeMode.system;
    }
  }
}
