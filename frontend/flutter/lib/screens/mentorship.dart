import 'package:material_ui/material_ui.dart';

import '../core/api.dart';
import '../widgets/ui.dart';

/// Module 15 — student mentorship participation.
///
/// Students can see their access status, relationships, goals and sessions, and
/// request a mentor. Administration of mentorships belongs to the PWA; this
/// screen only uses the student-facing contracts.
class MentorshipScreen extends StatefulWidget {
  const MentorshipScreen({super.key});

  @override
  State<MentorshipScreen> createState() => _MentorshipScreenState();
}

class _MentorshipScreenState extends State<MentorshipScreen> {
  late Future<_MentorshipData> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<Map<String, dynamic>>> _safeList(String path) async {
    try {
      return ApiClient.asList(await ApiClient.instance.get(path));
    } on ApiException {
      return const [];
    }
  }

  Future<_MentorshipData> _load() async {
    final results = await Future.wait([
      _safeList('/mentorships'),
      _safeList('/mentorship-goals'),
      _safeList('/mentorship-sessions'),
      _safeList('/mentors'),
    ]);
    Map<String, dynamic> access = const {};
    try {
      access = ApiClient.asMap(await ApiClient.instance.get('/mentorship/access'));
    } on ApiException {
      access = const {};
    }
    return _MentorshipData(results[0], results[1], results[2], results[3], access);
  }

  void _reload() => setState(() => _future = _load());

