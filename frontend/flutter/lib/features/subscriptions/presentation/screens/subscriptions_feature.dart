import 'package:material_ui/material_ui.dart';

import '../../../shared/domain/feature_definition.dart';

const subscriptionsFeature = FeatureDefinition(
  slug: 'subscriptions',
  title: 'Subscriptions and Payments',
  icon: Icons.account_balance_wallet_outlined,
  readiness: FeatureReadiness.foundation,
  dataDependency: 'Subscription and payment initiation/status contracts; never infer payment success on-device.',
  destinations: [
    FeatureDestination(
      slug: 'subscription-overview',
      title: 'Subscription Overview',
      purpose: 'Student-facing subscription overview in the subscriptions and payments module.',
    ),
    FeatureDestination(
      slug: 'available-plans',
      title: 'Available Plans',
      purpose: 'Student-facing available plans in the subscriptions and payments module.',
    ),
    FeatureDestination(
      slug: 'current-subscription',
      title: 'Current Subscription',
      purpose: 'Student-facing current subscription in the subscriptions and payments module.',
    ),
    FeatureDestination(
      slug: 'payment-initiation',
      title: 'Payment Initiation',
      purpose: 'Student-facing payment initiation in the subscriptions and payments module.',
    ),
    FeatureDestination(
      slug: 'payment-status',
      title: 'Payment Status',
      purpose: 'Student-facing payment status in the subscriptions and payments module.',
    ),
    FeatureDestination(
      slug: 'payment-history',
      title: 'Payment History',
      purpose: 'Student-facing payment history in the subscriptions and payments module.',
    ),
    FeatureDestination(
      slug: 'receipts',
      title: 'Receipts',
      purpose:
          'Student-facing receipts in the subscriptions and payments module.',
    ),
  ],
);
