import 'package:flutter_test/flutter_test.dart';
import 'package:smart_comrade/features/feature_catalog.dart';

void main() {
  test('catalog registers the requested student modules', () {
    expect(FeatureCatalog.all, hasLength(19));
    expect(
      FeatureCatalog.all.map((feature) => feature.slug),
      containsAll(const [
        'home',
        'academic',
        'groups',
        'governance',
        'representation',
        'learning',
        'timetable',
        'communication',
        'community',
        'support',
        'projects',
        'innovation',
        'portfolio',
        'mentorship',
        'opportunities',
        'assessment_awareness',
        'events',
        'subscriptions',
        'account',
      ]),
    );
  });

  test(
    'assessment awareness exposes status screens without exam execution',
    () {
      final feature = FeatureCatalog.bySlug('assessment_awareness')!;
      final titles = feature.destinations
          .map((screen) => screen.title)
          .toList();

      expect(titles, contains('Released Results'));
      expect(titles, contains('Assessment History'));
      expect(titles, isNot(contains('Examination Workspace')));
      expect(titles, isNot(contains('Formal Submission')));
    },
  );
}
