import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const governanceFeature = FeatureDefinition(
  slug: 'governance',
  title: 'Governance',
  icon: Icons.how_to_vote_outlined,
  readiness: FeatureReadiness.connected,
  dataDependency: 'Backend election and leadership endpoints; eligibility, voting and outcomes remain server-authoritative.',
  destinations: [
    FeatureDestination(
      slug: 'governance-home',
      title: 'Governance Home',
      purpose: 'Student-facing governance home in the governance module.',
    ),
    FeatureDestination(
      slug: 'group-leadership',
      title: 'Group Leadership',
      purpose: 'Student-facing group leadership in the governance module.',
    ),
    FeatureDestination(
      slug: 'elections',
      title: 'Elections',
      purpose: 'Student-facing elections in the governance module.',
    ),
    FeatureDestination(
      slug: 'election-details',
      title: 'Election Details',
      purpose: 'Student-facing election details in the governance module.',
    ),
    FeatureDestination(
      slug: 'candidate-profiles',
      title: 'Candidate Profiles',
      purpose: 'Student-facing candidate profiles in the governance module.',
    ),
    FeatureDestination(
      slug: 'voting-screen',
      title: 'Voting Screen',
      purpose: 'Student-facing voting screen in the governance module.',
    ),
    FeatureDestination(
      slug: 'election-results',
      title: 'Election Results',
      purpose: 'Student-facing election results in the governance module.',
    ),
    FeatureDestination(
      slug: 'governance-history',
      title: 'Governance History',
      purpose: 'Student-facing governance history in the governance module.',
    ),
    FeatureDestination(
      slug: 'impeachment-and-resignation',
      title: 'Impeachment and Resignation',
      purpose: 'Student-facing impeachment and resignation in the governance module.',
    ),
    FeatureDestination(
      slug: 'representation-directory',
      title: 'Representation Directory',
      purpose:
          'Student-facing representation directory in the governance module.',
    ),
  ],
);
