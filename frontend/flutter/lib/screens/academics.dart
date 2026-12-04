import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import 'package:provider/provider.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../state/auth.dart';
import '../widgets/ui.dart';

Future<List<Map<String, dynamic>>> _getList(
  String path, [
  Map<String, dynamic>? query,
]) async {
  try {
    return ApiClient.asList(await ApiClient.instance.get(path, query: query));
  } on ApiException {
    return const [];
  }
}

Future<Map<String, dynamic>> _getMap(String path) async {
  try {
    return ApiClient.asMap(await ApiClient.instance.get(path));
  } on ApiException {
    return const {};
  }
}

class AcademicsScreen extends StatelessWidget {
  const AcademicsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user ?? const <String, dynamic>{};
    final programme = pick(user, ['course_name', 'programme_name', 'course']);
    final year = pick(user, ['academic_year_name', 'year_level', 'year']);
    final body = ListView(
      padding: const EdgeInsets.fromLTRB(18, 10, 18, 30),
      children: [
        const SectionLabel('Academic profile'),
        ListRow(
          title: auth.institutionName.isEmpty
              ? 'Your institution'
              : auth.institutionName,
          subtitle: [programme, year].where((e) => e.isNotEmpty).join(' · '),
          icon: Icons.account_balance_outlined,
          onTap: () =>
              SmartNavigator.pushNamed(context, Routes.academicProfile),
        ),
        const SectionLabel('Your academic space'),
        ListRow(
          title: 'My Units',
          subtitle: 'Registered units and unit information',
          icon: Icons.menu_book_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.units),
        ),
        ListRow(
          title: 'Timetable',
          subtitle: 'Lectures, practicals and study blocks',
          icon: Icons.calendar_today_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.timetable),
        ),
        ListRow(
          title: 'Learning resources',
          subtitle: 'Notes, documents and shared materials',
          icon: Icons.folder_open_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.resources),
        ),
        ListRow(
          title: 'Academic calendar',
          subtitle: 'Semester dates and important academic dates',
          icon: Icons.event_available_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.calendar),
        ),
        ListRow(
          title: 'Academic updates',
          subtitle: 'Notices from your institution and school',
          icon: Icons.campaign_outlined,
          onTap: () =>
              SmartNavigator.pushNamed(context, Routes.academicUpdates),
        ),
        ListRow(
          title: 'Assessments',
          subtitle: 'Availability, deadlines, results and history',
          icon: Icons.assignment_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.assessments),
        ),
        const SectionLabel('Coordination'),
        ListRow(
          title: 'Unit representatives',
          subtitle: 'Coordination and unit-level support',
          icon: Icons.record_voice_over_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.unitAdmin),
        ),
        ListRow(
          title: 'Productivity',
          subtitle: 'Study plans, tasks and catch-up',
          icon: Icons.timer_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.leadership),
        ),
      ],
    );
    if (embedded) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Academics'),
          actions: globalActions(context),
        ),
        body: SafeArea(top: false, child: body),
      );
    }
    return SmartPage(
      title: 'Academics',
      subtitle: 'Your academic management centre',
      actions: globalActions(context),
      child: body,
    );
  }
}

class AcademicProfileScreen extends StatefulWidget {
  const AcademicProfileScreen({super.key});

  @override
  State<AcademicProfileScreen> createState() => _AcademicProfileScreenState();
}

class _AcademicProfileScreenState extends State<AcademicProfileScreen> {
  late Future<Map<String, dynamic>> _me;
  late Future<Map<String, dynamic>> _entitlement;

