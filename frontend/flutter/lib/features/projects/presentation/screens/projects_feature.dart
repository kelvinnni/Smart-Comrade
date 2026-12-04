import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const projectsFeature = FeatureDefinition(
  slug: 'projects',
  title: 'Projects',
  icon: Icons.workspaces_outline,
  readiness: FeatureReadiness.connected,
  dataDependency:
      'Existing /projects/* team, task, milestone and showcase services.',
  destinations: [
    FeatureDestination(
      slug: 'projects-home',
      title: 'Projects Home',
      purpose: 'Student-facing projects home in the projects module.',
    ),
    FeatureDestination(
      slug: 'project-discovery',
      title: 'Project Discovery',
      purpose: 'Student-facing project discovery in the projects module.',
    ),
    FeatureDestination(
      slug: 'create-project',
      title: 'Create Project',
      purpose: 'Student-facing create project in the projects module.',
    ),
    FeatureDestination(
      slug: 'project-details',
      title: 'Project Details',
      purpose: 'Student-facing project details in the projects module.',
    ),
    FeatureDestination(
      slug: 'project-team',
      title: 'Project Team',
      purpose: 'Student-facing project team in the projects module.',
    ),
    FeatureDestination(
      slug: 'tasks',
      title: 'Tasks',
      purpose: 'Student-facing tasks in the projects module.',
    ),
    FeatureDestination(
      slug: 'task-details',
      title: 'Task Details',
      purpose: 'Student-facing task details in the projects module.',
    ),
    FeatureDestination(
      slug: 'milestones',
      title: 'Milestones',
      purpose: 'Student-facing milestones in the projects module.',
    ),
    FeatureDestination(
      slug: 'project-files',
      title: 'Project Files',
      purpose: 'Student-facing project files in the projects module.',
    ),
    FeatureDestination(
      slug: 'project-discussions',
      title: 'Project Discussions',
      purpose: 'Student-facing project discussions in the projects module.',
    ),
    FeatureDestination(
      slug: 'submission-preparation',
      title: 'Submission Preparation',
      purpose: 'Student-facing submission preparation in the projects module.',
    ),
  ],
);
