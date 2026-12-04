import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const timetableFeature = FeatureDefinition(
  slug: 'timetable',
  title: 'Timetable',
  icon: Icons.calendar_month_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Academic timetable and calendar contracts; no institutional schedule records are fabricated.',
  destinations: [
    FeatureDestination(
      slug: 'timetable',
      title: 'Timetable',
      purpose: 'Student-facing timetable in the timetable module.',
    ),
    FeatureDestination(
      slug: 'class-details',
      title: 'Class Details',
      purpose: 'Student-facing class details in the timetable module.',
    ),
    FeatureDestination(
      slug: 'academic-calendar',
      title: 'Academic Calendar',
      purpose: 'Student-facing academic calendar in the timetable module.',
    ),
    FeatureDestination(
      slug: 'personal-schedule',
      title: 'Personal Schedule',
      purpose: 'Student-facing personal schedule in the timetable module.',
    ),
    FeatureDestination(
      slug: 'schedule-details',
      title: 'Schedule Details',
      purpose: 'Student-facing schedule details in the timetable module.',
    ),
  ],
);
