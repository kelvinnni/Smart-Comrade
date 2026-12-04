import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const assessmentAwarenessFeature = FeatureDefinition(
  slug: 'assessment_awareness',
  title: 'Assessment Awareness',
  icon: Icons.fact_check_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Assessment schedule and released-result read contracts only. Formal execution and submissions remain in the PWA.',
  destinations: [
    FeatureDestination(
      slug: 'assessment-overview',
      title: 'Assessment Overview',
      purpose: 'Student-facing assessment overview in the assessment awareness module.',
    ),
    FeatureDestination(
      slug: 'upcoming-assessments',
      title: 'Upcoming Assessments',
      purpose: 'Student-facing upcoming assessments in the assessment awareness module.',
    ),
    FeatureDestination(
      slug: 'assessment-details',
      title: 'Assessment Details',
      purpose: 'Student-facing assessment details in the assessment awareness module.',
    ),
    FeatureDestination(
      slug: 'assessment-instructions',
      title: 'Assessment Instructions',
      purpose: 'Student-facing assessment instructions in the assessment awareness module.',
    ),
    FeatureDestination(
      slug: 'assessment-status',
      title: 'Assessment Status',
      purpose: 'Student-facing assessment status in the assessment awareness module.',
    ),
    FeatureDestination(
      slug: 'released-results',
      title: 'Released Results',
      purpose:
          'Student-facing released results in the assessment awareness module.',
    ),
    FeatureDestination(
      slug: 'assessment-history',
      title: 'Assessment History',
      purpose: 'Student-facing assessment history in the assessment awareness module.',
    ),
  ],
);
