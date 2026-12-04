import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../widgets/ui.dart';

/// Module 10 — Smart Study.
///
/// One screen that reads the student's study intelligence (insights and the
/// merged week), then opens the two write paths: a study plan and a tracked
/// study session. All AI-derived guidance is labelled as a suggestion.
class SmartStudyScreen extends StatefulWidget {
  const SmartStudyScreen({super.key});

  @override
  State<SmartStudyScreen> createState() => _SmartStudyScreenState();
}

class _SmartStudyScreenState extends State<SmartStudyScreen> {
  late Future<_StudyData> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<_StudyData> _load() async {
    Future<Map<String, dynamic>> safeMap(String path) async {
      try {
        return ApiClient.asMap(await ApiClient.instance.get(path));
      } on ApiException {
        return const {};
      }
    }

    Future<List<Map<String, dynamic>>> safeList(String path) async {
      try {
        return ApiClient.asList(await ApiClient.instance.get(path));
      } on ApiException {
        return const [];
      }
    }

    final results = await Future.wait<dynamic>([
      safeMap('/productivity/insights'),
      safeMap('/productivity/week'),
      safeList('/productivity/sessions'),
    ]);
    return _StudyData(results[0], results[1], results[2]);
  }

  void _reload() => setState(() => _future = _load());

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Smart Study',
      subtitle: 'Study intelligence, plans and focused sessions',
      child: FutureBuilder<_StudyData>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          if (snapshot.hasError) {
            return ErrorView(
              message: snapshot.error is ApiException
                  ? (snapshot.error as ApiException).message
                  : 'Study data could not be loaded.',
              onRetry: _reload,
            );
          }
          final data =
              snapshot.data ?? _StudyData(const {}, const {}, const []);
          final insights = data.insights.entries
              .where((e) => e.value is num || e.value is String)
              .take(8)
              .toList();
          final days = _weekDays(data.week);
          return RefreshIndicator(
            onRefresh: () async => _reload(),
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(18, 10, 18, 32),
              children: [
                const SectionLabel('Study intelligence'),
                if (insights.isEmpty)
                  Text(
                    'Study a little more to unlock personalised insights. '
                    'Your tracked sessions feed this panel.',
                    style: Theme.of(context).textTheme.bodyMedium,
                  )
                else
                  for (final entry in insights)
                    KeyValueLine(_label(entry.key), '${entry.value}'),
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    'Recommendations are suggestions generated from your own activity. '
                    'They do not replace your lecturer, timetable or institution guidance.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
                const SectionLabel('This week'),
                if (days.isEmpty)
                  Text(
                    'No timetable or study blocks recorded for this week.',
                    style: Theme.of(context).textTheme.bodyMedium,
                  )
                else
                  for (final day in days)
                    ListRow(
                      title: day.$1,
                      subtitle: day.$2,
                      icon: Icons.calendar_today_outlined,
                    ),
                const SectionLabel('Study tools'),
                ListRow(
                  title: 'Create a study plan',
                  subtitle: 'Break a unit into dated topics and objectives',
                  icon: Icons.checklist_outlined,
                  onTap: () async {
                    await SmartNavigator.pushNamed(context, Routes.studyPlan);
                    if (mounted) _reload();
                  },
                ),
                ListRow(
                  title: 'Start a study session',
                  subtitle: 'Track focused time and end with a reflection',
                  icon: Icons.timer_outlined,
                  onTap: () async {
                    await SmartNavigator.pushNamed(
                      context,
                      Routes.studySession,
                    );
                    if (mounted) _reload();
                  },
                ),
                ListRow(
                  title: 'Study sessions',
                  subtitle: '${data.sessions.length} recorded session(s)',
                  icon: Icons.history_outlined,
                  onTap: () => _showSessions(data.sessions),
                ),
                ListRow(
                  title: 'Missed classes',
                  subtitle: 'Record a missed class and build a catch-up plan',
                  icon: Icons.event_busy_outlined,
                  onTap: () =>
                      SmartNavigator.pushNamed(context, Routes.missedClasses),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  String _label(String key) {
    final words = key.replaceAll('_', ' ');
    return words.isEmpty
        ? words
        : '${words[0].toUpperCase()}${words.substring(1)}';
  }

  List<(String, String)> _weekDays(Map<String, dynamic> week) {
    final rows = <(String, String)>[];
    for (final entry in week.entries) {
      final value = entry.value;
      if (value is List && value.isNotEmpty) {
        final titles = value
            .whereType<Map>()
            .map(
              (item) => pick(Map<String, dynamic>.from(item), [
                'title',
                'name',
                'topic',
              ]),
            )
            .where((label) => label.isNotEmpty)
            .join(', ');
        if (titles.isNotEmpty) rows.add((entry.key, titles));
      } else if (value is Map && value.isNotEmpty) {
        final titles = value.entries
            .where((item) => item.value is List)
            .map((item) => '${item.key}: ${(item.value as List).length}')
            .join(' · ');
        if (titles.isNotEmpty) rows.add((entry.key, titles));
      }
    }
    return rows;
  }

  void _showSessions(List<Map<String, dynamic>> sessions) {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (sheetContext) => SizedBox(
        height: 380,
        child: sessions.isEmpty
            ? const EmptyState(
                icon: Icons.timer_outlined,
                title: 'No sessions yet',
                message: 'Start a session to build your study history.',
              )
            : ListView.separated(
                padding: const EdgeInsets.all(18),
                itemCount: sessions.length,
                separatorBuilder: (_, _) => const Divider(),
                itemBuilder: (context, index) => ListRow(
                  title: pick(sessions[index], [
                    'topic',
                    'title',
                  ], 'Study session'),
                  subtitle: pick(sessions[index], ['notes']),
                  meta: [
                    pick(sessions[index], ['status']),
                    prettyDate(sessions[index]['started_at']),
                  ].where((e) => e.isNotEmpty).join(' · '),
                  icon: Icons.timer_outlined,
                ),
              ),
      ),
    );
  }
}

class _StudyData {
  const _StudyData(this.insights, this.week, this.sessions);

  final Map<String, dynamic> insights;
  final Map<String, dynamic> week;
  final List<Map<String, dynamic>> sessions;
}

class MissedClassesScreen extends StatefulWidget {
  const MissedClassesScreen({super.key});

  @override
  State<MissedClassesScreen> createState() => _MissedClassesScreenState();
}

class _MissedClassesScreenState extends State<MissedClassesScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<Map<String, dynamic>>> _load() async {
    try {
      return ApiClient.asList(
        await ApiClient.instance.get('/productivity/missed-classes'),
      );
    } on ApiException {
      return const [];
    }
  }

  Future<void> _record() async {
    final title = TextEditingController();
    final overview = TextEditingController();
    final created = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Record a missed class'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: title,
              autofocus: true,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Class title'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: overview,
              minLines: 3,
              maxLines: 5,
              decoration: const InputDecoration(labelText: 'What was covered?'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Save'),
          ),
        ],
      ),
    );
    if (created != true || overview.text.trim().length < 5 || !mounted) return;
    try {
      await ApiClient.instance.post(
        '/productivity/missed-classes',
        body: {
          'topic_overview': overview.text.trim(),
          'class_title': title.text.trim().isEmpty ? null : title.text.trim(),
        },
      );
      if (!mounted) return;
      setState(() => _future = _load());
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _catchUp(Map<String, dynamic> row) async {
    final id = pick(row, ['id']);
    if (id.isEmpty) return;
    try {
      await ApiClient.instance.post(
        '/productivity/missed-classes/$id/task',
        body: const {},
      );
      if (!mounted) return;
      setState(() => _future = _load());
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Catch-up task created.')));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Missed classes',
      subtitle: 'Catch up without losing the thread',
      floatingActionButton: FloatingActionButton(
        tooltip: 'Record a missed class',
        onPressed: _record,
        child: const Icon(Icons.add),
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
              icon: Icons.event_busy_outlined,
              title: 'No missed classes',
              message: 'Record a class you missed to build a catch-up task.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['class_title'], 'Missed class'),
              subtitle: pick(rows[index], ['topic_overview']),
              meta: pick(rows[index], ['status']),
              trailing: rows[index]['caught_up'] == true
                  ? const Icon(Icons.check_circle, size: 20)
                  : TextButton(
                      onPressed: () => _catchUp(rows[index]),
                      child: const Text('Catch up'),
                    ),
            ),
          );
        },
      ),
    );
  }
}

