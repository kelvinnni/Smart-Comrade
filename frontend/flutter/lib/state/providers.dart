import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/routing/app_router.dart';
import '../core/api.dart';
import '../core/storage/local_database.dart';
import '../features/shared/data/repositories/api_feature_repository.dart';
import '../features/shared/domain/repositories/feature_repository.dart';
import 'auth.dart';

/// The existing ChangeNotifier remains the auth controller while screens are
/// migrated. It is owned by Riverpod and bridged into legacy widgets by app.dart.
final studentAuthProvider = Provider<AuthProvider>(
  (ref) => throw UnimplementedError('Override studentAuthProvider at startup.'),
);

final appRouterProvider = Provider<GoRouter>((ref) {
  final auth = ref.watch(studentAuthProvider);
  final router = createAppRouter(auth);
  ref.onDispose(router.dispose);
  return router;
});

final featureRepositoryProvider = Provider<FeatureRepository>(
  (ref) => ApiFeatureRepository(ApiClient.instance),
);

final localDatabaseProvider = Provider<LocalDatabase>(
  (ref) => LocalDatabase.instance,
);
