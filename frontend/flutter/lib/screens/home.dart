import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../state/auth.dart';
import '../widgets/ui.dart';

class _HomeData {
  _HomeData(
    this.announcements,
    this.events,
    this.opportunities,
    this.notifications,
  );

  final List<Map<String, dynamic>> announcements;
  final List<Map<String, dynamic>> events;
  final List<Map<String, dynamic>> opportunities;
  final List<Map<String, dynamic>> notifications;

  bool get isEmpty =>
      announcements.isEmpty &&
      events.isEmpty &&
      opportunities.isEmpty &&
      notifications.isEmpty;
}

class HomeFeedScreen extends StatefulWidget {
  const HomeFeedScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  State<HomeFeedScreen> createState() => _HomeFeedScreenState();
}

class _HomeFeedScreenState extends State<HomeFeedScreen> {
  String _filter = 'For You';
  late Future<_HomeData> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<Map<String, dynamic>>> _safe(
    String path, [
    Map<String, dynamic>? query,
  ]) async {
    try {
      return ApiClient.asList(await ApiClient.instance.get(path, query: query));
    } on ApiException {
      return const [];
    }
  }

  Future<_HomeData> _load() async {
    final results = await Future.wait([
      _safe('/announcements'),
      _safe('/events'),
      _safe('/opportunities'),
      _safe('/notifications'),
    ]);
    return _HomeData(results[0], results[1], results[2], results[3]);
  }

  Future<void> _refresh() async {
    setState(() => _future = _load());
    await _future;
  }

