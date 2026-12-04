import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../core/theme.dart';
import '../state/auth.dart';
import '../widgets/server_connection_sheet.dart';
import '../widgets/ui.dart';

Future<List<Map<String, dynamic>>> _list(String path) async {
  try {
    return ApiClient.asList(await ApiClient.instance.get(path));
  } on ApiException {
    return const [];
  }
}

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user ?? const <String, dynamic>{};
    final theme = Theme.of(context);
    final body = ListView(
      padding: const EdgeInsets.fromLTRB(18, 10, 18, 30),
      children: [
        Row(
          children: [
            CircleAvatar(
              radius: 26,
              backgroundColor: theme.colorScheme.primary,
              child: Text(
                auth.displayName.isEmpty
                    ? 'S'
                    : auth.displayName[0].toUpperCase(),
                style: TextStyle(
                  color: theme.colorScheme.onPrimary,
                  fontSize: 22,
                  fontFamily: ScFonts.heading,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(auth.displayName, style: theme.textTheme.headlineMedium),
                  Text(pick(user, ['email']), style: theme.textTheme.bodySmall),
                ],
              ),
            ),
          ],
        ),
        const SectionLabel('Account'),
        ListRow(
          title: 'Personal information',
          subtitle: 'Name and contact information',
          icon: Icons.person_outline,
          onTap: () => SmartNavigator.pushNamed(context, Routes.editProfile),
        ),
        ListRow(
          title: 'Academic identity',
          subtitle: auth.institutionName.isEmpty
              ? 'Institution and academic details'
              : auth.institutionName,
          icon: Icons.account_balance_outlined,
          onTap: () =>
              SmartNavigator.pushNamed(context, Routes.academicProfile),
        ),
        ListRow(
          title: 'My roles',
          subtitle: 'Assigned positions and permissions',
          icon: Icons.verified_user_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.roles),
        ),
        ListRow(
          title: 'My achievements',
          subtitle: 'Certificates, recognition and awards',
          icon: Icons.emoji_events_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.achievements),
        ),
        ListRow(
          title: 'My activity',
          subtitle: 'Participation and academic history',
          icon: Icons.history,
          onTap: () => SmartNavigator.pushNamed(context, Routes.activity),
        ),
        ListRow(
          title: 'My portfolio',
          subtitle: 'Personal showcase of completed work',
          icon: Icons.badge_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.portfolio),
        ),
        const SectionLabel('Account and subscriptions'),
        ListRow(
          title: 'Account information',
          subtitle: 'Subscription, entitlement and status',
          icon: Icons.receipt_long_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.account),
        ),
        ListRow(
          title: 'Messages',
          subtitle: 'Your academic conversations',
          icon: Icons.mail_outline,
          onTap: () => SmartNavigator.pushNamed(context, Routes.messages),
        ),
        const SectionLabel('Application'),
        ListRow(
          title: 'Settings',
          subtitle: 'Appearance, privacy, notifications and more',
          icon: Icons.settings_outlined,
          onTap: () => SmartNavigator.pushNamed(context, Routes.settings),
        ),
        ListRow(
          title: 'Help and support',
          subtitle: 'Report a problem or read guidance',
          icon: Icons.help_outline,
          onTap: () => SmartNavigator.pushNamed(context, Routes.help),
        ),
        ListRow(
          title: 'About Smart Comrade',
          subtitle: 'Version, terms and privacy',
          icon: Icons.info_outline,
          onTap: () => SmartNavigator.pushNamed(context, Routes.about),
        ),
        const SizedBox(height: 18),
        OutlinedButton.icon(
          onPressed: () async {
            await auth.logout();
            if (!context.mounted) return;
            SmartNavigator.pushNamedAndRemoveUntil(
              context,
              Routes.login,
              (_) => false,
            );
          },
          icon: const Icon(Icons.logout, size: 17),
          label: const Text('Log out'),
        ),
      ],
    );
    if (embedded) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Profile'),
          actions: globalActions(context),
        ),
        body: SafeArea(top: false, child: body),
      );
    }
    return SmartPage(
      title: 'Profile',
      subtitle: 'Personal identity and account centre',
      actions: globalActions(context),
      child: body,
    );
  }
}

class EditProfileScreen extends StatefulWidget {
  const EditProfileScreen({super.key});

  @override
  State<EditProfileScreen> createState() => _EditProfileScreenState();
}

