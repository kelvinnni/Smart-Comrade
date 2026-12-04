import 'package:material_ui/material_ui.dart';

/// Approved Smart Comrade design tokens.
///
/// Light: royal blue actions on a pale blue-white ground, deep navy headings.
/// Dark: near-black surfaces with restrained gold accents. Gold is an accent,
/// never the default treatment for every action.
///
/// Headings use Bell MT and body text uses Times New Roman, falling back to the
/// platform serif when either licensed family is unavailable on the device.
class ScColors {
  const ScColors._();

  // Light theme — approved tokens.
  static const primaryBlue = Color(0xFF2463A8);
  static const lightBlue = Color(0xFF91BFF0);
  static const white = Color(0xFFFFFFFF);
  static const background = Color(0xFFF3F7FC);
  static const deepNavy = Color(0xFF183153);
  static const primaryText = Color(0xFF263445);
  static const secondaryText = Color(0xFF64748B);
  static const mutedBlue = Color(0xFFDCEAF9);
  static const border = Color(0xFFDCE5EF);
  static const success = Color(0xFF16865D);
  static const warning = Color(0xFFE9A23B);
  static const danger = Color(0xFFD94343);
  static const info = Color(0xFF3182CE);

  // Dark theme — approved tokens.
  static const darkBackground = Color(0xFF0D0F12);
  static const darkSurface = Color(0xFF171A20);
  static const gold = Color(0xFFD4AF37);
  static const lightGold = Color(0xFFE8CC78);
  static const softWhite = Color(0xFFF5F5F5);
  static const silverGrey = Color(0xFFA7AFBA);
  static const darkBorder = Color(0xFF2A2F38);
  static const darkMuted = Color(0xFF232833);

  // Backwards-compatible aliases for screens written against the first token
  // names. Keeping them means one theme change refreshes every screen.
  static const royalBlue = primaryBlue;
  static const ink = primaryText;
  static const silver = secondaryText;
  static const line = border;
  static const paper = background;
  static const error = danger;
  static const deepBlack = darkBackground;
  static const surfaceBlack = darkSurface;
  static const silverGray = silverGrey;
}

class ScFonts {
  const ScFonts._();

  /// Bell MT is the approved heading face. Its files are not redistributable,
  /// so the family is only available where it is installed on the device;
  /// headings otherwise fall back to the bundled [body] serif.
  static const heading = 'Bell MT';

  /// Times New Roman is bundled under `assets/fonts/times` (pubspec), so it
  /// renders identically on Android, iOS, desktop and Flutter web instead of
  /// depending on the fonts installed on the device.
  static const body = 'Times New Roman';

  static const headingFallback = <String>[
    'Times New Roman',
    'Georgia',
    'Liberation Serif',
    'DejaVu Serif',
    'serif',
  ];
  static const bodyFallback = <String>[
    'Liberation Serif',
    'DejaVu Serif',
    'Georgia',
    'serif',
  ];
}

class ScSpacing {
  const ScSpacing._();

  static const xs = 4.0;
  static const sm = 8.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
  static const pageHorizontal = 20.0;
}

class ScRadii {
  const ScRadii._();

  static const control = 8.0;
  static const card = 12.0;
  static const panel = 16.0;
  static const pill = 999.0;
}

class ScShadows {
  const ScShadows._();

  static const card = <BoxShadow>[
    BoxShadow(color: Color(0x0A183153), blurRadius: 14, offset: Offset(0, 4)),
  ];
}

/// Semantic colours that are not expressible through [ColorScheme] alone.
///
/// Screens ask for `ScPalette.of(context).success` instead of hard-coding a
/// green, so light and dark stay consistent.
@immutable
class ScPalette extends ThemeExtension<ScPalette> {
  const ScPalette({
    required this.background,
    required this.surface,
    required this.surfaceMuted,
    required this.border,
    required this.heading,
    required this.body,
    required this.muted,
    required this.accent,
    required this.accentSoft,
    required this.success,
    required this.warning,
    required this.danger,
    required this.info,
  });

  final Color background;
  final Color surface;
  final Color surfaceMuted;
  final Color border;
  final Color heading;
  final Color body;
  final Color muted;
  final Color accent;
  final Color accentSoft;
  final Color success;
  final Color warning;
  final Color danger;
  final Color info;

  static ScPalette of(BuildContext context) =>
      Theme.of(context).extension<ScPalette>() ??
      (Theme.of(context).brightness == Brightness.dark
          ? _darkPalette
          : _lightPalette);

