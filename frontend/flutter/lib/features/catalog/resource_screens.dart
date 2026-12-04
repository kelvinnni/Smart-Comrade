import 'package:material_ui/material_ui.dart';

import '../../core/api.dart';
import '../../core/routing/smart_navigator.dart';
import '../../core/routes.dart';
import '../../widgets/ui.dart';
import 'generated_resource_catalog.dart';

/// One canonical screen for every backend collection contract.
///
/// The catalogue generated from the live route table decides which collections
/// exist. This screen loads the real endpoint, and shows loading, empty, error
/// and populated states. Nested collections ask for their path parameters
/// first; there is no invented data and no placeholder action.
class ResourceDirectoryScreen extends StatefulWidget {
  const ResourceDirectoryScreen({super.key, required this.spec});

  final ResourceSpec spec;

  @override
  State<ResourceDirectoryScreen> createState() => _ResourceDirectoryScreenState();
}

class _ResourceDirectoryScreenState extends State<ResourceDirectoryScreen> {
  final Map<String, TextEditingController> _params = {};
  final _search = TextEditingController();
  Future<List<Map<String, dynamic>>>? _future;
  String? _pathError;

  @override
  void initState() {
    super.initState();
    for (final param in widget.spec.params) {
      _params[param] = TextEditingController();
    }
    if (widget.spec.params.isEmpty) {
      _load();
    }
  }

  @override
  void dispose() {
    for (final controller in _params.values) {
      controller.dispose();
    }
    _search.dispose();
    super.dispose();
  }

  String _label(String value) {
    if (value.isEmpty) return '';
    final words = value.replaceAll('_', ' ').replaceAll('-', ' ').trim();
    return words.isEmpty ? words : '${words[0].toUpperCase()}${words.substring(1)}';
  }

  void _load() {
    var path = widget.spec.path;
    for (final entry in _params.entries) {
      final value = entry.value.text.trim();
      if (value.isEmpty) {
        setState(() => _pathError = 'Enter ${_label(entry.key)} to continue.');
        return;
      }
      path = path.replaceAll('{${entry.key}}', Uri.encodeComponent(value));
    }
    setState(() {
      _pathError = null;
      _future = _fetch(path);
    });
  }

  Future<List<Map<String, dynamic>>> _fetch(String path) async {
    try {
      return ApiClient.asList(await ApiClient.instance.get(path));
    } on ApiException {
      rethrow;
    }
  }

