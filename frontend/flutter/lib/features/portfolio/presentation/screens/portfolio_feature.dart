import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const portfolioFeature = FeatureDefinition(
  slug: 'portfolio',
  title: 'Portfolio',
  icon: Icons.badge_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Existing student portfolio/showcase data; confirm skill, certificate and evidence contracts.',
  destinations: [
    FeatureDestination(
      slug: 'my-portfolio',
      title: 'My Portfolio',
      purpose: 'Student-facing my portfolio in the portfolio module.',
    ),
    FeatureDestination(
      slug: 'skills',
      title: 'Skills',
      purpose: 'Student-facing skills in the portfolio module.',
    ),
    FeatureDestination(
      slug: 'contributions',
      title: 'Contributions',
      purpose: 'Student-facing contributions in the portfolio module.',
    ),
    FeatureDestination(
      slug: 'certificates',
      title: 'Certificates',
      purpose: 'Student-facing certificates in the portfolio module.',
    ),
    FeatureDestination(
      slug: 'portfolio-evidence',
      title: 'Portfolio Evidence',
      purpose: 'Student-facing portfolio evidence in the portfolio module.',
    ),
  ],
);
