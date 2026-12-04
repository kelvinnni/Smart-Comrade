import 'package:flutter_test/flutter_test.dart';
import 'package:smart_comrade/core/routes.dart';
import 'package:smart_comrade/core/routing/route_access_policy.dart';

void main() {
  const noPermission = false;

  test('unauthenticated users are redirected away from protected routes', () {
    final redirect = RouteAccessPolicy.redirect(
      location: Routes.home,
      isAuthenticated: false,
      accountStatus: null,
      requiredPermission: null,
      authorizationLoaded: false,
      hasPermission: noPermission,
    );

    expect(redirect, startsWith(Routes.login));
  });

  test('suspended accounts reach the account status screen', () {
    final redirect = RouteAccessPolicy.redirect(
      location: Routes.home,
      isAuthenticated: true,
      accountStatus: 'suspended',
      requiredPermission: null,
      authorizationLoaded: true,
      hasPermission: noPermission,
    );

    expect(redirect, Routes.accountReadiness);
  });

  test('pending institutional verification does not revoke authentication', () {
    final redirect = RouteAccessPolicy.redirect(
      location: Routes.home,
      isAuthenticated: true,
      accountStatus: 'active',
      requiredPermission: null,
      authorizationLoaded: true,
      hasPermission: noPermission,
    );

    expect(redirect, isNull);
  });

  test('role-specific routes require the backend supplied permission', () {
    final denied = RouteAccessPolicy.redirect(
      location: Routes.unitAdmin,
      isAuthenticated: true,
      accountStatus: 'active',
      requiredPermission: 'unit.view',
      authorizationLoaded: true,
      hasPermission: false,
    );
    final allowed = RouteAccessPolicy.redirect(
      location: Routes.unitAdmin,
      isAuthenticated: true,
      accountStatus: 'active',
      requiredPermission: 'unit.view',
      authorizationLoaded: true,
      hasPermission: true,
    );

    expect(denied, contains(Routes.permissionRestricted));
    expect(allowed, isNull);
  });
}
