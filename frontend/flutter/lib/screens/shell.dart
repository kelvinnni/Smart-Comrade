import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../core/routes.dart';

/// The five approved student destinations: Home, Groups, Academics, Projects,
/// Profile. Selected state uses the brand blue through the navigation theme.
class AppShell extends StatelessWidget {
  const AppShell({super.key, required this.child});

  final Widget child;

  static const _destinations = [
    NavigationDestination(
      icon: Icon(Icons.home_outlined),
      selectedIcon: Icon(Icons.home),
      label: 'Home',
    ),
    NavigationDestination(
      icon: Icon(Icons.groups_outlined),
      selectedIcon: Icon(Icons.groups),
      label: 'Groups',
    ),
    NavigationDestination(
      icon: Icon(Icons.school_outlined),
      selectedIcon: Icon(Icons.school),
      label: 'Academics',
    ),
    NavigationDestination(
      icon: Icon(Icons.workspaces_outline),
      selectedIcon: Icon(Icons.workspaces),
      label: 'Projects',
    ),
    NavigationDestination(
      icon: Icon(Icons.person_outline),
      selectedIcon: Icon(Icons.person),
      label: 'Profile',
    ),
  ];

  static const _locations = [
    Routes.home,
    Routes.groups,
    Routes.academics,
    Routes.projects,
    Routes.profile,
  ];

  @override
  Widget build(BuildContext context) {
    final path = GoRouterState.of(context).uri.path;
    final selected = _selectedIndex(path);
    return Scaffold(
      body: child,
      bottomNavigationBar: NavigationBar(
        selectedIndex: selected,
        destinations: _destinations,
        onDestinationSelected: (index) => context.go(_locations[index]),
      ),
    );
  }

  static int _selectedIndex(String path) {
    if (_matches(path, '/app/groups') ||
        _matches(path, '/app/modules/groups')) {
      return 1;
    }
    if (_matches(path, '/app/academics') ||
        _matches(path, '/app/modules/academic')) {
      return 2;
    }
    if (_matches(path, '/app/projects') ||
        _matches(path, '/app/modules/projects') ||
        _matches(path, '/app/showcase') ||
        _matches(path, '/app/portfolio')) {
      return 3;
    }
    if (_matches(path, '/app/profile') ||
        _matches(path, '/app/more') ||
        _matches(path, '/app/modules')) {
      return 4;
    }
    return 0;
  }

  static bool _matches(String path, String base) =>
      path == base || path.startsWith('$base/');
}
