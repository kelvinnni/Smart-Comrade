import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const homeFeature = FeatureDefinition(
  slug: 'home',
  title: 'Home',
  icon: Icons.home_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Connected dashboard resources: /announcements, /events, /opportunities, /notifications.',
  destinations: [
    FeatureDestination(
      slug: 'student-dashboard',
      title: 'Student Dashboard',
      purpose: 'Student-facing student dashboard in the home module.',
    ),
    FeatureDestination(
      slug: 'notifications',
      title: 'Notifications',
      purpose: 'Student-facing notifications in the home module.',
    ),
    FeatureDestination(
      slug: 'notification-details',
      title: 'Notification Details',
      purpose: 'Student-facing notification details in the home module.',
    ),
    FeatureDestination(
      slug: 'global-search',
      title: 'Global Search',
      purpose: 'Student-facing global search in the home module.',
    ),
    FeatureDestination(
      slug: 'quick-access',
      title: 'Quick Access',
      purpose: 'Student-facing quick access in the home module.',
    ),
  ],
);
