import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../widgets/ui.dart';

Future<List<Map<String, dynamic>>> _list(
  String path, [
  Map<String, dynamic>? query,
]) async {
  try {
    return ApiClient.asList(await ApiClient.instance.get(path, query: query));
  } on ApiException {
    return const [];
  }
}

class EventsScreen extends StatefulWidget {
  const EventsScreen({super.key});

  @override
  State<EventsScreen> createState() => _EventsScreenState();
}

class _EventsScreenState extends State<EventsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/events');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Events',
      subtitle: 'Academic and community activities',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.event_outlined,
              title: 'No upcoming events',
              message: 'Institution, county and group events will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title', 'name'], 'Event'),
              subtitle: pick(rows[index], ['description', 'summary']),
              meta: [
                prettyDate(
                  rows[index]['start_at'] ?? rows[index]['starts_at'],
                  withTime: true,
                ),
                pick(rows[index], ['venue', 'location']),
              ].where((e) => e.isNotEmpty).join(' · '),
              icon: Icons.event_outlined,
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.event,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class ElectionsScreen extends StatefulWidget {
  const ElectionsScreen({super.key});

  @override
  State<ElectionsScreen> createState() => _ElectionsScreenState();
}

class _ElectionsScreenState extends State<ElectionsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/elections');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Elections and governance',
      subtitle: 'Student leadership and participation',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.how_to_vote_outlined,
              title: 'No elections are open',
              message: 'Group, school, institution and county elections will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], [
                'title',
                'name',
                'position',
              ], 'Election'),
              subtitle: pick(rows[index], ['description', 'level']),
              meta: [
                pick(rows[index], ['status', 'phase']),
                prettyDate(rows[index]['closes_at']),
              ].where((e) => e.isNotEmpty).join(' · '),
              icon: Icons.how_to_vote_outlined,
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.voting,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class CandidateDetailScreen extends StatelessWidget {
  const CandidateDetailScreen({super.key, required this.candidate});

  final Map<String, dynamic> candidate;

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Candidate',
      subtitle: pick(candidate, ['position', 'role']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Text(
            '${pick(candidate, ['first_name'])} ${pick(candidate, ['last_name'])}'
                .trim(),
            style: Theme.of(context).textTheme.displaySmall,
          ),
          const SizedBox(height: 8),
          Text(
            pick(candidate, [
              'manifesto',
              'description',
            ], 'No manifesto supplied.'),
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const Divider(height: 28),
          KeyValueLine('Position', pick(candidate, ['position', 'role'])),
          KeyValueLine('Status', pick(candidate, ['status'])),
          KeyValueLine('Institution', pick(candidate, ['institution_name'])),
        ],
      ),
    );
  }
}

class VotingScreen extends StatefulWidget {
  const VotingScreen({super.key, required this.election});

  final Map<String, dynamic> election;

  @override
  State<VotingScreen> createState() => _VotingScreenState();
}

class _VotingScreenState extends State<VotingScreen> {
  late Future<List<Map<String, dynamic>>> _candidates;
  String? _selected;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _candidates = _list(
      '/elections/${pick(widget.election, ['id'])}/candidates',
    );
  }

  Future<void> _vote() async {
    if (_selected == null) return;
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/elections/${pick(widget.election, ['id'])}/vote',
        body: {'candidate_id': _selected},
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Your vote has been recorded.')),
      );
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
      title: pick(widget.election, ['title', 'name', 'position'], 'Election'),
      subtitle: pick(widget.election, ['status', 'phase']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _candidates,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              title: 'No approved candidates',
              message: 'Candidates will appear once approved.',
            );
          }
          return ListView(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            children: [
              for (final candidate in rows)
                RadioListTile<String>(
                  contentPadding: EdgeInsets.zero,
                  value: pick(candidate, ['id']),
                  groupValue: _selected,
                  onChanged: (value) => setState(() => _selected = value),
                  title: Text(
                    '${pick(candidate, ['first_name'])} ${pick(candidate, ['last_name'])}'
                        .trim(),
                  ),
                  subtitle: Text(
                    pick(candidate, ['manifesto', 'position'], 'Candidate'),
                  ),
                ),
              const Divider(height: 30),
              PrimaryButton(
                label: 'Cast vote',
                busy: _busy,
                onPressed: _selected == null ? null : _vote,
              ),
              const SizedBox(height: 10),
              Text(
                'Voting is secret. Election records are audited, and administrative corrections must follow an established procedure.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          );
        },
      ),
    );
  }
}

