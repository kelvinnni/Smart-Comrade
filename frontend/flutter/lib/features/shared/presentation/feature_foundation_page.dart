import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../../shared/domain/feature_definition.dart';

/// Consistent, honest foundation state for screens whose backend contract is
/// not wired yet. Existing data-backed screens continue to own live loading,
/// empty and error behavior in their feature modules.
class FeatureFoundationPage extends StatelessWidget {
  const FeatureFoundationPage({
    super.key,
    required this.feature,
    required this.destination,
  });

  final FeatureDefinition feature;
  final FeatureDestination destination;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: Text(destination.title)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 760),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(22, 16, 22, 40),
              children: [
                Semantics(
                  header: true,
                  child: Row(
                    children: [
                      Icon(feature.icon, size: 24, color: colors.primary),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          feature.title,
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  destination.purpose,
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 24),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              Icons.cloud_off_outlined,
                              color: colors.secondary,
                            ),
                            const SizedBox(width: 9),
                            Text(
                              'Screen foundation',
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        Text(
                          'This screen is ready for its approved backend data. No sample records or account decisions are shown here.',
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                        const SizedBox(height: 12),
                        Text(
                          'Data dependency',
                          style: Theme.of(context).textTheme.labelMedium,
                        ),
                        const SizedBox(height: 4),
                        SelectableText(
                          feature.dataDependency,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        const SizedBox(height: 12),
                        Text(
                          feature.readiness == FeatureReadiness.connected
                              ? 'Live feature screens are available from this module. This destination is an additional screen foundation.'
                              : 'Backend contract pending. This destination is not presented as a live feature.',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                Text(
                  'Related screens',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 8),
                ...feature.destinations
                    .where((item) => item.slug != destination.slug)
                    .map(
                      (item) => Semantics(
                        button: true,
                        label: 'Open ${item.title}',
                        child: ListTile(
                          contentPadding: EdgeInsets.zero,
                          title: Text(item.title),
                          subtitle: Text(
                            item.purpose,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                          trailing: const Icon(Icons.chevron_right),
                          onTap: () => context.push(feature.routeFor(item)),
                        ),
                      ),
                    ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
