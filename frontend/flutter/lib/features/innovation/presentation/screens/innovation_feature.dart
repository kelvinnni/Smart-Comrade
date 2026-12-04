import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const innovationFeature = FeatureDefinition(
  slug: 'innovation',
  title: 'Innovation',
  icon: Icons.lightbulb_outline,
  readiness: FeatureReadiness.foundation,
  dataDependency:
      'Innovation challenge, solution workspace and contribution contracts.',
  destinations: [
    FeatureDestination(
      slug: 'innovation-home',
      title: 'Innovation Home',
      purpose: 'Student-facing innovation home in the innovation module.',
    ),
    FeatureDestination(
      slug: 'innovation-challenges',
      title: 'Innovation Challenges',
      purpose: 'Student-facing innovation challenges in the innovation module.',
    ),
    FeatureDestination(
      slug: 'challenge-details',
      title: 'Challenge Details',
      purpose: 'Student-facing challenge details in the innovation module.',
    ),
    FeatureDestination(
      slug: 'solution-workspace',
      title: 'Solution Workspace',
      purpose: 'Student-facing solution workspace in the innovation module.',
    ),
    FeatureDestination(
      slug: 'innovation-contributions',
      title: 'Innovation Contributions',
      purpose:
          'Student-facing innovation contributions in the innovation module.',
    ),
  ],
);