  @override
  void initState() {
    super.initState();
    _me = _getMap('/auth/me');
    _entitlement = _getMap('/institutions/me/entitlement');
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return SmartPage(
      title: 'Academic profile',
      child: FutureBuilder<Map<String, dynamic>>(
        future: _me,
        builder: (context, snapshot) {
          final user = snapshot.data?.isNotEmpty == true
              ? snapshot.data!
              : (auth.user ?? const <String, dynamic>{});
          return ListView(
            padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
            children: [
              Text(
                auth.displayName,
                style: Theme.of(context).textTheme.displaySmall,
              ),
              const SizedBox(height: 4),
              Text(
                pick(user, ['email']),
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const Divider(height: 28),
              KeyValueLine(
                'Institution',
                pick(user, ['institution_name']) == ''
                    ? auth.institutionName
                    : pick(user, ['institution_name']),
              ),
              KeyValueLine(
                'School',
                pick(user, ['school_name', 'faculty_name']),
              ),
              KeyValueLine(
                'Programme',
                pick(user, ['course_name', 'programme_name']),
              ),
              KeyValueLine(
                'Year',
                pick(user, ['year_level', 'academic_year_name']),
              ),
              KeyValueLine('Semester', pick(user, ['semester_name'])),
              KeyValueLine(
                'Registration no.',
                pick(user, [
                  'registration_number',
                  'student_registration_number',
                ]),
              ),
              KeyValueLine(
                'Account status',
                pick(user, ['status', 'account_status']),
              ),
              const SectionLabel('Entitlement'),
              FutureBuilder<Map<String, dynamic>>(
                future: _entitlement,
                builder: (context, entitlement) {
                  final data = entitlement.data ?? const {};
                  return Column(
                    children: [
                      KeyValueLine(
                        'Coverage',
                        data['has_entitlement'] == true
                            ? 'Institution subscription'
                            : 'Individual / group subscription',
                      ),
                      KeyValueLine('Status', pick(data, ['status'])),
                      KeyValueLine(
                        'Period ends',
                        prettyDate(data['period_end']),
                      ),
                      KeyValueLine('Reason', pick(data, ['reason'])),
                    ],
                  );
                },
              ),
            ],
          );
        },
      ),
    );
  }
}

class InstitutionScreen extends StatelessWidget {
  const InstitutionScreen({super.key, this.institution = const {}});

  final Map<String, dynamic> institution;

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: pick(institution, ['name'], 'Institution'),
      subtitle: 'Institution information',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Text(
            pick(institution, ['name'], 'Institution'),
            style: Theme.of(context).textTheme.headlineLarge,
          ),
          const SizedBox(height: 8),
          Text(
            pick(institution, [
              'description',
              'summary',
            ], 'Approved Smart Comrade institution.'),
            style: Theme.of(context).textTheme.bodyLarge,
          ),
          const Divider(height: 28),
          KeyValueLine('Type', pick(institution, ['institution_type', 'type'])),
          KeyValueLine('Campus role', pick(institution, ['campus_role'])),
          KeyValueLine('County', pick(institution, ['county_name'])),
          KeyValueLine('Region', pick(institution, ['region_name'])),
          KeyValueLine(
            'Verification',
            pick(institution, ['verification_status', 'status']),
          ),
        ],
      ),
    );
  }
}

class SchoolScreen extends StatelessWidget {
  const SchoolScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final user =
        context.watch<AuthProvider>().user ?? const <String, dynamic>{};
    return SmartPage(
      title: 'My school',
      subtitle: pick(user, ['school_name', 'faculty_name']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          KeyValueLine(
            'School / Faculty',
            pick(user, ['school_name', 'faculty_name']),
          ),
          KeyValueLine('Department', pick(user, ['department_name'])),
          KeyValueLine('Institution', pick(user, ['institution_name'])),
          const SizedBox(height: 16),
          Text(
            'School-specific academic information and representatives are managed by your institution.',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      ),
    );
  }
}

class ProgrammeScreen extends StatelessWidget {
  const ProgrammeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final user =
        context.watch<AuthProvider>().user ?? const <String, dynamic>{};
    return SmartPage(
      title: 'My programme',
      subtitle: pick(user, ['course_name', 'programme_name']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          KeyValueLine(
            'Programme',
            pick(user, ['course_name', 'programme_name']),
          ),
          KeyValueLine('Course code', pick(user, ['course_code'])),
          KeyValueLine('Combination', pick(user, ['combination_name'])),
          KeyValueLine('Year level', pick(user, ['year_level', 'year'])),
          KeyValueLine('Semester', pick(user, ['semester_name'])),
        ],
      ),
    );
  }
}

