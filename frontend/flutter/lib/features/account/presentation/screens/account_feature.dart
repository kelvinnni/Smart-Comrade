import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const accountFeature = FeatureDefinition(
  slug: 'account',
  title: 'Account',
  icon: Icons.manage_accounts_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency:
      'Existing /auth/me, role, security, preference and session endpoints.',
  destinations: [
    FeatureDestination(
      slug: 'student-profile',
      title: 'Student Profile',
      purpose: 'Student-facing student profile in the account module.',
    ),
    FeatureDestination(
      slug: 'personal-information',
      title: 'Personal Information',
      purpose: 'Student-facing personal information in the account module.',
    ),
    FeatureDestination(
      slug: 'academic-profile',
      title: 'Academic Profile',
      purpose: 'Student-facing academic profile in the account module.',
    ),
    FeatureDestination(
      slug: 'edit-profile',
      title: 'Edit Profile',
      purpose: 'Student-facing edit profile in the account module.',
    ),
    FeatureDestination(
      slug: 'privacy-settings',
      title: 'Privacy Settings',
      purpose: 'Student-facing privacy settings in the account module.',
    ),
    FeatureDestination(
      slug: 'security-settings',
      title: 'Security Settings',
      purpose: 'Student-facing security settings in the account module.',
    ),
    FeatureDestination(
      slug: 'app-preferences',
      title: 'App Preferences',
      purpose: 'Student-facing app preferences in the account module.',
    ),
    FeatureDestination(
      slug: 'active-sessions',
      title: 'Active Sessions',
      purpose: 'Student-facing active sessions in the account module.',
    ),
    FeatureDestination(
      slug: 'logout',
      title: 'Logout',
      purpose: 'Student-facing logout in the account module.',
    ),
  ],
);
