import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

/// Stores the last institution profile returned by the authenticated backend.
/// It never accepts a student supplied logo URL.
class BrandingService {
  static const _key = 'sc_institution_branding';
  static Future<Map<String, dynamic>?> load() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_key);
    if (raw == null) return null;
    try {
      final value = jsonDecode(raw);
      if (value is Map) return Map<String, dynamic>.from(value);
    } catch (_) {
      await prefs.remove(_key);
    }
    return null;
  }

  static Future<void> saveFromAccount(Map<String, dynamic>? user) async {
    final prefs = await SharedPreferences.getInstance();
    final institution = user?['institution'];
    final logo = institution is Map ? institution['logo_url'] : null;
    final name = institution is Map ? institution['name'] : null;
    if (institution is Map && name is String && name.trim().isNotEmpty) {
      await prefs.setString(
        _key,
        jsonEncode({
          'email': user?['email'],
          'name': name,
          'logo_url': logo is String && logo.trim().isNotEmpty ? logo : null,
          'registration_number_verified':
              user?['registration_number_verified'] == true,
        }),
      );
    } else {
      await prefs.remove(_key);
    }
  }
}