  Future<void> _requestMentor(List<Map<String, dynamic>> mentors) async {
    if (mentors.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No mentor profiles are available to request yet.')),
      );
      return;
    }
    String mentorId = pick(mentors.first, ['id']);
    final scope = TextEditingController();
    final message = TextEditingController();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('Request a mentor'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: mentorId,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Mentor'),
                  items: [
                    for (final mentor in mentors.take(50))
                      DropdownMenuItem(
                        value: pick(mentor, ['id']),
                        child: Text(pick(mentor, ['headline', 'expertise', 'department'], 'Mentor profile')),
                      ),
                  ],
                  onChanged: (value) => setDialogState(() => mentorId = value ?? mentorId),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: scope,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(
                    labelText: 'What do you want mentorship on?',
                    helperText: 'At least a few words.',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: message,
                  minLines: 2,
                  maxLines: 4,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(labelText: 'Message (optional)'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Send request')),
          ],
        ),
      ),
    );
    if (confirmed != true || !mounted) return;
    if (scope.text.trim().length < 5) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Describe the mentorship you are looking for.')),
      );
      return;
    }
    try {
      await ApiClient.instance.post('/mentorships', body: {
        'mentor_profile_id': mentorId,
        'scope': scope.text.trim(),
        'message': message.text.trim().isEmpty ? null : message.text.trim(),
      });
      if (!mounted) return;
      _reload();
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Mentorship request sent.')));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _addGoal(String? relationshipId) async {
    final title = TextEditingController();
    final description = TextEditingController();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Add a mentorship goal'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: title,
              autofocus: true,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Goal'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: description,
              minLines: 2,
              maxLines: 4,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'How will you know it is done?'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Add goal')),
        ],
      ),
    );
    if (confirmed != true || !mounted || title.text.trim().isEmpty) return;
    try {
      await ApiClient.instance.post('/mentorship-goals', body: {
        'title': title.text.trim(),
        'description': description.text.trim().isEmpty ? null : description.text.trim(),
        'relationship_id': relationshipId,
      });
      if (!mounted) return;
      _reload();
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Goal added.')));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _proposeSession(Map<String, dynamic> relationship) async {
    final relationshipId = pick(relationship, ['id']);
    final title = TextEditingController();
    DateTime? when;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('Propose a session'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: title,
                textCapitalization: TextCapitalization.sentences,
                decoration: const InputDecoration(labelText: 'Session title'),
              ),
              const SizedBox(height: 12),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: () async {
                    final now = DateTime.now();
                    final picked = await showDatePicker(
                      context: dialogContext,
                      initialDate: now.add(const Duration(days: 1)),
                      firstDate: now,
                      lastDate: now.add(const Duration(days: 180)),
                    );
                    if (picked == null || !dialogContext.mounted) return;
                    final time = await showTimePicker(
                      context: dialogContext,
                      initialTime: const TimeOfDay(hour: 16, minute: 0),
                    );
                    if (time == null) return;
                    setDialogState(() {
                      when = DateTime(picked.year, picked.month, picked.day, time.hour, time.minute);
                    });
                  },
                  icon: const Icon(Icons.schedule_outlined),
                  label: Text(when == null ? 'Choose date and time' : when.toString().substring(0, 16)),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Propose')),
          ],
        ),
      ),
    );
    if (confirmed != true || when == null || !mounted) return;
    try {
      await ApiClient.instance.post('/mentorship-sessions', body: {
        'relationship_id': relationshipId,
        'scheduled_at': when!.toUtc().toIso8601String(),
        'title': title.text.trim().isEmpty ? null : title.text.trim(),
      });
      if (!mounted) return;
      _reload();
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Session proposed.')));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Mentorship',
      subtitle: 'Guidance, goals and sessions with a mentor',
      child: FutureBuilder<_MentorshipData>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) return const LoadingView();
          final data = snapshot.data ?? const _MentorshipData([], [], [], [], {});
          final accessNotes = data.access.entries
              .where((entry) => entry.value is bool || entry.value is num || entry.value is String)
              .take(6)
              .toList();
          return RefreshIndicator(
            onRefresh: () async => _reload(),
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
              children: [
                const SectionLabel('Your access'),
                if (accessNotes.isEmpty)
                  Text(
                    'Ask your institution about mentorship eligibility. '
                    'Availability depends on your programme and the mentors approved for it.',
                    style: Theme.of(context).textTheme.bodyMedium,
                  )
                else
                  for (final entry in accessNotes)
                    KeyValueLine(
                      _label(entry.key),
                      entry.value is bool
                          ? ((entry.value as bool) ? 'Yes' : 'No')
                          : '${entry.value}',
                    ),
                const SectionLabel('Your mentorships'),
                if (data.relationships.isEmpty)
                  const EmptyState(
                    icon: Icons.handshake_outlined,
                    title: 'No mentorship yet',
                    message: 'Request a mentor to start a relationship.',
                  )
                else
                  for (final relationship in data.relationships)
                    ListRow(
                      title: _label(pick(relationship, ['type'], 'Mentorship')),
                      subtitle: pick(relationship, ['scope']),
                      meta: _label(pick(relationship, ['status'])),
                      icon: Icons.handshake_outlined,
                      trailing: PopupMenuButton<String>(
                        tooltip: 'Mentorship actions',
                        onSelected: (value) {
                          if (value == 'goal') {
                            _addGoal(pick(relationship, ['id']));
                          } else if (value == 'session') {
                            _proposeSession(relationship);
                          }
                        },
                        itemBuilder: (menuContext) => const [
                          PopupMenuItem(value: 'goal', child: Text('Add a goal')),
                          PopupMenuItem(value: 'session', child: Text('Propose a session')),
                        ],
                      ),
                    ),
                ListRow(
                  title: 'Request a mentor',
                  subtitle: 'Browse approved mentor profiles',
                  icon: Icons.person_add_alt_outlined,
                  onTap: () => _requestMentor(data.mentors),
                ),
                const SectionLabel('Goals'),
                if (data.goals.isEmpty)
                  Text('No goals yet.', style: Theme.of(context).textTheme.bodyMedium)
                else
                  for (final goal in data.goals)
                    ListRow(
                      title: pick(goal, ['title'], 'Goal'),
                      subtitle: pick(goal, ['description']),
                      meta: _label(pick(goal, ['status'])),
                      icon: Icons.flag_outlined,
                    ),
                const SectionLabel('Sessions'),
                if (data.sessions.isEmpty)
                  Text('No sessions proposed yet.', style: Theme.of(context).textTheme.bodyMedium)
                else
                  for (final session in data.sessions)
                    ListRow(
                      title: pick(session, ['title'], 'Mentorship session'),
                      subtitle: _label(pick(session, ['mode'])),
                      meta: '${prettyDate(session['scheduled_at'])} · ${_label(pick(session, ['status']))}',
                      icon: Icons.video_call_outlined,
                    ),
              ],
            ),
          );
        },
      ),
    );
  }

  String _label(String value) {
    if (value.isEmpty) return '';
    final words = value.replaceAll('_', ' ').trim();
    return words.isEmpty ? words : '${words[0].toUpperCase()}${words.substring(1)}';
  }
}

class _MentorshipData {
  const _MentorshipData(this.relationships, this.goals, this.sessions, this.mentors, this.access);

  final List<Map<String, dynamic>> relationships;
  final List<Map<String, dynamic>> goals;
  final List<Map<String, dynamic>> sessions;
  final List<Map<String, dynamic>> mentors;
  final Map<String, dynamic> access;
}
