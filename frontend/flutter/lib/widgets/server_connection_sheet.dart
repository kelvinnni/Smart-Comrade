import 'package:material_ui/material_ui.dart';

import '../core/api.dart';
import '../core/config/app_config.dart';
import '../core/theme.dart';

/// Bottom sheet that points the student application at a backend server.
///
/// The address is validated against `GET /health` before it is saved, so a
/// mistyped host does not silently break the whole app.
Future<void> showServerConnectionSheet(BuildContext context) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (_) => const _ServerConnectionSheet(),
  );
}

class _ServerConnectionSheet extends StatefulWidget {
  const _ServerConnectionSheet();

  @override
  State<_ServerConnectionSheet> createState() => _ServerConnectionSheetState();
}

class _ServerConnectionSheetState extends State<_ServerConnectionSheet> {
  late final TextEditingController _address = TextEditingController(
    text: ApiClient.instance.baseUrl,
  );
  bool _busy = false;
  String _feedback = '';
  bool _healthy = false;

  @override
  void dispose() {
    _address.dispose();
    super.dispose();
  }

  ApiException? _failure;

  Future<bool> _probe() async {
    setState(() {
      _busy = true;
      _feedback = '';
      _failure = null;
    });
    try {
      final health = await ApiClient.instance.checkHealthAt(_address.text);
      if (!mounted) return false;
      final app = health['app'] is String ? health['app'] as String : 'the server';
      final environment = health['environment'] is String
          ? ' (${health['environment']})'
          : '';
      setState(() {
        _healthy = true;
        _feedback = 'Reached $app$environment.';
      });
      return true;
    } on ApiException catch (error) {
      if (!mounted) return false;
      setState(() {
        _healthy = false;
        _failure = error;
        _feedback = error.message;
      });
      return false;
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _save() async {
    final reachable = await _probe();
    if (!reachable || !mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    await ApiClient.instance.useServer(_address.text);
    if (!mounted) return;
    Navigator.of(context).pop();
    messenger.showSnackBar(
      SnackBar(content: Text('Connected to ${ApiClient.instance.baseUrl}')),
    );
  }

  void _resetToDefault() {
    setState(() {
      _address.text = AppConfig.defaultApiBaseUrl;
      _feedback = '';
      _healthy = false;
      _failure = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final palette = ScPalette.of(context);
    final feedbackColour = _feedback.isEmpty
        ? palette.muted
        : _healthy
        ? palette.success
        : palette.danger;
    return Padding(
      padding: EdgeInsets.only(
        left: ScSpacing.pageHorizontal,
        right: ScSpacing.pageHorizontal,
        bottom: MediaQuery.viewInsetsOf(context).bottom + 20,
        top: 4,
      ),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('Server connection', style: theme.textTheme.headlineSmall),
            const SizedBox(height: 6),
            Text(
              'The student app reads and writes to this Smart Comrade API. '
              'Use your institution server address, or the local development server.',
              style: theme.textTheme.bodyMedium,
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _address,
              keyboardType: TextInputType.url,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'API address',
                hintText: 'https://api.example.com/api/v1',
                helperText: 'The /api/v1 suffix is added automatically.',
              ),
              onChanged: (_) {
                if (_feedback.isNotEmpty) {
                  setState(() {
                    _feedback = '';
                    _healthy = false;
                  });
                }
              },
            ),
            if (_feedback.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 10),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      _healthy
                          ? Icons.check_circle_outline
                          : Icons.error_outline,
                      size: 18,
                      color: feedbackColour,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _feedback,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: feedbackColour,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            if (_failure?.offline == true)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  'On an Android emulator the host machine is 10.0.2.2. '
                  'On a physical phone, use an address the phone can reach.',
                  style: theme.textTheme.bodySmall,
                ),
              ),
            const SizedBox(height: 20),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: _busy ? null : _probe,
                    child: const Text('Test connection'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: FilledButton(
                    onPressed: _busy ? null : _save,
                    child: _busy
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Text('Save and use'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(
                onPressed: _busy ? null : _resetToDefault,
                child: const Text('Use the platform default'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
