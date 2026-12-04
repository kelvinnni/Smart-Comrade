import 'package:material_ui/material_ui.dart';

import '../../../../../core/routing/smart_navigator.dart';
import '../../../../../core/routes.dart';
import '../../../../../widgets/ui.dart';
import '../shared/representation_shared.dart';

/// Institution-level student representation.
///
/// Includes the institution impeachment dialogue: cases at this level are
/// reviewed by the committee process the backend enforces. The app shows the
/// record and the current stage; it does not invent committee decisions.
class InstitutionRepresentationScreen extends StatelessWidget {
  const InstitutionRepresentationScreen({super.key});

  void _open(BuildContext context, String route) => SmartNavigator.pushNamed(context, route);

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Institution representation',
      subtitle: 'Institution-wide student representation and governance',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
        children: [
          const SectionLabel('Elections'),
          const RepresentationElectionsSection(level: 'institution'),
          const SectionLabel('Impeachment dialogue'),
          const RepresentationCasesSection(level: 'institution'),
          ListRow(
            title: 'Dialogue records',
            subtitle: 'Minutes, verdicts and filed records you may access',
            icon: Icons.folder_open_outlined,
            onTap: () => _open(context, Routes.representationReports),
          ),
          const SectionLabel('Schools'),
          ListRow(
            title: 'School representatives',
            subtitle: 'View representatives across institution schools',
            icon: Icons.badge_outlined,
            onTap: () => _open(context, Routes.leadership),
          ),
          ListRow(
            title: 'School reports',
            subtitle: 'Review reports escalated from schools',
            icon: Icons.description_outlined,
            onTap: () => _open(context, Routes.representationReports),
          ),
          const SectionLabel('Meetings'),
          ListRow(
            title: 'Institution meetings',
            subtitle: 'Coordinate representation meetings',
            icon: Icons.event_note_outlined,
            onTap: () => _open(context, Routes.representationGroup),
          ),
          ListRow(
            title: 'Institution leadership',
            subtitle: 'View elected responsibilities and terms',
            icon: Icons.workspace_premium_outlined,
            onTap: () => _open(context, Routes.leadership),
          ),
        ],
      ),
    );
  }
}