  void _showRecord(Map<String, dynamic> row, int index) {
    final fields = row.entries
        .where((entry) => !entry.key.endsWith('_id') && entry.key != 'id')
        .where((entry) => entry.value is String || entry.value is num || entry.value is bool)
        .toList();
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (sheetContext) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.6,
        maxChildSize: 0.92,
        builder: (context, scrollController) => ListView(
          controller: scrollController,
          padding: const EdgeInsets.fromLTRB(18, 0, 18, 28),
          children: [
            Text(widget.spec.title, style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 12),
            if (fields.isEmpty)
              Text('This record has no readable fields yet.',
                  style: Theme.of(context).textTheme.bodyMedium)
            else
              for (final field in fields)
                KeyValueLine(
                  _label(field.key),
                  field.value is bool
                      ? ((field.value as bool) ? 'Yes' : 'No')
                      : '${field.value}',
                ),
            const SizedBox(height: 12),
            Text(
              'Technical identifiers are hidden. Full editing for this record '
              'lives in its dedicated workflow.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }

  String _rowTitle(Map<String, dynamic> row, int index) {
    final title = pick(row, [
      'title', 'name', 'full_name', 'label', 'subject', 'topic',
      'class_title', 'headline', 'code',
    ]);
    return title.isEmpty ? '${widget.spec.title} record ${index + 1}' : title;
  }

  String _rowSubtitle(Map<String, dynamic> row) {
    final subtitle = pick(row, ['description', 'summary', 'content', 'agenda', 'notes']);
    if (subtitle.isEmpty) return '';
    return subtitle.length > 140 ? '${subtitle.substring(0, 140)}…' : subtitle;
  }

  String _rowMeta(Map<String, dynamic> row) {
    final parts = <String>[
      _label(pick(row, ['status', 'state', 'level', 'type'])),
      prettyDate(row['created_at'] ?? row['updated_at'] ?? row['scheduled_at']),
    ];
    return parts.where((part) => part.isNotEmpty).join(' · ');
  }

  @override
  Widget build(BuildContext context) {
    final needsParams = widget.spec.params.isNotEmpty && _future == null;
    return SmartPage(
      title: widget.spec.title,
      subtitle: 'Student records available to your account',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
        children: [
          if (needsParams) ...[
            Text(
              'This collection sits inside another record. Enter the '
              'reference it belongs to.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: 12),
            for (final entry in _params.entries)
              LabelledField(
                label: _label(entry.key),
                child: TextField(
                  controller: entry.value,
                  autocorrect: false,
                  decoration: InputDecoration(hintText: '${_label(entry.key)} reference'),
                ),
              ),
            if (_pathError != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Text(
                  _pathError!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ),
            PrimaryButton(label: 'Load records', onPressed: _load),
          ] else ...[
            TextField(
              controller: _search,
              onChanged: (_) => setState(() {}),
              decoration: const InputDecoration(
                hintText: 'Filter records',
                prefixIcon: Icon(Icons.search),
              ),
            ),
            const SizedBox(height: 8),
            FutureBuilder<List<Map<String, dynamic>>>(
              future: _future,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const Padding(
                    padding: EdgeInsets.symmetric(vertical: 40),
                    child: LoadingView(),
                  );
                }
                if (snapshot.hasError) {
                  final error = snapshot.error;
                  return ErrorView(
                    message: error is ApiException
                        ? error.message
                        : 'These records could not be loaded for your account.',
                    onRetry: _load,
                  );
                }
                var rows = snapshot.data ?? const <Map<String, dynamic>>[];
                final query = _search.text.trim().toLowerCase();
                if (query.isNotEmpty) {
                  rows = rows.where((row) {
                    return _rowTitle(row, 0).toLowerCase().contains(query) ||
                        _rowSubtitle(row).toLowerCase().contains(query) ||
                        _rowMeta(row).toLowerCase().contains(query);
                  }).toList();
                }
                if (rows.isEmpty) {
                  return EmptyState(
                    icon: Icons.folder_open_outlined,
                    title: query.isEmpty ? 'Nothing here yet' : 'No matching records',
                    message: query.isEmpty
                        ? 'This collection exists, but your account has no records in it yet.'
                        : 'Try a different filter.',
                  );
                }
                return Column(
                  children: [
                    for (var index = 0; index < rows.length; index++)
                      ListRow(
                        title: _rowTitle(rows[index], index),
                        subtitle: _rowSubtitle(rows[index]),
                        meta: _rowMeta(rows[index]),
                        icon: Icons.chevron_right,
                        onTap: () => _showRecord(rows[index], index),
                      ),
                  ],
                );
              },
            ),
          ],
        ],
      ),
    );
  }
}

class ResourceNotFoundScreen extends StatelessWidget {
  const ResourceNotFoundScreen({super.key});

  @override
  Widget build(BuildContext context) => const SmartPage(
        title: 'Collection not found',
        child: EmptyState(
          icon: Icons.search_off,
          title: 'Not in the catalogue',
          message: 'This record screen is not part of the current backend catalogue.',
        ),
      );
}

/// Searchable index of every generated record screen. This is how a student
/// reaches collections that do not have a bespoke module screen yet.
class ResourceCatalogScreen extends StatefulWidget {
  const ResourceCatalogScreen({super.key});

  @override
  State<ResourceCatalogScreen> createState() => _ResourceCatalogScreenState();
}

class _ResourceCatalogScreenState extends State<ResourceCatalogScreen> {
  final _search = TextEditingController();

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final query = _search.text.trim().toLowerCase();
    final rows = resourceCatalog.where((spec) {
      if (query.isEmpty) return true;
      return spec.title.toLowerCase().contains(query) ||
          spec.group.toLowerCase().contains(query);
    }).toList();
    return SmartPage(
      title: 'All student records',
      subtitle: '${resourceCatalog.length} collections available to your account',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
        children: [
          TextField(
            controller: _search,
            onChanged: (_) => setState(() {}),
            decoration: const InputDecoration(
              hintText: 'Search collections',
              prefixIcon: Icon(Icons.search),
            ),
          ),
          const SizedBox(height: 8),
          if (rows.isEmpty)
            const EmptyState(
              icon: Icons.search_off,
              title: 'No matching collection',
              message: 'Try the name of the records you are looking for.',
            )
          else
            for (final spec in rows)
              ListRow(
                title: spec.title,
                subtitle: spec.path,
                meta: spec.params.isEmpty
                    ? null
                    : 'Needs ${spec.params.map((value) => value.replaceAll('_', ' ')).join(', ')}',
                icon: Icons.table_rows_outlined,
                onTap: () => SmartNavigator.pushNamed(
                  context,
                  Routes.resource,
                  arguments: {'slug': spec.slug},
                ),
              ),
        ],
      ),
    );
  }
}