  void _open(String route, Map<String, dynamic> item) {
    SmartNavigator.pushNamed(context, route, arguments: item);
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final theme = Theme.of(context);
    final body = RefreshIndicator(
      onRefresh: _refresh,
      child: FutureBuilder<_HomeData>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          if (snapshot.hasError) {
            return ErrorView(
              message: snapshot.error is ApiException
                  ? (snapshot.error as ApiException).message
                  : 'The feed could not be loaded.',
              onRetry: _refresh,
            );
          }
          final data =
              snapshot.data ??
              _HomeData(const [], const [], const [], const []);
          final announcements = _filtered(data.announcements);
          final events = data.events.take(3).toList();
          final opportunities = data.opportunities.take(3).toList();
          final lead = announcements.isNotEmpty ? announcements.first : null;
          final rest = announcements.length > 1
              ? announcements.sublist(1)
              : <Map<String, dynamic>>[];

          return ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.fromLTRB(18, 6, 18, 30),
            children: [
              Text(
                'SMART COMRADE',
                style: theme.textTheme.labelSmall?.copyWith(letterSpacing: 2.6),
              ),
              const SizedBox(height: 8),
              Text(
                '${greeting()}, ${auth.displayName.split(' ').first}.',
                style: theme.textTheme.displaySmall,
              ),
              const SizedBox(height: 4),
              Text(
                auth.institutionName.isEmpty
                    ? 'Your academic community, all in one place.'
                    : 'Your academic space at ${auth.institutionName}.',
                style: theme.textTheme.bodyMedium,
              ),
              const SizedBox(height: 14),
              if (lead != null)
                LeadStory(
                  eyebrow: pick(lead, [
                    'category',
                    'scope',
                    'type',
                  ], 'Featured'),
                  title: pick(lead, [
                    'title',
                    'headline',
                    'subject',
                  ], 'Announcement'),
                  summary: pick(lead, [
                    'summary',
                    'body',
                    'content',
                    'message',
                  ]),
                  meta: [
                    pick(lead, [
                      'publisher_name',
                      'author_name',
                      'source',
                    ], 'Smart Comrade'),
                    timeAgo(lead['published_at'] ?? lead['created_at']),
                  ].where((e) => e.isNotEmpty).join(' · '),
                  onTap: () => _open(Routes.article, lead),
                ),
              const SectionLabel('Quick access'),
              ListRow(
                title: 'My Groups',
                subtitle: 'Your groups and discussions',
                icon: Icons.groups_outlined,
                onTap: () => SmartNavigator.pushNamed(context, Routes.groups),
              ),
              ListRow(
                title: 'My Units',
                subtitle: 'Access your registered units',
                icon: Icons.menu_book_outlined,
                onTap: () => SmartNavigator.pushNamed(context, Routes.units),
              ),
              ListRow(
                title: 'Timetable',
                subtitle: 'View your academic schedule',
                icon: Icons.calendar_today_outlined,
                onTap: () =>
                    SmartNavigator.pushNamed(context, Routes.timetable),
              ),
              ListRow(
                title: 'Projects',
                subtitle: 'Manage your collaborative work',
                icon: Icons.workspaces_outline,
                onTap: () => SmartNavigator.pushNamed(context, Routes.projects),
              ),
              const SectionLabel('Community feed'),
              FilterRow(
                values: const [
                  'For You',
                  'My Institution',
                  'County',
                  'Trending',
                  'Events',
                ],
                selected: _filter,
                onSelected: (value) => setState(() => _filter = value),
                padding: EdgeInsets.zero,
              ),
              if (data.isEmpty && announcements.isEmpty)
                const EmptyState(
                  icon: Icons.newspaper_outlined,
                  title: 'Nothing has been published yet',
                  message: 'Announcements from your institution and community discussions will appear here.',
                )
              else ...[
                if (rest.isEmpty && lead == null)
                  const EmptyState(
                    title: 'No announcements in this filter',
                    message: 'Try another feed filter or search the platform.',
                  ),
                ...rest
                    .take(6)
                    .map(
                      (item) => ListRow(
                        title: pick(item, [
                          'title',
                          'headline',
                          'subject',
                        ], 'Announcement'),
                        subtitle: pick(item, [
                          'summary',
                          'body',
                          'content',
                          'message',
                        ]),
                        meta: [
                          pick(item, [
                            'publisher_name',
                            'author_name',
                            'source',
                          ], 'Publisher'),
                          timeAgo(item['published_at'] ?? item['created_at']),
                        ].where((e) => e.isNotEmpty).join(' · '),
                        onTap: () => _open(Routes.article, item),
                      ),
                    ),
              ],
              if (events.isNotEmpty) ...[
                const SectionLabel('Upcoming events'),
                ...events.map(
                  (item) => ListRow(
                    title: pick(item, ['title', 'name'], 'Event'),
                    subtitle: pick(item, ['description', 'summary']),
                    meta: [
                      prettyDate(
                        item['start_at'] ?? item['starts_at'] ?? item['date'],
                        withTime: true,
                      ),
                      pick(item, ['venue', 'location', 'meeting_link']),
                    ].where((e) => e.isNotEmpty).join(' · '),
                    icon: Icons.event_outlined,
                    onTap: () => _open(Routes.event, item),
                  ),
                ),
              ],
              if (opportunities.isNotEmpty) ...[
                const SectionLabel('Opportunities for you'),
                ...opportunities.map(
                  (item) => ListRow(
                    title: pick(item, ['title', 'name'], 'Opportunity'),
                    subtitle: pick(item, ['description', 'summary']),
                    meta: [
                      pick(item, [
                        'organization_name',
                        'provider',
                        'poster_name',
                      ]),
                      pick(item, ['opportunity_type', 'type']),
                    ].where((e) => e.isNotEmpty).join(' · '),
                    icon: Icons.work_outline,
                    onTap: () => _open(Routes.opportunity, item),
                  ),
                ),
              ],
              if (data.notifications.isNotEmpty) ...[
                const SectionLabel('Your updates'),
                ...data.notifications
                    .take(3)
                    .map(
                      (item) => ListRow(
                        title: pick(item, ['title'], 'Notification'),
                        subtitle: pick(item, ['message', 'body']),
                        meta: timeAgo(item['created_at']),
                        icon: Icons.notifications_none,
                        onTap: () => SmartNavigator.pushNamed(
                          context,
                          Routes.notifications,
                        ),
                      ),
                    ),
              ],
            ],
          );
        },
      ),
    );

    if (widget.embedded) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('SMART COMRADE'),
          actions: globalActions(context),
        ),
        body: SafeArea(top: false, child: body),
      );
    }
    return SmartPage(
      title: 'SMART COMRADE',
      subtitle: 'Academic community',
      actions: globalActions(context),
      child: body,
    );
  }

  List<Map<String, dynamic>> _filtered(List<Map<String, dynamic>> items) {
    if (_filter == 'Events') return const [];
    if (_filter == 'For You' || _filter == 'Trending') return items;
    final needle = _filter == 'County' ? 'county' : 'institution';
    final matches = items.where((item) {
      final scope = pick(item, [
        'scope',
        'audience_scope',
        'category',
      ]).toLowerCase();
      return scope.contains(needle);
    }).toList();
    return matches.isEmpty ? items : matches;
  }
}

