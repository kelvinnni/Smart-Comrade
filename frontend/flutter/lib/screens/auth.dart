import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/routing/smart_navigator.dart';

import 'package:provider/provider.dart';

import '../core/api.dart';
import '../core/config/app_config.dart';
import '../core/routes.dart';
import '../core/theme.dart';
import '../state/auth.dart';
import '../widgets/ui.dart';
import '../widgets/login_brand_header.dart';
import '../widgets/institution_logo.dart';

/// Holds the personal details while the student moves between registration
/// steps. Academic selections live in the institution step.
class RegistrationDraft {
  static final Map<String, dynamic> profile = <String, dynamic>{};
  static void reset() => profile.clear();
}

class _AuthFrame extends StatelessWidget {
  const _AuthFrame({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final palette = ScPalette.of(context);
    return Scaffold(
      backgroundColor: palette.background,
      body: Stack(
        fit: StackFit.expand,
        children: [
          Image.asset(
            'assets/images/jooust1.jpeg',
            fit: BoxFit.cover,
            semanticLabel: 'Campus background',
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
          ColoredBox(color: palette.background.withValues(alpha: 0.92)),
          SafeArea(
        child: Column(
          children: [
            Container(
              padding: const EdgeInsets.fromLTRB(22, 12, 22, 10),
              decoration: BoxDecoration(
                border: Border(
                  bottom: BorderSide(color: palette.accent, width: 2),
                ),
              ),
              child: Row(
                children: [
                  IconButton(
                    padding: EdgeInsets.zero,
                    alignment: Alignment.centerLeft,
                    icon: const Icon(Icons.arrow_back, size: 20),
                    onPressed: () => SmartNavigator.maybePop(context),
                  ),
                  Text(
                    'SMART COMRADE',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      letterSpacing: 2.2,
                      color: palette.heading,
                    ),
                  ),
                  const Spacer(),
                  Text(
                    'STUDENT',
                    style: Theme.of(context).textTheme.labelSmall?.copyWith(
                      color: palette.accent,
                      letterSpacing: 1.8,
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(22, 16, 22, 36),
                child: child,
              ),
            ),
          ],
        ),
          ),
        ],
      ),
    );
  }
}

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final auth = context.read<AuthProvider>();
      SmartNavigator.pushReplacementNamed(
        context,
        auth.isAuthenticated ? Routes.shell : Routes.welcome,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final palette = ScPalette.of(context);
    return Scaffold(
      backgroundColor: palette.background,
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'SMART COMRADE',
              style: Theme.of(context).textTheme.headlineLarge?.copyWith(
                letterSpacing: 3,
                color: palette.heading,
              ),
            ),
            const SizedBox(height: 18),
            const SizedBox(
              width: 22,
              height: 22,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
          ],
        ),
      ),
    );
  }
}