class CreateStudyPlanScreen extends StatefulWidget {
  const CreateStudyPlanScreen({super.key});

  @override
  State<CreateStudyPlanScreen> createState() => _CreateStudyPlanScreenState();
}

class _CreateStudyPlanScreenState extends State<CreateStudyPlanScreen> {
  final _title = TextEditingController();
  final _objectives = TextEditingController();
  final _topics = TextEditingController();
  final _hours = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _title.dispose();
    _objectives.dispose();
    _topics.dispose();
    _hours.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (_title.text.trim().isEmpty) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Give the plan a title.')));
      return;
    }
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/productivity/study-plans',
        body: {
          'title': _title.text.trim(),
          'objectives': _objectives.text.trim().isEmpty
              ? null
              : _objectives.text.trim(),
          'available_study_hours': double.tryParse(_hours.text.trim()),
          'topics': _topics.text
              .split('\n')
              .map((line) => line.trim())
              .where((line) => line.isNotEmpty)
              .map((line) => {'title': line})
              .toList(),
        },
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Study plan created.')));
      Navigator.pop(context);
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Create study plan',
      subtitle: 'Turn a unit or goal into dated work',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          LabelledField(
            label: 'Plan title',
            child: TextField(
              controller: _title,
              textCapitalization: TextCapitalization.sentences,
            ),
          ),
          LabelledField(
            label: 'Objectives',
            helper: 'What should be true when this plan is complete?',
            child: TextField(controller: _objectives, minLines: 3, maxLines: 5),
          ),
          LabelledField(
            label: 'Topics',
            helper: 'One topic per line.',
            child: TextField(controller: _topics, minLines: 4, maxLines: 8),
          ),
          LabelledField(
            label: 'Available study hours',
            child: TextField(
              controller: _hours,
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              decoration: const InputDecoration(hintText: 'e.g. 6'),
            ),
          ),
          const SizedBox(height: 8),
          PrimaryButton(label: 'Create plan', busy: _busy, onPressed: _save),
        ],
      ),
    );
  }
}

