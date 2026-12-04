import 'package:flutter_test/flutter_test.dart';
import 'package:smart_comrade/features/representation/presentation/screens/shared/representation_shared.dart';

void main() {
  group('representation presentation', () {
    test('turns backend level and state values into readable text', () {
      expect(representationLabel('institution'), 'Institution');
      expect(representationLabel('verdict_open'), 'Verdict open');
      expect(representationLabel(''), '');
    });

    test('names each jurisdiction workspace', () {
      expect(jurisdictionTitle('group'), 'Group representation');
      expect(jurisdictionTitle('school'), 'School representation');
      expect(jurisdictionTitle('institution'), 'Institution representation');
      expect(jurisdictionTitle('county'), 'County representation');
      expect(jurisdictionTitle('unknown'), 'Representation');
    });

    test('never exposes a raw identifier as a fallback title', () {
      final label = representationValue(
        {'id': '9f1c-internal', 'target_level': 'county'},
        ['title', 'name'],
        'Case',
      );
      expect(label, 'Case');
    });
  });
}
