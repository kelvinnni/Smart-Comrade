import '../../../../core/network/paginated_response.dart';

abstract interface class FeatureRepository {
  Future<List<Map<String, dynamic>>> collection(
    String endpoint, {
    Map<String, dynamic>? query,
  });

  Future<Map<String, dynamic>> record(
    String endpoint, {
    Map<String, dynamic>? query,
  });

  Future<ApiPage<Map<String, dynamic>>> page(
    String endpoint, {
    Map<String, dynamic>? query,
  });
}
