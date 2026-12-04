import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const eventsFeature = FeatureDefinition(
  slug: 'events',
  title: 'Events',
  icon: Icons.event_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency:
      'Existing /events/* directory, registration and reminder services.',
  destinations: [
    FeatureDestination(
      slug: 'events-directory',
      title: 'Events Directory',
      purpose: 'Student-facing events directory in the events module.',
    ),
    FeatureDestination(
      slug: 'event-details',
      title: 'Event Details',
      purpose: 'Student-facing event details in the events module.',
    ),
    FeatureDestination(
      slug: 'event-registration',
      title: 'Event Registration',
      purpose: 'Student-facing event registration in the events module.',
    ),
    FeatureDestination(
      slug: 'my-events',
      title: 'My Events',
      purpose: 'Student-facing my events in the events module.',
    ),
    FeatureDestination(
      slug: 'event-reminders',
      title: 'Event Reminders',
      purpose: 'Student-facing event reminders in the events module.',
    ),
  ],
);
