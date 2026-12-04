import 'package:material_ui/material_ui.dart';

import '../../../../../core/routing/smart_navigator.dart';
import '../../../../../core/routes.dart';
import '../../../../../widgets/ui.dart';
import '../shared/representation_shared.dart';

/// School-level student representation.
///
/// School representatives coordinate the groups inside one school and escalate
/// matters that cannot be resolved locally. The backend scopes every call.
class SchoolRepresentationScreen extends StatelessWidget {
  const SchoolRepresentationScreen({super.key});

  void _open(BuildContext context, String route) => SmartNavigator.pushNamed(context, route);

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'School representation',
      subtitle: 'Coordinate representatives across your school',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
        children: [
          const SectionLabel('Elections'),
          const RepresentationElectionsSection(level: 'school'),
          const SectionLabel('Groups in your school'),
          ListRow(
            title: 'Group directory',
            subtitle: 'View the groups that make up your school',
            icon: Icons.folder_shared_outlined,
            onTap: () => _open(context, Routes.groups),
          ),
          const SectionLabel('Matters and reports'),
          ListRow(
            title: 'School issues and requests',
            subtitle: 'Escalate student matters to institution representatives',
            icon: Icons.report_outlined,
            onTap: () => _open(context, Routes.representationReports),
          ),
          ListRow(
            title: 'Representation reports',
            subtitle: 'Track reports you have submitted',
            icon: Icons.description_outlined,
            onTap: () => _open(context, Routes.representationReports),
          ),
          const SectionLabel('Governance'),
          ListRow(
            title: 'Impeachment records',
            subtitle: 'School-level cases visible to you',
            icon: Icons.gavel_outlined,
            onTap: () => _open(context, Routes.representationInstitution),
          ),
          ListRow(
            title: 'Meetings and minutes',
            subtitle: 'Schedule and review representation meetings',
            icon: Icons.event_note_outlined,
            onTap: () => _open(context, Routes.representationGroup),
          ),
          const SectionLabel('Leadership'),
          ListRow(
            title: 'School leadership',
            subtitle: 'View elected responsibilities and terms',
            icon: Icons.workspace_premium_outlined,
            onTap: () => _open(context, Routes.leadership),
          ),
        ],
      ),
    );
  }
}