class LeadershipDashboardScreen extends StatelessWidget {
  const LeadershipDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Leadership',
      subtitle: 'Tools available to your assigned position',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
        children: [
          const SectionLabel('Group leadership'),
          ListRow(
            title: 'Manage members',
            subtitle: 'Approve, remove and assign positions',
            icon: Icons.people_outline,
            onTap: () => SmartNavigator.pushNamed(context, Routes.groups),
          ),
          ListRow(
            title: 'Membership requests',
            subtitle: 'Review pending join requests',
            icon: Icons.person_add_alt,
            onTap: () =>
                SmartNavigator.pushNamed(context, Routes.membershipRequests),
          ),
          ListRow(
            title: 'Group announcements',
            subtitle: 'Publish official updates',
            icon: Icons.campaign_outlined,
            onTap: () =>
                SmartNavigator.pushNamed(context, Routes.manageAnnouncements),
          ),
          const SectionLabel('Coordination'),
          ListRow(
            title: 'Unit administration',
            subtitle: 'Unit representatives and coordination',
            icon: Icons.record_voice_over_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.unitAdmin),
          ),
          ListRow(
            title: 'Events',
            subtitle: 'Academic and community activities',
            icon: Icons.event_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.events),
          ),
          ListRow(
            title: 'Elections',
            subtitle: 'Leadership and governance processes',
            icon: Icons.how_to_vote_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.elections),
          ),
        ],
      ),
    );
  }
}

class MembershipRequestsScreen extends StatefulWidget {
  const MembershipRequestsScreen({super.key, this.group = const {}});

  final Map<String, dynamic> group;

  @override
  State<MembershipRequestsScreen> createState() =>
      _MembershipRequestsScreenState();
}

class _MembershipRequestsScreenState extends State<MembershipRequestsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    final groupId = pick(widget.group, ['id']);
    _future = groupId.isEmpty
        ? _list('/groups')
        : _list('/groups/$groupId/join-requests');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Membership requests',
      subtitle: 'Pending group join requests',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.person_add_alt,
              title: 'No pending requests',
              message: 'New membership requests will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title:
                  '${pick(rows[index], ['first_name'])} ${pick(rows[index], ['last_name'])}'
                      .trim()
                      .isEmpty
                  ? pick(rows[index], ['user_name', 'name'], 'Student')
                  : '${pick(rows[index], ['first_name'])} ${pick(rows[index], ['last_name'])}'
                        .trim(),
              subtitle: pick(rows[index], [
                'message',
                'reason',
              ], 'Requested to join'),
              meta: pick(rows[index], ['status']),
              icon: Icons.person_outline,
            ),
          );
        },
      ),
    );
  }
}

class ManageAnnouncementsScreen extends StatefulWidget {
  const ManageAnnouncementsScreen({super.key});

  @override
  State<ManageAnnouncementsScreen> createState() =>
      _ManageAnnouncementsScreenState();
}

class _ManageAnnouncementsScreenState extends State<ManageAnnouncementsScreen> {
  final _title = TextEditingController();
  final _body = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _title.dispose();
    _body.dispose();
    super.dispose();
  }

  Future<void> _publish() async {
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/announcements',
        body: {
          'title': _title.text.trim(),
          'body': _body.text.trim(),
          'scope': 'group',
        },
      );
      if (!mounted) return;
      _title.clear();
      _body.clear();
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Announcement submitted.')));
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
      title: 'Group announcements',
      subtitle: 'Publish an official update',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          LabelledField(
            label: 'Title',
            child: TextField(controller: _title),
          ),
          LabelledField(
            label: 'Message',
            child: TextField(controller: _body, minLines: 6, maxLines: 12),
          ),
          PrimaryButton(
            label: 'Publish announcement',
            busy: _busy,
            onPressed: _publish,
          ),
          const SizedBox(height: 12),
          Text(
            'Announcement authority follows your position and audience boundaries. '
            'A group official cannot publish to an institution audience.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class UnitAdminScreen extends StatefulWidget {
  const UnitAdminScreen({super.key});

  @override
  State<UnitAdminScreen> createState() => _UnitAdminScreenState();
}

class _UnitAdminScreenState extends State<UnitAdminScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/unit-representatives');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Unit coordination',
      subtitle: 'Representatives and unit support',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.record_voice_over_outlined,
              title: 'No unit representatives recorded',
              message: 'Unit coordination information will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title:
                  '${pick(rows[index], ['first_name'])} ${pick(rows[index], ['last_name'])}'
                      .trim()
                      .isEmpty
                  ? pick(rows[index], ['user_name', 'name'], 'Representative')
                  : '${pick(rows[index], ['first_name'])} ${pick(rows[index], ['last_name'])}'
                        .trim(),
              subtitle: pick(rows[index], ['unit_name', 'unit_code', 'role']),
              meta: pick(rows[index], ['status', 'term']),
              icon: Icons.record_voice_over_outlined,
            ),
          );
        },
      ),
    );
  }
}
