import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const opportunitiesFeature = FeatureDefinition(
  slug: 'opportunities',
  title: 'Opportunities',
  icon: Icons.work_outline,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Existing opportunity feed; saved state, eligibility and application status contracts need confirmation.',
  destinations: [
    FeatureDestination(
      slug: 'opportunities-directory',
      title: 'Opportunities Directory',
      purpose:
          'Student-facing opportunities directory in the opportunities module.',
    ),
    FeatureDestination(
      slug: 'opportunity-details',
      title: 'Opportunity Details',
      purpose:
          'Student-facing opportunity details in the opportunities module.',
    ),
    FeatureDestination(
      slug: 'eligibility-information',
      title: 'Eligibility Information',
      purpose:
          'Student-facing eligibility information in the opportunities module.',
    ),
    FeatureDestination(
      slug: 'saved-opportunities',
      title: 'Saved Opportunities',
      purpose:
          'Student-facing saved opportunities in the opportunities module.',
    ),
    FeatureDestination(
      slug: 'application-status',
      title: 'Application Status',
      purpose: 'Student-facing application status in the opportunities module.',
    ),
  ],
);
