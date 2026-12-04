import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../widgets/ui.dart';

Future<List<Map<String, dynamic>>> _fetchList(
  String path, [
  Map<String, dynamic>? query,
]) async {
  try {
    return ApiClient.asList(await ApiClient.instance.get(path, query: query));
  } on ApiException {
    return const [];
  }
}

class GroupsScreen extends StatefulWidget {
  const GroupsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  State<GroupsScreen> createState() => _GroupsScreenState();
}

class _GroupsScreenState extends State<GroupsScreen> {
  String _tab = 'My Groups';
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _fetchList('/groups');
  }

  void _reload() => setState(() => _future = _fetchList('/groups'));

  Widget _body(List<Map<String, dynamic>> groups) {
    final visible = _tab == 'My Groups'
        ? groups.where((g) => g['is_member'] != false).toList()
        : groups;
    if (visible.isEmpty) {
      return EmptyState(
        icon: Icons.groups_outlined,
        title: _tab == 'My Groups'
            ? 'You have not joined a group yet'
            : 'No groups found',
        message: _tab == 'My Groups'
            ? 'Discover groups in your course and request to join.'
            : 'Groups approved for your institution will appear here.',
      );
    }
    return ListView(
      padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
      children: [
        for (var i = 0; i < visible.length; i++) ...[
          ListRow(
            title: pick(visible[i], ['name', 'title'], 'Student group'),
            subtitle: pick(visible[i], ['description', 'summary']),
            meta: [
              pick(visible[i], ['group_type', 'type']),
              '${asInt(visible[i]['member_count'] ?? visible[i]['members_count'])} members',
            ].where((e) => e.isNotEmpty).join(' · '),
            icon: Icons.groups_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupDetail,
              arguments: visible[i],
            ),
          ),
          if (i != visible.length - 1) const Divider(),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final content = Column(
      children: [
        FilterRow(
          values: const ['My Groups', 'Discover Groups'],
          selected: _tab,
          onSelected: (value) => setState(() => _tab = value),
        ),
        Expanded(
          child: FutureBuilder<List<Map<String, dynamic>>>(
            future: _future,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const LoadingView();
              }
              if (snapshot.hasError) {
                return ErrorView(
                  message: snapshot.error is ApiException
                      ? (snapshot.error as ApiException).message
                      : 'Groups could not be loaded.',
                  onRetry: _reload,
                );
              }
              return RefreshIndicator(
                onRefresh: () async => _reload(),
                child: _body(snapshot.data ?? const []),
              );
            },
          ),
        ),
      ],
    );
    if (widget.embedded) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Groups'),
          actions: globalActions(context),
        ),
        body: SafeArea(top: false, child: content),
      );
    }
    return SmartPage(
      title: 'Groups',
      subtitle: 'Your collaboration centre',
      actions: globalActions(context),
      child: content,
    );
  }
}

class GroupDetailScreen extends StatefulWidget {
  const GroupDetailScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupDetailScreen> createState() => _GroupDetailScreenState();
}

class _GroupDetailScreenState extends State<GroupDetailScreen> {
  late Map<String, dynamic> _group = widget.group;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final id = pick(_group, ['id']);
    if (id.isEmpty) return;
    try {
      final data = ApiClient.asMap(await ApiClient.instance.get('/groups/$id'));
      if (mounted && data.isNotEmpty) {
        setState(() => _group = {..._group, ...data});
      }
    } on ApiException {
      // Keep the listing copy offline.
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return SmartPage(
      title: pick(_group, ['name', 'title'], 'Group'),
      subtitle: pick(_group, ['group_type', 'type', 'institution_name']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Text(
            pick(_group, [
              'description',
              'summary',
            ], 'No description supplied.'),
            style: theme.textTheme.bodyLarge,
          ),
          const SizedBox(height: 14),
          KeyValueLine('Course', pick(_group, ['course_name', 'course'])),
          KeyValueLine(
            'Members',
            '${asInt(_group['member_count'] ?? _group['members_count'])}',
          ),
          KeyValueLine('Status', pick(_group, ['status'])),
          const SectionLabel('Group workspace'),
          ListRow(
            title: 'Members',
            subtitle: 'Roles and assigned positions',
            icon: Icons.people_outline,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupMembers,
              arguments: _group,
            ),
          ),
          ListRow(
            title: 'Discussions',
            subtitle: 'Conversations within this group',
            icon: Icons.forum_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupDiscussions,
              arguments: _group,
            ),
          ),
          ListRow(
            title: 'Resources',
            subtitle: 'Shared documents and learning materials',
            icon: Icons.folder_open_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupResources,
              arguments: _group,
            ),
          ),
          ListRow(
            title: 'Activities',
            subtitle: 'Meetings, tasks and group events',
            icon: Icons.event_note_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupActivities,
              arguments: _group,
            ),
          ),
          ListRow(
            title: 'Announcements',
            subtitle: 'Official updates from group leadership',
            icon: Icons.campaign_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupAnnouncements,
              arguments: _group,
            ),
          ),
          const SectionLabel('Leadership'),
          ListRow(
            title: 'Group management',
            subtitle: 'Membership, invitations and group settings',
            icon: Icons.admin_panel_settings_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupManagement,
              arguments: _group,
            ),
          ),
          ListRow(
            title: 'Create a post',
            subtitle: 'Share an update with the group',
            icon: Icons.edit_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.createPost,
              arguments: _group,
            ),
          ),
        ],
      ),
    );
  }
}