class ArticleScreen extends StatefulWidget {
  const ArticleScreen({super.key, required this.item});

  final Map<String, dynamic> item;

  @override
  State<ArticleScreen> createState() => _ArticleScreenState();
}

class _ArticleScreenState extends State<ArticleScreen> {
  late Map<String, dynamic> _item = widget.item;
  bool _saved = false;

  @override
  void initState() {
    super.initState();
    _load();
    _checkSaved();
  }

  Future<void> _load() async {
    final id = pick(_item, ['id']);
    if (id.isEmpty) return;
    try {
      final full = ApiClient.asMap(
        await ApiClient.instance.get('/announcements/$id'),
      );
      if (mounted && full.isNotEmpty) {
        setState(() => _item = {..._item, ...full});
      }
    } on ApiException {
      // The feed copy is still readable offline.
    }
  }

  Future<void> _checkSaved() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getStringList('sc_saved_articles') ?? [];
    if (mounted) setState(() => _saved = saved.contains(pick(_item, ['id'])));
  }

  Future<void> _toggleSaved() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getStringList('sc_saved_articles') ?? [];
    final id = pick(_item, ['id']);
    if (saved.contains(id)) {
      saved.remove(id);
    } else {
      saved.add(id);
    }
    await prefs.setStringList('sc_saved_articles', saved);
    if (mounted) {
      setState(() => _saved = saved.contains(id));
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            _saved ? 'Saved to your reading list.' : 'Removed from saved.',
          ),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return SmartPage(
      title: pick(_item, ['category', 'scope'], 'News'),
      subtitle: pick(_item, ['publisher_name', 'author_name', 'source']),
      actions: [
        IconButton(
          tooltip: _saved ? 'Remove from saved' : 'Save story',
          onPressed: _toggleSaved,
          icon: Icon(_saved ? Icons.bookmark : Icons.bookmark_border, size: 21),
        ),
      ],
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 10, 18, 34),
        children: [
          Text(
            pick(_item, ['title', 'headline', 'subject'], 'Announcement'),
            style: theme.textTheme.displaySmall,
          ),
          const SizedBox(height: 10),
          Text(
            [
              pick(_item, [
                'publisher_name',
                'author_name',
                'source',
              ], 'Smart Comrade'),
              prettyDate(
                _item['published_at'] ?? _item['created_at'],
                withTime: true,
              ),
            ].where((e) => e.isNotEmpty).join(' · '),
            style: theme.textTheme.bodySmall,
          ),
          const Divider(height: 30),
          Text(
            pick(_item, [
              'body',
              'content',
              'message',
              'summary',
            ], 'No content was supplied for this story.'),
            style: theme.textTheme.bodyLarge?.copyWith(height: 1.7),
          ),
          const SizedBox(height: 26),
          Row(
            children: [
              TextButton.icon(
                onPressed: () => SmartNavigator.pushNamed(
                  context,
                  Routes.publisher,
                  arguments: _item,
                ),
                icon: const Icon(Icons.verified_outlined, size: 17),
                label: const Text('View publisher'),
              ),
              const Spacer(),
              TextButton.icon(
                onPressed: () => SmartNavigator.pushNamed(
                  context,
                  Routes.report,
                  arguments: _item,
                ),
                icon: const Icon(Icons.flag_outlined, size: 17),
                label: const Text('Report'),
              ),
            ],
          ),
          const Divider(height: 30),
          const SectionLabel('More from Smart Comrade'),
          ListRow(
            title: 'Community discussions',
            subtitle: 'Continue to the conversations around this story.',
            icon: Icons.forum_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.groups),
          ),
          ListRow(
            title: 'Saved reading',
            subtitle: 'Keep articles for later study.',
            icon: Icons.bookmarks_outlined,
            onTap: _toggleSaved,
          ),
        ],
      ),
    );
  }
}

class PublisherScreen extends StatelessWidget {
  const PublisherScreen({super.key, required this.publisher});

