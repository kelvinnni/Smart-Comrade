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

class ProjectsScreen extends StatefulWidget {
  const ProjectsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  State<ProjectsScreen> createState() => _ProjectsScreenState();
}

class _ProjectsScreenState extends State<ProjectsScreen> {
  String _tab = 'My Projects';
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/projects');
  }

  void _reload() => setState(() => _future = _list('/projects'));

  Widget _content(List<Map<String, dynamic>> rows) {
    final visible = _tab == 'My Projects'
        ? rows
              .where((p) => p['is_member'] != false && p['is_owner'] != false)
              .toList()
        : rows;
    if (visible.isEmpty) {
      return EmptyState(
        icon: Icons.workspaces_outline,
        title: _tab == 'My Projects'
            ? 'No projects yet'
            : 'No projects to discover',
        message:
            'Create a project or join a team through the project directory.',
        action: FilledButton(
          onPressed: () =>
              SmartNavigator.pushNamed(context, Routes.createProject),
          child: const Text('Create a project'),
        ),
      );
    }
    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
      itemCount: visible.length,
      separatorBuilder: (_, _) => const Divider(),
      itemBuilder: (context, index) => ListRow(
        title: pick(visible[index], ['title', 'name'], 'Project'),
        subtitle: pick(visible[index], ['description', 'summary']),
        meta: [
          pick(visible[index], ['project_type', 'type']),
          pick(visible[index], ['status']),
          pick(visible[index], ['visibility']),
        ].where((e) => e.isNotEmpty).join(' · '),
        icon: Icons.workspaces_outline,
        onTap: () => SmartNavigator.pushNamed(
          context,
          Routes.projectDetail,
          arguments: visible[index],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final content = Column(
      children: [
        FilterRow(
          values: const ['My Projects', 'Discover', 'Showcase'],
          selected: _tab,
          onSelected: (value) {
            setState(() => _tab = value);
            if (value == 'Showcase') {
              SmartNavigator.pushNamed(context, Routes.showcase);
            }
          },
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
                      : 'Projects could not be loaded.',
                  onRetry: _reload,
                );
              }
              return RefreshIndicator(
                onRefresh: () async => _reload(),
                child: _content(snapshot.data ?? const []),
              );
            },
          ),
        ),
      ],
    );
    final actions = [
      ...globalActions(context),
      IconButton(
        tooltip: 'My portfolio',
        icon: const Icon(Icons.badge_outlined),
        onPressed: () => SmartNavigator.pushNamed(context, Routes.portfolio),
      ),
    ];
    if (widget.embedded) {
      return Scaffold(
        appBar: AppBar(title: const Text('Projects'), actions: actions),
        body: SafeArea(top: false, child: content),
        floatingActionButton: FloatingActionButton(
          onPressed: () =>
              SmartNavigator.pushNamed(context, Routes.createProject),
          child: const Icon(Icons.add),
        ),
      );
    }
    return SmartPage(
      title: 'Projects',
      subtitle: 'Your innovation and development centre',
      actions: actions,
      floatingActionButton: FloatingActionButton(
        onPressed: () =>
            SmartNavigator.pushNamed(context, Routes.createProject),
        child: const Icon(Icons.add),
      ),
      child: content,
    );
  }
}

class ProjectDetailScreen extends StatefulWidget {
  const ProjectDetailScreen({super.key, required this.project});

  final Map<String, dynamic> project;

  @override
  State<ProjectDetailScreen> createState() => _ProjectDetailScreenState();
}

