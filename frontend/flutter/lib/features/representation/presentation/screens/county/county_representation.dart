import 'package:material_ui/material_ui.dart';

import '../../../../../core/routing/smart_navigator.dart';
import '../../../../../core/routes.dart';
import '../../../../../widgets/ui.dart';
import '../shared/representation_shared.dart';

/// County-level student representation.
///
/// County impeachment voting is reserved for eligible elected student
/// administrators. The voting control is shown here, but the backend validates
/// eligibility and records the ballot. Reading a county record and voting in a
/// county case are separate permissions.
class CountyRepresentationScreen extends StatelessWidget {
  const CountyRepresentationScreen({super.key});

  void _open(BuildContext context, String route) => SmartNavigator.pushNamed(context, route);

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'County representation',
      subtitle: 'County-wide student representation and oversight',
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 8, 18, 32),
        children: [
          const SectionLabel('Elections'),
          const RepresentationElectionsSection(level: 'county'),
          const SectionLabel('Impeachment voting'),
          const RepresentationCasesSection(level: 'county', allowVoting: true),
          Text(
            'Only eligible elected student administrators may vote. Votes are '
            'recorded against the case and cannot be changed after submission.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SectionLabel('Participating institutions'),
          ListRow(
            title: 'Institutions in your county',
            subtitle: 'View participating institutions and their representatives',
            icon: Icons.account_balance_outlined,
            onTap: () => _open(context, Routes.representationInstitution),
          ),
          ListRow(
            title: 'County representation directory',
            subtitle: 'View authorized county representation structures',
            icon: Icons.people_outline,
            onTap: () => _open(context, Routes.leadership),
          ),
          const SectionLabel('Matters and reports'),
          ListRow(
            title: 'County issues and requests',
            subtitle: 'Track matters escalated from institutions',
            icon: Icons.report_outlined,
            onTap: () => _open(context, Routes.representationReports),
          ),
          ListRow(
            title: 'County reports and analytics',
            subtitle: 'Review permitted representation summaries',
            icon: Icons.insights_outlined,
            onTap: () => _open(context, Routes.representationReports),
          ),
          const SectionLabel('Governance'),
          ListRow(
            title: 'County meetings',
            subtitle: 'Coordinate county representation meetings',
            icon: Icons.event_note_outlined,
            onTap: () => _open(context, Routes.representationGroup),
          ),
          ListRow(
            title: 'County leadership',
            subtitle: 'View leadership and responsibilities',
            icon: Icons.workspace_premium_outlined,
            onTap: () => _open(context, Routes.leadership),
          ),
        ],
      ),
    );
  }
}
