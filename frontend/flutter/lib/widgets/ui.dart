import 'package:material_ui/material_ui.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../core/routing/smart_navigator.dart';
import '../core/theme.dart';

/// Standard page frame: fixed compact header, serif title, optional subtitle,
/// a body that scrolls. No sidebar, no footer, no grid.
class SmartPage extends StatelessWidget {
  const SmartPage({
    super.key,
    required this.title,
    this.subtitle,
    required this.child,
    this.actions,
    this.floatingActionButton,
    this.showBack = true,
    this.bottom,
  });

  final String title;
  final String? subtitle;
  final Widget child;
  final List<Widget>? actions;
  final Widget? floatingActionButton;
  final bool showBack;
  final Widget? bottom;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: showBack,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(title),
            if (subtitle != null)
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Text(
                  subtitle!,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
          ],
        ),
        actions: actions,
      ),
      body: SafeArea(top: false, child: child),
      bottomNavigationBar: bottom,
      floatingActionButton: floatingActionButton,
    );
  }
}

class SectionLabel extends StatelessWidget {
  const SectionLabel(this.text, {super.key, this.action});

  final String text;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(0, 26, 0, 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Expanded(
            child: Text(
              text.toUpperCase(),
              style: Theme.of(context).textTheme.labelSmall?.copyWith(
                color: Theme.of(context).colorScheme.primary,
                letterSpacing: 1.4,
              ),
            ),
          ),
          ?action,
        ],
      ),
    );
  }
}

class ListRow extends StatelessWidget {
  const ListRow({
    super.key,
    required this.title,
    this.subtitle,
    this.meta,
    this.icon,
    this.trailing,
    this.onTap,
    this.emphasised = false,
  });

  final String title;
  final String? subtitle;
  final String? meta;
  final IconData? icon;
  final Widget? trailing;
  final VoidCallback? onTap;
  final bool emphasised;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (icon != null) ...[
              Padding(
                padding: const EdgeInsets.only(top: 2, right: 12),
                child: Icon(icon, size: 19, color: theme.colorScheme.primary),
              ),
            ],
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: emphasised
                        ? theme.textTheme.headlineSmall
                        : theme.textTheme.titleMedium,
                  ),
                  if (subtitle != null && subtitle!.isNotEmpty) ...[
                    const SizedBox(height: 3),
                    Text(
                      subtitle!,
                      maxLines: 3,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.bodyMedium,
                    ),
                  ],
                  if (meta != null && meta!.isNotEmpty) ...[
                    const SizedBox(height: 5),
                    Text(meta!, style: theme.textTheme.bodySmall),
                  ],
                ],
              ),
            ),
            if (trailing != null)
              Padding(padding: const EdgeInsets.only(left: 8), child: trailing!)
            else if (onTap != null)
              const Padding(
                padding: EdgeInsets.only(left: 6, top: 3),
                child: Icon(Icons.chevron_right, size: 18),
              ),
          ],
        ),
      ),
    );
  }
}

class SmartList extends StatelessWidget {
  const SmartList({super.key, required this.children, this.padding});

  final List<Widget> children;
  final EdgeInsets? padding;

  @override
  Widget build(BuildContext context) {
    final rows = <Widget>[];
    for (var i = 0; i < children.length; i++) {
      rows.add(children[i]);
      if (i != children.length - 1) {
        rows.add(const Divider());
      }
    }
    return ListView(
      padding: padding ?? const EdgeInsets.fromLTRB(18, 8, 18, 32),
      children: rows,
    );
  }
}

class FilterRow extends StatelessWidget {
  const FilterRow({
    super.key,
    required this.values,
    required this.selected,
    required this.onSelected,
    this.padding = const EdgeInsets.fromLTRB(18, 4, 18, 10),
  });

  final List<String> values;
  final String selected;
  final ValueChanged<String> onSelected;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 44,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: padding,
        itemBuilder: (context, index) {
          final value = values[index];
          final active = value == selected;
          return ChoiceChip(
            label: Text(value),
            selected: active,
            onSelected: (_) => onSelected(value),
            showCheckmark: false,
            labelStyle: Theme.of(context).textTheme.labelMedium?.copyWith(
              color: active
                  ? Theme.of(context).colorScheme.primary
                  : Theme.of(context).textTheme.bodySmall?.color,
            ),
            side: BorderSide(
              color: active
                  ? Theme.of(context).colorScheme.primary
                  : Theme.of(context).dividerColor,
            ),
            backgroundColor: Colors.transparent,
          );
        },
        separatorBuilder: (_, _) => const SizedBox(width: 8),
        itemCount: values.length,
      ),
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState({
    super.key,
    required this.title,
    this.message,
    this.icon = Icons.article_outlined,
    this.action,
  });

  final String title;
  final String? message;
  final IconData icon;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 54, horizontal: 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 32, color: Theme.of(context).colorScheme.primary),
          const SizedBox(height: 12),
          Text(
            title,
            style: Theme.of(context).textTheme.headlineSmall,
            textAlign: TextAlign.center,
          ),
          if (message != null) ...[
            const SizedBox(height: 8),
            Text(
              message!,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ],
          if (action != null) ...[const SizedBox(height: 18), action!],
        ],
      ),
    );
  }
}

class ErrorView extends StatelessWidget {
  const ErrorView({super.key, required this.message, this.onRetry});

  final String message;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return EmptyState(
      icon: Icons.cloud_off_outlined,
      title: 'Unable to load this page',
      message: message,
      action: onRetry == null
          ? null
          : OutlinedButton(onPressed: onRetry, child: const Text('Try again')),
    );
  }
}