/// The approved Smart Comrade welcome page.
///
/// One vertical editorial flow: identity, headline, a single community image,
/// open benefit rows and a concluding brand band. No feature-card grid.
class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  static const _benefits = <(IconData, String, String)>[
    (
      Icons.menu_book_outlined,
      'Your units, without the guesswork',
      'Registered units, timetables, resources and unit conversations in one academic record.',
    ),
    (
      Icons.groups_outlined,
      'Groups that work like your campus',
      'Class groups, study circles and society teams with real membership and shared work.',
    ),
    (
      Icons.workspaces_outline,
      'Projects that become a portfolio',
      'Team projects, tasks, milestones and verified contributions you can carry forward.',
    ),
    (
      Icons.verified_outlined,
      'A verified student identity',
      'Your institution is bound to your account, so the community you see is genuinely your own.',
    ),
  ];

  Future<void> _openPwa(BuildContext context) async {
    final uri = Uri.tryParse(AppConfig.pwaUrl);
    var opened = false;
    if (uri != null) {
      opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
    if (!context.mounted || opened) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text(
          'Open the Smart Comrade PWA in a browser to continue as a lecturer, alumnus or professional.',
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final palette = ScPalette.of(context);
    return Scaffold(
      body: Stack(
        fit: StackFit.expand,
        children: [
          Image.asset(
            'assets/images/jooust1.jpeg',
            fit: BoxFit.cover,
            semanticLabel: 'Campus background',
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
          // Keeps the editorial text readable against the photograph, matching
          // the PWA landing page treatment.
          ColoredBox(color: palette.background.withValues(alpha: 0.94)),
          SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 720),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(22, 18, 22, 32),
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'SMART COMRADE',
                            style: theme.textTheme.titleSmall?.copyWith(
                              letterSpacing: 3,
                              color: palette.heading,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            AppConfig.productOwner,
                            style: theme.textTheme.bodySmall?.copyWith(
                              letterSpacing: 0.4,
                            ),
                          ),
                        ],
                      ),
                    ),
                    TextButton(
                      onPressed: () =>
                          SmartNavigator.pushNamed(context, Routes.login),
                      child: const Text('Student login'),
                    ),
                  ],
                ),
                const SizedBox(height: 22),
                ClipRRect(
                  borderRadius: BorderRadius.circular(ScRadii.card),
                  child: AspectRatio(
                    aspectRatio: 3 / 2,
                    child: Image.asset(
                      'assets/images/community_landing.jpg',
                      fit: BoxFit.cover,
                      semanticLabel:
                          'Students collaborating over notebooks and a laptop in a campus study space',
                    ),
                  ),
                ),
                const SizedBox(height: 26),
                Text(
                  'STUDENT COMMUNITY PLATFORM',
                  style: theme.textTheme.labelSmall?.copyWith(
                    color: palette.accent,
                    letterSpacing: 2.2,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  'Connect. Learn.\nCollaborate. Grow.',
                  style: theme.textTheme.displayLarge,
                ),
                const SizedBox(height: 14),
                Text(
                  'Smart Comrade brings your academic units, student groups, collaborative '
                  'projects and professional portfolio into one calm, verified space built '
                  'for university students.',
                  style: theme.textTheme.bodyLarge,
                ),
                const SizedBox(height: 26),
                PrimaryButton(
                  label: 'Get Started',
                  onPressed: () {
                    RegistrationDraft.reset();
                    SmartNavigator.pushNamed(
                      context,
                      Routes.registerPersonal,
                    );
                  },
                ),
                const SizedBox(height: 10),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton(
                    onPressed: () =>
                        SmartNavigator.pushNamed(context, Routes.login),
                    child: const Text('Student Login'),
                  ),
                ),
                const SizedBox(height: 30),
                const Divider(),
                const SizedBox(height: 18),
                Text(
                  'What you get',
                  style: theme.textTheme.headlineSmall,
                ),
                const SizedBox(height: 4),
                for (var i = 0; i < _benefits.length; i++) ...[
                  _BenefitRow(
                    icon: _benefits[i].$1,
                    title: _benefits[i].$2,
                    body: _benefits[i].$3,
                  ),
                  if (i != _benefits.length - 1)
                    Divider(color: palette.border),
                ],
                const SizedBox(height: 26),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.fromLTRB(20, 22, 20, 22),
                  decoration: BoxDecoration(
                    color: Theme.of(context).brightness == Brightness.dark
                        ? palette.surface
                        : ScColors.deepNavy,
                    borderRadius: BorderRadius.circular(ScRadii.card),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Built around the student record.',
                        style: theme.textTheme.headlineSmall?.copyWith(
                          color: ScColors.softWhite,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'One account, one institution and one academic identity — from '
                        'first-year units to the portfolio you graduate with.',
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: ScColors.mutedBlue,
                        ),
                      ),
                      const SizedBox(height: 14),
                      Text(
                        AppConfig.productOwner,
                        style: theme.textTheme.labelSmall?.copyWith(
                          color: ScColors.lightBlue,
                          letterSpacing: 1.6,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 22),
                Text(
                  'Lecturers, alumni, researchers and professionals use the Smart Comrade PWA.',
                  style: theme.textTheme.bodySmall,
                ),
                Align(
                  alignment: Alignment.centerLeft,
                  child: TextButton(
                    onPressed: () => _openPwa(context),
                    child: const Text('Continue in the PWA'),
                  ),
                ),
              ],
            ),
          ),
        ),
          ),
        ],
      ),
    );
  }
}

class _BenefitRow extends StatelessWidget {
  const _BenefitRow({
    required this.icon,
    required this.title,
    required this.body,
  });