class _ProjectDetailScreenState extends State<ProjectDetailScreen> {
  late Map<String, dynamic> _project = widget.project;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final id = pick(_project, ['id']);
    if (id.isEmpty) return;
    final detail = await _list('/projects/$id');
    if (!mounted) return;
    if (detail.isNotEmpty) {
      setState(() => _project = {..._project, ...detail.first});
    }
  }

  @override
  Widget build(BuildContext context) {
    final project = _project;
    return SmartPage(
      title: pick(project, ['title', 'name'], 'Project'),
      subtitle: pick(project, ['project_type', 'type']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Text(
            pick(project, [
              'description',
              'summary',
            ], 'No description supplied.'),
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const SizedBox(height: 12),
          KeyValueLine('Status', pick(project, ['status'])),
          KeyValueLine('Visibility', pick(project, ['visibility'])),
          KeyValueLine('Team', pick(project, ['team_status', 'member_count'])),
          KeyValueLine('Supervisor', pick(project, ['supervisor_name'])),
          const SectionLabel('Workspace'),
          ListRow(
            title: 'Team',
            subtitle: 'Members, roles and responsibilities',
            icon: Icons.people_outline,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.projectTeam,
              arguments: project,
            ),
          ),
          ListRow(
            title: 'Workspace',
            subtitle: 'Discussions, files and collaboration',
            icon: Icons.forum_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.projectWorkspace,
              arguments: project,
            ),
          ),
          ListRow(
            title: 'Tasks',
            subtitle: 'Allocation and progress',
            icon: Icons.checklist_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.projectTasks,
              arguments: project,
            ),
          ),
          ListRow(
            title: 'Milestones',
            subtitle: 'Important development stages',
            icon: Icons.flag_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.projectMilestones,
              arguments: project,
            ),
          ),
          const SectionLabel('Development'),
          ListRow(
            title: 'Portfolio',
            subtitle: 'Completed work and achievements',
            icon: Icons.badge_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.portfolio),
          ),
          ListRow(
            title: 'Showcase',
            subtitle: 'Published projects and pitch cards',
            icon: Icons.storefront_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.showcase),
          ),
        ],
      ),
    );
  }
}

class CreateProjectScreen extends StatefulWidget {
  const CreateProjectScreen({super.key});

  @override
  State<CreateProjectScreen> createState() => _CreateProjectScreenState();
}

class _CreateProjectScreenState extends State<CreateProjectScreen> {
  final _title = TextEditingController();
  final _description = TextEditingController();
  String _type = 'academic';
  String _visibility = 'private';
  bool _busy = false;

  @override
  void dispose() {
    _title.dispose();
    _description.dispose();
    super.dispose();
  }

  Future<void> _create() async {
    if (_title.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Give the project a title.')),
      );
      return;
    }
    setState(() => _busy = true);
    try {
      final created = ApiClient.asMap(
        await ApiClient.instance.post(
          '/projects',
          body: {
            'title': _title.text.trim(),
            'description': _description.text.trim(),
            'project_type': _type,
            'visibility': _visibility,
          },
        ),
      );
      if (!mounted) return;
      SmartNavigator.pushReplacementNamed(
        context,
        Routes.projectDetail,
        arguments: created,
      );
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
      title: 'Create project',
      subtitle: 'Start an authorised project',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          LabelledField(
            label: 'Project title',
            child: TextField(
              controller: _title,
              textCapitalization: TextCapitalization.sentences,
            ),
          ),
          LabelledField(
            label: 'Description',
            child: TextField(
              controller: _description,
              minLines: 5,
              maxLines: 10,
            ),
          ),
          LabelledField(
            label: 'Project type',
            child: DropdownButtonFormField<String>(
              initialValue: _type,
              items: const ['academic', 'innovation', 'research', 'community']
                  .map(
                    (value) =>
                        DropdownMenuItem(value: value, child: Text(value)),
                  )
                  .toList(),
              onChanged: (value) => setState(() => _type = value ?? _type),
            ),
          ),
          LabelledField(
            label: 'Visibility',
            child: DropdownButtonFormField<String>(
              initialValue: _visibility,
              items:
                  const [
                        'private',
                        'group',
                        'institution',
                        'cross_institution',
                        'public',
                      ]
                      .map(
                        (value) => DropdownMenuItem(
                          value: value,
                          child: Text(value.replaceAll('_', ' ')),
                        ),
                      )
                      .toList(),
              onChanged: (value) =>
                  setState(() => _visibility = value ?? _visibility),
            ),
          ),
          const SizedBox(height: 10),
          Text(
            'Creating a project requires an active subscription or a covered institution. '
            'Public visibility also requires team consent and institution review before a pitch card is published.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 16),
          PrimaryButton(
            label: 'Create project',
            busy: _busy,
            onPressed: _create,
          ),
        ],
      ),
    );
  }
}

class ProjectTeamScreen extends StatefulWidget {
  const ProjectTeamScreen({super.key, required this.project});