class LoadingView extends StatelessWidget {
  const LoadingView({super.key});

  @override
  Widget build(BuildContext context) {
    return const Padding(
      padding: EdgeInsets.symmetric(vertical: 60),
      child: Center(child: CircularProgressIndicator(strokeWidth: 2)),
    );
  }
}

/// Future-driven list page body with loading, error, empty and refresh states.
class AsyncListBuilder extends StatelessWidget {
  const AsyncListBuilder({
    super.key,
    required this.future,
    required this.builder,
    this.emptyTitle = 'Nothing here yet',
    this.emptyMessage,
    this.onRefresh,
    this.padding = const EdgeInsets.fromLTRB(18, 8, 18, 32),
  });

  final Future<List<Map<String, dynamic>>> future;
  final Widget Function(BuildContext, List<Map<String, dynamic>>) builder;
  final String emptyTitle;
  final String? emptyMessage;
  final Future<void> Function()? onRefresh;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<List<Map<String, dynamic>>>(
      future: future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const LoadingView();
        }
        if (snapshot.hasError) {
          final error = snapshot.error;
          return ErrorView(
            message: error is ApiException ? error.message : '$error',
            onRetry: onRefresh == null ? null : () => onRefresh!(),
          );
        }
        final rows = snapshot.data ?? const [];
        if (rows.isEmpty) {
          return EmptyState(title: emptyTitle, message: emptyMessage);
        }
        return RefreshIndicator(
          onRefresh: onRefresh ?? () async {},
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: padding,
            children: [builder(context, rows)],
          ),
        );
      },
    );
  }
}

class LabelledField extends StatelessWidget {
  const LabelledField({
    super.key,
    required this.label,
    required this.child,
    this.helper,
  });

  final String label;
  final Widget child;
  final String? helper;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.labelMedium),
          const SizedBox(height: 2),
          child,
          if (helper != null)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Text(
                helper!,
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),
        ],
      ),
    );
  }
}

class PrimaryButton extends StatelessWidget {
  const PrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.busy = false,
    this.icon,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool busy;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      child: FilledButton(
        onPressed: busy ? null : onPressed,
        child: busy
            ? const SizedBox(
                height: 18,
                width: 18,
                child: CircularProgressIndicator(strokeWidth: 2),
              )
            : Row(
                mainAxisAlignment: MainAxisAlignment.center,
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (icon != null) ...[
                    Icon(icon, size: 17),
                    const SizedBox(width: 8),
                  ],
                  Text(label),
                ],
              ),
      ),
    );
  }
}

class KeyValueLine extends StatelessWidget {
  const KeyValueLine(this.label, this.value, {super.key});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 118,
            child: Text(label, style: Theme.of(context).textTheme.bodySmall),
          ),
          Expanded(
            child: Text(
              value.isEmpty ? '—' : value,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
        ],
      ),
    );
  }
}

/// A quiet horizontal reading panel used for the Home lead story.
class LeadStory extends StatelessWidget {
  const LeadStory({
    super.key,
    required this.eyebrow,
    required this.title,
    required this.summary,
    required this.meta,
    this.onTap,
  });

  final String eyebrow;
  final String title;
  final String summary;
  final String meta;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return InkWell(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 18),
        decoration: BoxDecoration(
          border: Border(
            top: BorderSide(color: theme.colorScheme.primary, width: 3),
            bottom: BorderSide(color: theme.dividerColor),
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              eyebrow.toUpperCase(),
              style: theme.textTheme.labelSmall?.copyWith(
                color: theme.colorScheme.primary,
              ),
            ),
            const SizedBox(height: 8),
            Text(title, style: theme.textTheme.displaySmall),
            const SizedBox(height: 8),
            Text(summary, style: theme.textTheme.bodyLarge),
            const SizedBox(height: 10),
            Text(meta, style: theme.textTheme.bodySmall),
          ],
        ),
      ),
    );
  }
}

/// Page-level state helper used by screens that need to refresh after an
/// action without rebuilding the whole shell.
mixin RefreshableState<T extends StatefulWidget> on State<T> {
  int generation = 0;
  void reload() => setState(() => generation++);
}

/// Global header actions shared by the five primary destinations.
List<Widget> globalActions(BuildContext context) {
  return [
    IconButton(
      tooltip: 'Search Smart Comrade',
      icon: const Icon(Icons.search, size: 21),
      onPressed: () => SmartNavigator.pushNamed(context, Routes.search),
    ),
    IconButton(
      tooltip: 'Notifications',
      icon: const Icon(Icons.notifications_none, size: 21),
      onPressed: () => SmartNavigator.pushNamed(context, Routes.notifications),
    ),
    const SizedBox(width: 4),
  ];
}

String greeting() {
  final hour = DateTime.now().hour;
  if (hour < 12) return 'Good morning';
  if (hour < 17) return 'Good afternoon';
  return 'Good evening';
}

Color statusColour(BuildContext context, String status) {
  final palette = ScPalette.of(context);
  switch (status.toLowerCase()) {
    case 'active':
    case 'approved':
    case 'confirmed':
    case 'published':
    case 'completed':
      return palette.success;
    case 'pending':
    case 'under_review':
    case 'grace':
      return palette.warning;
    case 'rejected':
    case 'expired':
    case 'revoked':
    case 'cancelled':
      return palette.danger;
    default:
      return palette.muted;
  }
}