  final IconData icon;
  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final palette = ScPalette.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 3, right: 14),
            child: Icon(icon, size: 20, color: palette.accent),
          ),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: theme.textTheme.titleMedium),
                const SizedBox(height: 4),
                Text(body, style: theme.textTheme.bodyMedium),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _obscure = true;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    final auth = context.read<AuthProvider>();
    try {
      final result = await auth.login(_email.text, _password.text);
      if (!mounted) return;
      // External and administrative accounts complete their work in the PWA.
      if (result['is_external'] == true) {
        await _openPwa(result['pwa_url']);
        return;
      }
      if (result['requires_2fa'] == true ||
          result['requires_admin_2fa_setup'] == true) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(auth.notice ?? 'Additional verification required.'),
          ),
        );
        return;
      }
      SmartNavigator.pushNamedAndRemoveUntil(
        context,
        Routes.shell,
        (_) => false,
      );
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  /// Opens the PWA login in the device browser. The Flutter app never stores a
  /// session for an external account.
  Future<void> _openPwa(Object? rawUrl) async {
    final fallback = 'http://localhost:5173/login';
    final value = (rawUrl is String && rawUrl.trim().isNotEmpty) ? rawUrl.trim() : fallback;
    final uri = Uri.tryParse(value);
    var opened = false;
    if (uri != null) {
      opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
    if (!mounted) return;
    if (!opened) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Open the Smart Comrade PWA in a browser to continue with this account.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return _AuthFrame(
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            LoginBrandHeader(identity: _email),
            const SizedBox(height: 24),
            Text('Sign in', style: Theme.of(context).textTheme.displaySmall),
            const SizedBox(height: 6),
            Text(
              'Your institution is bound to your account, not to this phone.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: 26),
            LabelledField(
              label: 'Email or registered username',
              child: TextFormField(
                controller: _email,
                keyboardType: TextInputType.emailAddress,
                autofillHints: const [AutofillHints.username],
                decoration: const InputDecoration(hintText: 'you@example.com'),
                validator: (v) => (v == null || v.trim().isEmpty)
                    ? 'Enter your email or username.'
                    : null,
              ),
            ),
            LabelledField(
              label: 'Password',
              child: TextFormField(
                controller: _password,
                obscureText: _obscure,
                autofillHints: const [AutofillHints.password],
                decoration: InputDecoration(
                  hintText: 'Your password',
                  suffixIcon: IconButton(
                    icon: Icon(
                      _obscure
                          ? Icons.visibility_outlined
                          : Icons.visibility_off_outlined,
                      size: 19,
                    ),
                    onPressed: () => setState(() => _obscure = !_obscure),
                  ),
                ),
                validator: (v) =>
                    (v == null || v.isEmpty) ? 'Enter your password.' : null,
              ),
            ),
            const SizedBox(height: 8),
            PrimaryButton(
              label: 'Sign in',
              busy: auth.busy,
              onPressed: _submit,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: TextButton(
                    onPressed: () => SmartNavigator.pushNamed(
                      context,
                      Routes.forgotPassword,
                    ),
                    child: const Text('Forgot password?'),
                  ),
                ),
                Expanded(
                  child: TextButton(
                    onPressed: () async {
                      await auth.switchAccount();
                      if (!context.mounted) return;
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text(
                            'Previous account cleared. Sign in with another account.',
                          ),
                        ),
                      );
                    },
                    child: const Text('Use another account'),
                  ),
                ),
              ],
            ),
            const Divider(height: 38),
            Center(
              child: TextButton(
                onPressed: () {
                  RegistrationDraft.reset();
                  SmartNavigator.pushNamed(context, Routes.registerPersonal);
                },
                child: const Text('New student? Create an account'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class RegisterPersonalScreen extends StatefulWidget {
  const RegisterPersonalScreen({super.key});

  @override
  State<RegisterPersonalScreen> createState() => _RegisterPersonalScreenState();
}

class _RegisterPersonalScreenState extends State<RegisterPersonalScreen> {
  final _form = GlobalKey<FormState>();
  final _first = TextEditingController();
  final _last = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  DateTime? _dob;
  String _gender = 'Prefer not to say';

  @override
  void dispose() {
    for (final controller in [
      _first,
      _last,
      _email,
      _phone,
      _password,
      _confirm,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final value = await showDatePicker(
      context: context,
      firstDate: DateTime(now.year - 60),
      lastDate: DateTime(now.year - 14, now.month, now.day),
      initialDate: DateTime(now.year - 20),
    );
    if (value != null) setState(() => _dob = value);
  }

  void _next() {
    if (!_form.currentState!.validate()) return;
    if (_password.text != _confirm.text) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Passwords do not match.')));
      return;
    }
    RegistrationDraft.profile
      ..clear()
      ..addAll({
        'first_name': _first.text.trim(),
        'last_name': _last.text.trim(),
        'email': _email.text.trim(),
        'phone': _phone.text.trim(),
        'password': _password.text,
        'date_of_birth': _dob?.toIso8601String().split('T').first,
        'gender': _gender,
      });
    // The account is only staged by the backend at the end of the flow, and
    // that is what generates and emails the verification code. Collecting the
    // institution first keeps the code valid when it arrives.
    SmartNavigator.pushNamed(
      context,
      Routes.registerInstitution,
      arguments: RegistrationDraft.profile,
    );
  }

  @override
  Widget build(BuildContext context) {
    return _AuthFrame(
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('STEP 1 OF 3', style: Theme.of(context).textTheme.labelSmall),
            const SizedBox(height: 8),
            Text(
              'Tell us about yourself',
              style: Theme.of(context).textTheme.displaySmall,
            ),
            const SizedBox(height: 6),
            Text(
              'Enter your personal details. Your email becomes your login identifier.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: 22),
            LabelledField(
              label: 'First name',
              child: TextFormField(
                controller: _first,
                textCapitalization: TextCapitalization.words,
                validator: (v) =>
                    (v == null || v.trim().isEmpty) ? 'Required' : null,
              ),
            ),
            LabelledField(
              label: 'Last name',
              child: TextFormField(
                controller: _last,
                textCapitalization: TextCapitalization.words,
                validator: (v) =>
                    (v == null || v.trim().isEmpty) ? 'Required' : null,
              ),
            ),
            LabelledField(
              label: 'Email address',
              helper: 'Your email will be your login identifier.',
              child: TextFormField(
                controller: _email,
                keyboardType: TextInputType.emailAddress,
                validator: (v) {
                  final value = v?.trim() ?? '';
                  return value.contains('@') && value.contains('.')
                      ? null
                      : 'Enter a valid email.';
                },
              ),
            ),
            LabelledField(
              label: 'Phone number',
              child: TextFormField(
                controller: _phone,
                keyboardType: TextInputType.phone,
                validator: (v) => (v == null || v.trim().length < 7)
                    ? 'Enter a valid phone number.'
                    : null,
              ),
            ),
            LabelledField(
              label: 'Password',
              helper: 'At least 8 characters.',
              child: TextFormField(
                controller: _password,
                obscureText: true,
                validator: (v) => (v == null || v.length < 8)
                    ? 'Use at least 8 characters.'
                    : null,
              ),
            ),
            LabelledField(
              label: 'Confirm password',
              child: TextFormField(
                controller: _confirm,
                obscureText: true,
                validator: (v) =>
                    (v == null || v.isEmpty) ? 'Confirm your password.' : null,
              ),
            ),
            LabelledField(
              label: 'Date of birth',
              child: OutlinedButton(
                onPressed: _pickDate,
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: Text(
                    _dob == null
                        ? 'Select date of birth'
                        : prettyDate(_dob!.toIso8601String()),
                  ),
                ),
              ),
            ),
            LabelledField(
              label: 'Gender (optional)',
              child: DropdownButtonFormField<String>(
                initialValue: _gender,
                items: const ['Male', 'Female', 'Prefer not to say']
                    .map(
                      (value) =>
                          DropdownMenuItem(value: value, child: Text(value)),
                    )
                    .toList(),
                onChanged: (value) =>
                    setState(() => _gender = value ?? _gender),
              ),
            ),
            const SizedBox(height: 6),
            PrimaryButton(
              label: 'Continue to email verification',
              onPressed: _next,
            ),
          ],
        ),
      ),
    );
  }
}

class VerifyEmailScreen extends StatefulWidget {
  const VerifyEmailScreen({super.key, this.email});

  final String? email;

  @override
  State<VerifyEmailScreen> createState() => _VerifyEmailScreenState();
}

class _VerifyEmailScreenState extends State<VerifyEmailScreen> {
  final _otp = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _otp.dispose();
    super.dispose();
  }

  Future<void> _verify() async {
    final email = widget.email ?? text(RegistrationDraft.profile['email']);
    if (email.isEmpty) {
      SmartNavigator.pushReplacementNamed(context, Routes.registerPersonal);
      return;
    }
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/auth/verify-email',
        body: {
          'email': email,
          'otp': _otp.text.trim(),
          'purpose': 'registration',
        },
      );
      if (!mounted) return;

      // The account exists now. Sign in with the password from step 1 so the
      // student lands in the app instead of retyping their credentials.
      final password = text(RegistrationDraft.profile['password']);
      final auth = context.read<AuthProvider>();
      if (password.isNotEmpty) {
        try {
          await auth.login(email, password);
          if (!mounted) return;
          if (auth.isAuthenticated) {
            RegistrationDraft.reset();
            SmartNavigator.pushReplacementNamed(context, Routes.shell);
            return;
          }
        } on ApiException {
          // Verification succeeded; the login screen can retry the sign-in.
        }
      }
      if (!mounted) return;
      RegistrationDraft.reset();
      SmartNavigator.pushReplacementNamed(context, Routes.login);
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _resend() async {
    final email = widget.email ?? text(RegistrationDraft.profile['email']);
    try {
      await ApiClient.instance.post(
        '/auth/resend-otp',
        body: {'email': email, 'purpose': 'registration'},
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('A new code has been sent.')),
      );
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final email = widget.email ?? text(RegistrationDraft.profile['email']);
    return _AuthFrame(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'STEP 3 OF 3 · VERIFY YOUR EMAIL',
            style: Theme.of(context).textTheme.labelSmall,
          ),
          const SizedBox(height: 8),
          Text(
            'Confirm your email',
            style: Theme.of(context).textTheme.displaySmall,
          ),
          const SizedBox(height: 6),
          Text(
            'Enter the verification code sent to $email.',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: 26),
          LabelledField(
            label: 'Verification code',
            child: TextField(
              controller: _otp,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(hintText: '6-digit code'),
            ),
          ),
          PrimaryButton(label: 'Verify email', busy: _busy, onPressed: _verify),
          const SizedBox(height: 10),
          Center(
            child: TextButton(
              onPressed: _resend,
              child: const Text('Resend code'),
            ),
          ),
        ],
      ),
    );
  }
}

