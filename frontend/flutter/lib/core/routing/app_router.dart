import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../features/feature_catalog.dart';
import '../../features/shared/presentation/feature_foundation_page.dart';
import '../../features/account/presentation/screens/more_services_screen.dart';
import '../../features/community/presentation/screens/community_home_screen.dart';
import '../../features/authentication/presentation/screens/auth_foundation_screens.dart';
import '../../screens/academics.dart';
import '../../screens/auth.dart';
import '../../screens/governance.dart';
import '../../screens/groups.dart';
import '../../screens/home.dart';
import '../../screens/messages.dart';
import '../../screens/profile.dart';
import '../../screens/projects.dart';
import '../../screens/study.dart';
import '../../screens/mentorship.dart';
import '../../features/catalog/generated_resource_catalog.dart';
import '../../features/catalog/resource_screens.dart';
import '../../features/representation/presentation/screens/shared/representation_shared.dart';
import '../../features/representation/presentation/screens/group/group_representation.dart';
import '../../features/representation/presentation/screens/school/school_representation.dart';
import '../../features/representation/presentation/screens/institution/institution_representation.dart';
import '../../features/representation/presentation/screens/county/county_representation.dart';
import '../../screens/shell.dart';
import '../../state/auth.dart';
import 'route_access_policy.dart';
import '../routes.dart';