  final Map<String, dynamic> project;

  @override
  State<ProjectTeamScreen> createState() => _ProjectTeamScreenState();
}

class _ProjectTeamScreenState extends State<ProjectTeamScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/projects/${pick(widget.project, ['id'])}/members');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Project team',
      subtitle: pick(widget.project, ['title', 'name']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(title: 'No team members recorded');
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
                  ? pick(rows[index], ['user_name', 'name'], 'Member')
                  : '${pick(rows[index], ['first_name'])} ${pick(rows[index], ['last_name'])}'
                        .trim(),
              subtitle: pick(rows[index], [
                'role',
                'project_role',
              ], 'Contributor'),
              meta: pick(rows[index], ['status', 'membership_status']),
              icon: Icons.person_outline,
            ),
          );
        },
      ),
    );
  }
}

class ProjectWorkspaceScreen extends StatefulWidget {
  const ProjectWorkspaceScreen({super.key, required this.project});

  final Map<String, dynamic> project;

  @override
  State<ProjectWorkspaceScreen> createState() => _ProjectWorkspaceScreenState();
}

class _ProjectWorkspaceScreenState extends State<ProjectWorkspaceScreen> {
  String get _projectId => pick(widget.project, ['id']);
  late Future<List<Map<String, dynamic>>> _discussions;
  bool _innovating = false;

  @override
  void initState() {
    super.initState();
    _discussions = _list('/forums', {'project_id': _projectId});
  }

  Future<void> _innovate(
    String label,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    setState(() => _innovating = true);
    try {
      final result = ApiClient.asMap(
        await ApiClient.instance.post(path, body: body),
      );
      if (!mounted) return;
      final summary = pick(result, [
        'summary',
        'message',
        'status',
      ], 'Request completed.');
      showDialog<void>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: Text(label),
          content: Text(summary),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Done'),
            ),
          ],
        ),
      );
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _innovating = false);
    }
  }

  Future<void> _askIdeas() async {
    final domain = TextEditingController();
    final go = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Suggest project ideas'),
        content: TextField(
          controller: domain,
          autofocus: true,
          decoration: const InputDecoration(
            labelText: 'Domain or problem area',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Suggest'),
          ),
        ],
      ),
    );
    if (go != true || !mounted) return;
    await _innovate(
      'Project ideas',
      '/projects/ai/ideas',
      body: {'domain': domain.text.trim(), 'count': 5},
    );
  }

  Future<void> _referIncubation() async {
    final programme = TextEditingController();
    final rationale = TextEditingController();
    final go = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Refer to incubation'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: programme,
              autofocus: true,
              decoration: const InputDecoration(labelText: 'Programme name'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: rationale,
              minLines: 2,
              maxLines: 4,
              decoration: const InputDecoration(labelText: 'Rationale'),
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
            child: const Text('Refer'),
          ),
        ],
      ),
    );
    if (go != true || programme.text.trim().isEmpty || !mounted) return;
    await _innovate(
      'Incubation referral',
      '/projects/$_projectId/incubation',
      body: {
        'program_name': programme.text.trim(),
        'rationale': rationale.text.trim(),
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Workspace',
      subtitle: pick(widget.project, ['title', 'name']),
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _discussions,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          return ListView(
            padding: const EdgeInsets.fromLTRB(18, 10, 18, 30),
            children: [
              const SectionLabel('Discussions'),
              if (rows.isEmpty)
                const EmptyState(
                  title: 'No project discussions',
                  message: 'Team conversations will appear here.',
                )
              else
                for (final row in rows)
                  ListRow(
                    title: pick(row, ['title', 'name'], 'Discussion'),
                    subtitle: pick(row, ['description', 'body']),
                    meta: timeAgo(row['updated_at'] ?? row['created_at']),
                    onTap: () => SmartNavigator.pushNamed(
                      context,
                      Routes.discussion,
                      arguments: row,
                    ),
                  ),
              const SectionLabel('Workspace areas'),
              ListRow(
                title: 'Tasks',
                subtitle: 'Assignments and progress',
                icon: Icons.checklist_outlined,
                onTap: () => SmartNavigator.pushNamed(
                  context,
                  Routes.projectTasks,
                  arguments: widget.project,
                ),
              ),
              ListRow(
                title: 'Milestones',
                subtitle: 'Development stages',
                icon: Icons.flag_outlined,
                onTap: () => SmartNavigator.pushNamed(
                  context,
                  Routes.projectMilestones,
                  arguments: widget.project,
                ),
              ),
              ListRow(
                title: 'Files',
                subtitle: 'Project documents and versions',
                icon: Icons.folder_open_outlined,
                onTap: () =>
                    SmartNavigator.pushNamed(context, Routes.resources),
              ),
              const SectionLabel('Innovation assistance'),
              Text(
                'AI suggestions are optional drafts. Review and own everything you submit.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
              if (_innovating) const LoadingView(),
              ListRow(
                title: 'Suggest project ideas',
                subtitle:
                    'Generate starting points for the problem you are solving',
                icon: Icons.lightbulb_outline,
                onTap: _innovating ? null : _askIdeas,
              ),
              ListRow(
                title: 'Draft a project plan',
                subtitle: 'Task and milestone outline based on this project',
                icon: Icons.auto_awesome_outlined,
                onTap: _innovating
                    ? null
                    : () => _innovate(
                        'Project plan',
                        '/projects/$_projectId/ai/plan',
                      ),
              ),
              ListRow(
                title: 'Draft a presentation',
                subtitle: 'Pitch outline for review before publication',
                icon: Icons.slideshow_outlined,
                onTap: _innovating
                    ? null
                    : () => _innovate(
                        'Presentation draft',
                        '/projects/$_projectId/ai/presentation',
                      ),
              ),
              ListRow(
                title: 'Refer to incubation',
                subtitle: 'Hand a mature project to an incubation programme',
                icon: Icons.rocket_launch_outlined,
                onTap: _innovating ? null : _referIncubation,
              ),
            ],
          );
        },
      ),
    );
  }
}