class RegisterInstitutionScreen extends StatefulWidget {
  const RegisterInstitutionScreen({super.key, this.profile = const {}});

  final Map<String, dynamic> profile;

  @override
  State<RegisterInstitutionScreen> createState() =>
      _RegisterInstitutionScreenState();
}

class _RegisterInstitutionScreenState extends State<RegisterInstitutionScreen> {
  final _regNumber = TextEditingController();

  String? _region;
  String? _county;
  String? _institution;
  String? _school;
  String? _studyLevel;
  String _studyLevelLabel = '';
  String? _course;
  int? _yearLevel;
  String? _year;
  String? _semester;
  final Set<String> _units = {};
  bool _terms = false;
  String _error = '';

  List<Map<String, dynamic>> _regions = [];
  List<Map<String, dynamic>> _counties = [];
  List<Map<String, dynamic>> _institutions = [];
  List<Map<String, dynamic>> _schools = [];
  List<Map<String, dynamic>> _courses = [];
  List<Map<String, dynamic>> _studyLevels = [];
  List<String> _institutionLevels = [];
  List<Map<String, dynamic>> _years = [];
  List<Map<String, dynamic>> _semesters = [];
  List<Map<String, dynamic>> _availableUnits = [];
  bool _loading = true;
  bool _loadFailed = false;