class UnitsScreen extends StatefulWidget {
  const UnitsScreen({super.key});

  @override
  State<UnitsScreen> createState() => _UnitsScreenState();
}

class _UnitsScreenState extends State<UnitsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _loaded();
  }

  Future<List<Map<String, dynamic>>> _loaded() async {
    final memberships = await _getList('/academic/unit-memberships');
    if (memberships.isNotEmpty) return memberships;
    return _getList('/unit-offerings');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'My units',
      subtitle: 'Registered units this semester',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.menu_book_outlined,
              title: 'No units on record',
              message: 'Your registered units will appear once your membership is confirmed.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) {
              final unit = rows[index];
              return ListRow(
                title: pick(unit, [
                  'unit_code',
                  'code',
                  'unit_name',
                  'name',
                ], 'Academic unit'),
                subtitle: pick(unit, ['unit_name', 'name', 'lecturer_name']),
                meta: [
                  pick(unit, ['confirmation_status', 'status']),
                  pick(unit, ['semester_name']),
                ].where((e) => e.isNotEmpty).join(' · '),
                icon: Icons.book_outlined,
                onTap: () => SmartNavigator.pushNamed(
                  context,
                  Routes.unitDetail,
                  arguments: unit,
                ),
              );
            },
          );
        },
      ),
    );
  }
}

class UnitDetailScreen extends StatefulWidget {
  const UnitDetailScreen({super.key, required this.unit});

  final Map<String, dynamic> unit;

  @override
  State<UnitDetailScreen> createState() => _UnitDetailScreenState();
}

class _UnitDetailScreenState extends State<UnitDetailScreen> {
  late Future<List<Map<String, dynamic>>> _resources;

  @override
  void initState() {
    super.initState();
    final id = pick(widget.unit, ['unit_offering_id', 'id']);
    _resources = _getList('/files', {'unit_id': id});
  }

  @override
  Widget build(BuildContext context) {
    final unit = widget.unit;
    final lecturer = pick(unit, ['lecturer_name', 'instructor_name']);
    return SmartPage(
      title: pick(unit, ['unit_code', 'code', 'unit_name', 'name'], 'Unit'),
      subtitle: pick(unit, ['unit_name', 'name']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          KeyValueLine('Unit code', pick(unit, ['unit_code', 'code'])),
          KeyValueLine('Semester', pick(unit, ['semester_name'])),
          KeyValueLine(
            'Confirmation',
            pick(unit, ['confirmation_status', 'status']),
          ),
          KeyValueLine(
            'Unit lecturer',
            lecturer.isEmpty ? 'Not yet assigned' : lecturer,
          ),
          const SectionLabel('Learning materials'),
          FutureBuilder<List<Map<String, dynamic>>>(
            future: _resources,
            builder: (context, snapshot) {
              final rows = snapshot.data ?? const [];
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Padding(
                  padding: EdgeInsets.all(12),
                  child: LinearProgressIndicator(),
                );
              }
              if (rows.isEmpty) {
                return const EmptyState(
                  icon: Icons.folder_open_outlined,
                  title: 'No materials published',
                  message: 'Notes uploaded by your lecturer will appear here.',
                );
              }
              return Column(
                children: [
                  for (final resource in rows)
                    ListRow(
                      title: pick(resource, [
                        'name',
                        'title',
                        'file_name',
                      ], 'Material'),
                      subtitle: pick(resource, ['category', 'mime_type']),
                      icon: Icons.description_outlined,
                      onTap: () => SmartNavigator.pushNamed(
                        context,
                        Routes.resourceViewer,
                        arguments: resource,
                      ),
                    ),
                ],
              );
            },
          ),
          const SectionLabel('Unit workspace'),
          ListRow(
            title: 'Unit discussions',
            subtitle: 'Questions and academic conversations',
            icon: Icons.forum_outlined,
            onTap: () => SmartNavigator.pushNamed(
              context,
              Routes.groupDiscussions,
              arguments: unit,
            ),
          ),
          ListRow(
            title: 'Contact lecturer',
            subtitle: 'Authorized academic communication',
            icon: Icons.mail_outline,
            onTap: () => SmartNavigator.pushNamed(context, Routes.messages),
          ),
        ],
      ),
    );
  }
}