  static const _lightPalette = ScPalette(
    background: ScColors.background,
    surface: ScColors.white,
    surfaceMuted: ScColors.mutedBlue,
    border: ScColors.border,
    heading: ScColors.deepNavy,
    body: ScColors.primaryText,
    muted: ScColors.secondaryText,
    accent: ScColors.primaryBlue,
    accentSoft: ScColors.mutedBlue,
    success: ScColors.success,
    warning: ScColors.warning,
    danger: ScColors.danger,
    info: ScColors.info,
  );

  static const _darkPalette = ScPalette(
    background: ScColors.darkBackground,
    surface: ScColors.darkSurface,
    surfaceMuted: ScColors.darkMuted,
    border: ScColors.darkBorder,
    heading: ScColors.softWhite,
    body: ScColors.softWhite,
    muted: ScColors.silverGrey,
    accent: ScColors.lightGold,
    accentSoft: ScColors.darkMuted,
    success: Color(0xFF57C79A),
    warning: ScColors.lightGold,
    danger: Color(0xFFF08C8C),
    info: Color(0xFF6FB2E8),
  );

  @override
  ScPalette copyWith({
    Color? background,
    Color? surface,
    Color? surfaceMuted,
    Color? border,
    Color? heading,
    Color? body,
    Color? muted,
    Color? accent,
    Color? accentSoft,
    Color? success,
    Color? warning,
    Color? danger,
    Color? info,
  }) {
    return ScPalette(
      background: background ?? this.background,
      surface: surface ?? this.surface,
      surfaceMuted: surfaceMuted ?? this.surfaceMuted,
      border: border ?? this.border,
      heading: heading ?? this.heading,
      body: body ?? this.body,
      muted: muted ?? this.muted,
      accent: accent ?? this.accent,
      accentSoft: accentSoft ?? this.accentSoft,
      success: success ?? this.success,
      warning: warning ?? this.warning,
      danger: danger ?? this.danger,
      info: info ?? this.info,
    );
  }

  @override
  ScPalette lerp(ThemeExtension<ScPalette>? other, double t) {
    if (other is! ScPalette) return this;
    Color blend(Color a, Color b) => Color.lerp(a, b, t) ?? a;
    return ScPalette(
      background: blend(background, other.background),
      surface: blend(surface, other.surface),
      surfaceMuted: blend(surfaceMuted, other.surfaceMuted),
      border: blend(border, other.border),
      heading: blend(heading, other.heading),
      body: blend(body, other.body),
      muted: blend(muted, other.muted),
      accent: blend(accent, other.accent),
      accentSoft: blend(accentSoft, other.accentSoft),
      success: blend(success, other.success),
      warning: blend(warning, other.warning),
      danger: blend(danger, other.danger),
      info: blend(info, other.info),
    );
  }
}

/// Shared typography scale. Headings are Bell MT, reading text Times New Roman.
TextTheme _textTheme({
  required Color heading,
  required Color body,
  required Color muted,
}) {
  TextStyle head(double size, {FontWeight weight = FontWeight.w700}) =>
      TextStyle(
        fontFamily: ScFonts.heading,
        fontFamilyFallback: ScFonts.headingFallback,
        fontSize: size,
        fontWeight: weight,
        color: heading,
        height: 1.2,
        letterSpacing: -0.3,
      );
  TextStyle text(double size, {FontWeight weight = FontWeight.w400}) =>
      TextStyle(
        fontFamily: ScFonts.body,
        fontFamilyFallback: ScFonts.bodyFallback,
        fontSize: size,
        fontWeight: weight,
        color: body,
        height: 1.5,
      );

  return TextTheme(
    displayLarge: head(40, weight: FontWeight.w700),
    displayMedium: head(32),
    displaySmall: head(27),
    headlineLarge: head(24),
    headlineMedium: head(21),
    headlineSmall: head(19),
    titleLarge: head(18),
    titleMedium: head(16),
    titleSmall: head(14.5),
    bodyLarge: text(16),
    bodyMedium: text(14.5),
    bodySmall: text(13).copyWith(color: muted),
    labelLarge: text(14.5, weight: FontWeight.w700),
    labelMedium: text(12.5, weight: FontWeight.w700),
    labelSmall: text(11, weight: FontWeight.w700)
        .copyWith(letterSpacing: 1.2, color: muted),
  );
}

