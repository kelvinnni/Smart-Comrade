import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:provider/provider.dart' as legacy;

import 'core/theme.dart';
import 'state/auth.dart';
import 'state/providers.dart';

class SmartComradeApp extends StatelessWidget {
  const SmartComradeApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Compatibility bridge for existing screens. Riverpod owns this same auth
    // instance and provides the router and new feature state.
    final auth = legacy.Provider.of<AuthProvider>(context);
    final container = ProviderScope.containerOf(context, listen: false);
    final router = container.read(appRouterProvider);
    return MaterialApp.router(
      title: 'Smart Comrade',
      debugShowCheckedModeBanner: false,
      theme: lightTheme(),
      darkTheme: darkTheme(),
      themeMode: auth.themeMode,
      routerConfig: router,
    );
  }
}

Widget buildStudentApplication(AuthProvider auth) => ProviderScope(
  overrides: [studentAuthProvider.overrideWithValue(auth)],
  child: legacy.ChangeNotifierProvider<AuthProvider>.value(
    value: auth,
    child: const SmartComradeApp(),
  ),
);
