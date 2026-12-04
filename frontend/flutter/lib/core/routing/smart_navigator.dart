import 'package:flutter/widgets.dart';
import 'package:go_router/go_router.dart';

/// Keeps existing feature call sites readable while using GoRouter underneath.
class SmartNavigator {
  const SmartNavigator._();

  static Future<T?> pushNamed<T>(
    BuildContext context,
    String location, {
    Object? arguments,
  }) => GoRouter.of(context).push<T>(location, extra: arguments);

  static Future<T?> pushReplacementNamed<T>(
    BuildContext context,
    String location, {
    Object? arguments,
  }) => GoRouter.of(context).pushReplacement<T>(location, extra: arguments);

  static void pushNamedAndRemoveUntil(
    BuildContext context,
    String location,
    RoutePredicate predicate, {
    Object? arguments,
  }) => GoRouter.of(context).go(location, extra: arguments);

  static Future<bool> maybePop<T extends Object?>(
    BuildContext context, [
    T? result,
  ]) async {
    final router = GoRouter.of(context);
    if (!router.canPop()) return false;
    router.pop<T>(result);
    return true;
  }
}
