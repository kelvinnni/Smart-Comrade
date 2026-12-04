class Routes {
  static const splash = '/';
  static const welcome = '/welcome';
  static const login = '/login';
  static const registerPersonal = '/register/personal';
  static const verifyEmail = '/register/verify';
  static const registerInstitution = '/register/institution';
  static const registerReview = '/register/review';
  static const forgotPassword = '/forgot-password';
  static const resetPassword = '/reset-password';
  static const institutionalVerification =
      '/registration/institutional-verification';
  static const profileSetup = '/registration/profile-setup';
  static const accountReadiness = '/registration/account-readiness';
  static const permissionRestricted = '/permission-restricted';

  static const shell = '/app';
  static const home = '/app/home';
  static const article = '/app/article';
  static const publisher = '/app/publisher';
  static const discussion = '/app/discussion';
  static const event = '/app/event';
  static const opportunity = '/app/opportunity';
  static const search = '/app/search';
  static const notifications = '/app/notifications';
  static const report = '/app/report';
  static const messages = '/app/messages';
  static const conversation = '/app/conversation';

  static const groups = '/app/groups';
  static const groupDetail = '/app/groups/detail';
  static const groupMembers = '/app/groups/members';
  static const groupDiscussions = '/app/groups/discussions';
  static const groupResources = '/app/groups/resources';
  static const groupActivities = '/app/groups/activities';
  static const groupManagement = '/app/groups/manage';
  static const createPost = '/app/groups/post';
  static const groupAnnouncements = '/app/groups/announcements';

  static const academics = '/app/academics';
  static const academicProfile = '/app/academics/profile';
  static const institution = '/app/academics/institution';
  static const school = '/app/academics/school';
  static const programme = '/app/academics/programme';
  static const units = '/app/academics/units';
  static const unitDetail = '/app/academics/unit';
  static const timetable = '/app/academics/timetable';
  static const resources = '/app/academics/resources';
  static const resourceViewer = '/app/academics/resource';
  static const calendar = '/app/academics/calendar';
  static const academicUpdates = '/app/academics/updates';
  static const assessments = '/app/academics/assessments';
  static const assessmentSummary = '/app/academics/assessment';

  static const projects = '/app/projects';
  static const projectDetail = '/app/projects/detail';
  static const createProject = '/app/projects/create';
  static const projectTeam = '/app/projects/team';
  static const projectWorkspace = '/app/projects/workspace';
  static const projectTasks = '/app/projects/tasks';
  static const projectMilestones = '/app/projects/milestones';
  static const showcase = '/app/projects/showcase';
  static const portfolio = '/app/projects/portfolio';

  static const profile = '/app/profile';
  static const editProfile = '/app/profile/edit';
  static const roles = '/app/profile/roles';
  static const achievements = '/app/profile/achievements';
  static const activity = '/app/profile/activity';
  static const account = '/app/profile/account';
  static const settings = '/app/profile/settings';
  static const privacy = '/app/profile/privacy';
  static const notificationSettings = '/app/profile/notifications';
  static const appearance = '/app/profile/appearance';
  static const language = '/app/profile/language';
  static const accessibility = '/app/profile/accessibility';
  static const storage = '/app/profile/storage';
  static const help = '/app/profile/help';
  static const about = '/app/profile/about';

  static const events = '/app/events';
  static const elections = '/app/elections';
  static const candidate = '/app/elections/candidate';
  static const voting = '/app/elections/vote';
  static const leadership = '/app/leadership';
  static const manageMembers = '/app/leadership/members';
  static const membershipRequests = '/app/leadership/requests';
  static const manageAnnouncements = '/app/leadership/announcements';
  static const unitAdmin = '/app/leadership/unit';
  static const records = '/app/records';
  static const resource = '/app/records/:slug';

  static const mentorship = '/app/mentorship';

  static const representation = '/app/representation';
  static const representationGroup = '/app/representation/group';
  static const representationGroupWorkspace = '/app/representation/group/workspace';
  static const representationSchool = '/app/representation/school';
  static const representationInstitution = '/app/representation/institution';
  static const representationCounty = '/app/representation/county';
  static const representationReports = '/app/representation/reports';

  static const study = '/app/learning';
  static const studyPlan = '/app/learning/study-plan';
  static const studySession = '/app/learning/session';
  static const missedClasses = '/app/timetable/missed-classes';

  static const community = '/app/community';
  static const more = '/app/more';
  static const modulePattern = '/app/modules/:feature/:screen';
  static const moduleFeaturePattern = '/app/modules/:feature';
  static String module(String feature, [String? screen]) => screen == null
      ? '/app/modules/$feature'
      : '/app/modules/$feature/$screen';
}
