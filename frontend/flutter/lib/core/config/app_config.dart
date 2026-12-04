import 'package:flutter/foundation.dart';

/// Runtime configuration for the student application.
///
/// The API address can be overridden at build time:
/// `flutter run --dart-define=API_BASE_URL=https://api.smartcomrade.example/api/v1`
/// and changed at runtime from Settings → Server connection.
class AppConfig {
  const AppConfig._();

  static const appName = 'Smart Comrade';
  static const productOwner = 'N.O.U. Digital Systems';

  /// Build-time override. Empty when the app should use the platform default.
  static const apiBaseUrlOverride = String.fromEnvironment('API_BASE_URL');

  /// The PWA that serves lecturers, alumni and other external participants.
  static const pwaUrl = String.fromEnvironment(
    'PWA_URL',
    defaultValue: 'http://localhost:5173',
  );

  static const requestTimeout = Duration(seconds: 25);
  static const connectTimeout = Duration(seconds: 15);

  /// A physical device or emulator is not the same host as the development
  /// machine, so the default differs per platform.
  static String get defaultApiBaseUrl {
    if (kIsWeb) return 'http://127.0.0.1:8000/api/v1';
    if (defaultTargetPlatform == TargetPlatform.android) {
      // 10.0.2.2 is the host machine as seen from the Android emulator.
      return 'http://10.0.2.2:8000/api/v1';
    }
    return 'http://127.0.0.1:8000/api/v1';
  }

  static String get apiBaseUrl {
    final override = apiBaseUrlOverride.trim();
    return override.isEmpty ? defaultApiBaseUrl : override;
  }
}
