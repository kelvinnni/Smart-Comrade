import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_comrade/core/api.dart';
import 'package:smart_comrade/core/theme.dart';
import 'package:smart_comrade/screens/auth.dart';

void main() {
  test('response helpers flatten the backend envelopes', () {
    expect(
      ApiClient.asList({
        'items': [
          {'id': '1'},
        ],
      }).length,
      1,
    );
    expect(
      ApiClient.asList([
        {'id': '2'},
      ]).first['id'],
      '2',
    );
    expect(pick({'title': 'Unit'}, ['name', 'title']), 'Unit');
    expect(asInt('7'), 7);
  });

  testWidgets('welcome screen keeps the academic identity', (tester) async {
    // The editorial welcome page is taller than the default test surface; a
    // tall viewport builds the sign-in affordance instead of skipping it as
    // offstage content.
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      MaterialApp(theme: lightTheme(), home: const WelcomeScreen()),
    );
    expect(find.text('SMART COMRADE'), findsOneWidget);
    // The welcome page offers its own sign-in affordance; the login form
    // itself is a separate screen.
    expect(find.text('Student Login'), findsOneWidget);
  });
}
