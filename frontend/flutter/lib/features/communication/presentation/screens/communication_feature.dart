import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const communicationFeature = FeatureDefinition(
  slug: 'communication',
  title: 'Communication',
  icon: Icons.chat_bubble_outline,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Existing /messages/* and conversation request endpoints.',
  destinations: [
    FeatureDestination(
      slug: 'messages',
      title: 'Messages',
      purpose: 'Student-facing messages in the communication module.',
    ),
    FeatureDestination(
      slug: 'conversation',
      title: 'Conversation',
      purpose: 'Student-facing conversation in the communication module.',
    ),
    FeatureDestination(
      slug: 'contacts-and-people',
      title: 'Contacts and People',
      purpose:
          'Student-facing contacts and people in the communication module.',
    ),
    FeatureDestination(
      slug: 'communication-details',
      title: 'Communication Details',
      purpose:
          'Student-facing communication details in the communication module.',
    ),
  ],
);