ThemeData lightTheme() {
  const scheme = ColorScheme(
    brightness: Brightness.light,
    primary: ScColors.primaryBlue,
    onPrimary: ScColors.white,
    primaryContainer: ScColors.mutedBlue,
    onPrimaryContainer: ScColors.deepNavy,
    secondary: ScColors.lightBlue,
    onSecondary: ScColors.deepNavy,
    tertiary: ScColors.info,
    error: ScColors.danger,
    onError: ScColors.white,
    surface: ScColors.white,
    onSurface: ScColors.primaryText,
    surfaceContainerHighest: ScColors.background,
    outline: ScColors.border,
    outlineVariant: ScColors.border,
  );
  const radiusControl = BorderRadius.all(Radius.circular(ScRadii.control));
  final textTheme = _textTheme(
    heading: ScColors.deepNavy,
    body: ScColors.primaryText,
    muted: ScColors.secondaryText,
  );

  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    colorScheme: scheme,
    scaffoldBackgroundColor: ScColors.background,
    canvasColor: ScColors.background,
    fontFamily: ScFonts.body,
    fontFamilyFallback: ScFonts.bodyFallback,
    textTheme: textTheme,
    extensions: const [ScPalette._lightPalette],
    dividerTheme: const DividerThemeData(
      color: ScColors.border,
      thickness: 1,
      space: 1,
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: ScColors.background,
      surfaceTintColor: Colors.transparent,
      foregroundColor: ScColors.deepNavy,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: textTheme.titleLarge?.copyWith(fontSize: 20),
      iconTheme: const IconThemeData(color: ScColors.deepNavy, size: 21),
      actionsIconTheme: const IconThemeData(color: ScColors.deepNavy, size: 21),
    ),
    iconTheme: const IconThemeData(color: ScColors.primaryBlue, size: 20),
    cardTheme: const CardThemeData(
      color: ScColors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(ScRadii.card)),
        side: BorderSide(color: ScColors.border),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: ScColors.white,
      isDense: true,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      hintStyle: textTheme.bodyMedium?.copyWith(color: ScColors.secondaryText),
      labelStyle: textTheme.bodyMedium?.copyWith(
        color: ScColors.secondaryText,
      ),
      helperStyle: textTheme.bodySmall,
      errorStyle: textTheme.bodySmall?.copyWith(color: ScColors.danger),
      enabledBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: ScColors.border),
      ),
      focusedBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: ScColors.primaryBlue, width: 1.6),
      ),
      errorBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: ScColors.danger),
      ),
      focusedErrorBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: ScColors.danger, width: 1.6),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: ScColors.primaryBlue,
        foregroundColor: ScColors.white,
        disabledBackgroundColor: ScColors.border,
        disabledForegroundColor: ScColors.secondaryText,
        minimumSize: const Size(0, 50),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        shape: const RoundedRectangleBorder(borderRadius: radiusControl),
        textStyle: textTheme.labelLarge,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: ScColors.deepNavy,
        minimumSize: const Size(0, 50),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        side: const BorderSide(color: ScColors.border),
        shape: const RoundedRectangleBorder(borderRadius: radiusControl),
        textStyle: textTheme.labelLarge,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: ScColors.primaryBlue,
        minimumSize: const Size(44, 44),
        textStyle: textTheme.labelLarge,
      ),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: IconButton.styleFrom(foregroundColor: ScColors.deepNavy),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: ScColors.white,
      surfaceTintColor: Colors.transparent,
      indicatorColor: ScColors.mutedBlue,
      elevation: 0,
      height: 68,
      labelTextStyle: WidgetStateProperty.resolveWith(
        (states) => textTheme.labelMedium?.copyWith(
          fontSize: 11.5,
          color: states.contains(WidgetState.selected)
              ? ScColors.primaryBlue
              : ScColors.secondaryText,
        ),
      ),
      iconTheme: WidgetStateProperty.resolveWith(
        (states) => IconThemeData(
          size: 22,
          color: states.contains(WidgetState.selected)
              ? ScColors.primaryBlue
              : ScColors.secondaryText,
        ),
      ),
    ),
    chipTheme: ChipThemeData(
      backgroundColor: Colors.transparent,
      selectedColor: ScColors.mutedBlue,
      side: const BorderSide(color: ScColors.border),
      shape: const StadiumBorder(),
      labelStyle: textTheme.labelMedium,
      secondaryLabelStyle: textTheme.labelMedium?.copyWith(
        color: ScColors.primaryBlue,
      ),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: ScColors.white,
      surfaceTintColor: Colors.transparent,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(ScRadii.panel)),
        side: BorderSide(color: ScColors.border),
      ),
      titleTextStyle: textTheme.headlineSmall,
      contentTextStyle: textTheme.bodyMedium,
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: ScColors.white,
      surfaceTintColor: Colors.transparent,
      modalBackgroundColor: ScColors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(ScRadii.panel)),
      ),
    ),
    snackBarTheme: SnackBarThemeData(
      backgroundColor: ScColors.deepNavy,
      contentTextStyle: textTheme.bodyMedium?.copyWith(color: ScColors.white),
      actionTextColor: ScColors.lightBlue,
      behavior: SnackBarBehavior.floating,
      shape: const RoundedRectangleBorder(borderRadius: radiusControl),
    ),
    progressIndicatorTheme: const ProgressIndicatorThemeData(
      color: ScColors.primaryBlue,
      linearTrackColor: ScColors.border,
      circularTrackColor: ScColors.border,
    ),
    listTileTheme: const ListTileThemeData(
      iconColor: ScColors.primaryBlue,
      textColor: ScColors.primaryText,
    ),
    textSelectionTheme: const TextSelectionThemeData(
      cursorColor: ScColors.primaryBlue,
      selectionColor: ScColors.mutedBlue,
      selectionHandleColor: ScColors.primaryBlue,
    ),
    switchTheme: SwitchThemeData(
      thumbColor: WidgetStateProperty.resolveWith(
        (states) => states.contains(WidgetState.selected)
            ? ScColors.white
            : ScColors.white,
      ),
      trackColor: WidgetStateProperty.resolveWith(
        (states) => states.contains(WidgetState.selected)
            ? ScColors.primaryBlue
            : ScColors.border,
      ),
      trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
    ),
    dropdownMenuTheme: DropdownMenuThemeData(
      textStyle: textTheme.bodyMedium,
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(borderRadius: radiusControl),
      ),
    ),
    tooltipTheme: TooltipThemeData(
      decoration: BoxDecoration(
        color: ScColors.deepNavy,
        borderRadius: BorderRadius.circular(6),
      ),
      textStyle: textTheme.bodySmall?.copyWith(color: ScColors.white),
    ),
  );
}