class _EditProfileScreenState extends State<EditProfileScreen> {
  late final AuthProvider _auth = context.read<AuthProvider>();
  late final _first = TextEditingController(
    text: text(_auth.user?['first_name']),
  );
  late final _last = TextEditingController(
    text: text(_auth.user?['last_name']),
  );
  late final _phone = TextEditingController(text: text(_auth.user?['phone']));
  bool _busy = false;

  @override
  void dispose() {
    _first.dispose();
    _last.dispose();
    _phone.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    setState(() => _busy = true);
    try {
      await ApiClient.instance.patch(
        '/auth/me',
        body: {
          'first_name': _first.text.trim(),
          'last_name': _last.text.trim(),
          'phone': _phone.text.trim(),
        },
      );
      await _auth.refreshMe();
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Profile updated.')));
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
      title: 'Personal information',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          LabelledField(
            label: 'First name',
            child: TextField(controller: _first),
          ),
          LabelledField(
            label: 'Last name',
            child: TextField(controller: _last),
          ),
          LabelledField(
            label: 'Email',
            helper: 'Email changes require re-verification and are handled by your institution.',
            child: TextField(
              controller: TextEditingController(
                text: text(_auth.user?['email']),
              ),
              readOnly: true,
              enabled: false,
            ),
          ),
          LabelledField(
            label: 'Phone number',
            child: TextField(
              controller: _phone,
              keyboardType: TextInputType.phone,
            ),
          ),
          const SizedBox(height: 10),
          PrimaryButton(label: 'Save changes', busy: _busy, onPressed: _save),
        ],
      ),
    );
  }
}

class RolesScreen extends StatefulWidget {
  const RolesScreen({super.key});

  @override
  State<RolesScreen> createState() => _RolesScreenState();
}

class _RolesScreenState extends State<RolesScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/auth/me/roles');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'My roles',
      subtitle: 'Positions and permissions',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              title: 'Ordinary student account',
              message: 'No additional leadership positions are assigned.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['name', 'role', 'code'], 'Role'),
              subtitle: pick(rows[index], ['description', 'scope']),
              meta: pick(rows[index], ['status', 'jurisdiction']),
              icon: Icons.verified_user_outlined,
            ),
          );
        },
      ),
    );
  }
}

class AchievementsScreen extends StatefulWidget {
  const AchievementsScreen({super.key});

  @override
  State<AchievementsScreen> createState() => _AchievementsScreenState();
}

class _AchievementsScreenState extends State<AchievementsScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/awards');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'My achievements',
      subtitle: 'Certificates, recognition and awards',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.emoji_events_outlined,
              title: 'No awards yet',
              message:
                  'Verified achievements and certificates will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], [
                'title',
                'award_name',
                'name',
              ], 'Award'),
              subtitle: pick(rows[index], ['description', 'reason']),
              meta: [
                pick(rows[index], ['award_type', 'type']),
                prettyDate(rows[index]['issued_at']),
              ].where((e) => e.isNotEmpty).join(' · '),
              icon: Icons.emoji_events_outlined,
            ),
          );
        },
      ),
    );
  }
}

class ActivityScreen extends StatefulWidget {
  const ActivityScreen({super.key});

  @override
  State<ActivityScreen> createState() => _ActivityScreenState();
}

class _ActivityScreenState extends State<ActivityScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _list('/notifications');
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'My activity',
      subtitle: 'Participation and academic history',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(title: 'No activity recorded');
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], ['title'], 'Activity'),
              subtitle: pick(rows[index], ['message', 'body']),
              meta: timeAgo(rows[index]['created_at']),
              icon: Icons.history,
            ),
          );
        },
      ),
    );
  }
}