class ProjectTasksScreen extends StatefulWidget {
  const ProjectTasksScreen({super.key, required this.project});

  final Map<String, dynamic> project;

  @override
  State<ProjectTasksScreen> createState() => _ProjectTasksScreenState();
}

class _ProjectTasksScreenState extends State<ProjectTasksScreen> {
  String get _projectId => pick(widget.project, ['id']);
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/projects/$_projectId/tasks');
  }

  Future<void> _complete(Map<String, dynamic> task) async {
    try {
      await ApiClient.instance.patch(
        '/project-tasks/${pick(task, ['id'])}',
        body: {'status': 'completed'},
      );
      if (!mounted) return;
      setState(() => _future = _list('/projects/$_projectId/tasks'));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _addTask() async {
    final title = TextEditingController();
    String priority = 'medium';
    final created = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('New task'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: title,
                autofocus: true,
                textCapitalization: TextCapitalization.sentences,
                decoration: const InputDecoration(labelText: 'Task title'),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: priority,
                items: const ['low', 'medium', 'high']
                    .map(
                      (value) =>
                          DropdownMenuItem(value: value, child: Text(value)),
                    )
                    .toList(),
                onChanged: (value) =>
                    setDialogState(() => priority = value ?? priority),
                decoration: const InputDecoration(labelText: 'Priority'),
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
              child: const Text('Add task'),
            ),
          ],
        ),
      ),
    );
    if (created != true || title.text.trim().isEmpty || !mounted) return;
    try {
      await ApiClient.instance.post(
        '/projects/$_projectId/tasks',
        body: {'title': title.text.trim(), 'priority': priority},
      );
      if (!mounted) return;
      setState(() => _future = _list('/projects/$_projectId/tasks'));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Tasks',
      subtitle: pick(widget.project, ['title', 'name']),
      floatingActionButton: FloatingActionButton(
        tooltip: 'Add task',
        onPressed: _addTask,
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
              title: 'No tasks assigned',
              message: 'Project tasks will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) {
              final task = rows[index];
              final complete = pick(task, ['status']) == 'completed';
              return ListRow(
                title: pick(task, ['title', 'name'], 'Task'),
                subtitle: pick(task, ['description']),
                meta: [
                  pick(task, ['priority']),
                  pick(task, ['due_date']),
                ].where((e) => e.isNotEmpty).join(' · '),
                trailing: IconButton(
                  tooltip: complete ? 'Completed' : 'Mark complete',
                  icon: Icon(
                    complete
                        ? Icons.check_circle
                        : Icons.radio_button_unchecked,
                    size: 20,
                  ),
                  onPressed: complete ? null : () => _complete(task),
                ),
              );
            },
          );
        },
      ),
    );
  }
}