ThemeData darkTheme() {
  const scheme = ColorScheme(
    brightness: Brightness.dark,
    primary: ScColors.lightGold,
    onPrimary: ScColors.darkBackground,
    primaryContainer: ScColors.darkMuted,
    onPrimaryContainer: ScColors.lightGold,
    secondary: ScColors.gold,
    onSecondary: ScColors.darkBackground,
    tertiary: Color(0xFF6FB2E8),
    error: Color(0xFFF08C8C),
    onError: ScColors.darkBackground,
    surface: ScColors.darkSurface,
    onSurface: ScColors.softWhite,
    surfaceContainerHighest: ScColors.darkMuted,
    outline: ScColors.darkBorder,
    outlineVariant: ScColors.darkBorder,
  );
  const radiusControl = BorderRadius.all(Radius.circular(ScRadii.control));
  final textTheme = _textTheme(
    heading: ScColors.softWhite,
    body: ScColors.softWhite,
    muted: ScColors.silverGrey,
  );

  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    colorScheme: scheme,
    scaffoldBackgroundColor: ScColors.darkBackground,
    canvasColor: ScColors.darkBackground,
    fontFamily: ScFonts.body,
    fontFamilyFallback: ScFonts.bodyFallback,
    textTheme: textTheme,
    extensions: const [ScPalette._darkPalette],
    dividerTheme: const DividerThemeData(
      color: ScColors.darkBorder,
      thickness: 1,
      space: 1,
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: ScColors.darkBackground,
      surfaceTintColor: Colors.transparent,
      foregroundColor: ScColors.softWhite,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: textTheme.titleLarge?.copyWith(fontSize: 20),
      iconTheme: const IconThemeData(color: ScColors.softWhite, size: 21),
      actionsIconTheme: const IconThemeData(
        color: ScColors.softWhite,
        size: 21,
      ),
    ),
    iconTheme: const IconThemeData(color: ScColors.lightGold, size: 20),
    cardTheme: const CardThemeData(
      color: ScColors.darkSurface,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(ScRadii.card)),
        side: BorderSide(color: ScColors.darkBorder),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: ScColors.darkSurface,
      isDense: true,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      hintStyle: textTheme.bodyMedium?.copyWith(color: ScColors.silverGrey),
      labelStyle: textTheme.bodyMedium?.copyWith(color: ScColors.silverGrey),
      helperStyle: textTheme.bodySmall,
      errorStyle: textTheme.bodySmall?.copyWith(color: const Color(0xFFF08C8C)),
      enabledBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: ScColors.darkBorder),
      ),
      focusedBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: ScColors.lightGold, width: 1.6),
      ),
      errorBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: Color(0xFFF08C8C)),
      ),
      focusedErrorBorder: const OutlineInputBorder(
        borderRadius: radiusControl,
        borderSide: BorderSide(color: Color(0xFFF08C8C), width: 1.6),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: ScColors.gold,
        foregroundColor: ScColors.darkBackground,
        disabledBackgroundColor: ScColors.darkMuted,
        disabledForegroundColor: ScColors.silverGrey,
        minimumSize: const Size(0, 50),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        shape: const RoundedRectangleBorder(borderRadius: radiusControl),
        textStyle: textTheme.labelLarge,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: ScColors.lightGold,
        minimumSize: const Size(0, 50),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
        side: const BorderSide(color: ScColors.darkBorder),
        shape: const RoundedRectangleBorder(borderRadius: radiusControl),
        textStyle: textTheme.labelLarge,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: ScColors.lightGold,
        minimumSize: const Size(44, 44),
        textStyle: textTheme.labelLarge,
      ),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: IconButton.styleFrom(foregroundColor: ScColors.softWhite),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: ScColors.darkSurface,
      surfaceTintColor: Colors.transparent,
      indicatorColor: ScColors.darkMuted,
      elevation: 0,
      height: 68,
      labelTextStyle: WidgetStateProperty.resolveWith(
        (states) => textTheme.labelMedium?.copyWith(
          fontSize: 11.5,
          color: states.contains(WidgetState.selected)
              ? ScColors.lightGold
              : ScColors.silverGrey,
        ),
      ),
      iconTheme: WidgetStateProperty.resolveWith(
        (states) => IconThemeData(
          size: 22,
          color: states.contains(WidgetState.selected)
              ? ScColors.lightGold
              : ScColors.silverGrey,
        ),
      ),
    ),
    chipTheme: ChipThemeData(
      backgroundColor: Colors.transparent,
      selectedColor: ScColors.darkMuted,
      side: const BorderSide(color: ScColors.darkBorder),
      shape: const StadiumBorder(),
      labelStyle: textTheme.labelMedium,
      secondaryLabelStyle: textTheme.labelMedium?.copyWith(
        color: ScColors.lightGold,
      ),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: ScColors.darkSurface,
      surfaceTintColor: Colors.transparent,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(ScRadii.panel)),
        side: BorderSide(color: ScColors.darkBorder),
      ),
      titleTextStyle: textTheme.headlineSmall,
      contentTextStyle: textTheme.bodyMedium,
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: ScColors.darkSurface,
      surfaceTintColor: Colors.transparent,
      modalBackgroundColor: ScColors.darkSurface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(ScRadii.panel)),
      ),
    ),
    snackBarTheme: SnackBarThemeData(
      backgroundColor: ScColors.darkSurface,
      contentTextStyle: textTheme.bodyMedium,
      actionTextColor: ScColors.lightGold,
      behavior: SnackBarBehavior.floating,
      shape: const RoundedRectangleBorder(borderRadius: radiusControl),
    ),
    progressIndicatorTheme: const ProgressIndicatorThemeData(
      color: ScColors.lightGold,
      linearTrackColor: ScColors.darkBorder,
      circularTrackColor: ScColors.darkBorder,
    ),
    listTileTheme: const ListTileThemeData(
      iconColor: ScColors.lightGold,
      textColor: ScColors.softWhite,
    ),
    textSelectionTheme: const TextSelectionThemeData(
      cursorColor: ScColors.lightGold,
      selectionColor: Color(0xFF3A3220),
      selectionHandleColor: ScColors.lightGold,
    ),
    switchTheme: SwitchThemeData(
      thumbColor: const WidgetStatePropertyAll(ScColors.darkBackground),
      trackColor: WidgetStateProperty.resolveWith(
        (states) => states.contains(WidgetState.selected)
            ? ScColors.gold
            : ScColors.darkBorder,
      ),
      trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
    ),
    dropdownMenuTheme: DropdownMenuThemeData(
      textStyle: textTheme.bodyMedium,
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(borderRadius: radiusControl),
      ),
    ),
    tooltipTheme: TooltipThemeData(
      decoration: BoxDecoration(
        color: ScColors.darkSurface,
        borderRadius: BorderRadius.circular(6),
      ),
      textStyle: textTheme.bodySmall,
    ),
  );
}