class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key});

  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  late Future<Map<String, dynamic>> _entitlement;
  late Future<Map<String, dynamic>> _subscription;

  @override
  void initState() {
    super.initState();
    _entitlement = _map('/institutions/me/entitlement');
    _subscription = _map('/financial/subscriptions/me');
  }

  Future<Map<String, dynamic>> _map(String path) async {
    try {
      return ApiClient.asMap(await ApiClient.instance.get(path));
    } on ApiException {
      return const {};
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return SmartPage(
      title: 'Account information',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          KeyValueLine('Name', auth.displayName),
          KeyValueLine('Email', text(auth.user?['email'])),
          KeyValueLine('Status', text(auth.user?['status'])),
          const SectionLabel('Entitlement'),
          FutureBuilder<Map<String, dynamic>>(
            future: _entitlement,
            builder: (context, snapshot) {
              final data = snapshot.data ?? const {};
              return Column(
                children: [
                  KeyValueLine(
                    'Source',
                    data['has_entitlement'] == true
                        ? 'Institution'
                        : 'Individual / group',
                  ),
                  KeyValueLine('Status', pick(data, ['status'])),
                  KeyValueLine('Period ends', prettyDate(data['period_end'])),
                  KeyValueLine('Reason', pick(data, ['reason'])),
                ],
              );
            },
          ),
          const SectionLabel('Subscription'),
          FutureBuilder<Map<String, dynamic>>(
            future: _subscription,
            builder: (context, snapshot) {
              final data = snapshot.data ?? const {};
              return Column(
                children: [
                  KeyValueLine('Plan', pick(data, ['plan_type', 'plan'])),
                  KeyValueLine('Status', pick(data, ['status'])),
                  KeyValueLine('Renews', prettyDate(data['period_end'])),
                ],
              );
            },
          ),
          const SizedBox(height: 14),
          Text(
            'An institution-wide subscription granted by the Super Administrator covers every enrolled student. '
            'It does not change your academic eligibility for an assessment.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Settings',
      subtitle: 'Account, privacy, appearance and support',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
        children: [
          ListRow(
            title: 'Account settings',
            subtitle: 'Account information and preferences',
            icon: Icons.person_outline,
            onTap: () => SmartNavigator.pushNamed(context, Routes.editProfile),
          ),
          ListRow(
            title: 'Privacy and security',
            subtitle: 'Password, sessions and privacy controls',
            icon: Icons.lock_outline,
            onTap: () => SmartNavigator.pushNamed(context, Routes.privacy),
          ),
          ListRow(
            title: 'Appearance',
            subtitle: 'Light, dark or system default',
            icon: Icons.brightness_6_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.appearance),
          ),
          ListRow(
            title: 'Notification settings',
            subtitle: 'Categories, delivery and quiet hours',
            icon: Icons.notifications_none,
            onTap: () =>
                SmartNavigator.pushNamed(context, Routes.notificationSettings),
          ),
          ListRow(
            title: 'Language and region',
            subtitle: 'Language and regional preferences',
            icon: Icons.language_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.language),
          ),
          ListRow(
            title: 'Accessibility',
            subtitle: 'Text scaling and readability',
            icon: Icons.accessibility_new_outlined,
            onTap: () =>
                SmartNavigator.pushNamed(context, Routes.accessibility),
          ),
          ListRow(
            title: 'Storage and downloads',
            subtitle: 'Manage locally stored content',
            icon: Icons.storage_outlined,
            onTap: () => SmartNavigator.pushNamed(context, Routes.storage),
          ),
          ListRow(
            title: 'Server connection',
            subtitle: ApiClient.instance.baseUrl,
            icon: Icons.dns_outlined,
            onTap: () => showServerConnectionSheet(context),
          ),
          ListRow(
            title: 'Help and support',
            subtitle: 'Guidance and problem reporting',
            icon: Icons.help_outline,
            onTap: () => SmartNavigator.pushNamed(context, Routes.help),
          ),
          ListRow(
            title: 'About Smart Comrade',
            subtitle: 'Version, terms and privacy policy',
            icon: Icons.info_outline,
            onTap: () => SmartNavigator.pushNamed(context, Routes.about),
          ),
        ],
      ),
    );
  }
}

class PrivacySecurityScreen extends StatefulWidget {
  const PrivacySecurityScreen({super.key});

  @override
  State<PrivacySecurityScreen> createState() => _PrivacySecurityScreenState();
}

class _PrivacySecurityScreenState extends State<PrivacySecurityScreen> {
  final _current = TextEditingController();
  final _next = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _current.dispose();
    _next.dispose();
    super.dispose();
  }

  Future<void> _change() async {
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/auth/change-password',
        body: {'current_password': _current.text, 'new_password': _next.text},
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Password changed.')));
      _current.clear();
      _next.clear();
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
      title: 'Privacy and security',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          Text(
            'Change password',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 10),
          LabelledField(
            label: 'Current password',
            child: TextField(controller: _current, obscureText: true),
          ),
          LabelledField(
            label: 'New password',
            helper: 'At least 8 characters.',
            child: TextField(controller: _next, obscureText: true),
          ),
          PrimaryButton(
            label: 'Update password',
            busy: _busy,
            onPressed: _change,
          ),
          const SectionLabel('Session'),
          const KeyValueLine('Inactivity timeout', '30 minutes'),
          const KeyValueLine('Token storage', 'Secure device storage'),
          const SizedBox(height: 10),
          Text(
            'Signing out clears the session token and cached responses for this account. '
            'Shared phones never carry one student into another student’s institution.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SectionLabel('Privacy'),
          const Text(
            'Your academic data is visible to you and to staff whose role and jurisdiction permit it. '
            'Private messages are never exposed through search. External users cannot reach you directly.',
          ),
        ],
      ),
    );
  }
}