class GroupMembersScreen extends StatefulWidget {
  const GroupMembersScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupMembersScreen> createState() => _GroupMembersScreenState();
}

class _GroupMembersScreenState extends State<GroupMembersScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _fetchList('/groups/${pick(widget.group, ['id'])}/members');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Members',
      subtitle: pick(widget.group, ['name']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              title: 'No members to display',
              message: 'Membership records may be private.',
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
                'role',
                'position',
                'group_role',
              ], 'Member'),
              meta: pick(rows[index], ['status', 'membership_status']),
              icon: Icons.person_outline,
            ),
          );
        },
      ),
    );
  }
}

class GroupDiscussionsScreen extends StatefulWidget {
  const GroupDiscussionsScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupDiscussionsScreen> createState() => _GroupDiscussionsScreenState();
}

class _GroupDiscussionsScreenState extends State<GroupDiscussionsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _fetchList('/communities', {
      'group_id': pick(widget.group, ['id']),
    });
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Discussions',
      subtitle: pick(widget.group, ['name']),
      actions: [
        IconButton(
          icon: const Icon(Icons.add_comment_outlined),
          onPressed: () => SmartNavigator.pushNamed(
            context,
            Routes.createPost,
            arguments: widget.group,
          ),
        ),
      ],
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return EmptyState(
              title: 'No discussions yet',
              message: 'Start the first conversation in this group.',
              action: FilledButton(
                onPressed: () => SmartNavigator.pushNamed(
                  context,
                  Routes.createPost,
                  arguments: widget.group,
                ),
                child: const Text('Create a post'),
              ),
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title', 'name'], 'Discussion'),
              subtitle: pick(rows[index], [
                'description',
                'last_message',
                'body',
              ]),
              meta: timeAgo(
                rows[index]['updated_at'] ?? rows[index]['created_at'],
              ),
              icon: Icons.forum_outlined,
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.discussion,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class GroupResourcesScreen extends StatefulWidget {
  const GroupResourcesScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupResourcesScreen> createState() => _GroupResourcesScreenState();
}

class _GroupResourcesScreenState extends State<GroupResourcesScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _fetchList('/files', {
      'group_id': pick(widget.group, ['id']),
    });
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Resources',
      subtitle: pick(widget.group, ['name']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.folder_open_outlined,
              title: 'No shared resources',
              message: 'Documents shared with this group will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], [
                'name',
                'title',
                'file_name',
              ], 'Resource'),
              subtitle: pick(rows[index], [
                'description',
                'category',
                'mime_type',
              ]),
              meta: timeAgo(rows[index]['created_at']),
              icon: Icons.insert_drive_file_outlined,
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.resourceViewer,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class GroupActivitiesScreen extends StatefulWidget {
  const GroupActivitiesScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupActivitiesScreen> createState() => _GroupActivitiesScreenState();
}

class _GroupActivitiesScreenState extends State<GroupActivitiesScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _fetchList('/events', {
      'group_id': pick(widget.group, ['id']),
    });
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Activities',
      subtitle: pick(widget.group, ['name']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.event_note_outlined,
              title: 'No activities scheduled',
              message: 'Meetings and group events will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title', 'name'], 'Activity'),
              subtitle: pick(rows[index], ['description', 'summary']),
              meta: prettyDate(
                rows[index]['start_at'] ?? rows[index]['starts_at'],
                withTime: true,
              ),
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

class GroupAnnouncementsScreen extends StatefulWidget {
  const GroupAnnouncementsScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupAnnouncementsScreen> createState() =>
      _GroupAnnouncementsScreenState();
}

