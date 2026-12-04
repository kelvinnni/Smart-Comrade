import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const supportFeature = FeatureDefinition(
  slug: 'support',
  title: 'Student Support',
  icon: Icons.support_agent_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Student support request and help-centre contracts; separate from the Comrade Support product.',
  destinations: [
    FeatureDestination(
      slug: 'support-home',
      title: 'Support Home',
      purpose: 'Student-facing support home in the student support module.',
    ),
    FeatureDestination(
      slug: 'support-requests',
      title: 'Support Requests',
      purpose: 'Student-facing support requests in the student support module.',
    ),
    FeatureDestination(
      slug: 'new-support-request',
      title: 'New Support Request',
      purpose:
          'Student-facing new support request in the student support module.',
    ),
    FeatureDestination(
      slug: 'request-details',
      title: 'Request Details',
      purpose: 'Student-facing request details in the student support module.',
    ),
    FeatureDestination(
      slug: 'help-centre',
      title: 'Help Centre',
      purpose: 'Student-facing help centre in the student support module.',
    ),
  ],
);