class TimetableScreen extends StatefulWidget {
  const TimetableScreen({super.key});

  @override
  State<TimetableScreen> createState() => _TimetableScreenState();
}

class _TimetableScreenState extends State<TimetableScreen> {
  late Future<Map<String, dynamic>> _week;

  @override
  void initState() {
    super.initState();
    _week = _getMap('/productivity/week');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Timetable',
      subtitle: 'Your merged academic week',
      child: FutureBuilder<Map<String, dynamic>>(
        future: _week,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final data = snapshot.data ?? const {};
          final entries = ApiClient.asList(
            data['items'] ?? data['days'] ?? data['schedule'] ?? data,
          );
          if (entries.isEmpty) {
            return const EmptyState(
              icon: Icons.calendar_today_outlined,
              title: 'No timetable entries',
              message: 'Lectures, practicals and confirmed study blocks will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: entries.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(entries[index], [
                'title',
                'name',
                'unit_name',
              ], 'Session'),
              subtitle: pick(entries[index], [
                'description',
                'venue',
                'location',
                'category',
              ]),
              meta: prettyDate(
                entries[index]['start_at'] ?? entries[index]['start'],
                withTime: true,
              ),
              icon: Icons.schedule_outlined,
            ),
          );
        },
      ),
    );
  }
}

class ResourcesScreen extends StatefulWidget {
  const ResourcesScreen({super.key});

  @override
  State<ResourcesScreen> createState() => _ResourcesScreenState();
}

class _ResourcesScreenState extends State<ResourcesScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _getList('/files');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Learning resources',
      subtitle: 'Notes, documents and shared materials',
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
              title: 'No resources available',
              message: 'Materials shared with your units and groups will appear here.',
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

class ResourceViewerScreen extends StatelessWidget {
  const ResourceViewerScreen({super.key, required this.resource});

  final Map<String, dynamic> resource;

  @override
  Widget build(BuildContext context) {
    final url = pick(resource, ['url', 'download_url', 'file_url']);
    return SmartPage(
      title: pick(resource, ['name', 'title', 'file_name'], 'Resource'),
      subtitle: pick(resource, ['category', 'mime_type']),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          KeyValueLine('Type', pick(resource, ['mime_type', 'file_type'])),
          KeyValueLine('Size', pick(resource, ['size', 'file_size'])),
          KeyValueLine('Uploaded', prettyDate(resource['created_at'])),
          KeyValueLine('Source', pick(resource, ['scope', 'source'])),
          if (url.isNotEmpty) ...[
            const SizedBox(height: 14),
            SelectableText(url, style: Theme.of(context).textTheme.bodyMedium),
          ],
          const SizedBox(height: 18),
          Text(
            'Resources are available only while you hold the academic relationship that grants access.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class AcademicCalendarScreen extends StatefulWidget {
  const AcademicCalendarScreen({super.key});

  @override
  State<AcademicCalendarScreen> createState() => _AcademicCalendarScreenState();
}

class _AcademicCalendarScreenState extends State<AcademicCalendarScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _getList('/academic/semesters');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Academic calendar',
      subtitle: 'Semester dates and academic periods',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              title: 'No calendar records',
              message: 'Academic periods are published by your institution.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['name', 'title'], 'Semester'),
              subtitle:
                  '${prettyDate(rows[index]['start_date'])} — ${prettyDate(rows[index]['end_date'])}',
              meta: pick(rows[index], ['status']),
              icon: Icons.date_range_outlined,
            ),
          );
        },
      ),
    );
  }
}

class AcademicUpdatesScreen extends StatefulWidget {
  const AcademicUpdatesScreen({super.key});

