import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'config/app_config.dart';
import 'storage/secure_token_storage.dart';

/// Resolves a backend media path such as `/branding/logo.png` against the
/// current API origin. Absolute URLs are returned unchanged.
String resolveMediaUrl(String url) {
  final value = url.trim();
  if (value.isEmpty || !value.startsWith('/')) return value;
  final base = Uri.tryParse(ApiClient.instance.baseUrl);
  if (base == null || !base.hasScheme) return value;
  return base.replace(path: value, query: null, fragment: null).toString();
}

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode, this.offline = false});

  final String message;
  final int? statusCode;
  final bool offline;

  bool get isSessionExpired => statusCode == 401;

  @override
  String toString() => message;
}

class _CacheEntry {
  _CacheEntry(this.data, this.storedAt);
  final dynamic data;
  final DateTime storedAt;
  bool get fresh =>
      DateTime.now().difference(storedAt) < const Duration(minutes: 5);
}

/// One HTTP client for the whole student app.
///
/// The bearer token is kept in secure storage where the platform supports it,
/// with a preferences fallback so the app still works on desktop test targets.
/// A request after 30 minutes of inactivity is treated as an expired session,
/// and every cached response is invalidated when the account changes.
class ApiClient {
  ApiClient._() {
    _dio = Dio(
      BaseOptions(
        baseUrl: AppConfig.apiBaseUrl,
        connectTimeout: AppConfig.connectTimeout,
        receiveTimeout: AppConfig.requestTimeout,
        headers: const {'Accept': 'application/json'},
        validateStatus: (status) => status != null && status < 500,
      ),
    );
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          touch();
          final token = _token;
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  static final ApiClient instance = ApiClient._();

  /// The address in use. Overridden at build time with
  /// `--dart-define=API_BASE_URL=...` and at runtime from Settings.
  String get baseUrl => _dio.options.baseUrl;

  static const Duration idleTimeout = Duration(minutes: 30);
  static const int cacheLimit = 120;

  late final Dio _dio;
  final SecureTokenStorage _secure = SecureTokenStorage.instance;
  final Map<String, _CacheEntry> _memory = {};

  String? _token;
  String? _userId;
  DateTime _lastActivity = DateTime.now();
  bool _signingOut = false;

  VoidCallback? onSessionExpired;

  String? get token => _token;
  String? get userId => _userId;

  bool get idleExpired =>
      DateTime.now().difference(_lastActivity) > idleTimeout;

  void touch() => _lastActivity = DateTime.now();

  Future<void> restoreSession() async {
    _token = await _readSecure('sc_token');
    _userId = await _readSecure('sc_user_id');
    final prefs = await SharedPreferences.getInstance();
    final savedBaseUrl = prefs.getString('sc_api_base_url');
    if (savedBaseUrl != null && savedBaseUrl.trim().isNotEmpty) {
      _dio.options.baseUrl = normalizeBaseUrl(savedBaseUrl);
    }
  }

  /// Normalises a server address typed by a student: adds the scheme when it
  /// is missing, removes a trailing slash and appends the versioned prefix.
  static String normalizeBaseUrl(String raw) {
    var value = raw.trim();
    if (value.isEmpty) return AppConfig.defaultApiBaseUrl;
    if (!value.startsWith('http://') && !value.startsWith('https://')) {
      value = 'http://$value';
    }
    while (value.endsWith('/')) {
      value = value.substring(0, value.length - 1);
    }
    if (!value.endsWith('/api/v1')) value = '$value/api/v1';
    return value;
  }

  /// Points every later request at [raw] and remembers the address on device.
  Future<void> useServer(String raw) async {
    final normalized = normalizeBaseUrl(raw);
    _dio.options.baseUrl = normalized;
    _memory.clear();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('sc_api_base_url', normalized);
  }

  /// Probes `GET /health` at [raw] without changing the active server.
  /// Throws [ApiException] when the address is unreachable or unhealthy.
  Future<Map<String, dynamic>> checkHealthAt(String raw) async {
    final normalized = normalizeBaseUrl(raw);
    final root = normalized.replaceAll(RegExp(r'/api/v1$'), '');
    final probe = Dio(
      BaseOptions(
        connectTimeout: AppConfig.connectTimeout,
        receiveTimeout: AppConfig.requestTimeout,
        validateStatus: (status) => status != null && status < 500,
      ),
    );
    try {
      final response = await probe.get<dynamic>('$root/health');
      if (response.statusCode == 200 && response.data is Map) {
        return Map<String, dynamic>.from(response.data as Map);
      }
      throw ApiException(
        'The server responded, but it did not report a healthy Smart Comrade API.',
        statusCode: response.statusCode,
      );
    } on DioException catch (error) {
      if (error.type == DioExceptionType.connectionError ||
          error.type == DioExceptionType.connectionTimeout) {
        throw ApiException(
          'No Smart Comrade server answered at $root.',
          offline: true,
        );
      }
      throw ApiException(
        'The address could not be verified. Check the host and port.',
      );
    }
  }

  Future<void> setSession(String token, {String? userId}) async {
    _token = token;
    _userId = userId;
    _lastActivity = DateTime.now();
    await _writeSecure('sc_token', token);
    if (userId != null) await _writeSecure('sc_user_id', userId);
  }

  Future<void> clearSession() async {
    if (_signingOut) return;
    _signingOut = true;
    _token = null;
    _userId = null;
    _memory.clear();
    try {
      await _secure.delete('sc_token');
      await _secure.delete('sc_user_id');
    } catch (_) {
      // ignore: avoid_print
    }
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('sc_token');
    await prefs.remove('sc_user_id');
    final keys = prefs
        .getKeys()
        .where((k) => k.startsWith('sc_cache_'))
        .toList();
    // The server address is configuration, not session state, so it stays.
    for (final key in keys) {
      await prefs.remove(key);
    }
    _signingOut = false;
  }

  Future<dynamic> get(
    String path, {
    Map<String, dynamic>? query,
    bool cache = true,
  }) async {
    await _guardSession();
    final key = cacheKey(path, query);
    final cached = _memory[key];
    if (cache && cached != null && cached.fresh) return cached.data;

    try {
      final response = await _dio.get(path, queryParameters: query);
      _check(response);
      final data = response.data;
      if (cache) {
        await _store(key, data);
      }
      return data;
    } on DioException catch (error) {
      if (cache) {
        final stored = await _readCache(key);
        if (stored != null) return stored;
      }
      throw _translate(error);
    }
  }

  Future<dynamic> post(
    String path, {
    Object? body,
    Map<String, dynamic>? query,
  }) async {
    await _guardSession();
    try {
      final response = await _dio.post(
        path,
        data: body,
        queryParameters: query,
      );
      _check(response);
      _memory.clear();
      return response.data;
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  Future<dynamic> patch(String path, {Object? body}) async {
    await _guardSession();
    try {
      final response = await _dio.patch(path, data: body);
      _check(response);
      _memory.clear();
      return response.data;
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  Future<dynamic> delete(String path, {Object? body}) async {
    await _guardSession();
    try {
      final response = await _dio.delete(path, data: body);
      _check(response);
      _memory.clear();
      return response.data;
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  Future<dynamic> upload(
    String path, {
    required String filePath,
    required String fieldName,
    Map<String, dynamic> fields = const {},
  }) async {
    await _guardSession();
    try {
      final form = FormData.fromMap({
        ...fields,
        fieldName: await MultipartFile.fromFile(filePath),
      });
      final response = await _dio.post(path, data: form);
      _check(response);
      _memory.clear();
      return response.data;
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  /// Multipart upload from memory. Works on web (file_picker returns bytes)
  /// as well as on mobile and desktop.
  Future<dynamic> uploadBytes(
    String path, {
    required List<int> bytes,
    required String filename,
    required String fieldName,
    Map<String, dynamic> fields = const {},
  }) async {
    await _guardSession();
    try {
      final form = FormData.fromMap({
        ...fields,
        fieldName: MultipartFile.fromBytes(bytes, filename: filename),
      });
      final response = await _dio.post(path, data: form);
      _check(response);
      _memory.clear();
      return response.data;
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  Future<void> download(String path, String destination) async {
    await _guardSession();
    try {
      final response = await _dio.download(path, destination);
      _check(response);
    } on DioException catch (error) {
      throw _translate(error);
    }
  }

  Future<void> _guardSession() async {
    if (idleExpired && _token != null) {
      await clearSession();
      onSessionExpired?.call();
      throw ApiException(
        'Your session expired after 30 minutes of inactivity. Please sign in again.',
        statusCode: 401,
      );
    }
  }

  void _check(Response<dynamic> response) {
    final status = response.statusCode ?? 0;
    if (status >= 200 && status < 300) {
      touch();
      return;
    }
    if (status == 401) {
      clearSession();
      onSessionExpired?.call();
    }
    final data = response.data;
    String message = 'Request failed ($status).';
    if (data is Map && data['detail'] != null) {
      final detail = data['detail'];
      message = detail is String ? detail : detail.toString();
    }
    throw ApiException(message, statusCode: status);
  }

  ApiException _translate(DioException error) {
    final response = error.response;
    if (response != null) {
      final status = response.statusCode ?? 0;
      var message = 'The server rejected the request.';
      final data = response.data;
      if (data is Map && data['detail'] != null) {
        final detail = data['detail'];
        message = detail is String
            ? detail
            : detail is List
            ? detail.map((e) => e is Map ? (e['msg'] ?? e) : e).join(', ')
            : detail.toString();
      }
      if (status == 401) {
        clearSession();
        onSessionExpired?.call();
      }
      return ApiException(message, statusCode: status);
    }
    if (error.type == DioExceptionType.connectionError ||
        error.type == DioExceptionType.connectionTimeout) {
      return ApiException(
        'Smart Comrade cannot reach the server. Check your connection and try again.',
        offline: true,
      );
    }
    return ApiException('Something went wrong. Please try again.');
  }

  static String cacheKey(String path, Map<String, dynamic>? query) {
    final sorted = <String, String>{};
    if (query != null) {
      query.forEach((key, value) {
        if (value != null) sorted[key] = value.toString();
      });
    }
    final q = sorted.entries.map((e) => '${e.key}=${e.value}').join('&');
    return q.isEmpty ? path : '$path?$q';
  }

  Future<void> _store(String key, dynamic data) async {
    _memory[key] = _CacheEntry(data, DateTime.now());
    if (_memory.length > cacheLimit) {
      _memory.remove(_memory.keys.first);
    }
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(
        'sc_cache_$key',
        jsonEncode({'t': DateTime.now().millisecondsSinceEpoch, 'd': data}),
      );
    } catch (_) {
      // Cache is an optimisation, never a correctness requirement.
    }
  }

  Future<dynamic> _readCache(String key) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString('sc_cache_$key');
      if (raw == null) return null;
      final decoded = jsonDecode(raw);
      if (decoded is! Map) return null;
      return decoded['d'];
    } catch (_) {
      return null;
    }
  }

  Future<String?> _readSecure(String key) async {
    return _secure.read(key);
  }

  Future<void> _writeSecure(String key, String value) async {
    await _secure.write(key, value);
  }

  // ── Response helpers ──────────────────────────────────────────────────

  static List<Map<String, dynamic>> asList(dynamic data) {
    if (data is List) {
      return data
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList();
    }
    if (data is Map) {
      for (final key in const [
        'items',
        'results',
        'data',
        'records',
        'rows',
        'milestones',
      ]) {
        final value = data[key];
        if (value is List) return asList(value);
      }
    }
    return const [];
  }

  static Map<String, dynamic> asMap(dynamic data) {
    if (data is Map<String, dynamic>) return data;
    if (data is Map) return Map<String, dynamic>.from(data);
    return const {};
  }
}

// ── Small value readers shared by the screens ─────────────────────────────

String pick(
  Map<String, dynamic> map,
  List<String> keys, [
  String fallback = '',
]) {
  for (final key in keys) {
    final value = map[key];
    if (value != null &&
        value.toString().isNotEmpty &&
        value.toString() != 'null') {
      return value.toString();
    }
  }
  return fallback;
}

String text(dynamic value, [String fallback = '']) {
  if (value == null) return fallback;
  final result = value.toString();
  return result.isEmpty || result == 'null' ? fallback : result;
}

int asInt(dynamic value, [int fallback = 0]) {
  if (value is int) return value;
  if (value is num) return value.toInt();
  return int.tryParse(value?.toString() ?? '') ?? fallback;
}

DateTime? asDate(dynamic value) {
  if (value == null) return null;
  return DateTime.tryParse(value.toString())?.toLocal();
}

String prettyDate(dynamic value, {bool withTime = false}) {
  final date = asDate(value);
  if (date == null) return '';
  const months = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  final base = '${date.day} ${months[date.month - 1]} ${date.year}';
  if (!withTime) return base;
  final hour = date.hour.toString().padLeft(2, '0');
  final minute = date.minute.toString().padLeft(2, '0');
  return '$base · $hour:$minute';
}

String timeAgo(dynamic value) {
  final date = asDate(value);
  if (date == null) return '';
  final diff = DateTime.now().difference(date);
  if (diff.inMinutes < 1) return 'Just now';
  if (diff.inMinutes < 60) return '${diff.inMinutes} min ago';
  if (diff.inHours < 24) return '${diff.inHours} h ago';
  if (diff.inDays < 7) return '${diff.inDays} d ago';
  return prettyDate(value);
}