  @override
  void initState() {
    super.initState();
    _bootstrap();
  }

  @override
  void dispose() {
    _regNumber.dispose();
    super.dispose();
  }

  Future<List<Map<String, dynamic>>> _fetch(
    String path,
    Map<String, dynamic> query,
  ) async {
    try {
      return ApiClient.asList(await ApiClient.instance.get(path, query: query));
    } on ApiException {
      return [];
    }
  }

  Future<void> _bootstrap() async {
    // Registration runs before sign-in, so it uses the public catalog rather
    // than the authenticated academic endpoints.
    setState(() {
      _loading = true;
      _loadFailed = false;
    });
    final options = await _fetch('/registration/options', {});
    final regions = await _fetch('/registration/regions', {});
    final levels = options.isEmpty
        ? const <Map<String, dynamic>>[]
        : ApiClient.asList(options.first['study_levels']);
    final resolved =
        options.isNotEmpty &&
            ApiClient.asList(options.first['regions']).isNotEmpty
        ? ApiClient.asList(options.first['regions'])
        : regions;
    setState(() {
      _regions = resolved;
      _studyLevels = levels;
      _loading = false;
      _loadFailed = resolved.isEmpty;
    });
  }

  void _resetAfter(String level) {
    switch (level) {
      case 'region':
        _county = _institution = _school = _course = _year = _semester = null;
        _yearLevel = null;
        _studyLevel = null;
        _studyLevelLabel = '';
        _institutionLevels = [];
        _counties = _institutions = _schools = _courses = _years = _semesters =
            [];
        _availableUnits = [];
        break;
      case 'county':
        _institution = _school = _course = _year = _semester = null;
        _yearLevel = null;
        _studyLevel = null;
        _studyLevelLabel = '';
        _institutionLevels = [];
        _institutions = _schools = _courses = _years = _semesters = [];
        _availableUnits = [];
        break;
      case 'institution':
        _school = _course = _year = _semester = null;
        _yearLevel = null;
        _studyLevel = null;
        _studyLevelLabel = '';
        _institutionLevels = [];
        _schools = _courses = _years = _semesters = [];
        _availableUnits = [];
        break;
      case 'school':
        _course = _year = _semester = null;
        _yearLevel = null;
        _courses = _years = _semesters = [];
        _availableUnits = [];
        break;
      case 'course':
        _year = _semester = null;
        _yearLevel = null;
        _years = _semesters = [];
        _availableUnits = [];
        break;
      case 'year':
        _semester = null;
        _semesters = [];
        _availableUnits = [];
        break;
    }
    _units.clear();
  }

  Future<void> _selectRegion(String? value) async {
    if (value == null) return;
    setState(() {
      _region = value;
      _resetAfter('region');
    });
    final rows = await _fetch('/registration/counties', {'region_id': value});
    if (mounted) setState(() => _counties = rows);
  }

  Future<void> _selectCounty(String? value) async {
    if (value == null) return;
    setState(() {
      _county = value;
      _resetAfter('county');
    });
    final rows = await _fetch('/registration/institutions', {
      'county_id': value,
    });
    if (mounted) setState(() => _institutions = rows);
  }

  Future<void> _selectInstitution(String? value) async {
    if (value == null) return;
    setState(() {
      _institution = value;
      _resetAfter('institution');
    });
    final schools = await _fetch('/registration/schools', {
      'institution_id': value,
    });
    final years = await _fetch('/registration/academic-years', {
      'institution_id': value,
    });
    if (mounted) {
      setState(() {
        _schools = schools;
        final row = _institutions
            .where((item) => pick(item, ['id']) == value)
            .firstOrNull;
        final offered = row?['study_levels'];
        _institutionLevels = offered is List
            ? offered
                  .map((level) => text(level))
                  .where((level) => level.isNotEmpty)
                  .toList()
            : const <String>[];
        _years = years;
      });
    }
  }