class StudySessionScreen extends StatefulWidget {
  const StudySessionScreen({super.key});

  @override
  State<StudySessionScreen> createState() => _StudySessionScreenState();
}

class _StudySessionScreenState extends State<StudySessionScreen> {
  final _topic = TextEditingController();
  final _notes = TextEditingController();
  String? _sessionId;
  DateTime? _startedAt;
  Timer? _ticker;
  int _rating = 4;
  bool _busy = false;

  @override
  void dispose() {
    _ticker?.cancel();
    _topic.dispose();
    _notes.dispose();
    super.dispose();
  }

  Future<void> _start() async {
    setState(() => _busy = true);
    try {
      final data = ApiClient.asMap(
        await ApiClient.instance.post(
          '/productivity/sessions/start',
          body: {
            'topic': _topic.text.trim().isEmpty ? null : _topic.text.trim(),
          },
        ),
      );
      if (!mounted) return;
      setState(() {
        _sessionId = pick(data, ['id', 'session_id']);
        _startedAt = DateTime.now();
      });
      _ticker?.cancel();
      _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
        if (mounted) setState(() {});
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _end() async {
    final id = _sessionId;
    if (id == null || id.isEmpty) return;
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/productivity/sessions/$id/end',
        body: {
          'notes': _notes.text.trim().isEmpty ? null : _notes.text.trim(),
          'effectiveness_rating': _rating,
        },
      );
      _ticker?.cancel();
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Session recorded.')));
      Navigator.pop(context);
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  String get _elapsed {
    final start = _startedAt;
    if (start == null) return '00:00:00';
    final span = DateTime.now().difference(start);
    String two(int value) => value.toString().padLeft(2, '0');
    return '${two(span.inHours)}:${two(span.inMinutes % 60)}:${two(span.inSeconds % 60)}';
  }

  @override
  Widget build(BuildContext context) {
    final running = _sessionId != null && _sessionId!.isNotEmpty;
    return SmartPage(
      title: 'Study session',
      subtitle: running ? 'Session in progress' : 'Start a focused block',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Center(
            child: Text(
              _elapsed,
              style: Theme.of(context).textTheme.displayMedium?.copyWith(
                fontFeatures: const [FontFeature.tabularFigures()],
              ),
            ),
          ),
          const SizedBox(height: 18),
          if (!running) ...[
            LabelledField(
              label: 'Topic',
              helper: 'Optional. What are you working on?',
              child: TextField(
                controller: _topic,
                textCapitalization: TextCapitalization.sentences,
              ),
            ),
            PrimaryButton(
              label: 'Start session',
              busy: _busy,
              onPressed: _start,
            ),
          ] else ...[
            LabelledField(
              label: 'Session notes',
              child: TextField(controller: _notes, minLines: 3, maxLines: 5),
            ),
            LabelledField(
              label: 'Effectiveness',
              child: Row(
                children: [
                  for (var score = 1; score <= 5; score++)
                    IconButton(
                      tooltip: '$score of 5',
                      onPressed: () => setState(() => _rating = score),
                      icon: Icon(
                        score <= _rating ? Icons.star : Icons.star_border,
                        size: 22,
                      ),
                    ),
                ],
              ),
            ),
            PrimaryButton(label: 'End and save', busy: _busy, onPressed: _end),
          ],
        ],
      ),
    );
  }
}
