# Student Flutter Screen Register

The destinations below are registered in GoRouter under /app/modules/<module>/<screen>.
Existing routes map to retained API-backed screens where one exists. Other entries are foundation screens that display the required contract and no fabricated records.

| Module | Route | Readiness | Data dependency |
|---|---|---|---|
| Academic | /app/modules/academic | connected | Authenticated student profile and institution-owned /academic/* structures. |
| Account | /app/modules/account | connected | Existing /auth/me, role, security, preference and session endpoints. |
| Assessment Awareness | /app/modules/assessment_awareness | foundation | Assessment schedule and released-result read contracts only. Formal execution and submissions remain in the PWA. |
| Communication | /app/modules/communication | connected | Existing /messages/* and conversation request endpoints. |
| Community | /app/modules/community | foundation | Community directory, feed, moderation and post contracts for student scope. |
| Events | /app/modules/events | connected | Existing /events/* directory, registration and reminder services. |
| Governance | /app/modules/governance | connected | Backend election and leadership endpoints; eligibility, voting and outcomes remain server-authoritative. |
| Groups | /app/modules/groups | connected | Backend-authorized /groups/* membership, discovery and workspace contracts. |
| Home | /app/modules/home | connected | Connected dashboard resources: /announcements, /events, /opportunities, /notifications. |
| Innovation | /app/modules/innovation | foundation | Innovation challenge, solution workspace and contribution contracts. |
| Learning | /app/modules/learning | connected | Academic resource and unit discussion contracts; offline files require signed download URLs. |
| Mentorship | /app/modules/mentorship | foundation | Mentor directory, request and session endpoints; verify student mobile scope. |
| Opportunities | /app/modules/opportunities | connected | Existing opportunity feed; saved state, eligibility and application status contracts need confirmation. |
| Portfolio | /app/modules/portfolio | connected | Existing student portfolio/showcase data; confirm skill, certificate and evidence contracts. |
| Projects | /app/modules/projects | connected | Existing /projects/* team, task, milestone and showcase services. |
| Representation | /app/modules/representation | foundation | Institutional representation endpoints and scope-filtered records; confirm mobile response contracts. |
| Subscriptions and Payments | /app/modules/subscriptions | foundation | Subscription and payment initiation/status contracts; never infer payment success on-device. |
| Student Support | /app/modules/support | foundation | Student support request and help-centre contracts; separate from the Comrade Support product. |
| Timetable | /app/modules/timetable | foundation | Academic timetable and calendar contracts; no institutional schedule records are fabricated. |

## Registered screens

### Academic

- Academic Overview (/app/modules/academic/academic-overview) ? Student-facing academic overview in the academic module.
- My Course (/app/modules/academic/my-course) ? Student-facing my course in the academic module.
- Academic Years (/app/modules/academic/academic-years) ? Student-facing academic years in the academic module.
- Semester Details (/app/modules/academic/semester-details) ? Student-facing semester details in the academic module.
- My Units (/app/modules/academic/my-units) ? Student-facing my units in the academic module.
- Unit Details (/app/modules/academic/unit-details) ? Student-facing unit details in the academic module.
- Academic Records (/app/modules/academic/academic-records) ? Student-facing academic records in the academic module.
- Academic Announcements (/app/modules/academic/academic-announcements) ? Student-facing academic announcements in the academic module.

### Account

- Student Profile (/app/modules/account/student-profile) ? Student-facing student profile in the account module.
- Personal Information (/app/modules/account/personal-information) ? Student-facing personal information in the account module.
- Academic Profile (/app/modules/account/academic-profile) ? Student-facing academic profile in the account module.
- Edit Profile (/app/modules/account/edit-profile) ? Student-facing edit profile in the account module.
- Privacy Settings (/app/modules/account/privacy-settings) ? Student-facing privacy settings in the account module.
- Security Settings (/app/modules/account/security-settings) ? Student-facing security settings in the account module.
- App Preferences (/app/modules/account/app-preferences) ? Student-facing app preferences in the account module.
- Active Sessions (/app/modules/account/active-sessions) ? Student-facing active sessions in the account module.
- Logout (/app/modules/account/logout) ? Student-facing logout in the account module.

### Assessment Awareness

- Assessment Overview (/app/modules/assessment_awareness/assessment-overview) ? Student-facing assessment overview in the assessment awareness module.
- Upcoming Assessments (/app/modules/assessment_awareness/upcoming-assessments) ? Student-facing upcoming assessments in the assessment awareness module.
- Assessment Details (/app/modules/assessment_awareness/assessment-details) ? Student-facing assessment details in the assessment awareness module.
- Assessment Instructions (/app/modules/assessment_awareness/assessment-instructions) ? Student-facing assessment instructions in the assessment awareness module.
- Assessment Status (/app/modules/assessment_awareness/assessment-status) ? Student-facing assessment status in the assessment awareness module.
- Released Results (/app/modules/assessment_awareness/released-results) ? Student-facing released results in the assessment awareness module.
- Assessment History (/app/modules/assessment_awareness/assessment-history) ? Student-facing assessment history in the assessment awareness module.

### Communication

- Messages (/app/modules/communication/messages) ? Student-facing messages in the communication module.
- Conversation (/app/modules/communication/conversation) ? Student-facing conversation in the communication module.
- Contacts and People (/app/modules/communication/contacts-and-people) ? Student-facing contacts and people in the communication module.
- Communication Details (/app/modules/communication/communication-details) ? Student-facing communication details in the communication module.

### Community

- Community Home (/app/modules/community/community-home) ? Student-facing community home in the community module.
- Organizations Directory (/app/modules/community/organizations-directory) ? Student-facing organizations directory in the community module.
- Organization Details (/app/modules/community/organization-details) ? Student-facing organization details in the community module.
- Community Feed (/app/modules/community/community-feed) ? Student-facing community feed in the community module.
- Post Details (/app/modules/community/post-details) ? Student-facing post details in the community module.
- Student Activities (/app/modules/community/student-activities) ? Student-facing student activities in the community module.

### Events

- Events Directory (/app/modules/events/events-directory) ? Student-facing events directory in the events module.
- Event Details (/app/modules/events/event-details) ? Student-facing event details in the events module.
- Event Registration (/app/modules/events/event-registration) ? Student-facing event registration in the events module.
- My Events (/app/modules/events/my-events) ? Student-facing my events in the events module.
- Event Reminders (/app/modules/events/event-reminders) ? Student-facing event reminders in the events module.

### Governance

- Governance Home (/app/modules/governance/governance-home) ? Student-facing governance home in the governance module.
- Group Leadership (/app/modules/governance/group-leadership) ? Student-facing group leadership in the governance module.
- Elections (/app/modules/governance/elections) ? Student-facing elections in the governance module.
- Election Details (/app/modules/governance/election-details) ? Student-facing election details in the governance module.
- Candidate Profiles (/app/modules/governance/candidate-profiles) ? Student-facing candidate profiles in the governance module.
- Voting Screen (/app/modules/governance/voting-screen) ? Student-facing voting screen in the governance module.
- Election Results (/app/modules/governance/election-results) ? Student-facing election results in the governance module.
- Governance History (/app/modules/governance/governance-history) ? Student-facing governance history in the governance module.
- Impeachment and Resignation (/app/modules/governance/impeachment-and-resignation) ? Student-facing impeachment and resignation in the governance module.
- Representation Directory (/app/modules/governance/representation-directory) ? Student-facing representation directory in the governance module.

### Groups

- My Groups (/app/modules/groups/my-groups) ? Student-facing my groups in the groups module.
- Discover Groups (/app/modules/groups/discover-groups) ? Student-facing discover groups in the groups module.
- Create Group (/app/modules/groups/create-group) ? Student-facing create group in the groups module.
- Group Details (/app/modules/groups/group-details) ? Student-facing group details in the groups module.
- Group Workspace (/app/modules/groups/group-workspace) ? Student-facing group workspace in the groups module.
- Group Members (/app/modules/groups/group-members) ? Student-facing group members in the groups module.
- Join Group (/app/modules/groups/join-group) ? Student-facing join group in the groups module.
- Group Requests (/app/modules/groups/group-requests) ? Student-facing group requests in the groups module.
- Group Resources (/app/modules/groups/group-resources) ? Student-facing group resources in the groups module.
- Group Discussions (/app/modules/groups/group-discussions) ? Student-facing group discussions in the groups module.
- Group Activities (/app/modules/groups/group-activities) ? Student-facing group activities in the groups module.
- Group Settings (/app/modules/groups/group-settings) ? Student-facing group settings in the groups module.

### Home

- Student Dashboard (/app/modules/home/student-dashboard) ? Student-facing student dashboard in the home module.
- Notifications (/app/modules/home/notifications) ? Student-facing notifications in the home module.
- Notification Details (/app/modules/home/notification-details) ? Student-facing notification details in the home module.
- Global Search (/app/modules/home/global-search) ? Student-facing global search in the home module.
- Quick Access (/app/modules/home/quick-access) ? Student-facing quick access in the home module.

### Innovation

- Innovation Home (/app/modules/innovation/innovation-home) ? Student-facing innovation home in the innovation module.
- Innovation Challenges (/app/modules/innovation/innovation-challenges) ? Student-facing innovation challenges in the innovation module.
- Challenge Details (/app/modules/innovation/challenge-details) ? Student-facing challenge details in the innovation module.
- Solution Workspace (/app/modules/innovation/solution-workspace) ? Student-facing solution workspace in the innovation module.
- Innovation Contributions (/app/modules/innovation/innovation-contributions) ? Student-facing innovation contributions in the innovation module.

### Learning

- Learning Home (/app/modules/learning/learning-home) ? Student-facing learning home in the learning module.
- Resource Library (/app/modules/learning/resource-library) ? Student-facing resource library in the learning module.
- Resource Details (/app/modules/learning/resource-details) ? Student-facing resource details in the learning module.
- Study Discussions (/app/modules/learning/study-discussions) ? Student-facing study discussions in the learning module.
- Discussion Details (/app/modules/learning/discussion-details) ? Student-facing discussion details in the learning module.
- Saved Resources (/app/modules/learning/saved-resources) ? Student-facing saved resources in the learning module.
- Downloads (/app/modules/learning/downloads) ? Student-facing downloads in the learning module.

### Mentorship

- Mentorship Home (/app/modules/mentorship/mentorship-home) ? Student-facing mentorship home in the mentorship module.
- Mentor Directory (/app/modules/mentorship/mentor-directory) ? Student-facing mentor directory in the mentorship module.
- Mentor Profile (/app/modules/mentorship/mentor-profile) ? Student-facing mentor profile in the mentorship module.
- Mentorship Requests (/app/modules/mentorship/mentorship-requests) ? Student-facing mentorship requests in the mentorship module.
- Mentorship Session (/app/modules/mentorship/mentorship-session) ? Student-facing mentorship session in the mentorship module.

### Opportunities

- Opportunities Directory (/app/modules/opportunities/opportunities-directory) ? Student-facing opportunities directory in the opportunities module.
- Opportunity Details (/app/modules/opportunities/opportunity-details) ? Student-facing opportunity details in the opportunities module.
- Eligibility Information (/app/modules/opportunities/eligibility-information) ? Student-facing eligibility information in the opportunities module.
- Saved Opportunities (/app/modules/opportunities/saved-opportunities) ? Student-facing saved opportunities in the opportunities module.
- Application Status (/app/modules/opportunities/application-status) ? Student-facing application status in the opportunities module.

### Portfolio

- My Portfolio (/app/modules/portfolio/my-portfolio) ? Student-facing my portfolio in the portfolio module.
- Skills (/app/modules/portfolio/skills) ? Student-facing skills in the portfolio module.
- Contributions (/app/modules/portfolio/contributions) ? Student-facing contributions in the portfolio module.
- Certificates (/app/modules/portfolio/certificates) ? Student-facing certificates in the portfolio module.
- Portfolio Evidence (/app/modules/portfolio/portfolio-evidence) ? Student-facing portfolio evidence in the portfolio module.

### Projects

- Projects Home (/app/modules/projects/projects-home) ? Student-facing projects home in the projects module.
- Project Discovery (/app/modules/projects/project-discovery) ? Student-facing project discovery in the projects module.
- Create Project (/app/modules/projects/create-project) ? Student-facing create project in the projects module.
- Project Details (/app/modules/projects/project-details) ? Student-facing project details in the projects module.
- Project Team (/app/modules/projects/project-team) ? Student-facing project team in the projects module.
- Tasks (/app/modules/projects/tasks) ? Student-facing tasks in the projects module.
- Task Details (/app/modules/projects/task-details) ? Student-facing task details in the projects module.
- Milestones (/app/modules/projects/milestones) ? Student-facing milestones in the projects module.
- Project Files (/app/modules/projects/project-files) ? Student-facing project files in the projects module.
- Project Discussions (/app/modules/projects/project-discussions) ? Student-facing project discussions in the projects module.
- Submission Preparation (/app/modules/projects/submission-preparation) ? Student-facing submission preparation in the projects module.

### Representation

- Unit Representation (/app/modules/representation/unit-representation) ? Student-facing unit representation in the representation module.
- School Representation (/app/modules/representation/school-representation) ? Student-facing school representation in the representation module.
- Institution Representation (/app/modules/representation/institution-representation) ? Student-facing institution representation in the representation module.
- Representative Profiles (/app/modules/representation/representative-profiles) ? Student-facing representative profiles in the representation module.
- Representation History (/app/modules/representation/representation-history) ? Student-facing representation history in the representation module.
- Relevant Notices (/app/modules/representation/relevant-notices) ? Student-facing relevant notices in the representation module.

### Subscriptions and Payments

- Subscription Overview (/app/modules/subscriptions/subscription-overview) ? Student-facing subscription overview in the subscriptions and payments module.
- Available Plans (/app/modules/subscriptions/available-plans) ? Student-facing available plans in the subscriptions and payments module.
- Current Subscription (/app/modules/subscriptions/current-subscription) ? Student-facing current subscription in the subscriptions and payments module.
- Payment Initiation (/app/modules/subscriptions/payment-initiation) ? Student-facing payment initiation in the subscriptions and payments module.
- Payment Status (/app/modules/subscriptions/payment-status) ? Student-facing payment status in the subscriptions and payments module.
- Payment History (/app/modules/subscriptions/payment-history) ? Student-facing payment history in the subscriptions and payments module.
- Receipts (/app/modules/subscriptions/receipts) ? Student-facing receipts in the subscriptions and payments module.

### Student Support

- Support Home (/app/modules/support/support-home) ? Student-facing support home in the student support module.
- Support Requests (/app/modules/support/support-requests) ? Student-facing support requests in the student support module.
- New Support Request (/app/modules/support/new-support-request) ? Student-facing new support request in the student support module.
- Request Details (/app/modules/support/request-details) ? Student-facing request details in the student support module.
- Help Centre (/app/modules/support/help-centre) ? Student-facing help centre in the student support module.

### Timetable

- Timetable (/app/modules/timetable/timetable) ? Student-facing timetable in the timetable module.
- Class Details (/app/modules/timetable/class-details) ? Student-facing class details in the timetable module.
- Academic Calendar (/app/modules/timetable/academic-calendar) ? Student-facing academic calendar in the timetable module.
- Personal Schedule (/app/modules/timetable/personal-schedule) ? Student-facing personal schedule in the timetable module.
- Schedule Details (/app/modules/timetable/schedule-details) ? Student-facing schedule details in the timetable module.

## Authentication and onboarding

- Splash and welcome screens are implemented in the authentication flow.
- Login, student registration, email verification and forgot password are retained from the existing app.
- Institutional verification status, student profile setup, account readiness and reset password have navigable foundation routes.
- Login branding uses an approved institution profile returned by the backend and falls back to N.O.U. Digital Systems when the profile/logo is absent or cannot load.

## Existing authenticated routes

Existing backend-connected destinations remain available for home feed, academics, groups, governance, messages, projects, profile/account, events, resources, timetable, notifications, and assessment awareness. Route builders are in lib/core/routing/app_router.dart; shared navigation and shell behavior are in lib/screens/shell.dart.

Assessment execution, examination workspaces and formal submissions are intentionally not registered in the Native Student App.
