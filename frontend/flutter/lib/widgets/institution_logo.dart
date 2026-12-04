import 'package:material_ui/material_ui.dart';

import '../core/api.dart';

class InstitutionLogo extends StatelessWidget {
  const InstitutionLogo({
    super.key,
    this.logoUrl,
    this.onError,
    this.size = 72,
  });

  final String? logoUrl;
  final VoidCallback? onError;
  final double size;

  @override
  Widget build(BuildContext context) {
    final url = resolveMediaUrl(logoUrl ?? '');
    if (url.isNotEmpty) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: Image.network(
          url,
          width: size,
          height: size,
          fit: BoxFit.contain,
          errorBuilder: (_, _, _) {
            onError?.call();
            return _fallback(context);
          },
        ),
      );
    }
    return _fallback(context);
  }

  Widget _fallback(BuildContext context) => Container(
    width: size,
    height: size,
    alignment: Alignment.center,
    decoration: BoxDecoration(
      color: Theme.of(context).colorScheme.primaryContainer,
      borderRadius: BorderRadius.circular(16),
    ),
    child: Icon(
      Icons.school_outlined,
      size: size * .48,
      color: Theme.of(context).colorScheme.primary,
    ),
  );
}
