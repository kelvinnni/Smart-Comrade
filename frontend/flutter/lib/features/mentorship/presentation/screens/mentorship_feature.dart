import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const mentorshipFeature = FeatureDefinition(
  slug: 'mentorship',
  title: 'Mentorship',
  icon: Icons.person_search_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Mentor directory, request and session endpoints; verify student mobile scope.',
  destinations: [
    FeatureDestination(
      slug: 'mentorship-home',
      title: 'Mentorship Home',
      purpose: 'Student-facing mentorship home in the mentorship module.',
    ),
    FeatureDestination(
      slug: 'mentor-directory',
      title: 'Mentor Directory',
      purpose: 'Student-facing mentor directory in the mentorship module.',
    ),
    FeatureDestination(
      slug: 'mentor-profile',
      title: 'Mentor Profile',
      purpose: 'Student-facing mentor profile in the mentorship module.',
    ),
    FeatureDestination(
      slug: 'mentorship-requests',
      title: 'Mentorship Requests',
      purpose: 'Student-facing mentorship requests in the mentorship module.',
    ),
    FeatureDestination(
      slug: 'mentorship-session',
      title: 'Mentorship Session',
      purpose: 'Student-facing mentorship session in the mentorship module.',
    ),
  ],
);
