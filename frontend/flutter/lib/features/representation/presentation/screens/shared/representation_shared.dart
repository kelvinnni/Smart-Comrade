import 'package:material_ui/material_ui.dart';

import '../../../../../core/api.dart';
import '../../../../../core/routing/smart_navigator.dart';
import '../../../../../core/routes.dart';
import '../../../../../widgets/ui.dart';

/// Shared building blocks for the student-representation workspaces.
///
/// Every operation here uses the real backend contract. The backend decides
/// whether the signed-in student may see or change anything; these screens only
/// hide actions that would fail for the current jurisdiction.

Future<List<Map<String, dynamic>>> representationList(
  String path, {
  Map<String, dynamic>? query,
}) async {
  try {
    return ApiClient.asList(await ApiClient.instance.get(path, query: query));
  } on ApiException {
    return const [];
  }
}

Future<Map<String, dynamic>> representationMap(String path) async {
  try {
    return ApiClient.asMap(await ApiClient.instance.get(path));
  } on ApiException {
    return const {};
  }
}

String representationValue(Map<String, dynamic> row, List<String> keys, [String fallback = '']) =>
    pick(row, keys, fallback);

/// Human-readable label for a backend state or level value.
String representationLabel(String value) {
  if (value.isEmpty) return '';
  final words = value.replaceAll('_', ' ').trim();
  return words.isEmpty ? words : '${words[0].toUpperCase()}${words.substring(1)}';
}

String jurisdictionTitle(String level) => switch (level) {
      'group' => 'Group representation',
      'school' => 'School representation',
      'institution' => 'Institution representation',
      'county' => 'County representation',
      _ => 'Representation',
    };

class RepresentationHubScreen extends StatefulWidget {
  const RepresentationHubScreen({super.key});

  @override
  State<RepresentationHubScreen> createState() => _RepresentationHubScreenState();
}

class _RepresentationHubScreenState extends State<RepresentationHubScreen> {
  late Future<_HubData> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<_HubData> _load() async {
    final results = await Future.wait([
      representationList('/elections', query: {'limit': 100}),
      representationList('/impeachments'),
      representationList('/groups', query: {'limit': 50}),
      representationList('/unit-representatives'),
    ]);
    return _HubData(results[0], results[1], results[2], results[3]);
  }

  void _reload() => setState(() => _future = _load());

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Representation',
      subtitle: 'Your authorized student-governance workspaces',
      child: FutureBuilder<_HubData>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final data = snapshot.data ?? const _HubData([], [], [], []);
          int electionCount(String level) =>
              data.elections.where((e) => representationValue(e, ['level']) == level).length;
          int caseCount(String level) =>
              data.cases.where((c) => representationValue(c, ['target_level']) == level).length;

          return RefreshIndicator(
            onRefresh: () async => _reload(),
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
              children: [
                Text(
                  'Only the scopes your account is authorized for will accept changes. '
                  'Where a screen shows records you cannot act on, the backend still '
                  'decides what is permitted.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SectionLabel('Workspaces'),
                ListRow(
                  title: 'Group representation',
                  subtitle: 'Meetings, announcements, members and reports',
                  meta: '${data.groups.length} group(s) · ${electionCount('group')} election(s)',
                  icon: Icons.groups_2_outlined,
                  onTap: () => SmartNavigator.pushNamed(context, Routes.representationGroup),
                ),
                ListRow(
                  title: 'School representation',
                  subtitle: 'School elections, groups and escalated matters',
                  meta: '${electionCount('school')} election(s) · ${caseCount('school')} case(s)',
                  icon: Icons.school_outlined,
                  onTap: () => SmartNavigator.pushNamed(context, Routes.representationSchool),
                ),
                ListRow(
                  title: 'Institution representation',
                  subtitle: 'Institution elections and impeachment dialogue',
                  meta: '${electionCount('institution')} election(s) · ${caseCount('institution')} case(s)',
                  icon: Icons.account_balance_outlined,
                  onTap: () => SmartNavigator.pushNamed(context, Routes.representationInstitution),
                ),
                ListRow(
                  title: 'County representation',
                  subtitle: 'County elections, impeachment voting and records',
                  meta: '${electionCount('county')} election(s) · ${caseCount('county')} case(s)',
                  icon: Icons.map_outlined,
                  onTap: () => SmartNavigator.pushNamed(context, Routes.representationCounty),
                ),
                const SectionLabel('Shared'),
                ListRow(
                  title: 'My representation reports',
                  subtitle: 'Submit and track reports for any scope you hold',
                  icon: Icons.description_outlined,
                  onTap: () => SmartNavigator.pushNamed(context, Routes.representationReports),
                ),
                if (data.appointments.isNotEmpty)
                  ListRow(
                    title: 'My representative appointments',
                    subtitle: data.appointments
                        .map((row) => representationLabel(representationValue(row, ['status'])))
                        .where((value) => value.isNotEmpty)
                        .join(' · '),
                    meta: '${data.appointments.length} appointment(s)',
                    icon: Icons.badge_outlined,
                  ),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _HubData {
  const _HubData(this.elections, this.cases, this.groups, this.appointments);

  final List<Map<String, dynamic>> elections;
  final List<Map<String, dynamic>> cases;
  final List<Map<String, dynamic>> groups;
  final List<Map<String, dynamic>> appointments;
}

/// Elections filtered to one jurisdiction, using the level query the backend
/// already supports.
class RepresentationElectionsSection extends StatefulWidget {
  const RepresentationElectionsSection({
    super.key,
    required this.level,
    this.title = 'Elections',
  });

  final String level;
  final String title;

  @override
  State<RepresentationElectionsSection> createState() =>
      _RepresentationElectionsSectionState();
}

class _RepresentationElectionsSectionState extends State<RepresentationElectionsSection> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = representationList('/elections', query: {'level': widget.level});
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<List<Map<String, dynamic>>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 18),
            child: LoadingView(),
          );
        }
        final rows = snapshot.data ?? const [];
        if (rows.isEmpty) {
          return Text(
            'No ${widget.level}-level elections have been recorded.',
            style: Theme.of(context).textTheme.bodyMedium,
          );
        }
        return Column(
          children: [
            for (final row in rows.take(12))
              ListRow(
                title: representationValue(row, ['title'], 'Election'),
                subtitle:
                    '${representationLabel(representationValue(row, ['state']))} · '
                    '${representationValue(row, ['election_day'])}',
                meta:
                    '${representationValue(row, ['votes_cast'], '0')} of '
                    '${representationValue(row, ['electorate_size'], '0')} votes cast',
                icon: Icons.how_to_vote_outlined,
                onTap: () => SmartNavigator.pushNamed(
                  context,
                  Routes.elections,
                ),
              ),
          ],
        );
      },
    );
  }
}

