import 'package:material_ui/material_ui.dart';

class InstitutionalVerificationScreen extends StatelessWidget {
  const InstitutionalVerificationScreen({super.key});

  @override
  Widget build(BuildContext context) => const _AuthFoundationScreen(
    title: 'Institutional verification',
    message: 'Account sign-in and institutional verification are separate. Your backend verification status will appear here when returned by your account profile.',
  );
}

class StudentProfileSetupScreen extends StatelessWidget {
  const StudentProfileSetupScreen({super.key});

  @override
  Widget build(BuildContext context) => const _AuthFoundationScreen(
    title: 'Student profile setup',
    message: 'Complete optional profile details after the account and academic profile have been confirmed.',
  );
}

class AccountReadinessScreen extends StatelessWidget {
  const AccountReadinessScreen({super.key});

  @override
  Widget build(BuildContext context) => const _AuthFoundationScreen(
    title: 'Account status',
    message: 'Smart Comrade received an account restriction from the backend. Contact your institution or support team for the next step.',
  );
}

class ResetPasswordFoundationScreen extends StatelessWidget {
  const ResetPasswordFoundationScreen({super.key});

  @override
  Widget build(BuildContext context) => const _AuthFoundationScreen(
    title: 'Reset password',
    message: 'Open this screen using the reset token supplied by the verified password-recovery flow.',
  );
}

class PermissionRestrictedScreen extends StatelessWidget {
  const PermissionRestrictedScreen({super.key, this.permission});

  final String? permission;

  @override
  Widget build(BuildContext context) => _AuthFoundationScreen(
    title: 'Access unavailable',
    message: permission == null
        ? 'The backend did not confirm access to this screen. Refresh your account roles or contact an administrator.'
        : 'Your backend account permissions do not include $permission.',
  );
}

class _AuthFoundationScreen extends StatelessWidget {
  const _AuthFoundationScreen({required this.title, required this.message});

  final String title;
  final String message;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(title)),
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 540),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(message, style: Theme.of(context).textTheme.bodyLarge),
        ),
      ),
    ),
  );
}
