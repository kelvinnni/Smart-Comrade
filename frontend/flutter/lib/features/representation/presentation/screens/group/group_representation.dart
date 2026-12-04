import 'package:material_ui/material_ui.dart';

import '../../../../../core/api.dart';
import '../../../../../core/routing/smart_navigator.dart';
import '../../../../../core/routes.dart';
import '../../../../../widgets/ui.dart';
import '../shared/representation_shared.dart';

/// Group-level student representation.
///
/// The backend exposes group meetings, announcements, members and reports under
/// the group id. This workspace lists the student's groups and opens the
/// authorized administrative actions for the selected group.
class GroupRepresentationScreen extends StatefulWidget {
  const GroupRepresentationScreen({super.key});

  @override
  State<GroupRepresentationScreen> createState() => _GroupRepresentationScreenState();
}

class _GroupRepresentationScreenState extends State<GroupRepresentationScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = representationList('/groups', query: {'limit': 50});
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Group representation',
      subtitle: 'Coordinate your group’s meetings, notices and reports',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.groups_2_outlined,
              title: 'No groups yet',
              message: 'Join or create a group before using group representation tools.',
            );
          }
          return ListView(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
            children: [
              const SectionLabel('Your groups'),
              for (final group in rows)
                ListRow(
                  title: representationValue(group, ['name'], 'Group'),
                  subtitle: representationValue(group, ['description']),
                  meta: representationLabel(representationValue(group, ['group_type'])),
                  icon: Icons.groups_2_outlined,
                  onTap: () => SmartNavigator.pushNamed(
                    context,
                    Routes.representationGroupWorkspace,
                    arguments: {
                      'id': representationValue(group, ['id']),
                      'name': representationValue(group, ['name'], 'Group'),
                    },
                  ),
                ),
              const SizedBox(height: 8),
              ListRow(
                title: 'Group elections',
                subtitle: 'View elections across your groups',
                icon: Icons.how_to_vote_outlined,
                onTap: () => SmartNavigator.pushNamed(context, Routes.elections),
              ),
              ListRow(
                title: 'My representation reports',
                subtitle: 'Escalate a group matter for review',
                icon: Icons.description_outlined,
                onTap: () => SmartNavigator.pushNamed(context, Routes.representationReports),
              ),
            ],
          );
        },
      ),
    );
  }
}

class GroupRepresentationWorkspace extends StatefulWidget {
  const GroupRepresentationWorkspace({
    super.key,
    required this.groupId,
    required this.groupName,
  });

  final String groupId;
  final String groupName;

  @override
  State<GroupRepresentationWorkspace> createState() =>
      _GroupRepresentationWorkspaceState();
}

class _GroupRepresentationWorkspaceState extends State<GroupRepresentationWorkspace> {
  late Future<_GroupData> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<_GroupData> _load() async {
    final results = await Future.wait([
      representationList('/groups/${widget.groupId}/meetings'),
      representationList('/groups/${widget.groupId}/announcements'),
      representationList('/groups/${widget.groupId}/members'),
    ]);
    return _GroupData(results[0], results[1], results[2]);
  }

  void _reload() => setState(() => _future = _load());