GoRouter createAppRouter(AuthProvider auth) {
  final appRoutes = <GoRoute>[
    GoRoute(
      path: Routes.home,
      builder: (_, _) => const HomeFeedScreen(embedded: true),
    ),
    GoRoute(
      path: Routes.article,
      builder: (_, state) => ArticleScreen(item: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.publisher,
      builder: (_, state) => PublisherScreen(publisher: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.discussion,
      builder: (_, state) => DiscussionDetailScreen(topic: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.event,
      builder: (_, state) => EventDetailScreen(event: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.opportunity,
      builder: (_, state) =>
          OpportunityDetailScreen(opportunity: _map(state.extra)),
    ),
    GoRoute(path: Routes.search, builder: (_, _) => const SearchScreen()),
    GoRoute(
      path: Routes.notifications,
      builder: (_, _) => const NotificationCentreScreen(),
    ),
    GoRoute(
      path: Routes.report,
      builder: (_, state) => ReportContentScreen(target: _map(state.extra)),
    ),
    GoRoute(path: Routes.messages, builder: (_, _) => const InboxScreen()),
    GoRoute(
      path: Routes.conversation,
      builder: (_, state) =>
          ConversationScreen(conversation: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groups,
      builder: (_, _) => const GroupsScreen(embedded: true),
    ),
    GoRoute(
      path: Routes.groupDetail,
      builder: (_, state) => GroupDetailScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groupMembers,
      builder: (_, state) => GroupMembersScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groupDiscussions,
      builder: (_, state) => GroupDiscussionsScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groupResources,
      builder: (_, state) => GroupResourcesScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groupActivities,
      builder: (_, state) => GroupActivitiesScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groupManagement,
      builder: (_, state) => GroupManagementScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.createPost,
      builder: (_, state) => CreatePostScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.groupAnnouncements,
      builder: (_, state) => GroupAnnouncementsScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.academics,
      builder: (_, _) => const AcademicsScreen(embedded: true),
    ),
    GoRoute(
      path: Routes.academicProfile,
      builder: (_, _) => const AcademicProfileScreen(),
    ),
    GoRoute(
      path: Routes.institution,
      builder: (_, state) => InstitutionScreen(institution: _map(state.extra)),
    ),
    GoRoute(path: Routes.school, builder: (_, _) => const SchoolScreen()),
    GoRoute(
      path: Routes.programme,
      builder: (_, _) => const ProgrammeScreen(),
    ),
    GoRoute(path: Routes.units, builder: (_, _) => const UnitsScreen()),
    GoRoute(
      path: Routes.unitDetail,
      builder: (_, state) => UnitDetailScreen(unit: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.timetable,
      builder: (_, _) => const TimetableScreen(),
    ),
    GoRoute(
      path: Routes.resources,
      builder: (_, _) => const ResourcesScreen(),
    ),
    GoRoute(
      path: Routes.resourceViewer,
      builder: (_, state) => ResourceViewerScreen(resource: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.calendar,
      builder: (_, _) => const AcademicCalendarScreen(),
    ),
    GoRoute(
      path: Routes.academicUpdates,
      builder: (_, _) => const AcademicUpdatesScreen(),
    ),
    GoRoute(
      path: Routes.assessments,
      builder: (_, _) => const AssessmentsScreen(),
    ),
    GoRoute(
      path: Routes.assessmentSummary,
      builder: (_, state) =>
          AssessmentSummaryScreen(assessment: _map(state.extra)),
    ),
    GoRoute(path: Routes.projects, builder: (_, _) => const ProjectsScreen()),
    GoRoute(
      path: Routes.projectDetail,
      builder: (_, state) => ProjectDetailScreen(project: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.createProject,
      builder: (_, _) => const CreateProjectScreen(),
    ),
    GoRoute(
      path: Routes.projectTeam,
      builder: (_, state) => ProjectTeamScreen(project: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.projectWorkspace,
      builder: (_, state) => ProjectWorkspaceScreen(project: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.projectTasks,
      builder: (_, state) => ProjectTasksScreen(project: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.projectMilestones,
      builder: (_, state) =>
          ProjectMilestonesScreen(project: _map(state.extra)),
    ),
    GoRoute(path: Routes.showcase, builder: (_, _) => const ShowcaseScreen()),
    GoRoute(
      path: Routes.portfolio,
      builder: (_, _) => const PortfolioScreen(),
    ),
    GoRoute(path: Routes.profile, builder: (_, _) => const ProfileScreen()),
    GoRoute(
      path: Routes.editProfile,
      builder: (_, _) => const EditProfileScreen(),
    ),
    GoRoute(path: Routes.roles, builder: (_, _) => const RolesScreen()),
    GoRoute(
      path: Routes.achievements,
      builder: (_, _) => const AchievementsScreen(),
    ),
    GoRoute(path: Routes.activity, builder: (_, _) => const ActivityScreen()),
    GoRoute(path: Routes.account, builder: (_, _) => const AccountScreen()),
    GoRoute(path: Routes.settings, builder: (_, _) => const SettingsScreen()),
    GoRoute(
      path: Routes.privacy,
      builder: (_, _) => const PrivacySecurityScreen(),
    ),
    GoRoute(
      path: Routes.notificationSettings,
      builder: (_, _) => const NotificationSettingsScreen(),
    ),
    GoRoute(
      path: Routes.appearance,
      builder: (_, _) => const AppearanceScreen(),
    ),
    GoRoute(
      path: Routes.language,
      builder: (_, _) => const LanguageRegionScreen(),
    ),
    GoRoute(
      path: Routes.accessibility,
      builder: (_, _) => const AccessibilityScreen(),
    ),
    GoRoute(path: Routes.storage, builder: (_, _) => const StorageScreen()),
    GoRoute(path: Routes.help, builder: (_, _) => const HelpScreen()),
    GoRoute(path: Routes.about, builder: (_, _) => const AboutScreen()),
    GoRoute(path: Routes.events, builder: (_, _) => const EventsScreen()),
    GoRoute(
      path: Routes.elections,
      builder: (_, _) => const ElectionsScreen(),
    ),
    GoRoute(
      path: Routes.candidate,
      builder: (_, state) =>
          CandidateDetailScreen(candidate: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.voting,
      builder: (_, state) => VotingScreen(election: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.leadership,
      builder: (_, _) => const LeadershipDashboardScreen(),
    ),
    GoRoute(
      path: Routes.manageMembers,
      builder: (_, state) => GroupMembersScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.membershipRequests,
      builder: (_, state) => MembershipRequestsScreen(group: _map(state.extra)),
    ),
    GoRoute(
      path: Routes.manageAnnouncements,
      builder: (_, _) => const ManageAnnouncementsScreen(),
    ),
    GoRoute(
      path: Routes.unitAdmin,
      builder: (_, _) => const UnitAdminScreen(),
    ),
    GoRoute(
      path: Routes.records,
      builder: (_, _) => const ResourceCatalogScreen(),
    ),
    GoRoute(
      path: Routes.resource,
      builder: (_, state) {
        final slug = state.pathParameters['slug'] ?? '';
        for (final spec in resourceCatalog) {
          if (spec.slug == slug) return ResourceDirectoryScreen(spec: spec);
        }
        return const ResourceNotFoundScreen();
      },
    ),
    GoRoute(
      path: Routes.mentorship,
      builder: (_, _) => const MentorshipScreen(),
    ),
    GoRoute(
      path: Routes.representation,
      builder: (_, _) => const RepresentationHubScreen(),
    ),
    GoRoute(
      path: Routes.representationGroup,
      builder: (_, _) => const GroupRepresentationScreen(),
    ),
    GoRoute(
      path: Routes.representationGroupWorkspace,
      builder: (_, state) {
        final args = _map(state.extra);
        return GroupRepresentationWorkspace(
          groupId: (args['id'] ?? '').toString(),
          groupName: (args['name'] ?? 'Group').toString(),
        );
      },
    ),
    GoRoute(
      path: Routes.representationSchool,
      builder: (_, _) => const SchoolRepresentationScreen(),
    ),
    GoRoute(
      path: Routes.representationInstitution,
      builder: (_, _) => const InstitutionRepresentationScreen(),
    ),
    GoRoute(
      path: Routes.representationCounty,
      builder: (_, _) => const CountyRepresentationScreen(),
    ),
    GoRoute(
      path: Routes.representationReports,
      builder: (_, _) => const RepresentationReportsScreen(),
    ),
    GoRoute(
      path: Routes.study,
      builder: (_, _) => const SmartStudyScreen(),
    ),
    GoRoute(
      path: Routes.studyPlan,
      builder: (_, _) => const CreateStudyPlanScreen(),
    ),
    GoRoute(
      path: Routes.studySession,
      builder: (_, _) => const StudySessionScreen(),
    ),
    GoRoute(
      path: Routes.missedClasses,
      builder: (_, _) => const MissedClassesScreen(),
    ),
    GoRoute(
      path: Routes.community,
      builder: (_, _) => const CommunityHomeScreen(),
    ),
    GoRoute(path: Routes.more, builder: (_, _) => const MoreServicesScreen()),
    GoRoute(
      path: Routes.modulePattern,
      builder: (_, state) => _featurePage(
        state.pathParameters['feature']!,
        state.pathParameters['screen']!,
      ),
    ),
    GoRoute(
      path: Routes.moduleFeaturePattern,
      builder: (_, state) => _featureHome(state.pathParameters['feature']!),
    ),
  ];

  return GoRouter(
    initialLocation: auth.isAuthenticated ? Routes.home : Routes.welcome,
    refreshListenable: auth,
    redirect: (context, state) {
      final location = state.matchedLocation;
      final requiredPermission = _requiredPermission(location);
      return RouteAccessPolicy.redirect(
        location: state.uri.toString(),
        isAuthenticated: auth.isAuthenticated,
        accountStatus: auth.user?['account_status']?.toString(),
        requiredPermission: requiredPermission,
        authorizationLoaded: auth.authorizationLoaded,
        hasPermission:
            requiredPermission != null &&
            auth.hasPermission(requiredPermission),
      );
    },
    routes: [
      GoRoute(path: Routes.splash, builder: (_, _) => const SplashScreen()),
      GoRoute(path: Routes.welcome, builder: (_, _) => const WelcomeScreen()),
      GoRoute(path: Routes.login, builder: (_, _) => const LoginScreen()),
      GoRoute(
        path: Routes.registerPersonal,
        builder: (_, _) => const RegisterPersonalScreen(),
      ),
      GoRoute(
        path: Routes.verifyEmail,
        builder: (_, state) => VerifyEmailScreen(
          email: state.extra is String ? state.extra as String : null,
        ),
      ),
      GoRoute(
        path: Routes.registerInstitution,
        builder: (_, state) =>
            RegisterInstitutionScreen(profile: _map(state.extra)),
      ),
      GoRoute(
        path: Routes.registerReview,
        builder: (_, state) => RegisterReviewScreen(payload: _map(state.extra)),
      ),
      GoRoute(
        path: Routes.forgotPassword,
        builder: (_, _) => const ForgotPasswordScreen(),
      ),
      GoRoute(
        path: Routes.resetPassword,
        builder: (_, _) => const ResetPasswordFoundationScreen(),
      ),
      GoRoute(
        path: Routes.institutionalVerification,
        builder: (_, _) => const InstitutionalVerificationScreen(),
      ),
      GoRoute(
        path: Routes.profileSetup,
        builder: (_, _) => const StudentProfileSetupScreen(),
      ),
      GoRoute(
        path: Routes.accountReadiness,
        builder: (_, _) => const AccountReadinessScreen(),
      ),
      GoRoute(
        path: Routes.permissionRestricted,
        builder: (_, state) => PermissionRestrictedScreen(
          permission: state.uri.queryParameters['permission'],
        ),
      ),
      GoRoute(path: Routes.shell, redirect: (_, _) => Routes.home),
      ShellRoute(
        builder: (context, state, child) => AppShell(child: child),
        routes: appRoutes,
      ),
    ],
    errorBuilder: (_, state) => Scaffold(
      appBar: AppBar(title: const Text('Page unavailable')),
      body: Center(
        child: Text(
          state.error?.toString() ?? 'This screen could not be opened.',
        ),
      ),
    ),
  );
}

String? _requiredPermission(String location) {
  switch (location) {
    case Routes.institution:
      return 'institution.view';
    case Routes.unitAdmin:
      return 'unit.view';
    case Routes.elections:
    case Routes.candidate:
    case Routes.voting:
      return 'election.view';
    default:
      return null;
  }
}

Map<String, dynamic> _map(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : const <String, dynamic>{};

Widget _featureHome(String slug) {
  final feature = FeatureCatalog.bySlug(slug);
  if (feature == null || feature.destinations.isEmpty) {
    return const FeatureNotFoundPage();
  }
  switch (slug) {
    case 'academic':
      return const AcademicsScreen(embedded: true);
    case 'groups':
      return const GroupsScreen(embedded: true);
    case 'projects':
      return const ProjectsScreen();
    case 'communication':
      return const InboxScreen();
    case 'events':
      return const EventsScreen();
    case 'governance':
      return const ElectionsScreen();
    case 'portfolio':
      return const PortfolioScreen();
    case 'account':
      return const ProfileScreen(embedded: true);
  }
  return FeatureFoundationPage(
    feature: feature,
    destination: feature.destinations.first,
  );
}

Widget _featurePage(String slug, String screen) {
  final feature = FeatureCatalog.bySlug(slug);
  if (feature == null) return const FeatureNotFoundPage();
  for (final destination in feature.destinations) {
    if (destination.slug == screen) {
      switch ('$slug/$screen') {
        case 'home/student-dashboard':
          return const HomeFeedScreen(embedded: true);
        case 'home/notifications':
        case 'home/notification-details':
          return const NotificationCentreScreen();
        case 'home/global-search':
          return const SearchScreen();
        case 'academic/academic-overview':
          return const AcademicsScreen(embedded: true);
        case 'academic/my-course':
          return const ProgrammeScreen();
        case 'academic/my-units':
          return const UnitsScreen();
        case 'academic/unit-details':
          return const UnitDetailScreen(unit: {});
        case 'academic/academic-years':
        case 'academic/semester-details':
        case 'academic/academic-records':
          return const AcademicProfileScreen();
        case 'academic/academic-announcements':
          return const AcademicUpdatesScreen();
        case 'groups/my-groups':
        case 'groups/discover-groups':
          return const GroupsScreen(embedded: true);
        case 'governance/governance-home':
        case 'governance/elections':
          return const ElectionsScreen();
        case 'governance/group-leadership':
          return const LeadershipDashboardScreen();
        case 'learning/learning-home':
          return const SmartStudyScreen();
        case 'learning/resource-library':
        case 'learning/resource-details':
          return const ResourcesScreen();
        case 'timetable/timetable':
          return const TimetableScreen();
        case 'timetable/academic-calendar':
          return const AcademicCalendarScreen();
        case 'communication/messages':
          return const InboxScreen();
        case 'projects/projects-home':
        case 'projects/project-discovery':
          return const ProjectsScreen();
        case 'portfolio/my-portfolio':
          return const PortfolioScreen();
        case 'assessment_awareness/assessment-overview':
        case 'assessment_awareness/upcoming-assessments':
          return const AssessmentsScreen();
        case 'events/events-directory':
          return const EventsScreen();
        case 'account/student-profile':
          return const ProfileScreen(embedded: true);
        case 'account/edit-profile':
          return const EditProfileScreen();
      }
      return FeatureFoundationPage(feature: feature, destination: destination);
    }
  }
  return const FeatureNotFoundPage();
}

class FeatureNotFoundPage extends StatelessWidget {
  const FeatureNotFoundPage({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Feature not found')),
    body: const Center(child: Text('This student screen is not registered.')),
  );
}
