import '../../../../core/api.dart';
import '../../../../core/network/paginated_response.dart';
import '../../domain/repositories/feature_repository.dart';

class ApiFeatureRepository implements FeatureRepository {
  ApiFeatureRepository(this._api);

  final ApiClient _api;

  @override
  Future<List<Map<String, dynamic>>> collection(
    String endpoint, {
    Map<String, dynamic>? query,
  }) async => ApiClient.asList(await _api.get(endpoint, query: query));

  @override
  Future<Map<String, dynamic>> record(
    String endpoint, {
    Map<String, dynamic>? query,
  }) async => ApiClient.asMap(await _api.get(endpoint, query: query));

  @override
  Future<ApiPage<Map<String, dynamic>>> page(
    String endpoint, {
    Map<String, dynamic>? query,
  }) async =>
      ApiPage.decode(await _api.get(endpoint, query: query), (row) => row);
}