  Future<void> _selectSchool(String? value) async {
    if (value == null) return;
    setState(() {
      _school = value;
      _resetAfter('school');
    });
    await _loadCourses();

  }

  Future<void> _selectYear(String? value) async {
    if (value == null) return;
    setState(() {
      _year = value;
      _resetAfter('year');
    });
    final rows = await _fetch('/registration/semesters', {
      'academic_year_id': value,
    });
    if (mounted) setState(() => _semesters = rows);
  }

  Future<void> _selectSemester(String? value) async {
    if (value == null) return;
    setState(() => _semester = value);
    final rows = await _fetch('/registration/units', {
      'course_id': _course,
      'semester_id': value,
      'year_level': _yearLevel,
      'study_level': _studyLevel,
    });
    if (mounted) setState(() => _availableUnits = rows);
  }

  List<Map<String, dynamic>> get _offeredStudyLevels {
    if (_institutionLevels.isEmpty) return _studyLevels;
    return _studyLevels
        .where((row) => _institutionLevels.contains(pick(row, ['code'])))
        .toList();
  }

  List<int> get _yearLevelOptions {
    final course = _courses
        .where((row) => pick(row, ['id']) == _course)
        .firstOrNull;
    final duration = course?['duration_years'];
    final years = duration is int ? duration : int.tryParse(text(duration));
    if (years == null || years < 1) {
      return const [1, 2, 3, 4];
    }
    return List<int>.generate(years > 10 ? 10 : years, (index) => index + 1);
  }

  void _selectYearLevel(int? value) {
    setState(() {
      _yearLevel = value;
      _semester = null;
      _semesters = [];
      _availableUnits = [];
      _units.clear();
    });
  }

  Future<void> _loadCourses() async {
    if (_school == null || _studyLevel == null) return;
    final rows = await _fetch('/registration/courses', {
      'school_id': _school,
      'study_level': _studyLevel,
    });
    if (mounted) {
      setState(() => _courses = rows);
    }
  }

  Future<void> _selectStudyLevel(String? value) async {
    if (value == null) return;
    final label = _offeredStudyLevels
        .where((row) => pick(row, ['code']) == value)
        .map((row) => pick(row, ['label', 'name']))
        .firstOrNull;
    setState(() {
      _studyLevel = value;
      _studyLevelLabel = label ?? value;
      _course = null;
      _courses = [];
      _yearLevel = null;
      _year = null;
      _years = [];
      _semester = null;
      _semesters = [];
      _availableUnits = [];
      _units.clear();
    });
    await _loadCourses();
  }

  void _review() {
    if (_institution == null ||
        _school == null ||
        _studyLevel == null ||
        _course == null ||
        _yearLevel == null ||
        _year == null ||
        _semester == null) {
      setState(
        () =>
            _error = 'Complete the academic structure and study level before continuing.',
      );
      return;
    }
    if (_regNumber.text.trim().isEmpty) {
      setState(
        () => _error = 'Your student registration number is compulsory.',
      );
      return;
    }
    if (_units.isEmpty) {
      setState(() => _error = 'Select at least one unit.');
      return;
    }
    if (!_terms) {
      setState(
        () => _error = 'Accept the terms and privacy policy to continue.',
      );
      return;
    }
    final payload = {
      ...RegistrationDraft.profile,
      'institution_id': _institution,
      'school_id': _school,
      'course_id': _course,
      'study_level': _studyLevel,
      'study_level_label': _studyLevelLabel,
      'year_of_study': _yearLevel,
      'academic_year_id': _year,
      'semester_id': _semester,
      'registration_number': _regNumber.text.trim(),
      'unit_ids': _units.toList(),
      'tos_accepted': true,
      'privacy_accepted': true,
    };
    SmartNavigator.pushNamed(
      context,
      Routes.registerReview,
      arguments: payload,
    );
  }

