import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const groupsFeature = FeatureDefinition(
  slug: 'groups',
  title: 'Groups',
  icon: Icons.groups_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Backend-authorized /groups/* membership, discovery and workspace contracts.',
  destinations: [
    FeatureDestination(
      slug: 'my-groups',
      title: 'My Groups',
      purpose: 'Student-facing my groups in the groups module.',
    ),
    FeatureDestination(
      slug: 'discover-groups',
      title: 'Discover Groups',
      purpose: 'Student-facing discover groups in the groups module.',
    ),
    FeatureDestination(
      slug: 'create-group',
      title: 'Create Group',
      purpose: 'Student-facing create group in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-details',
      title: 'Group Details',
      purpose: 'Student-facing group details in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-workspace',
      title: 'Group Workspace',
      purpose: 'Student-facing group workspace in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-members',
      title: 'Group Members',
      purpose: 'Student-facing group members in the groups module.',
    ),
    FeatureDestination(
      slug: 'join-group',
      title: 'Join Group',
      purpose: 'Student-facing join group in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-requests',
      title: 'Group Requests',
      purpose: 'Student-facing group requests in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-resources',
      title: 'Group Resources',
      purpose: 'Student-facing group resources in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-discussions',
      title: 'Group Discussions',
      purpose: 'Student-facing group discussions in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-activities',
      title: 'Group Activities',
      purpose: 'Student-facing group activities in the groups module.',
    ),
    FeatureDestination(
      slug: 'group-settings',
      title: 'Group Settings',
      purpose: 'Student-facing group settings in the groups module.',
    ),
  ],
);
