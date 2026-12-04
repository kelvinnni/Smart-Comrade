import 'package:material_ui/material_ui.dart';

enum FeatureReadiness { connected, foundation }

class FeatureDestination {
  const FeatureDestination({
    required this.slug,
    required this.title,
    required this.purpose,
  });

  final String slug;
  final String title;
  final String purpose;
}

class FeatureDefinition {
  const FeatureDefinition({
    required this.slug,
    required this.title,
    required this.icon,
    required this.readiness,
    required this.dataDependency,
    required this.destinations,
  });

  final String slug;
  final String title;
  final IconData icon;
  final FeatureReadiness readiness;
  final String dataDependency;
  final List<FeatureDestination> destinations;

  String get route => '/app/modules/$slug';
  String routeFor(FeatureDestination destination) =>
      '$route/${destination.slug}';
}