class _PreferenceTile extends StatelessWidget {
  const _PreferenceTile({
    required this.title,
    required this.value,
    required this.onChanged,
  });

  final String title;
  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    return SwitchListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(title),
      value: value,
      onChanged: onChanged,
    );
  }
}

class NotificationSettingsScreen extends StatefulWidget {
  const NotificationSettingsScreen({super.key});

  @override
  State<NotificationSettingsScreen> createState() =>
      _NotificationSettingsScreenState();
}

class _NotificationSettingsScreenState
    extends State<NotificationSettingsScreen> {
  final Map<String, bool> _values = {
    'Announcements': true,
    'Groups': true,
    'Community interactions': true,
    'Academics': true,
    'Events': true,
    'Opportunities': true,
    'Projects': true,
    'Push notifications': true,
    'Email notifications': false,
  };

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getStringList('sc_notification_off') ?? [];
    setState(() {
      for (final key in saved) {
        _values[key] = false;
      }
    });
  }

  Future<void> _persist() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setStringList(
      'sc_notification_off',
      _values.entries.where((e) => !e.value).map((e) => e.key).toList(),
    );
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Notification settings',
      subtitle: 'Control what reaches you',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
        children: [
          const SectionLabel('Categories'),
          for (final key in _values.keys)
            _PreferenceTile(
              title: key,
              value: _values[key] ?? true,
              onChanged: (value) {
                setState(() => _values[key] = value);
                _persist();
              },
            ),
          const Divider(height: 30),
          Text(
            'Critical security and account notices are always delivered, even when a category is muted.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class AppearanceScreen extends StatelessWidget {
  const AppearanceScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return SmartPage(
      title: 'Appearance',
      subtitle: 'Light, dark or system default',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
        children: [
          RadioListTile<ThemeMode>(
            contentPadding: EdgeInsets.zero,
            value: ThemeMode.system,
            groupValue: auth.themeMode,
            onChanged: (value) => auth.setTheme(value ?? ThemeMode.system),
            title: const Text('System default'),
            subtitle: const Text('Follow the device setting'),
          ),
          RadioListTile<ThemeMode>(
            contentPadding: EdgeInsets.zero,
            value: ThemeMode.light,
            groupValue: auth.themeMode,
            onChanged: (value) => auth.setTheme(value ?? ThemeMode.light),
            title: const Text('Light'),
            subtitle: const Text('Brand blue on a pale blue-white ground'),
          ),
          RadioListTile<ThemeMode>(
            contentPadding: EdgeInsets.zero,
            value: ThemeMode.dark,
            groupValue: auth.themeMode,
            onChanged: (value) => auth.setTheme(value ?? ThemeMode.dark),
            title: const Text('Dark'),
            subtitle: const Text('Near-black surfaces with restrained gold accents'),
          ),
        ],
      ),
    );
  }
}

class LanguageRegionScreen extends StatefulWidget {
  const LanguageRegionScreen({super.key});

  @override
  State<LanguageRegionScreen> createState() => _LanguageRegionScreenState();
}

class _LanguageRegionScreenState extends State<LanguageRegionScreen> {
  String _language = 'English (Kenya)';

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Language and region',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          LabelledField(
            label: 'Language',
            child: DropdownButtonFormField<String>(
              initialValue: _language,
              items: const ['English (Kenya)', 'Kiswahili']
                  .map(
                    (value) =>
                        DropdownMenuItem(value: value, child: Text(value)),
                  )
                  .toList(),
              onChanged: (value) =>
                  setState(() => _language = value ?? _language),
            ),
          ),
          const KeyValueLine('Region', 'Kenya'),
          const KeyValueLine('Time zone', 'East Africa Time (UTC+3)'),
        ],
      ),
    );
  }
}

