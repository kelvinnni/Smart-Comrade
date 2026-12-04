import 'package:flutter_test/flutter_test.dart';
import 'package:smart_comrade/core/branding/branding_decision.dart';

void main() {
  group('login branding selection', () {
    test('unregistered account uses N.O.U. identity', () {
      final decision = BrandingDecision.resolve(
        enteredEmail: 'new@student.test',
        savedProfile: null,
      );

      expect(decision.usesInstitution, isFalse);
      expect(decision.name, BrandingDecision.fallbackName);
      expect(decision.logoUrl, isNull);
    });

    test('registered matching account uses backend institution logo', () {
      final decision = BrandingDecision.resolve(
        enteredEmail: 'student@uni.test',
        savedProfile: _profile(),
      );

      expect(decision.usesInstitution, isTrue);
      expect(decision.name, 'University Example');
      expect(decision.logoUrl, 'https://assets.example/logo.png');
    });

    test('missing institution logo uses N.O.U. fallback', () {
      final decision = BrandingDecision.resolve(
        enteredEmail: 'student@uni.test',
        savedProfile: _profile()..['logo_url'] = null,
      );

      expect(decision.usesInstitution, isFalse);
      expect(decision.name, BrandingDecision.fallbackName);
    });

    test('pending institutional verification keeps institution branding', () {
      final decision = BrandingDecision.resolve(
        enteredEmail: 'student@uni.test',
        savedProfile: _profile()..['registration_number_verified'] = false,
      );

      expect(decision.usesInstitution, isTrue);
      expect(decision.verificationPending, isTrue);
    });

    test(
      'updated backend association replaces the old institution identity',
      () {
        final refreshed = _profile()
          ..['email'] = 'student@new-uni.test'
          ..['name'] = 'New University'
          ..['logo_url'] = 'https://assets.example/new-logo.png';

        final oldAccount = BrandingDecision.resolve(
          enteredEmail: 'student@uni.test',
          savedProfile: refreshed,
        );
        final refreshedAccount = BrandingDecision.resolve(
          enteredEmail: 'student@new-uni.test',
          savedProfile: refreshed,
        );

        expect(oldAccount.usesInstitution, isFalse);
        expect(refreshedAccount.name, 'New University');
        expect(refreshedAccount.logoUrl, 'https://assets.example/new-logo.png');
      },
    );
  });
}

Map<String, dynamic> _profile() => {
  'email': 'student@uni.test',
  'name': 'University Example',
  'logo_url': 'https://assets.example/logo.png',
  'registration_number_verified': true,
};
