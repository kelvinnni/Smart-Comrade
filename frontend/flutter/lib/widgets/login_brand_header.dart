import 'package:material_ui/material_ui.dart';

import '../core/branding/branding_decision.dart';
import '../core/branding/branding_service.dart';
import 'institution_logo.dart';

class LoginBrandHeader extends StatefulWidget {
  const LoginBrandHeader({super.key, required this.identity});

  final TextEditingController identity;

  @override
  State<LoginBrandHeader> createState() => _LoginBrandHeaderState();
}

class _LoginBrandHeaderState extends State<LoginBrandHeader> {
  late final Future<Map<String, dynamic>?> _branding = BrandingService.load();
  bool _logoFailed = false;
  bool _failureScheduled = false;

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.identity,
    builder: (context, _) => FutureBuilder<Map<String, dynamic>?>(
      future: _branding,
      builder: (context, snapshot) {
        final brand = snapshot.data;
        final decision = BrandingDecision.resolve(
          enteredEmail: widget.identity.text,
          savedProfile: brand,
        );
        final registered = decision.usesInstitution && !_logoFailed;
        final pending = registered && decision.verificationPending;
        return Center(
          child: Column(
            children: [
              if (registered)
                InstitutionLogo(
                  logoUrl: decision.logoUrl,
                  onError: () {
                    if (!mounted || _logoFailed || _failureScheduled) return;
                    _failureScheduled = true;
                    WidgetsBinding.instance.addPostFrameCallback((_) {
                      if (mounted) setState(() => _logoFailed = true);
                    });
                  },
                )
              else
                const _NouMark(),
              const SizedBox(height: 12),
              Text(
                registered ? decision.name : BrandingDecision.fallbackName,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.titleMedium
                    ?.copyWith(fontWeight: FontWeight.w700),
              ),
              if (pending) ...[
                const SizedBox(height: 4),
                Text(
                  'Institutional verification pending',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
              const SizedBox(height: 4),
              Text(
                'Smart Comrade',
                style: Theme.of(context).textTheme.labelSmall,
              ),
            ],
          ),
        );
      },
    ),
  );
}

class _NouMark extends StatelessWidget {
  const _NouMark();

  @override
  Widget build(BuildContext context) => Container(
    width: 72,
    height: 72,
    alignment: Alignment.center,
    decoration: BoxDecoration(
      color: Theme.of(context).colorScheme.primaryContainer,
      borderRadius: BorderRadius.circular(18),
    ),
    child: Text(
      'N.O.U.',
      style: Theme.of(context).textTheme.titleSmall?.copyWith(
        color: Theme.of(context).colorScheme.primary,
        fontWeight: FontWeight.w800,
      ),
    ),
  );
}
