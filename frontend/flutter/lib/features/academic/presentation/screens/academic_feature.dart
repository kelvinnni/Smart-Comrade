import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const academicFeature = FeatureDefinition(
  slug: 'academic',
  title: 'Academic',
  icon: Icons.school_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Authenticated student profile and institution-owned /academic/* structures.',
  destinations: [
    FeatureDestination(
      slug: 'academic-overview',
      title: 'Academic Overview',
      purpose: 'Student-facing academic overview in the academic module.',
    ),
    FeatureDestination(
      slug: 'my-course',
      title: 'My Course',
      purpose: 'Student-facing my course in the academic module.',
    ),
    FeatureDestination(
      slug: 'academic-years',
      title: 'Academic Years',
      purpose: 'Student-facing academic years in the academic module.',
    ),
    FeatureDestination(
      slug: 'semester-details',
      title: 'Semester Details',
      purpose: 'Student-facing semester details in the academic module.',
    ),
    FeatureDestination(
      slug: 'my-units',
      title: 'My Units',
      purpose: 'Student-facing my units in the academic module.',
    ),
    FeatureDestination(
      slug: 'unit-details',
      title: 'Unit Details',
      purpose: 'Student-facing unit details in the academic module.',
    ),
    FeatureDestination(
      slug: 'academic-records',
      title: 'Academic Records',
      purpose: 'Student-facing academic records in the academic module.',
    ),
    FeatureDestination(
      slug: 'academic-announcements',
      title: 'Academic Announcements',
      purpose: 'Student-facing academic announcements in the academic module.',
    ),
  ],
);