  final Map<String, dynamic> publisher;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final name = pick(publisher, [
      'publisher_name',
      'author_name',
      'source',
      'name',
    ], 'Smart Comrade publisher');
    return SmartPage(
      title: 'Publisher',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 20, 18, 30),
        children: [
          Text(name, style: theme.textTheme.displaySmall),
          const SizedBox(height: 6),
          Row(
            children: [
              Icon(Icons.verified, size: 16, color: theme.colorScheme.primary),
              const SizedBox(width: 6),
              Text(
                pick(publisher, [
                  'publisher_role',
                  'authority',
                ], 'Authorized publisher'),
                style: theme.textTheme.bodySmall,
              ),
            ],
          ),
          const Divider(height: 32),
          KeyValueLine('Category', pick(publisher, ['category', 'scope'])),
          KeyValueLine('Institution', pick(publisher, ['institution_name'])),
          KeyValueLine(
            'Published',
            prettyDate(publisher['published_at'] ?? publisher['created_at']),
          ),
          const SizedBox(height: 16),
          Text(
            'Official institution and administrative announcements are published by verified representatives. '
            'Student discussions are never presented as official announcements.',
            style: theme.textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }
}

class DiscussionDetailScreen extends StatefulWidget {
  const DiscussionDetailScreen({super.key, required this.topic});

  final Map<String, dynamic> topic;

  @override
  State<DiscussionDetailScreen> createState() => _DiscussionDetailScreenState();
}

class _DiscussionDetailScreenState extends State<DiscussionDetailScreen> {
  final _reply = TextEditingController();
  late Future<List<Map<String, dynamic>>> _replies;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _replies = _loadReplies();
  }

  @override
  void dispose() {
    _reply.dispose();
    super.dispose();
  }

  Future<List<Map<String, dynamic>>> _loadReplies() async {
    final id = pick(widget.topic, ['id', 'topic_id']);
    if (id.isEmpty) return const [];
    try {
      return ApiClient.asList(
        await ApiClient.instance.get('/topics/$id/replies'),
      );
    } on ApiException {
      return const [];
    }
  }