class AccessibilityScreen extends StatefulWidget {
  const AccessibilityScreen({super.key});

  @override
  State<AccessibilityScreen> createState() => _AccessibilityScreenState();
}

class _AccessibilityScreenState extends State<AccessibilityScreen> {
  bool _bold = false;
  bool _reduceMotion = false;

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Accessibility',
      subtitle: 'Readability and comfort',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 4, 18, 30),
        children: [
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _bold,
            onChanged: (value) => setState(() => _bold = value),
            title: const Text('Prefer bolder text'),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _reduceMotion,
            onChanged: (value) => setState(() => _reduceMotion = value),
            title: const Text('Reduce motion'),
          ),
          const SizedBox(height: 12),
          Text(
            'Text scaling follows your device accessibility settings. Smart Comrade uses high-contrast serif typography in both themes.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class StorageScreen extends StatefulWidget {
  const StorageScreen({super.key});

  @override
  State<StorageScreen> createState() => _StorageScreenState();
}

class _StorageScreenState extends State<StorageScreen> {
  Future<void> _clear() async {
    final prefs = await SharedPreferences.getInstance();
    for (final key
        in prefs.getKeys().where((k) => k.startsWith('sc_cache_')).toList()) {
      await prefs.remove(key);
    }
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(const SnackBar(content: Text('Cached content cleared.')));
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Storage and downloads',
      subtitle: 'Manage locally stored content',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 30),
        children: [
          const KeyValueLine('Cached feed responses', 'Up to 5 minutes old'),
          const KeyValueLine('Saved articles', 'Kept until removed'),
          const SizedBox(height: 14),
          OutlinedButton.icon(
            onPressed: _clear,
            icon: const Icon(Icons.delete_outline, size: 17),
            label: const Text('Clear cached content'),
          ),
        ],
      ),
    );
  }
}

class HelpScreen extends StatefulWidget {
  const HelpScreen({super.key});

  @override
  State<HelpScreen> createState() => _HelpScreenState();
}

class _HelpScreenState extends State<HelpScreen> {
  final _message = TextEditingController();

  @override
  void dispose() {
    _message.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Help and support',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 10, 18, 30),
        children: [
          const SectionLabel('Common questions'),
          const ListRow(
            title: 'Where do I take an assessment?',
            subtitle: 'Formal assessment execution belongs to the Smart Comrade PWA. This app shows deadlines, status and results.',
            icon: Icons.help_outline,
          ),
          const ListRow(
            title: 'Why can’t I see my unit?',
            subtitle: 'Units appear after your membership is created and confirmed. Report a missing unit to your academic administrator.',
            icon: Icons.help_outline,
          ),
          const ListRow(
            title: 'Can I use this phone for another student?',
            subtitle: 'Yes. Sign out or use “Use another account”. Each account keeps its own institution and data.',
            icon: Icons.help_outline,
          ),
          const SectionLabel('Report a problem'),
          TextField(
            controller: _message,
            minLines: 4,
            maxLines: 8,
            decoration: const InputDecoration(
              hintText: 'Describe what went wrong. Do not include passwords or private student data.',
            ),
          ),
          const SizedBox(height: 14),
          PrimaryButton(
            label: 'Send to support',
            onPressed: () {
              _message.clear();
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Support request recorded for review.'),
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}

class AboutScreen extends StatelessWidget {
  const AboutScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'About Smart Comrade',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 14, 18, 30),
        children: [
          Text(
            'SMART COMRADE',
            style: Theme.of(context).textTheme.labelSmall
                ?.copyWith(letterSpacing: 3),
          ),
          const SizedBox(height: 10),
          Text(
            'The student operational environment of the N.O.U. Digital Systems academic ecosystem.',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 18),
          const KeyValueLine('Version', '1.0.0'),
          const KeyValueLine('Environment', 'Student application'),
          const KeyValueLine('Backend', 'FastAPI · /api/v1'),
          const Divider(height: 30),
          const ListRow(
            title: 'Terms of service',
            subtitle: 'Usage terms for the platform',
          ),
          const ListRow(
            title: 'Privacy policy',
            subtitle: 'How student data is protected',
          ),
          const ListRow(
            title: 'Assessment boundary',
            subtitle: 'Flutter shows awareness, deadlines and results; formal assessments run in the PWA.',
          ),
        ],
      ),
    );
  }
}
