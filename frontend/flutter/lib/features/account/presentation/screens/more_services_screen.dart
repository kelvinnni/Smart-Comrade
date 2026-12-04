import 'package:go_router/go_router.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../feature_catalog.dart';
import '../../../../core/routes.dart';

class MoreServicesScreen extends ConsumerWidget {
  const MoreServicesScreen({super.key});

  static const _primary = {'home', 'academic', 'groups', 'community'};

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final modules = ref
        .watch(featureCatalogProvider)
        .where((feature) => !_primary.contains(feature.slug))
        .toList();
    return Scaffold(
      appBar: AppBar(title: const Text('More services')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 32),
        children: [
          Text(
            'Student services',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 6),
          Text(
            'Open a service to see its screens and current backend readiness.',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: 12),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.table_rows_outlined),
            title: const Text('All student records'),
            subtitle: const Text('Every collection your account can read'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => context.push(Routes.records),
          ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.campaign_outlined),
            title: const Text('Representation'),
            subtitle: const Text('Group, school, institution and county workspaces'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => context.push(Routes.representation),
          ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.handshake_outlined),
            title: const Text('Mentorship'),
            subtitle: const Text('Mentors, goals and sessions'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => context.push(Routes.mentorship),
          ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.timer_outlined),
            title: const Text('Smart Study'),
            subtitle: const Text('Study intelligence, plans and focused sessions'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => context.push(Routes.study),
          ),
          const Divider(height: 28),
          ...modules.map(
            (feature) => Semantics(
              button: true,
              label: 'Open ${feature.title}',
              child: ListTile(
                contentPadding: EdgeInsets.zero,
                leading: Icon(feature.icon),
                title: Text(feature.title),
                subtitle: Text(
                  feature.destinations.length == 1
                      ? '1 screen'
                      : '${feature.destinations.length} screens',
                ),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => context.go(feature.route),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