  Future<void> _send() async {
    final id = pick(widget.topic, ['id', 'topic_id']);
    if (id.isEmpty || _reply.text.trim().isEmpty) return;
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/topics/$id/replies',
        body: {'content': _reply.text.trim()},
      );
      _reply.clear();
      setState(() => _replies = _loadReplies());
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
    final theme = Theme.of(context);
    return SmartPage(
      title: 'Discussion',
      subtitle: pick(widget.topic, [
        'group_name',
        'institution_name',
        'forum_name',
      ]),
      child: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.fromLTRB(18, 12, 18, 10),
              children: [
                Text(
                  pick(widget.topic, ['title', 'subject'], 'Conversation'),
                  style: theme.textTheme.headlineLarge,
                ),
                const SizedBox(height: 6),
                Text(
                  '${pick(widget.topic, ['author_name', 'posted_by'], 'Student')} · ${timeAgo(widget.topic['created_at'])}',
                  style: theme.textTheme.bodySmall,
                ),
                const Divider(height: 28),
                Text(
                  pick(widget.topic, [
                    'content',
                    'body',
                    'description',
                  ], 'No message body.'),
                  style: theme.textTheme.bodyLarge,
                ),
                const SectionLabel('Replies'),
                FutureBuilder<List<Map<String, dynamic>>>(
                  future: _replies,
                  builder: (context, snapshot) {
                    if (snapshot.connectionState == ConnectionState.waiting) {
                      return const LoadingView();
                    }
                    final rows = snapshot.data ?? const [];
                    if (rows.isEmpty) {
                      return const EmptyState(
                        title: 'No replies yet',
                        message:
                            'Be the first to contribute to this discussion.',
                      );
                    }
                    return Column(
                      children: [
                        for (var i = 0; i < rows.length; i++) ...[
                          ListRow(
                            title: pick(rows[i], [
                              'author_name',
                              'user_name',
                            ], 'Student'),
                            subtitle: pick(rows[i], [
                              'content',
                              'body',
                              'message',
                            ]),
                            meta: timeAgo(rows[i]['created_at']),
                          ),
                          if (i != rows.length - 1) const Divider(),
                        ],
                      ],
                    );
                  },
                ),
              ],
            ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(18, 8, 18, 12),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _reply,
                      minLines: 1,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        hintText: 'Write a reply…',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    onPressed: _busy ? null : _send,
                    icon: const Icon(Icons.send_outlined),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class EventDetailScreen extends StatefulWidget {
  const EventDetailScreen({super.key, required this.event});

  final Map<String, dynamic> event;

  @override
  State<EventDetailScreen> createState() => _EventDetailScreenState();
}

class _EventDetailScreenState extends State<EventDetailScreen> {
  late Map<String, dynamic> _event = widget.event;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final id = pick(_event, ['id']);
    if (id.isEmpty) return;
    try {
      final full = ApiClient.asMap(await ApiClient.instance.get('/events/$id'));
      if (mounted && full.isNotEmpty) {
        setState(() => _event = {..._event, ...full});
      }
    } on ApiException {
      // Keep the listing copy.
    }
  }

  Future<void> _join() async {
    final id = pick(_event, ['id']);
    if (id.isEmpty) return;
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post('/events/$id/join');
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('You are registered for this event.')),
      );
      _load();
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
    final theme = Theme.of(context);
    final link = pick(_event, ['meeting_link', 'join_url']);
    return SmartPage(
      title: 'Event',
      subtitle: pick(_event, ['scope', 'event_type']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 14, 18, 30),
        children: [
          Text(
            pick(_event, ['title', 'name'], 'Event'),
            style: theme.textTheme.displaySmall,
          ),
          const SizedBox(height: 8),
          Text(
            pick(_event, ['description', 'summary']),
            style: theme.textTheme.bodyLarge,
          ),
          const Divider(height: 30),
          KeyValueLine(
            'Organizer',
            pick(_event, ['organizer_name', 'publisher_name']),
          ),
          KeyValueLine(
            'Starts',
            prettyDate(
              _event['start_at'] ?? _event['starts_at'],
              withTime: true,
            ),
          ),
          KeyValueLine(
            'Ends',
            prettyDate(_event['end_at'] ?? _event['ends_at'], withTime: true),
          ),
          KeyValueLine('Venue', pick(_event, ['venue', 'location'])),
          KeyValueLine(
            'Status',
            pick(_event, ['status', 'publication_status']),
          ),
          if (link.isNotEmpty) KeyValueLine('Meeting', link),
          const SizedBox(height: 18),
          PrimaryButton(
            label: 'Register for this event',
            busy: _busy,
            onPressed: _join,
          ),
          const SizedBox(height: 8),
          Text(
            'Registration confirms your participation request. Attendance is recorded by the meeting provider '
            'and is visible only where the teaching relationship justifies it.',
            style: theme.textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class OpportunityDetailScreen extends StatelessWidget {
  const OpportunityDetailScreen({super.key, required this.opportunity});

  final Map<String, dynamic> opportunity;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return SmartPage(
      title: 'Opportunity',
      subtitle: pick(opportunity, ['opportunity_type', 'type']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 14, 18, 30),
        children: [
          Text(
            pick(opportunity, ['title', 'name'], 'Opportunity'),
            style: theme.textTheme.displaySmall,
          ),
          const SizedBox(height: 6),
          Text(
            pick(opportunity, ['organization_name', 'provider', 'poster_name']),
            style: theme.textTheme.bodyMedium,
          ),
          const Divider(height: 30),
          Text(
            pick(opportunity, ['description', 'summary']),
            style: theme.textTheme.bodyLarge,
          ),
          const SizedBox(height: 16),
          KeyValueLine(
            'Eligibility',
            pick(opportunity, ['eligibility', 'eligibility_criteria']),
          ),
          KeyValueLine(
            'Deadline',
            prettyDate(opportunity['deadline'] ?? opportunity['closes_at']),
          ),
          KeyValueLine('Location', pick(opportunity, ['location'])),
          KeyValueLine(
            'Apply',
            pick(opportunity, ['application_link', 'link', 'apply_url']),
          ),
          const SizedBox(height: 18),
          Text(
            'Applications are handled by the provider. Smart Comrade never shares your private student data '
            'with an external user outside a consented relationship.',
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: 14),
          OutlinedButton.icon(
            onPressed: () => SmartNavigator.pushNamed(
              context,
              Routes.report,
              arguments: opportunity,
            ),
            icon: const Icon(Icons.flag_outlined, size: 17),
            label: const Text('Report outdated information'),
          ),
        ],
      ),
    );
  }
}

class SearchScreen extends StatefulWidget {
  const SearchScreen({super.key});

  @override
  State<SearchScreen> createState() => _SearchScreenState();
}

class _SearchScreenState extends State<SearchScreen> {
  final _query = TextEditingController();
  String _category = 'All';
  Future<List<Map<String, dynamic>>>? _results;

  @override
  void dispose() {
    _query.dispose();
    super.dispose();
  }

  Future<void> _search() async {
    final term = _query.text.trim();
    if (term.isEmpty) return;
    setState(() {
      _results = _run(term);
    });
  }

  Future<List<Map<String, dynamic>>> _run(String term) async {
    try {
      final rows = ApiClient.asList(
        await ApiClient.instance.get(
          '/search',
          query: {
            'q': term,
            if (_category != 'All') 'category': _category.toLowerCase(),
          },
        ),
      );
      if (rows.isNotEmpty) return rows;
    } on ApiException {
      // Fall through to the local composite search.
    }
    final results = <Map<String, dynamic>>[];
    for (final source in [
      ('/announcements', 'News'),
      ('/events', 'Event'),
      ('/projects', 'Project'),
      ('/groups', 'Group'),
      ('/opportunities', 'Opportunity'),
    ]) {
      if (_category != 'All' &&
          !source.$2.toLowerCase().contains(_category.toLowerCase())) {
        continue;
      }
      try {
        final rows = ApiClient.asList(await ApiClient.instance.get(source.$1));
        for (final row in rows) {
          final haystack =
              '${pick(row, ['title', 'name'])} ${pick(row, ['description', 'summary', 'body'])}'
                  .toLowerCase();
          if (haystack.contains(term.toLowerCase())) {
            results.add({...row, 'result_type': source.$2});
          }
        }
      } on ApiException {
        continue;
      }
    }
    return results;
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Search',
      subtitle: 'Universal search across Smart Comrade',
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 6, 18, 0),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _query,
                    textInputAction: TextInputAction.search,
                    onSubmitted: (_) => _search(),
                    autofocus: true,
                    decoration: const InputDecoration(
                      hintText: 'Search news, groups, units, events, projects…',
                    ),
                  ),
                ),
                IconButton(
                  onPressed: _search,
                  icon: const Icon(Icons.arrow_forward),
                ),
              ],
            ),
          ),
          FilterRow(
            values: const [
              'All',
              'News',
              'Groups',
              'Events',
              'Opportunities',
              'Projects',
              'Academics',
            ],
            selected: _category,
            onSelected: (value) {
              setState(() => _category = value);
              if (_query.text.trim().isNotEmpty) _search();
            },
          ),
          Expanded(
            child: _results == null
                ? const EmptyState(
                    icon: Icons.travel_explore,
                    title: 'What are you looking for?',
                    message: 'Search students, institutions, news, events, units and projects.',
                  )
                : FutureBuilder<List<Map<String, dynamic>>>(
                    future: _results,
                    builder: (context, snapshot) {
                      if (snapshot.connectionState == ConnectionState.waiting) {
                        return const LoadingView();
                      }
                      if (snapshot.hasError) {
                        return ErrorView(
                          message: snapshot.error is ApiException
                              ? (snapshot.error as ApiException).message
                              : 'Search could not complete.',
                          onRetry: _search,
                        );
                      }
                      final rows = snapshot.data ?? const [];
                      if (rows.isEmpty) {
                        return const EmptyState(
                          icon: Icons.search_off,
                          title: 'No matching results',
                          message:
                              'Try another keyword or remove some filters.',
                        );
                      }
                      return ListView(
                        padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
                        children: [
                          for (var i = 0; i < rows.length; i++) ...[
                            ListRow(
                              title: pick(rows[i], ['title', 'name'], 'Result'),
                              subtitle: pick(rows[i], [
                                'description',
                                'summary',
                                'body',
                              ]),
                              meta: pick(rows[i], [
                                'result_type',
                                'category',
                                'scope',
                              ]),
                              icon: Icons.article_outlined,
                              onTap: () {
                                final type = pick(rows[i], [
                                  'result_type',
                                ]).toLowerCase();
                                if (type.contains('event')) {
                                  SmartNavigator.pushNamed(
                                    context,
                                    Routes.event,
                                    arguments: rows[i],
                                  );
                                } else if (type.contains('project')) {
                                  SmartNavigator.pushNamed(
                                    context,
                                    Routes.projectDetail,
                                    arguments: rows[i],
                                  );
                                } else if (type.contains('group')) {
                                  SmartNavigator.pushNamed(
                                    context,
                                    Routes.groupDetail,
                                    arguments: rows[i],
                                  );
                                } else if (type.contains('opportunity')) {
                                  SmartNavigator.pushNamed(
                                    context,
                                    Routes.opportunity,
                                    arguments: rows[i],
                                  );
                                } else {
                                  SmartNavigator.pushNamed(
                                    context,
                                    Routes.article,
                                    arguments: rows[i],
                                  );
                                }
                              },
                            ),
                            if (i != rows.length - 1) const Divider(),
                          ],
                        ],
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}

class NotificationCentreScreen extends StatefulWidget {
  const NotificationCentreScreen({super.key});

  @override
  State<NotificationCentreScreen> createState() =>
      _NotificationCentreScreenState();
}

class _NotificationCentreScreenState extends State<NotificationCentreScreen> {
  String _filter = 'All';
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<Map<String, dynamic>>> _load() async {
    try {
      return ApiClient.asList(
        await ApiClient.instance.get('/notifications', cache: false),
      );
    } on ApiException {
      return const [];
    }
  }

  Future<void> _markAll() async {
    try {
      await ApiClient.instance.post('/notifications/read', body: {'all': true});
      if (!mounted) return;
      setState(() => _future = _load());
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _dismiss(String id) async {
    try {
      await ApiClient.instance.post('/notifications/$id/dismiss');
      if (mounted) setState(() => _future = _load());
    } on ApiException {
      // Leave the row in place when dismissal fails.
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Notifications',
      subtitle: 'Your latest updates',
      actions: [
        TextButton(onPressed: _markAll, child: const Text('Mark all read')),
      ],
      child: Column(
        children: [
          FilterRow(
            values: const [
              'All',
              'Unread',
              'Announcements',
              'Groups',
              'Academics',
              'Community',
              'Events',
            ],
            selected: _filter,
            onSelected: (value) => setState(() => _filter = value),
          ),
          Expanded(
            child: FutureBuilder<List<Map<String, dynamic>>>(
              future: _future,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const LoadingView();
                }
                final rows = snapshot.data ?? const [];
                if (rows.isEmpty) {
                  return const EmptyState(
                    icon: Icons.notifications_none,
                    title: 'No notifications',
                    message: 'Announcements, group activity and academic updates will appear here.',
                  );
                }
                return ListView(
                  padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
                  children: [
                    for (var i = 0; i < rows.length; i++) ...[
                      ListRow(
                        title: pick(rows[i], ['title'], 'Notification'),
                        subtitle: pick(rows[i], ['message', 'body']),
                        meta: [
                          timeAgo(rows[i]['created_at']),
                          pick(rows[i], ['category', 'type']),
                        ].where((e) => e.isNotEmpty).join(' · '),
                        trailing: IconButton(
                          tooltip: 'Dismiss',
                          icon: const Icon(Icons.close, size: 17),
                          onPressed: () => _dismiss(pick(rows[i], ['id'])),
                        ),
                      ),
                      if (i != rows.length - 1) const Divider(),
                    ],
                  ],
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class ReportContentScreen extends StatefulWidget {
  const ReportContentScreen({super.key, this.target = const {}});

  final Map<String, dynamic> target;

  @override
  State<ReportContentScreen> createState() => _ReportContentScreenState();
}

class _ReportContentScreenState extends State<ReportContentScreen> {
  String _reason = 'Misleading information';
  final _details = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _details.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/reports',
        body: {
          'content_type': pick(widget.target, [
            'result_type',
            'category',
          ], 'content'),
          'content_id': pick(widget.target, ['id']),
          'reason': _reason,
          'details': _details.text.trim(),
        },
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Report submitted for moderation review.'),
        ),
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
      title: 'Report content',
      subtitle: pick(widget.target, ['title', 'name'], 'Report to moderation'),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Text(
            'Reports are reviewed by authorized moderators. False reports may be restricted.',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: 18),
          DropdownButtonFormField<String>(
            initialValue: _reason,
            items:
                const [
                      'Misleading information',
                      'Harassment or abuse',
                      'Impersonation',
                      'Spam',
                      'Inappropriate content',
                      'Other',
                    ]
                    .map(
                      (value) =>
                          DropdownMenuItem(value: value, child: Text(value)),
                    )
                    .toList(),
            onChanged: (value) => setState(() => _reason = value ?? _reason),
            decoration: const InputDecoration(labelText: 'Reason'),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _details,
            minLines: 4,
            maxLines: 8,
            decoration: const InputDecoration(
              labelText: 'Additional details',
              hintText: 'Explain what is wrong.',
            ),
          ),
          const SizedBox(height: 22),
          PrimaryButton(
            label: 'Submit report',
            busy: _busy,
            onPressed: _submit,
          ),
        ],
      ),
    );
  }
}