/// Impeachment records for one jurisdiction. County workspaces additionally
/// allow an eligible voter to record a verdict vote.
class RepresentationCasesSection extends StatefulWidget {
  const RepresentationCasesSection({
    super.key,
    required this.level,
    this.allowVoting = false,
  });

  final String level;
  final bool allowVoting;

  @override
  State<RepresentationCasesSection> createState() => _RepresentationCasesSectionState();
}

class _RepresentationCasesSectionState extends State<RepresentationCasesSection> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = representationList('/impeachments');
  }

  Future<void> _vote(Map<String, dynamic> row, String vote) async {
    final id = representationValue(row, ['id']);
    if (id.isEmpty) return;
    try {
      await ApiClient.instance.post('/impeachments/$id/verdict/vote', body: {'vote': vote});
      if (!mounted) return;
      setState(() => _future = representationList('/impeachments'));
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Vote recorded: ${vote == 'remove' ? 'remove from office' : 'keep in office'}.')),
      );
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<List<Map<String, dynamic>>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 18),
            child: LoadingView(),
          );
        }
        final rows = (snapshot.data ?? const [])
            .where((row) => representationValue(row, ['target_level']) == widget.level)
            .toList();
        if (rows.isEmpty) {
          return Text(
            'No ${widget.level}-level impeachment records are visible to you.',
            style: Theme.of(context).textTheme.bodyMedium,
          );
        }
        return Column(
          children: [
            for (final row in rows)
              ListRow(
                title: 'Case against ${representationValue(row, ['target_role_code'], 'a representative')}',
                subtitle: '${representationLabel(representationValue(row, ['status']))} · '
                    '${representationValue(row, ['target_level'])}',
                meta: 'Filed ${prettyDate(row['filed_at'])}',
                icon: Icons.gavel_outlined,
                trailing: widget.allowVoting
                    ? PopupMenuButton<String>(
                        tooltip: 'Record a verdict vote',
                        onSelected: (value) => _vote(row, value),
                        itemBuilder: (menuContext) => const [
                          PopupMenuItem(value: 'remove', child: Text('Vote to remove')),
                          PopupMenuItem(value: 'keep', child: Text('Vote to keep')),
                        ],
                      )
                    : null,
              ),
          ],
        );
      },
    );
  }
}

/// Reports are the shared escalation path for every jurisdiction.
class RepresentationReportsScreen extends StatefulWidget {
  const RepresentationReportsScreen({super.key});

  @override
  State<RepresentationReportsScreen> createState() => _RepresentationReportsScreenState();
}

class _RepresentationReportsScreenState extends State<RepresentationReportsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = representationList('/reports/mine');
  }

  Future<void> _submit() async {
    final title = TextEditingController();
    final details = TextEditingController();
    var scope = 'group';
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('Submit representation report'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: scope,
                  decoration: const InputDecoration(labelText: 'Jurisdiction'),
                  items: const [
                    DropdownMenuItem(value: 'group', child: Text('Group')),
                    DropdownMenuItem(value: 'school', child: Text('School')),
                    DropdownMenuItem(value: 'institution', child: Text('Institution')),
                    DropdownMenuItem(value: 'county', child: Text('County')),
                  ],
                  onChanged: (value) => setDialogState(() => scope = value ?? scope),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: title,
                  autofocus: true,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(labelText: 'Subject'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: details,
                  minLines: 3,
                  maxLines: 6,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(labelText: 'What should be reviewed?'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Submit')),
          ],
        ),
      ),
    );
    if (confirmed != true || !mounted) return;
    if (title.text.trim().length < 3 || details.text.trim().length < 10) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Add a subject and enough detail for review.')),
      );
      return;
    }
    try {
      await ApiClient.instance.post('/reports', body: {
        'content_type': 'representation_report',
        'content_id': scope,
        'reason': 'other',
        'details': '${title.text.trim()}: ${details.text.trim()}',
      });
      if (!mounted) return;
      setState(() => _future = representationList('/reports/mine'));
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Report submitted for review.')),
      );
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Representation reports',
      subtitle: 'Reports you have submitted',
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _submit,
        icon: const Icon(Icons.add),
        label: const Text('New report'),
      ),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.description_outlined,
              title: 'No reports yet',
              message: 'Reports you submit for a jurisdiction appear here with their review status.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 90),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: representationLabel(representationValue(rows[index], ['reason'], 'Report')),
              subtitle: representationValue(rows[index], ['details']),
              meta: '${representationLabel(representationValue(rows[index], ['status']))} · '
                  '${prettyDate(rows[index]['created_at'])}',
              icon: Icons.description_outlined,
            ),
          );
        },
      ),
    );
  }
}