class ProjectMilestonesScreen extends StatefulWidget {
  const ProjectMilestonesScreen({super.key, required this.project});

  final Map<String, dynamic> project;

  @override
  State<ProjectMilestonesScreen> createState() =>
      _ProjectMilestonesScreenState();
}

class _ProjectMilestonesScreenState extends State<ProjectMilestonesScreen> {
  String get _projectId => pick(widget.project, ['id']);
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/projects/$_projectId/milestones');
  }

  Future<void> _complete(Map<String, dynamic> milestone) async {
    try {
      await ApiClient.instance.post(
        '/project-milestones/${pick(milestone, ['id'])}/complete',
      );
      if (!mounted) return;
      setState(() => _future = _list('/projects/$_projectId/milestones'));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  Future<void> _addMilestone() async {
    final title = TextEditingController();
    final description = TextEditingController();
    final created = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('New milestone'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: title,
              autofocus: true,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Milestone title'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: description,
              minLines: 2,
              maxLines: 4,
              decoration: const InputDecoration(
                labelText: 'Expected deliverables',
              ),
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
            child: const Text('Add milestone'),
          ),
        ],
      ),
    );
    if (created != true || title.text.trim().isEmpty || !mounted) return;
    try {
      await ApiClient.instance.post(
        '/projects/$_projectId/milestones',
        body: {
          'title': title.text.trim(),
          'description': description.text.trim(),
        },
      );
      if (!mounted) return;
      setState(() => _future = _list('/projects/$_projectId/milestones'));
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Milestones',
      subtitle: pick(widget.project, ['title', 'name']),
      floatingActionButton: FloatingActionButton(
        tooltip: 'Add milestone',
        onPressed: _addMilestone,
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
              title: 'No milestones',
              message: 'Development stages will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) {
              final row = rows[index];
              return ListRow(
                title: pick(row, ['title', 'name'], 'Milestone'),
                subtitle: pick(row, ['description']),
                meta: [
                  pick(row, ['status']),
                  prettyDate(row['deadline']),
                ].where((e) => e.isNotEmpty).join(' · '),
                trailing: IconButton(
                  tooltip: 'Complete milestone',
                  icon: const Icon(Icons.flag_outlined, size: 20),
                  onPressed: () => _complete(row),
                ),
              );
            },
          );
        },
      ),
    );
  }
}

class ShowcaseScreen extends StatefulWidget {
  const ShowcaseScreen({super.key});

  @override
  State<ShowcaseScreen> createState() => _ShowcaseScreenState();
}

class _ShowcaseScreenState extends State<ShowcaseScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/showcase');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Project showcase',
      subtitle: 'Approved and published student work',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.storefront_outlined,
              title: 'No published projects',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title', 'name'], 'Project'),
              subtitle: pick(rows[index], ['short_description', 'description']),
              meta: [
                pick(rows[index], ['category']),
                pick(rows[index], ['institution_name']),
              ].where((e) => e.isNotEmpty).join(' · '),
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.projectDetail,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class PortfolioScreen extends StatefulWidget {
  const PortfolioScreen({super.key});

  @override
  State<PortfolioScreen> createState() => _PortfolioScreenState();
}

class _PortfolioScreenState extends State<PortfolioScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/portfolio/items');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'My portfolio',
      subtitle: 'Completed work and verified achievements',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.badge_outlined,
              title: 'Your portfolio is empty',
              message: 'Completed projects, awards and verified evidence will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title', 'name'], 'Portfolio item'),
              subtitle: pick(rows[index], ['description', 'summary']),
              meta: [
                pick(rows[index], ['item_type', 'type']),
                pick(rows[index], ['visibility']),
                rows[index]['verified'] == true ? 'Verified' : 'Self-declared',
              ].where((e) => e.isNotEmpty).join(' · '),
              icon: Icons.badge_outlined,
            ),
          );
        },
      ),
    );
  }
}