  Future<void> _scheduleMeeting() async {
    final title = TextEditingController();
    final agenda = TextEditingController();
    final location = TextEditingController();
    DateTime? when;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('Schedule a meeting'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: title,
                  autofocus: true,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(labelText: 'Title'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: agenda,
                  minLines: 2,
                  maxLines: 4,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(labelText: 'Agenda'),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: location,
                  decoration: const InputDecoration(labelText: 'Location or link'),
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
                        lastDate: now.add(const Duration(days: 365)),
                      );
                      if (picked == null || !dialogContext.mounted) return;
                      final time = await showTimePicker(
                        context: dialogContext,
                        initialTime: const TimeOfDay(hour: 17, minute: 0),
                      );
                      if (time == null) return;
                      setDialogState(() {
                        when = DateTime(picked.year, picked.month, picked.day, time.hour, time.minute);
                      });
                    },
                    icon: const Icon(Icons.event_outlined),
                    label: Text(when == null ? 'Choose date and time' : when.toString().substring(0, 16)),
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
            FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Schedule')),
          ],
        ),
      ),
    );
    if (confirmed != true || when == null || !mounted) return;
    if (title.text.trim().length < 2) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Give the meeting a title.')));
      return;
    }
    try {
      await ApiClient.instance.post('/groups/${widget.groupId}/meetings', body: {
        'title': title.text.trim(),
        'agenda': agenda.text.trim().isEmpty ? null : agenda.text.trim(),
        'scheduled_at': when!.toUtc().toIso8601String(),
        'location': location.text.trim().isEmpty ? null : location.text.trim(),
      });
      if (!mounted) return;
      _reload();
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Meeting scheduled.')));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _publishAnnouncement() async {
    final title = TextEditingController();
    final body = TextEditingController();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Group announcement'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: title,
              autofocus: true,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Title'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: body,
              minLines: 3,
              maxLines: 6,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Message'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Publish')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    if (title.text.trim().length < 2 || body.text.trim().length < 5) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Add a title and a message.')),
      );
      return;
    }
    try {
      await ApiClient.instance.post('/groups/${widget.groupId}/announcements', body: {
        'title': title.text.trim(),
        'content': body.text.trim(),
      });
      if (!mounted) return;
      _reload();
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Announcement published.')));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: widget.groupName,
      subtitle: 'Group representation workspace',
      child: FutureBuilder<_GroupData>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final data = snapshot.data ?? const _GroupData([], [], []);
          return ListView(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
            children: [
              const SectionLabel('Meetings'),
              for (final meeting in data.meetings)
                ListRow(
                  title: representationValue(meeting, ['title'], 'Meeting'),
                  subtitle: representationValue(meeting, ['agenda']),
                  meta: '${prettyDate(meeting['scheduled_at'])} · '
                      '${representationLabel(representationValue(meeting, ['status']))}',
                  icon: Icons.event_outlined,
                ),
              if (data.meetings.isEmpty)
                Text('No meetings scheduled.', style: Theme.of(context).textTheme.bodyMedium),
              ListRow(
                title: 'Schedule a meeting',
                subtitle: 'The meeting is recorded against this group',
                icon: Icons.add_circle_outline,
                onTap: _scheduleMeeting,
              ),
              const SectionLabel('Announcements'),
              for (final notice in data.announcements.take(10))
                ListRow(
                  title: representationValue(notice, ['title'], 'Announcement'),
                  subtitle: representationValue(notice, ['content']),
                  meta: prettyDate(notice['created_at']),
                  icon: Icons.campaign_outlined,
                ),
              if (data.announcements.isEmpty)
                Text('No group announcements yet.', style: Theme.of(context).textTheme.bodyMedium),
              ListRow(
                title: 'Publish an announcement',
                subtitle: 'Visible to group members',
                icon: Icons.add_circle_outline,
                onTap: _publishAnnouncement,
              ),
              const SectionLabel('Members'),
              for (final member in data.members.take(30))
                ListRow(
                  title: 'Group member',
                  subtitle: 'Joined ${prettyDate(member['joined_at'])}',
                  meta: representationLabel(representationValue(member, ['status'])),
                  icon: Icons.person_outline,
                ),
              const SectionLabel('Escalation'),
              ListRow(
                title: 'Submit a group report',
                subtitle: 'Raise a matter with the school or institution',
                icon: Icons.description_outlined,
                onTap: () => SmartNavigator.pushNamed(context, Routes.representationReports),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _GroupData {
  const _GroupData(this.meetings, this.announcements, this.members);

  final List<Map<String, dynamic>> meetings;
  final List<Map<String, dynamic>> announcements;
  final List<Map<String, dynamic>> members;
}
