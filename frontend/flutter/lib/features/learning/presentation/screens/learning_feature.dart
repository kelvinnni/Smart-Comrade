import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const learningFeature = FeatureDefinition(
  slug: 'learning',
  title: 'Learning',
  icon: Icons.menu_book_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Academic resource and unit discussion contracts; offline files require signed download URLs.',
  destinations: [
    FeatureDestination(
      slug: 'learning-home',
      title: 'Learning Home',
      purpose: 'Student-facing learning home in the learning module.',
    ),
    FeatureDestination(
      slug: 'resource-library',
      title: 'Resource Library',
      purpose: 'Student-facing resource library in the learning module.',
    ),
    FeatureDestination(
      slug: 'resource-details',
      title: 'Resource Details',
      purpose: 'Student-facing resource details in the learning module.',
    ),
    FeatureDestination(
      slug: 'study-discussions',
      title: 'Study Discussions',
      purpose: 'Student-facing study discussions in the learning module.',
    ),
    FeatureDestination(
      slug: 'discussion-details',
      title: 'Discussion Details',
      purpose: 'Student-facing discussion details in the learning module.',
    ),
    FeatureDestination(
      slug: 'saved-resources',
      title: 'Saved Resources',
      purpose: 'Student-facing saved resources in the learning module.',
    ),
    FeatureDestination(
      slug: 'downloads',
      title: 'Downloads',
      purpose: 'Student-facing downloads in the learning module.',
    ),
  ],
);
