import 'package:material_ui/material_ui.dart';

import '../../../feature_catalog.dart';
import '../../../shared/presentation/feature_foundation_page.dart';

class CommunityHomeScreen extends StatelessWidget {
  const CommunityHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final feature = FeatureCatalog.bySlug('community')!;
    final destination = feature.destinations.first;
    return FeatureFoundationPage(feature: feature, destination: destination);
  }
}
