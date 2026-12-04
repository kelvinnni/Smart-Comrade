import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'shared/domain/feature_definition.dart';
import 'home/presentation/screens/home_feature.dart';
import 'academic/presentation/screens/academic_feature.dart';
import 'groups/presentation/screens/groups_feature.dart';
import 'governance/presentation/screens/governance_feature.dart';
import 'representation/presentation/screens/representation_feature.dart';
import 'learning/presentation/screens/learning_feature.dart';
import 'timetable/presentation/screens/timetable_feature.dart';
import 'communication/presentation/screens/communication_feature.dart';
import 'community/presentation/screens/community_feature.dart';
import 'support/presentation/screens/support_feature.dart';
import 'projects/presentation/screens/projects_feature.dart';
import 'innovation/presentation/screens/innovation_feature.dart';
import 'portfolio/presentation/screens/portfolio_feature.dart';
import 'mentorship/presentation/screens/mentorship_feature.dart';
import 'opportunities/presentation/screens/opportunities_feature.dart';
import 'assessment_awareness/presentation/screens/assessment_awareness_feature.dart';
import 'events/presentation/screens/events_feature.dart';
import 'subscriptions/presentation/screens/subscriptions_feature.dart';
import 'account/presentation/screens/account_feature.dart';

class FeatureCatalog {
  const FeatureCatalog._();

  static const all = <FeatureDefinition>[
    homeFeature,
    academicFeature,
    groupsFeature,
    governanceFeature,
    representationFeature,
    learningFeature,
    timetableFeature,
    communicationFeature,
    communityFeature,
    supportFeature,
    projectsFeature,
    innovationFeature,
    portfolioFeature,
    mentorshipFeature,
    opportunitiesFeature,
    assessmentAwarenessFeature,
    eventsFeature,
    subscriptionsFeature,
    accountFeature,
  ];

  static FeatureDefinition? bySlug(String slug) {
    for (final feature in all) {
      if (feature.slug == slug) return feature;
    }
    return null;
  }
}

final featureCatalogProvider = Provider<List<FeatureDefinition>>(
  (ref) => FeatureCatalog.all,
);
