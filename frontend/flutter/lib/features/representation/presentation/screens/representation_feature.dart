import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const representationFeature = FeatureDefinition(
  slug: 'representation',
  title: 'Representation',
  icon: Icons.campaign_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Institutional representation endpoints and scope-filtered records; confirm mobile response contracts.',
  destinations: [
    FeatureDestination(
      slug: 'unit-representation',
      title: 'Unit Representation',
      purpose:
          'Student-facing unit representation in the representation module.',
    ),
    FeatureDestination(
      slug: 'school-representation',
      title: 'School Representation',
      purpose:
          'Student-facing school representation in the representation module.',
    ),
    FeatureDestination(
      slug: 'institution-representation',
      title: 'Institution Representation',
      purpose: 'Student-facing institution representation in the representation module.',
    ),
    FeatureDestination(
      slug: 'representative-profiles',
      title: 'Representative Profiles',
      purpose: 'Student-facing representative profiles in the representation module.',
    ),
    FeatureDestination(
      slug: 'representation-history',
      title: 'Representation History',
      purpose:
          'Student-facing representation history in the representation module.',
    ),
    FeatureDestination(
      slug: 'relevant-notices',
      title: 'Relevant Notices',
      purpose: 'Student-facing relevant notices in the representation module.',
    ),
  ],
);
