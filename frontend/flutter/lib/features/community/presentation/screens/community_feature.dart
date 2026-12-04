import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const communityFeature = FeatureDefinition(
  slug: 'community',
  title: 'Community',
  icon: Icons.diversity_3_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Community directory, feed, moderation and post contracts for student scope.',
  destinations: [
    FeatureDestination(
      slug: 'community-home',
      title: 'Community Home',
      purpose: 'Student-facing community home in the community module.',
    ),
    FeatureDestination(
      slug: 'organizations-directory',
      title: 'Organizations Directory',
      purpose:
          'Student-facing organizations directory in the community module.',
    ),
    FeatureDestination(
      slug: 'organization-details',
      title: 'Organization Details',
      purpose: 'Student-facing organization details in the community module.',
    ),
    FeatureDestination(
      slug: 'community-feed',
      title: 'Community Feed',
      purpose: 'Student-facing community feed in the community module.',
    ),
    FeatureDestination(
      slug: 'post-details',
      title: 'Post Details',
      purpose: 'Student-facing post details in the community module.',
    ),
    FeatureDestination(
      slug: 'student-activities',
      title: 'Student Activities',
      purpose: 'Student-facing student activities in the community module.',
    ),
  ],
);