  @override
  State<AcademicUpdatesScreen> createState() => _AcademicUpdatesScreenState();
}

class _AcademicUpdatesScreenState extends State<AcademicUpdatesScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _getList('/announcements', {'category': 'academic'});
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Academic updates',
      subtitle: 'Notices from your institution and school',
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
              title: 'No academic notices',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], [
                'title',
                'headline',
              ], 'Academic notice'),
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

class AssessmentsScreen extends StatefulWidget {
  const AssessmentsScreen({super.key});

  @override
  State<AssessmentsScreen> createState() => _AssessmentsScreenState();
}

class _AssessmentsScreenState extends State<AssessmentsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _getList('/me/assessments');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Assessments',
      subtitle: 'Awareness, deadlines and results',
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 4, 18, 8),
            child: Text(
              'Formal assessment execution takes place in the Smart Comrade PWA. '
              'This application shows what is available, what is due, and your results.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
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
                    icon: Icons.assignment_outlined,
                    title: 'No assessments available',
                    message: 'Assessments published for your units will appear here.',
                  );
                }
                return ListView.separated(
                  padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
                  itemCount: rows.length,
                  separatorBuilder: (_, _) => const Divider(),
                  itemBuilder: (context, index) => ListRow(
                    title: pick(rows[index], ['title', 'name'], 'Assessment'),
                    subtitle: pick(rows[index], [
                      'description',
                      'assessment_type',
                      'type',
                    ]),
                    meta: [
                      pick(rows[index], ['status', 'result_status']),
                      prettyDate(
                        rows[index]['deadline'] ?? rows[index]['closes_at'],
                        withTime: true,
                      ),
                    ].where((e) => e.isNotEmpty).join(' · '),
                    icon: Icons.assignment_outlined,
                    onTap: () => SmartNavigator.pushNamed(
                      context,
                      Routes.assessmentSummary,
                      arguments: rows[index],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class AssessmentSummaryScreen extends StatefulWidget {
  const AssessmentSummaryScreen({super.key, required this.assessment});

  final Map<String, dynamic> assessment;

  @override
  State<AssessmentSummaryScreen> createState() =>
      _AssessmentSummaryScreenState();
}

class _AssessmentSummaryScreenState extends State<AssessmentSummaryScreen> {
  late Future<Map<String, dynamic>> _summary;

  @override
  void initState() {
    super.initState();
    final id = pick(widget.assessment, ['id', 'assessment_id']);
    _summary = id.isEmpty
        ? Future.value(const {})
        : _getMap('/me/assessments/$id/summary');
  }

  @override
  Widget build(BuildContext context) {
    final item = widget.assessment;
    return SmartPage(
      title: pick(item, ['title', 'name'], 'Assessment'),
      subtitle: pick(item, ['assessment_type', 'type']),
      child: FutureBuilder<Map<String, dynamic>>(
        future: _summary,
        builder: (context, snapshot) {
          final data = snapshot.data ?? const {};
          return ListView(
            padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
            children: [
              KeyValueLine(
                'Status',
                pick(data, ['status']) == ''
                    ? pick(item, ['status'])
                    : pick(data, ['status']),
              ),
              KeyValueLine(
                'Deadline',
                prettyDate(
                  item['deadline'] ?? item['closes_at'],
                  withTime: true,
                ),
              ),
              KeyValueLine(
                'Questions',
                pick(data, ['question_count', 'total_questions']),
              ),
              KeyValueLine(
                'Your score',
                pick(data, ['score', 'result', 'percentage']),
              ),
              KeyValueLine(
                'Submission',
                pick(data, ['submission_status', 'attempt_status']),
              ),
              const Divider(height: 28),
              Text(
                pick(item, [
                  'description',
                  'instructions',
                ], 'No instructions supplied.'),
                style: Theme.of(context).textTheme.bodyLarge,
              ),
              const SizedBox(height: 16),
              Text(
                'Open the PWA to take a formal assessment. Results shown here are read-only.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          );
        },
      ),
    );
  }
}