  Widget _dropdown({
    required String label,
    required List<Map<String, dynamic>> items,
    required String? value,
    required ValueChanged<String?>? onChanged,
    String? helper,
    List<String> idKeys = const ['id', '_id'],
    List<String> labelKeys = const ['name', 'title', 'code', 'label'],
  }) {
    return LabelledField(
      label: label,
      helper: helper,
      child: DropdownButtonFormField<String>(
        key: ValueKey('$label::$value'),
        initialValue: value,
        isExpanded: true,
        items: items.map((item) {
          final id = pick(item, idKeys);
          final name = pick(item, labelKeys, id);
          return DropdownMenuItem(
            value: id,
            child: Text(name, overflow: TextOverflow.ellipsis),
          );
        }).toList(),
        onChanged: onChanged,
        decoration: const InputDecoration(hintText: 'Select'),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final selectedInstitution = _institutions
        .where((row) => pick(row, ['id']) == _institution)
        .firstOrNull;
    final institutionName = selectedInstitution == null
        ? null
        : pick(selectedInstitution, ['name']);
    return _AuthFrame(
      child: _loading
          ? const LoadingView()
          : _loadFailed
          ? ErrorView(
              message:
                  'The registration catalog could not be loaded from '
                  '${ApiClient.instance.baseUrl}. Check the server address in '
                  'Settings → Server connection and try again.',
              onRetry: _bootstrap,
            )
          : Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'STEP 2 OF 3',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: 8),
                Text(
                  'Your institution',
                  style: Theme.of(context).textTheme.displaySmall,
                ),
                const SizedBox(height: 6),
                Text(
                  'Students register against the approved academic structure. You will select your own units.',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                if (institutionName != null) ...[
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      InstitutionLogo(
                        logoUrl: pick(selectedInstitution ?? const {}, [
                          'logo_url',
                        ]),
                        size: 44,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          institutionName,
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                      ),
                    ],
                  ),
                ],
                const SectionLabel('Location'),
                _dropdown(
                  label: 'Region',
                  items: _regions,
                  value: _region,
                  onChanged: _selectRegion,
                ),
                _dropdown(
                  label: 'County',
                  items: _counties,
                  value: _county,
                  onChanged: _selectCounty,
                ),
                _dropdown(
                  label: 'Institution',
                  items: _institutions,
                  value: _institution,
                  onChanged: _selectInstitution,
                ),
                _dropdown(
                  label: 'Study level *',
                  items: _offeredStudyLevels,
                  value: _studyLevel,
                  idKeys: const ['code'],
                  labelKeys: const ['label', 'name'],
                  helper: _institution == null
                      ? 'Choose your institution first.'
                      : null,
                  onChanged: _institution == null ? null : _selectStudyLevel,
                ),
                _dropdown(
                  label: 'School / Faculty',
                  items: _schools,
                  value: _school,
                  onChanged: _selectSchool,
                ),
                _dropdown(
                  label: 'Course / Programme',
                  items: _courses,
                  value: _course,
                  onChanged: (value) async {
                    setState(() {
                      _course = value;
                      _resetAfter('course');
                    });
                    if (value != null) {
                      final years = await _fetch(
                        '/registration/academic-years',
                        {'institution_id': _institution},
                      );
                      if (mounted) setState(() => _years = years);
                    }
                  },
                ),
                LabelledField(
                  label: 'Year of study *',
                  helper: _course == null
                      ? 'Choose your course first.'
                      : 'The year of the programme you are joining. Units are offered per year.',
                  child: DropdownButtonFormField<int>(
                    key: ValueKey('year_of_study::$_yearLevel'),
                    initialValue: _yearLevel,
                    isExpanded: true,
                    items: _yearLevelOptions
                        .map(
                          (year) => DropdownMenuItem(
                            value: year,
                            child: Text('Year $year'),
                          ),
                        )
                        .toList(),
                    onChanged: _course == null ? null : _selectYearLevel,
                    decoration: const InputDecoration(hintText: 'Select'),
                  ),
                ),
                _dropdown(
                  label: 'Academic year',
                  items: _years,
                  value: _year,
                  onChanged: _selectYear,
                ),
                _dropdown(
                  label: 'Semester',
                  items: _semesters,
                  value: _semester,
                  onChanged: _selectSemester,
                ),
                const SectionLabel('Student identification'),
                LabelledField(
                  label: 'Student registration number *',
                  helper:
                      'Your institution verifies this number. An unverified number leaves the account subject to '
                      'deactivation until the authorized verification and reactivation process is complete.',
                  child: TextField(
                    controller: _regNumber,
                    textCapitalization: TextCapitalization.characters,
                    decoration: const InputDecoration(
                      hintText: 'e.g. IC/2026/001',
                    ),
                  ),
                ),
                const SectionLabel('Select your units'),
                if (_availableUnits.isEmpty)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    child: Text(
                      'Choose your course, year of study and semester to load the available units.',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  )
                else
                  ..._availableUnits.map((unit) {
                    final id = pick(unit, ['id']);
                    final code = pick(unit, ['code', 'unit_code']);
                    final name = pick(unit, ['name', 'title']);
                    return CheckboxListTile(
                      value: _units.contains(id),
                      onChanged: (checked) {
                        setState(() {
                          if (checked == true) {
                            _units.add(id);
                          } else {
                            _units.remove(id);
                          }
                        });
                      },
                      contentPadding: EdgeInsets.zero,
                      controlAffinity: ListTileControlAffinity.leading,
                      title: Text(code.isEmpty ? name : '$code — $name'),
                      subtitle: const Text('Academic unit'),
                    );
                  }),
                if (_availableUnits.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text(
                      '${_units.length} selected',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
                const SectionLabel('Agreement'),
                CheckboxListTile(
                  value: _terms,
                  onChanged: (value) => setState(() => _terms = value ?? false),
                  contentPadding: EdgeInsets.zero,
                  controlAffinity: ListTileControlAffinity.leading,
                  title: const Text(
                    'I accept the Terms of Service and Privacy Policy.',
                  ),
                ),
                if (_error.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 10),
                    child: Text(
                      _error,
                      style: TextStyle(
                        color: Theme.of(context).colorScheme.error,
                      ),
                    ),
                  ),
                const SizedBox(height: 12),
                PrimaryButton(label: 'Review registration', onPressed: _review),
              ],
            ),
    );
  }
}