class _GroupAnnouncementsScreenState extends State<GroupAnnouncementsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _fetchList('/announcements', {
      'group_id': pick(widget.group, ['id']),
    });
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Announcements',
      subtitle: pick(widget.group, ['name']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.campaign_outlined,
              title: 'No group announcements',
              message:
                  'Official updates from group officials will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title', 'headline'], 'Announcement'),
              subtitle: pick(rows[index], ['summary', 'body', 'content']),
              meta: timeAgo(
                rows[index]['published_at'] ?? rows[index]['created_at'],
              ),
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.article,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class CreatePostScreen extends StatefulWidget {
  const CreatePostScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<CreatePostScreen> createState() => _CreatePostScreenState();
}

class _CreatePostScreenState extends State<CreatePostScreen> {
  final _title = TextEditingController();
  final _body = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _title.dispose();
    _body.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final id = pick(widget.group, ['id', 'community_id']);
    if (id.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('This group has no discussion channel.')),
      );
      return;
    }
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/communities/$id/messages',
        body: {'title': _title.text.trim(), 'content': _body.text.trim()},
      );
      if (!mounted) return;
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
      title: 'New post',
      subtitle: pick(widget.group, ['name'], 'Group discussion'),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          LabelledField(
            label: 'Title',
            child: TextField(
              controller: _title,
              textCapitalization: TextCapitalization.sentences,
            ),
          ),
          LabelledField(
            label: 'Message',
            child: TextField(controller: _body, minLines: 6, maxLines: 14),
          ),
          PrimaryButton(
            label: 'Post to group',
            busy: _busy,
            onPressed: _submit,
          ),
        ],
      ),
    );
  }
}

class GroupManagementScreen extends StatefulWidget {
  const GroupManagementScreen({super.key, required this.group});

  final Map<String, dynamic> group;

  @override
  State<GroupManagementScreen> createState() => _GroupManagementScreenState();
}

class _GroupManagementScreenState extends State<GroupManagementScreen> {
  late Future<List<Map<String, dynamic>>> _requests;

  @override
  void initState() {
    super.initState();
    _requests = _fetchList(
      '/groups/${pick(widget.group, ['id'])}/join-requests',
    );
  }

  Future<void> _decide(String id, bool approve) async {
    try {
      await ApiClient.instance.post(
        '/groups/join-requests/$id/${approve ? 'approve' : 'reject'}',
      );
      if (!mounted) return;
      setState(
        () => _requests = _fetchList(
          '/groups/${pick(widget.group, ['id'])}/join-requests',
        ),
      );
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Group management',
      subtitle: pick(widget.group, ['name']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 10, 18, 30),
        children: [
          const SectionLabel('Membership'),
          ListRow(
            title: 'Members',
            subtitle: 'View and assign positions',
            icon: Icons.people_outline,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupMembers,
              arguments: widget.group,
            ),
          ),
          FutureBuilder<List<Map<String, dynamic>>>(
            future: _requests,
            builder: (context, snapshot) {
              final rows = snapshot.data ?? const [];
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Padding(
                  padding: EdgeInsets.all(16),
                  child: LinearProgressIndicator(),
                );
              }
              if (rows.isEmpty) {
                return const EmptyState(title: 'No pending join requests');
              }
              return Column(
                children: [
                  const SectionLabel('Join requests'),
                  for (final request in rows)
                    ListRow(
                      title:
                          '${pick(request, ['first_name'])} ${pick(request, ['last_name'])}'
                              .trim(),
                      subtitle: pick(request, [
                        'message',
                        'reason',
                      ], 'Requested to join the group'),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          IconButton(
                            tooltip: 'Approve',
                            icon: const Icon(Icons.check, size: 19),
                            onPressed: () =>
                                _decide(pick(request, ['id']), true),
                          ),
                          IconButton(
                            tooltip: 'Reject',
                            icon: const Icon(Icons.close, size: 19),
                            onPressed: () =>
                                _decide(pick(request, ['id']), false),
                          ),
                        ],
                      ),
                    ),
                ],
              );
            },
          ),
          const SectionLabel('Group records'),
          ListRow(
            title: 'Group announcements',
            subtitle: 'Publish an official group update',
            icon: Icons.campaign_outlined,
            onTap: () =>
                SmartNavigator.pushNamed(context, Routes.manageAnnouncements),
          ),
          ListRow(
            title: 'Reports and records',
            subtitle: 'Activity and participation history',
            icon: Icons.assessment_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.activity),
          ),
        ],
      ),
    );
  }
}
