import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:smart_comrade/features/shared/domain/feature_definition.dart';
import 'package:smart_comrade/features/shared/presentation/feature_foundation_page.dart';

void main() {
  testWidgets('foundation screen names its purpose and missing contract', (
    tester,
  ) async {
    const feature = FeatureDefinition(
      slug: 'community',
      title: 'Community',
      icon: Icons.diversity_3_outlined,
      readiness: FeatureReadiness.foundation,
      dataDependency: 'Community feed and moderation endpoints.',
      destinations: [
        FeatureDestination(
          slug: 'feed',
          title: 'Community Feed',
          purpose: 'Read community updates and student activities.',
        ),
      ],
    );

    await tester.pumpWidget(
      MaterialApp(
        home: FeatureFoundationPage(
          feature: feature,
          destination: feature.destinations.first,
        ),
      ),
    );

    expect(find.text('Community Feed'), findsOneWidget);
    expect(find.textContaining('Backend contract pending'), findsOneWidget);
    expect(
      find.text('Community feed and moderation endpoints.'),
      findsOneWidget,
    );
  });
}