class RegisterReviewScreen extends StatefulWidget {
  const RegisterReviewScreen({super.key, this.payload = const {}});

  final Map<String, dynamic> payload;

  @override
  State<RegisterReviewScreen> createState() => _RegisterReviewScreenState();
}

class _RegisterReviewScreenState extends State<RegisterReviewScreen> {
  bool _busy = false;

  Future<void> _submit() async {
    setState(() => _busy = true);
    final p = widget.payload;
    final phone = text(p['phone']);
    final payload = <String, dynamic>{
      'first_name': text(p['first_name']),
      'last_name': text(p['last_name']),
      'email': text(p['email']),
      'phone': phone.isEmpty ? null : phone,
      'password': text(p['password']),
      'institution_id': text(p['institution_id']),
      'school_id': text(p['school_id']),
      'course_id': text(p['course_id']),
      'study_level': text(p['study_level']),
      'year_of_study': int.tryParse(text(p['year_of_study'])),
      'academic_year_id': text(p['academic_year_id']),
      'semester_id': text(p['semester_id']),
      'registration_number': text(p['registration_number']),
      'unit_ids': (p['unit_ids'] as List?)?.cast<String>() ?? const <String>[],
      'date_of_birth': p['date_of_birth'],
      'gender': p['gender'],
      'tos_accepted': true,
      'privacy_accepted': true,
    };
    try {
      // The backend stages the account and emails the verification code here.
      await ApiClient.instance.post('/auth/register/student', body: payload);
      if (!mounted) return;
      RegistrationDraft.profile['email'] = payload['email'];
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'A verification code has been sent to ${payload['email']}.',
          ),
        ),
      );
      SmartNavigator.pushReplacementNamed(
        context,
        Routes.verifyEmail,
        arguments: payload['email'],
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
    final p = widget.payload;
    final units = (p['unit_ids'] as List?)?.length ?? 0;
    return SmartPage(
      title: 'Review registration',
      subtitle: 'Check every detail before submitting',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 10, 18, 30),
        children: [
          Text('STEP 3 OF 3', style: Theme.of(context).textTheme.labelSmall),
          const SizedBox(height: 8),
          KeyValueLine(
            'Name',
            '${text(p['first_name'])} ${text(p['last_name'])}',
          ),
          KeyValueLine('Email', text(p['email'])),
          KeyValueLine('Phone', text(p['phone'])),
          KeyValueLine('Registration no.', text(p['registration_number'])),
          const Divider(height: 28),
          KeyValueLine('Institution', text(p['institution_id'])),
          KeyValueLine(
            'Study level',
            text(p['study_level_label'], text(p['study_level'])),
          ),
          KeyValueLine('School', text(p['school_id'])),
          KeyValueLine('Course', text(p['course_id'])),
          KeyValueLine(
            'Year of study',
            text(p['year_of_study']).isEmpty
                ? ''
                : 'Year ${text(p['year_of_study'])}',
          ),
          KeyValueLine('Academic year', text(p['academic_year_id'])),
          KeyValueLine('Semester', text(p['semester_id'])),
          KeyValueLine('Selected units', '$units'),
          const SizedBox(height: 16),
          Text(
            'Submitting creates your academic enrollment and your unit memberships. '
            'Your institution will verify your registration number in its scheduled exercise.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 20),
          PrimaryButton(
            label: 'Submit registration',
            busy: _busy,
            onPressed: _submit,
          ),
          const SizedBox(height: 8),
          Center(
            child: TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Back to selections'),
            ),
          ),
        ],
      ),
    );
  }
}

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _email = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/auth/forgot-password',
        body: {'email': _email.text.trim()},
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('If that account exists, a reset link has been sent.'),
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
    return _AuthFrame(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Password recovery',
            style: Theme.of(context).textTheme.displaySmall,
          ),
          const SizedBox(height: 6),
          Text(
            'Enter the email on your student account.',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: 24),
          LabelledField(
            label: 'Email address',
            child: TextField(
              controller: _email,
              keyboardType: TextInputType.emailAddress,
            ),
          ),
          PrimaryButton(
            label: 'Send reset link',
            busy: _busy,
            onPressed: _send,
          ),
        ],
      ),
    );
  }
}
