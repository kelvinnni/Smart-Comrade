import '../routes.dart';

class RouteAccessPolicy {
  const RouteAccessPolicy._();

  static String? redirect({
    required String location,
    required bool isAuthenticated,
    required String? accountStatus,
    required String? requiredPermission,
    required bool authorizationLoaded,
    required bool hasPermission,
  }) {
    final protected = location.startsWith('/app');
    if (protected && !isAuthenticated) {
      return '${Routes.login}?from=${Uri.encodeComponent(location)}';
    }

    final normalizedStatus = accountStatus?.toLowerCase();
    if (protected &&
        const {
          'suspended',
          'restricted',
          'deactivated',
        }.contains(normalizedStatus)) {
      return Routes.accountReadiness;
    }

    if (protected &&
        requiredPermission != null &&
        (!authorizationLoaded || !hasPermission)) {
      return '${Routes.permissionRestricted}?permission=${Uri.encodeComponent(requiredPermission)}';
    }

    if (isAuthenticated &&
        (location == Routes.welcome || location == Routes.login)) {
      return Routes.home;
    }
    return null;
  }
}
