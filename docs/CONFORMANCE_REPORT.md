# Flutter, Backend and Document Conformance Test

Generated: 2026-11-24 06:23 UTC

This is a repeatable evidence check, not a claim that every module is complete. `evidence-present` means the documented screens, named routes, backend routes and at least one Flutter-to-backend link are present. It still needs the manual checks in each module before a module can be called Implemented.

## Summary

| Metric | Value |
| --- | --- |
| Documented modules | 22 |
| Modules with all expected evidence present | 0 |
| Partial modules | 22 |
| Missing modules | 0 |
| Unique screen widgets referenced by the catalog | 78 |
| Expected backend routes found | 118 / 118 |
| Expected routes linked to a Flutter call | 69 / 118 |
| Flutter API calls checked | 72 |
| Flutter contract failures | 0 |
| PWA API calls checked | 115 |
| PWA contract failures | 0 |
| Runtime smoke (student) | 22 pass / 0 warn / 0 fail |
| Canonical /api/v1 routes | 957 |
| Heuristic student-facing routes | 553 |

## Current findings

- Module 1 User accounts: **partial**.
- Module 2 Academic structure: **partial**.
- Module 3 Student management: **partial**.
- Module 4 Group management: **partial**.
- Module 5 Unit coordination: **partial**.
- Module 6 Communication: **partial**.
- Module 7 Announcements: **partial**.
- Module 8 Notifications: **partial**.
- Module 9 Learning resources: **partial**.
- Module 10 Smart Study: **partial**.
- Module 11 Timetable and scheduling: **partial**.
- Module 12 Academic activities: **partial**.
- Module 13 Student communities: **partial**.
- Module 14 Peer assistance: **partial**.
- Module 15 Mentorship: **partial**.
- Module 16 Competency development: **partial**.
- Module 17 Project management: **partial**.
- Module 18 Innovation: **partial**.
- Module 19 Student portfolios: **partial**.
- Module 20 External engagement access: **partial**.
- Module 21 Elections and governance: **partial**.
- Module 22 Reporting and activity records: **partial**.

The static result is evidence of wiring, not proof of correct behaviour. The manual checks under each module and the runtime smoke results still decide whether a module is Implemented.

## Hard contract failures

No Flutter API call failed the method/path contract check.

## Module evidence

| # | Module | Screens | Routes | Backend | Linked | Result | Gaps |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | User accounts | 10/10 | 0/10 | 9/9 | 7 | partial | route constants without a generator case: login, registerPersonal, verifyEmail, registerInstitution, registerReview, forgotPassword, profile, account, privacy, settings; backend routes not called by Flutter: POST /auth/deactivate, POST /auth/reactivate |
| 2 | Academic structure | 4/4 | 0/4 | 6/6 | 1 | partial | route constants without a generator case: academicProfile, institution, school, programme; backend routes not called by Flutter: GET /academic/institutions, GET /academic/schools, GET /academic/courses, GET /academic/units, GET /academic/academic-years |
| 3 | Student management | 3/3 | 0/3 | 3/3 | 1 | partial | route constants without a generator case: academicProfile, units, unitDetail; backend routes not called by Flutter: GET /academic/student-enrollments, GET /academic/registration-statistics |
| 4 | Group management | 5/5 | 0/5 | 6/6 | 3 | partial | route constants without a generator case: groups, groupDetail, groupMembers, groupManagement, membershipRequests; backend routes not called by Flutter: POST /groups, GET /groups/{group_id}/members, GET /groups/{group_id}/officials |
| 5 | Unit coordination | 2/2 | 0/2 | 4/4 | 2 | partial | route constants without a generator case: unitAdmin, unitDetail; backend routes not called by Flutter: GET /unit-networks/{network_id}, GET /unit-offerings/{unit_offering_id}/discussions |
| 6 | Communication | 4/4 | 0/4 | 7/7 | 6 | partial | route constants without a generator case: messages, conversation, groupDiscussions, discussion; backend routes not called by Flutter: GET /communities/{community_id}/messages |
| 7 | Announcements | 3/3 | 0/3 | 5/5 | 3 | partial | route constants without a generator case: groupAnnouncements, manageAnnouncements, academicUpdates; backend routes not called by Flutter: GET /announcements/mine, GET /groups/{group_id}/announcements |
| 8 | Notifications | 2/2 | 0/2 | 6/6 | 3 | partial | route constants without a generator case: notifications, notificationSettings; backend routes not called by Flutter: GET /notifications/count, GET /auth/notification-preferences, PATCH /auth/notification-preferences |
| 9 | Learning resources | 3/3 | 0/3 | 5/5 | 1 | partial | route constants without a generator case: resources, resourceViewer, groupResources; backend routes not called by Flutter: GET /unit-offerings/{unit_offering_id}/resources, POST /unit-offerings/{unit_offering_id}/resources, POST /groups/{group_id}/uploads, GET /files/{file_id} |
| 10 | Smart Study | 4/4 | 0/4 | 8/8 | 7 | partial | route constants without a generator case: study, studyPlan, studySession, missedClasses; backend routes not called by Flutter: GET /productivity/insights |
| 11 | Timetable and scheduling | 2/2 | 0/2 | 4/4 | 2 | partial | route constants without a generator case: timetable, calendar; backend routes not called by Flutter: GET /groups/{group_id}/timetables, POST /groups/timetables/{timetable_id}/entries |
| 12 | Academic activities | 3/3 | 0/3 | 5/5 | 3 | partial | route constants without a generator case: events, event, groupActivities; backend routes not called by Flutter: GET /groups/{group_id}/activities, POST /groups/{group_id}/activities |
| 13 | Student communities | 2/2 | 0/2 | 4/4 | 0 | partial | route constants without a generator case: groups, groupDetail; no Flutter API call links to the expected backend routes |
| 14 | Peer assistance | 1/1 | 0/1 | 3/3 | 3 | partial | route constants without a generator case: discussion |
| 15 | Mentorship | 1/1 | 0/1 | 7/7 | 4 | partial | route constants without a generator case: mentorship; backend routes not called by Flutter: GET /mentorships, GET /mentorship-goals, GET /mentorship-sessions |
| 16 | Competency development | 3/3 | 0/3 | 4/4 | 1 | partial | route constants without a generator case: portfolio, achievements, activity; backend routes not called by Flutter: POST /awards, GET /projects/{project_id}/evaluations, POST /projects/{project_id}/peer-ratings |
| 17 | Project management | 7/7 | 0/7 | 9/9 | 9 | partial | route constants without a generator case: projects, createProject, projectDetail, projectTeam, projectWorkspace, projectTasks, projectMilestones |
| 18 | Innovation | 3/3 | 0/3 | 4/4 | 0 | partial | route constants without a generator case: createProject, projectWorkspace, showcase; no Flutter API call links to the expected backend routes |
| 19 | Student portfolios | 3/3 | 0/3 | 5/5 | 3 | partial | route constants without a generator case: portfolio, showcase, achievements; backend routes not called by Flutter: POST /portfolio/items, POST /projects/{project_id}/publication-requests |
| 20 | External engagement access | 3/3 | 0/3 | 3/3 | 1 | partial | route constants without a generator case: opportunity, article, publisher; backend routes not called by Flutter: GET /opportunities/for-me, GET /opportunities/{opportunity_id}/matches |
| 21 | Elections and governance | 8/8 | 0/8 | 7/7 | 5 | partial | route constants without a generator case: events, elections, candidate, voting, leadership, membershipRequests, manageAnnouncements, unitAdmin; backend routes not called by Flutter: GET /elections/{election_id}, POST /elections/{election_id}/candidates |
| 22 | Reporting and activity records | 2/2 | 0/2 | 4/4 | 4 | partial | route constants without a generator case: activity, report |

## Per-module evidence and manual checks

### 1. User accounts (Profile)

- Document: Full_Implementation.txt section 2, module 1; frontend-flutter.txt registration and settings
- Automated result: **partial**
- Screens found: LoginScreen, RegisterPersonalScreen, VerifyEmailScreen, RegisterInstitutionScreen, RegisterReviewScreen, ForgotPasswordScreen, ProfileScreen, AccountScreen, PrivacySecurityScreen, SettingsScreen
- Named routes mapped: none
- Backend routes found: POST /auth/login, POST /auth/register/student, POST /auth/verify-email, POST /auth/resend-otp, GET /auth/me, POST /auth/logout, POST /auth/change-password, POST /auth/deactivate, POST /auth/reactivate
- Backend routes called by Flutter: POST /auth/login, POST /auth/register/student, POST /auth/verify-email, POST /auth/resend-otp, GET /auth/me, POST /auth/logout, POST /auth/change-password
- Gaps: route constants without a generator case: login, registerPersonal, verifyEmail, registerInstitution, registerReview, forgotPassword, profile, account, privacy, settings; backend routes not called by Flutter: POST /auth/deactivate, POST /auth/reactivate
- [ ] Three-step registration persists the compulsory registration number
- [ ] Institution verification state is shown after submission
- [ ] Six-month institutional verification and deactivation policy are represented

### 2. Academic structure (Academics)

- Document: Full_Implementation.txt section 2, module 2; frontend-flutter.txt Academics
- Automated result: **partial**
- Screens found: AcademicProfileScreen, InstitutionScreen, SchoolScreen, ProgrammeScreen
- Named routes mapped: none
- Backend routes found: GET /academic/institutions, GET /academic/schools, GET /academic/courses, GET /academic/units, GET /academic/academic-years, GET /academic/semesters
- Backend routes called by Flutter: GET /academic/semesters
- Gaps: route constants without a generator case: academicProfile, institution, school, programme; backend routes not called by Flutter: GET /academic/institutions, GET /academic/schools, GET /academic/courses, GET /academic/units, GET /academic/academic-years
- [ ] Institution, school, programme, year and semester are all visible in one coherent academic profile
- [ ] Values come from the backend rather than placeholder text

### 3. Student management (Academics)

- Document: Full_Implementation.txt section 2, module 3
- Automated result: **partial**
- Screens found: AcademicProfileScreen, UnitsScreen, UnitDetailScreen
- Named routes mapped: none
- Backend routes found: GET /academic/student-enrollments, GET /academic/unit-memberships, GET /academic/registration-statistics
- Backend routes called by Flutter: GET /academic/unit-memberships
- Gaps: route constants without a generator case: academicProfile, units, unitDetail; backend routes not called by Flutter: GET /academic/student-enrollments, GET /academic/registration-statistics
- [ ] Registered units reflect the student's real enrolments
- [ ] Registration relationships are visible without exposing another student's data

### 4. Group management (Groups)

- Document: Full_Implementation.txt section 2, module 4; frontend-flutter.txt Groups
- Automated result: **partial**
- Screens found: GroupsScreen, GroupDetailScreen, GroupMembersScreen, GroupManagementScreen, MembershipRequestsScreen
- Named routes mapped: none
- Backend routes found: GET /groups, POST /groups, GET /groups/{group_id}, GET /groups/{group_id}/members, GET /groups/{group_id}/officials, GET /groups/{group_id}/join-requests
- Backend routes called by Flutter: GET /groups, GET /groups/{group_id}, GET /groups/{group_id}/join-requests
- Gaps: route constants without a generator case: groups, groupDetail, groupMembers, groupManagement, membershipRequests; backend routes not called by Flutter: POST /groups, GET /groups/{group_id}/members, GET /groups/{group_id}/officials
- [ ] A student can create, discover, join or request to join a group
- [ ] Members and assigned positions are visible
- [ ] Leadership controls appear only for authorised officials

### 5. Unit coordination (Academics)

- Document: Full_Implementation.txt section 2, module 5
- Automated result: **partial**
- Screens found: UnitAdminScreen, UnitDetailScreen
- Named routes mapped: none
- Backend routes found: GET /unit-representatives, GET /unit-networks/{network_id}, GET /unit-offerings/{unit_offering_id}/discussions, GET /academic/unit-memberships
- Backend routes called by Flutter: GET /unit-representatives, GET /academic/unit-memberships
- Gaps: route constants without a generator case: unitAdmin, unitDetail; backend routes not called by Flutter: GET /unit-networks/{network_id}, GET /unit-offerings/{unit_offering_id}/discussions
- [ ] A Unit Representative can coordinate across groups studying the same unit
- [ ] Ordinary students cannot see representative administration controls
- [ ] Unit networks or unit discussions are reachable from the unit workspace

### 6. Communication (Groups)

- Document: Full_Implementation.txt section 2, module 6; frontend-flutter.txt Communication centre
- Automated result: **partial**
- Screens found: InboxScreen, ConversationScreen, GroupDiscussionsScreen, DiscussionDetailScreen
- Named routes mapped: none
- Backend routes found: GET /conversations, GET /conversations/{conversation_id}/messages, POST /conversations/{conversation_id}/messages, GET /communities/{community_id}/messages, POST /communities/{community_id}/messages, GET /topics/{topic_id}/replies, POST /topics/{topic_id}/replies
- Backend routes called by Flutter: GET /conversations, GET /conversations/{conversation_id}/messages, POST /conversations/{conversation_id}/messages, POST /communities/{community_id}/messages, GET /topics/{topic_id}/replies, POST /topics/{topic_id}/replies
- Gaps: route constants without a generator case: messages, conversation, groupDiscussions, discussion; backend routes not called by Flutter: GET /communities/{community_id}/messages
- [ ] Private message send and receive work
- [ ] Group and unit discussions are reachable
- [ ] Attachments and unread state are handled or explicitly out of scope

### 7. Announcements (Home)

- Document: Full_Implementation.txt section 2, module 7; frontend-flutter.txt Home and Groups
- Automated result: **partial**
- Screens found: GroupAnnouncementsScreen, ManageAnnouncementsScreen, AcademicUpdatesScreen
- Named routes mapped: none
- Backend routes found: GET /announcements, POST /announcements, GET /announcements/mine, GET /groups/{group_id}/announcements, POST /groups/{group_id}/announcements
- Backend routes called by Flutter: GET /announcements, POST /announcements, POST /groups/{group_id}/announcements
- Gaps: route constants without a generator case: groupAnnouncements, manageAnnouncements, academicUpdates; backend routes not called by Flutter: GET /announcements/mine, GET /groups/{group_id}/announcements
- [ ] Students can read institutional, academic and group announcements
- [ ] Authorised officials can create or manage announcements
- [ ] Scheduled, corrected and archived announcements are handled or documented as out of scope

### 8. Notifications (Home)

- Document: Full_Implementation.txt section 2, module 8
- Automated result: **partial**
- Screens found: NotificationCentreScreen, NotificationSettingsScreen
- Named routes mapped: none
- Backend routes found: GET /notifications, GET /notifications/count, POST /notifications/read, POST /notifications/{notification_id}/dismiss, GET /auth/notification-preferences, PATCH /auth/notification-preferences
- Backend routes called by Flutter: GET /notifications, POST /notifications/read, POST /notifications/{notification_id}/dismiss
- Gaps: route constants without a generator case: notifications, notificationSettings; backend routes not called by Flutter: GET /notifications/count, GET /auth/notification-preferences, PATCH /auth/notification-preferences
- [ ] Unread count and read/dismiss actions update the UI
- [ ] Category preferences are persisted
- [ ] A notification opens the relevant item without breaking navigation

### 9. Learning resources (Academics)

- Document: Full_Implementation.txt section 2, module 9
- Automated result: **partial**
- Screens found: ResourcesScreen, ResourceViewerScreen, GroupResourcesScreen
- Named routes mapped: none
- Backend routes found: GET /files, GET /unit-offerings/{unit_offering_id}/resources, POST /unit-offerings/{unit_offering_id}/resources, POST /groups/{group_id}/uploads, GET /files/{file_id}
- Backend routes called by Flutter: GET /files
- Gaps: route constants without a generator case: resources, resourceViewer, groupResources; backend routes not called by Flutter: GET /unit-offerings/{unit_offering_id}/resources, POST /unit-offerings/{unit_offering_id}/resources, POST /groups/{group_id}/uploads, GET /files/{file_id}
- [ ] Notes, documents and links are listed for the student's units and groups
- [ ] The viewer can open a real file or link
- [ ] Upload or download honours file type and size restrictions

### 10. Smart Study (Academics)

- Document: Full_Implementation.txt section 2, module 10
- Automated result: **partial**
- Screens found: SmartStudyScreen, CreateStudyPlanScreen, StudySessionScreen, MissedClassesScreen
- Named routes mapped: none
- Backend routes found: GET /productivity/insights, POST /productivity/study-plans, GET /productivity/week, POST /productivity/sessions/start, POST /productivity/sessions/{session_id}/end, GET /productivity/missed-classes, POST /productivity/missed-classes, POST /productivity/missed-classes/{catchup_id}/task
- Backend routes called by Flutter: POST /productivity/study-plans, GET /productivity/week, POST /productivity/sessions/start, POST /productivity/sessions/{session_id}/end, GET /productivity/missed-classes, POST /productivity/missed-classes, POST /productivity/missed-classes/{catchup_id}/task
- Gaps: route constants without a generator case: study, studyPlan, studySession, missedClasses; backend routes not called by Flutter: GET /productivity/insights
- [ ] Academic assistance, study support and intelligent recommendations exist in Flutter
- [ ] AI responses are student-safe and clearly labelled

### 11. Timetable and scheduling (Academics)

- Document: Full_Implementation.txt section 2, module 11
- Automated result: **partial**
- Screens found: TimetableScreen, AcademicCalendarScreen
- Named routes mapped: none
- Backend routes found: GET /productivity/week, GET /groups/{group_id}/timetables, GET /academic/semesters, POST /groups/timetables/{timetable_id}/entries
- Backend routes called by Flutter: GET /productivity/week, GET /academic/semesters
- Gaps: route constants without a generator case: timetable, calendar; backend routes not called by Flutter: GET /groups/{group_id}/timetables, POST /groups/timetables/{timetable_id}/entries
- [ ] The timetable contains real lectures, practicals and study blocks
- [ ] Calendar dates reflect the active semester
- [ ] Reminders or study sessions are available or explicitly out of scope

### 12. Academic activities (Home)

- Document: Full_Implementation.txt section 2, module 12
- Automated result: **partial**
- Screens found: EventsScreen, EventDetailScreen, GroupActivitiesScreen
- Named routes mapped: none
- Backend routes found: GET /events, GET /events/{event_id}, POST /events/{event_id}/join, GET /groups/{group_id}/activities, POST /groups/{group_id}/activities
- Backend routes called by Flutter: GET /events, GET /events/{event_id}, POST /events/{event_id}/join
- Gaps: route constants without a generator case: events, event, groupActivities; backend routes not called by Flutter: GET /groups/{group_id}/activities, POST /groups/{group_id}/activities
- [ ] Seminars, conferences, meetings and learning activities are represented
- [ ] Join, withdraw and attendance states are handled

### 13. Student communities (Home)

- Document: Full_Implementation.txt section 2, module 13
- Automated result: **partial**
- Screens found: GroupsScreen, GroupDetailScreen
- Named routes mapped: none
- Backend routes found: GET /communities, GET /clubs, POST /clubs/{club_id}/join, GET /clubs/{club_id}/members
- Backend routes called by Flutter: none
- Gaps: route constants without a generator case: groups, groupDetail; no Flutter API call links to the expected backend routes
- [ ] Clubs and communities are discoverable from Flutter
- [ ] Join and leave work for the student role
- [ ] A group is not silently presented as a club or vice versa

### 14. Peer assistance (Groups)

- Document: Full_Implementation.txt section 2, module 14
- Automated result: **partial**
- Screens found: DiscussionDetailScreen
- Named routes mapped: none
- Backend routes found: GET /topics/{topic_id}/replies, POST /topics/{topic_id}/replies, POST /communities/{community_id}/messages
- Backend routes called by Flutter: GET /topics/{topic_id}/replies, POST /topics/{topic_id}/replies, POST /communities/{community_id}/messages
- Gaps: route constants without a generator case: discussion
- [ ] A student can ask for academic help and receive peer replies
- [ ] Moderation and reporting paths exist for abusive replies

### 15. Mentorship (Academics)

- Document: Full_Implementation.txt section 2, module 15; frontend-flutter.txt Opportunities
- Automated result: **partial**
- Screens found: MentorshipScreen
- Named routes mapped: none
- Backend routes found: GET /mentorship/access, GET /mentorships, POST /mentorships, GET /mentorship-goals, GET /mentorship-sessions, POST /mentorship-goals, POST /mentorship-sessions
- Backend routes called by Flutter: GET /mentorship/access, POST /mentorships, POST /mentorship-goals, POST /mentorship-sessions
- Gaps: route constants without a generator case: mentorship; backend routes not called by Flutter: GET /mentorships, GET /mentorship-goals, GET /mentorship-sessions
- [ ] Mentor access, goals and sessions are available to students
- [ ] The Flutter app does not duplicate PWA mentor evaluation

### 16. Competency development (Projects)

- Document: Full_Implementation.txt section 2, module 16
- Automated result: **partial**
- Screens found: PortfolioScreen, AchievementsScreen, ActivityScreen
- Named routes mapped: none
- Backend routes found: GET /awards, POST /awards, GET /projects/{project_id}/evaluations, POST /projects/{project_id}/peer-ratings
- Backend routes called by Flutter: GET /awards
- Gaps: route constants without a generator case: portfolio, achievements, activity; backend routes not called by Flutter: POST /awards, GET /projects/{project_id}/evaluations, POST /projects/{project_id}/peer-ratings
- [ ] Practical skills, contributions and development evidence are recorded
- [ ] Evidence can be tied to a project, award or activity

### 17. Project management (Projects)

- Document: Full_Implementation.txt section 2, module 17; frontend-flutter.txt Projects
- Automated result: **partial**
- Screens found: ProjectsScreen, CreateProjectScreen, ProjectDetailScreen, ProjectTeamScreen, ProjectWorkspaceScreen, ProjectTasksScreen, ProjectMilestonesScreen
- Named routes mapped: none
- Backend routes found: GET /projects, POST /projects, GET /projects/{project_id}, GET /projects/{project_id}/tasks, POST /projects/{project_id}/tasks, GET /projects/{project_id}/milestones, POST /projects/{project_id}/milestones, PATCH /project-tasks/{task_id}, POST /project-milestones/{milestone_id}/complete
- Backend routes called by Flutter: GET /projects, POST /projects, GET /projects/{project_id}, GET /projects/{project_id}/tasks, POST /projects/{project_id}/tasks, GET /projects/{project_id}/milestones, POST /projects/{project_id}/milestones, PATCH /project-tasks/{task_id}, POST /project-milestones/{milestone_id}/complete
- Gaps: route constants without a generator case: projects, createProject, projectDetail, projectTeam, projectWorkspace, projectTasks, projectMilestones
- [ ] A student can create a project and invite or add a team
- [ ] Tasks and milestones are listed and updated against the real project
- [ ] Submissions and project documentation are handled or explicitly out of scope

### 18. Innovation (Projects)

- Document: Full_Implementation.txt section 2, module 18
- Automated result: **partial**
- Screens found: CreateProjectScreen, ProjectWorkspaceScreen, ShowcaseScreen
- Named routes mapped: none
- Backend routes found: POST /projects/ai/ideas, POST /projects/{project_id}/ai/plan, POST /projects/{project_id}/incubation, POST /projects/{project_id}/ai/presentation
- Backend routes called by Flutter: none
- Gaps: route constants without a generator case: createProject, projectWorkspace, showcase; no Flutter API call links to the expected backend routes
- [ ] Problem identification, ideas, prototypes and solutions are supported
- [ ] AI assistance is optional and does not replace student work
- [ ] Incubation or showcase handoff is visible where documented

### 19. Student portfolios (Projects)

- Document: Full_Implementation.txt section 2, module 19
- Automated result: **partial**
- Screens found: PortfolioScreen, ShowcaseScreen, AchievementsScreen
- Named routes mapped: none
- Backend routes found: GET /portfolio/items, POST /portfolio/items, GET /showcase, POST /projects/{project_id}/publication-requests, GET /awards
- Backend routes called by Flutter: GET /portfolio/items, GET /showcase, GET /awards
- Gaps: route constants without a generator case: portfolio, showcase, achievements; backend routes not called by Flutter: POST /portfolio/items, POST /projects/{project_id}/publication-requests
- [ ] Projects, achievements and practical capabilities appear in the portfolio
- [ ] A student can publish or request publication
- [ ] Showcase reflects published work, not private drafts

### 20. External engagement access (Home)

- Document: Full_Implementation.txt section 2, module 20
- Automated result: **partial**
- Screens found: OpportunityDetailScreen, ArticleScreen, PublisherScreen
- Named routes mapped: none
- Backend routes found: GET /opportunities, GET /opportunities/for-me, GET /opportunities/{opportunity_id}/matches
- Backend routes called by Flutter: GET /opportunities
- Gaps: route constants without a generator case: opportunity, article, publisher; backend routes not called by Flutter: GET /opportunities/for-me, GET /opportunities/{opportunity_id}/matches
- [ ] Approved opportunities are visible to students
- [ ] External participation stays in the PWA; Flutter is read-only
- [ ] No external-only controls are exposed to students

### 21. Elections and governance (Groups)

- Document: Full_Implementation.txt section 2, module 21
- Automated result: **partial**
- Screens found: EventsScreen, ElectionsScreen, CandidateDetailScreen, VotingScreen, LeadershipDashboardScreen, MembershipRequestsScreen, ManageAnnouncementsScreen, UnitAdminScreen
- Named routes mapped: none
- Backend routes found: GET /elections, GET /elections/{election_id}, GET /elections/{election_id}/candidates, POST /elections/{election_id}/candidates, POST /elections/{election_id}/vote, GET /unit-representatives, GET /groups/{group_id}/join-requests
- Backend routes called by Flutter: GET /elections, GET /elections/{election_id}/candidates, POST /elections/{election_id}/vote, GET /unit-representatives, GET /groups/{group_id}/join-requests
- Gaps: route constants without a generator case: events, elections, candidate, voting, leadership, membershipRequests, manageAnnouncements, unitAdmin; backend routes not called by Flutter: GET /elections/{election_id}, POST /elections/{election_id}/candidates
- [ ] Eligibility, candidate status and voting phase are clear
- [ ] A vote is submitted once and the result is confirmed safely
- [ ] Impeachment participation is present or explicitly documented as missing
- [ ] Leadership controls do not appear for ordinary members

### 22. Reporting and activity records (Profile)

- Document: Full_Implementation.txt section 2, module 22
- Automated result: **partial**
- Screens found: ActivityScreen, ReportContentScreen
- Named routes mapped: none
- Backend routes found: GET /notifications, GET /awards, GET /auth/me/roles, GET /projects
- Backend routes called by Flutter: GET /notifications, GET /awards, GET /auth/me/roles, GET /projects
- Gaps: route constants without a generator case: activity, report
- [ ] Participation, project and academic activity records are visible
- [ ] Content reporting is distinguished from activity reporting
- [ ] The activity screen does not merely relabel the notification inbox

## Flutter API contract

| Method | Path | Source | Matched backend route | Status |
| --- | --- | --- | --- | --- |
| GET | /academic/semesters | frontend/flutter/lib/screens/academics.dart:676 | GET /academic/semesters | PASS |
| GET | /academic/unit-memberships | frontend/flutter/lib/screens/academics.dart:343 | GET /academic/unit-memberships | PASS |
| GET | /announcements | frontend/flutter/lib/screens/academics.dart:727 | GET /announcements | PASS |
| GET | /announcements/{} | frontend/flutter/lib/screens/home.dart:358 | GET /announcements/{announcement_id} | PASS |
| GET | /auth/me | frontend/flutter/lib/screens/academics.dart:140 | GET /auth/me | PASS |
| GET | /auth/me/roles | frontend/flutter/lib/screens/profile.dart:274 | GET /auth/me/roles | PASS |
| GET | /awards | frontend/flutter/lib/screens/profile.dart:324 | GET /awards | PASS |
| GET | /conversations | frontend/flutter/lib/screens/messages.dart:27 | GET /conversations | PASS |
| GET | /conversations/{}/messages | frontend/flutter/lib/screens/messages.dart:117 | GET /conversations/{conversation_id}/messages | PASS |
| GET | /elections | frontend/flutter/lib/screens/governance.dart:95 | GET /elections | PASS |
| GET | /elections/{}/candidates | frontend/flutter/lib/screens/governance.dart:198 | GET /elections/{election_id}/candidates | PASS |
| GET | /events | frontend/flutter/lib/screens/governance.dart:33 | GET /events | PASS |
| GET | /events/{} | frontend/flutter/lib/screens/home.dart:722 | GET /events/{event_id} | PASS |
| GET | /files | frontend/flutter/lib/screens/academics.dart:415 | GET /files | PASS |
| GET | /financial/subscriptions/me | frontend/flutter/lib/screens/profile.dart:431 | GET /financial/subscriptions/me | PASS |
| GET | /forums | frontend/flutter/lib/screens/projects.dart:469 | GET /forums | PASS |
| GET | /groups | frontend/flutter/lib/screens/governance.dart:353 | GET /groups | PASS |
| GET | /groups/{} | frontend/flutter/lib/screens/groups.dart:152 | GET /groups/{group_id} | PASS |
| GET | /groups/{}/join-requests | frontend/flutter/lib/screens/governance.dart:354 | GET /groups/{group_id}/join-requests | PASS |
| GET | /institutions/me/entitlement | frontend/flutter/lib/screens/academics.dart:141 | GET /institutions/me/entitlement | PASS |
| GET | /me/assessments | frontend/flutter/lib/screens/academics.dart:786 | GET /me/assessments | PASS |
| GET | /me/assessments/{}/summary | frontend/flutter/lib/screens/academics.dart:872 | GET /me/assessments/{assessment_id}/summary | PASS |
| GET | /mentorship/access | frontend/flutter/lib/screens/mentorship.dart:44 | GET /mentorship/access | PASS |
| GET | /notifications | frontend/flutter/lib/screens/home.dart:1104 | GET /notifications | PASS |
| GET | /opportunities | frontend/flutter/lib/screens/home.dart:67 | GET /opportunities | PASS |
| GET | /portfolio/items | frontend/flutter/lib/screens/projects.dart:1055 | GET /portfolio/items | PASS |
| GET | /productivity/missed-classes | frontend/flutter/lib/screens/study.dart:260 | GET /productivity/missed-classes | PASS |
| GET | /productivity/week | frontend/flutter/lib/screens/academics.dart:513 | GET /productivity/week | PASS |
| GET | /projects | frontend/flutter/lib/screens/projects.dart:36 | GET /projects | PASS |
| GET | /projects/{} | frontend/flutter/lib/screens/projects.dart:175 | GET /projects/{project_id} | PASS |
| GET | /projects/{}/members | frontend/flutter/lib/screens/projects.dart:410 | GET /projects/{project_id}/members | PASS |
| GET | /projects/{}/milestones | frontend/flutter/lib/screens/projects.dart:864 | GET /projects/{project_id}/milestones | PASS |
| GET | /projects/{}/tasks | frontend/flutter/lib/screens/projects.dart:715 | GET /projects/{project_id}/tasks | PASS |
| GET | /search | frontend/flutter/lib/screens/home.dart:902 | GET /search | PASS |
| GET | /showcase | frontend/flutter/lib/screens/projects.dart:999 | GET /showcase | PASS |
| GET | /topics/{}/replies | frontend/flutter/lib/screens/home.dart:568 | GET /topics/{topic_id}/replies | PASS |
| GET | /unit-offerings | frontend/flutter/lib/screens/academics.dart:345 | GET /unit-offerings | PASS |
| GET | /unit-representatives | frontend/flutter/lib/screens/governance.dart:493 | GET /unit-representatives | PASS |
| PATCH | /auth/me | frontend/flutter/lib/screens/profile.dart:198 | PATCH /auth/me | PASS |
| PATCH | /project-tasks/{} | frontend/flutter/lib/screens/projects.dart:720 | PATCH /project-tasks/{task_id} | PASS |
| POST | /announcements | frontend/flutter/lib/screens/governance.dart:424 | POST /announcements | PASS |
| POST | /auth/change-password | frontend/flutter/lib/screens/profile.dart:594 | POST /auth/change-password | PASS |
| POST | /auth/forgot-password | frontend/flutter/lib/screens/auth.dart:1193 | POST /auth/forgot-password | PASS |
| POST | /auth/login | frontend/flutter/lib/state/auth.dart:78 | POST /auth/login | PASS |
| POST | /auth/logout | frontend/flutter/lib/state/auth.dart:135 | POST /auth/logout | PASS |
| POST | /auth/register/student | frontend/flutter/lib/screens/auth.dart:1086 | POST /auth/register/student | PASS |
| POST | /auth/resend-otp | frontend/flutter/lib/screens/auth.dart:593 | POST /auth/resend-otp | PASS |
| POST | /auth/verify-email | frontend/flutter/lib/screens/auth.dart:571 | POST /auth/verify-email | PASS |
| POST | /communities/{}/messages | frontend/flutter/lib/screens/groups.dart:631 | POST /communities/{community_id}/messages | PASS |
| POST | /conversations/{}/messages | frontend/flutter/lib/screens/messages.dart:129 | POST /conversations/{conversation_id}/messages | PASS |
| POST | /elections/{}/vote | frontend/flutter/lib/screens/governance.dart:207 | POST /elections/{election_id}/vote | PASS |
| POST | /events/{}/join | frontend/flutter/lib/screens/home.dart:735 | POST /events/{event_id}/join | PASS |
| POST | /groups/join-requests/{}/{} | frontend/flutter/lib/screens/groups.dart:698 | POST /groups/join-requests/{request_id}/approve | PASS |
| POST | /groups/{}/announcements | frontend/flutter/lib/features/representation/presentation/screens/group/group_representation.dart:254 | POST /groups/{group_id}/announcements | PASS |
| POST | /groups/{}/meetings | frontend/flutter/lib/features/representation/presentation/screens/group/group_representation.dart:199 | POST /groups/{group_id}/meetings | PASS |
| POST | /impeachments/{}/verdict/vote | frontend/flutter/lib/features/representation/presentation/screens/shared/representation_shared.dart:269 | POST /impeachments/{case_id}/verdict/vote | PASS |
| POST | /mentorship-goals | frontend/flutter/lib/screens/mentorship.dart:168 | POST /mentorship-goals | PASS |
| POST | /mentorship-sessions | frontend/flutter/lib/screens/mentorship.dart:236 | POST /mentorship-sessions | PASS |
| POST | /mentorships | frontend/flutter/lib/screens/mentorship.dart:120 | POST /mentorships | PASS |
| POST | /notifications/read | frontend/flutter/lib/screens/home.dart:1113 | POST /notifications/read | PASS |
| POST | /notifications/{}/dismiss | frontend/flutter/lib/screens/home.dart:1125 | POST /notifications/{notification_id}/dismiss | PASS |
| POST | /productivity/missed-classes | frontend/flutter/lib/screens/study.dart:306 | POST /productivity/missed-classes | PASS |
| POST | /productivity/missed-classes/{}/task | frontend/flutter/lib/screens/study.dart:326 | POST /productivity/missed-classes/{catchup_id}/task | PASS |
| POST | /productivity/sessions/start | frontend/flutter/lib/screens/study.dart:519 | POST /productivity/sessions/start | PASS |
| POST | /productivity/sessions/{}/end | frontend/flutter/lib/screens/study.dart:549 | POST /productivity/sessions/{session_id}/end | PASS |
| POST | /productivity/study-plans | frontend/flutter/lib/screens/study.dart:419 | POST /productivity/study-plans | PASS |
| POST | /project-milestones/{}/complete | frontend/flutter/lib/screens/projects.dart:869 | POST /project-milestones/{milestone_id}/complete | PASS |
| POST | /projects | frontend/flutter/lib/screens/projects.dart:293 | POST /projects | PASS |
| POST | /projects/{}/milestones | frontend/flutter/lib/screens/projects.dart:922 | POST /projects/{project_id}/milestones | PASS |
| POST | /projects/{}/tasks | frontend/flutter/lib/screens/projects.dart:780 | POST /projects/{project_id}/tasks | PASS |
| POST | /reports | frontend/flutter/lib/features/representation/presentation/screens/shared/representation_shared.dart:402 | POST /reports | PASS |
| POST | /topics/{}/replies | frontend/flutter/lib/screens/home.dart:580 | POST /topics/{topic_id}/replies | PASS |

## PWA API contract

All 115 literal PWA API calls resolve to a canonical backend method/path.

| Method | Path | Source | Matched backend route | Status |
| --- | --- | --- | --- | --- |
| DELETE | /assessments/{}/questions/{} | frontend/pwa/src/services/appService.js:103 | DELETE /assessments/{assessment_id}/questions/{question_id} | PASS |
| DELETE | /auth/sessions | frontend/pwa/src/services/appService.js:43 | DELETE /auth/sessions | PASS |
| DELETE | /auth/sessions/{} | frontend/pwa/src/services/appService.js:42 | DELETE /auth/sessions/{session_id} | PASS |
| DELETE | /break-glass/session | frontend/pwa/src/services/adminService.js:241 | DELETE /break-glass/session | PASS |
| DELETE | /institutions/{}/subscription | frontend/pwa/src/services/adminService.js:265 | DELETE /institutions/{institution_id}/subscription | PASS |
| DELETE | /lecturers/me/affiliations/{} | frontend/pwa/src/services/appService.js:48 | DELETE /lecturers/me/affiliations/{affiliation_id} | PASS |
| GET | /admin/rollout/region-view | frontend/pwa/src/pages/admin/RegionalDashboard.jsx:15 | GET /admin/rollout/region-view | PASS |
| GET | /assessment-catalog | frontend/pwa/src/services/appService.js:171 | GET /assessment-catalog | PASS |
| GET | /assessment-catalog/{} | frontend/pwa/src/services/appService.js:174 | GET /assessment-catalog/{assessment_id} | PASS |
| GET | /assessments | frontend/pwa/src/services/appService.js:65 | GET /assessments | PASS |
| GET | /assessments/{} | frontend/pwa/src/services/appService.js:68 | GET /assessments/{assessment_id} | PASS |
| GET | /assessments/{}/analytics | frontend/pwa/src/services/appService.js:166 | GET /assessments/{assessment_id}/analytics | PASS |
| GET | /assessments/{}/audience | frontend/pwa/src/services/appService.js:91 | GET /assessments/{assessment_id}/audience | PASS |
| GET | /assessments/{}/pending-grading | frontend/pwa/src/services/appService.js:144 | GET /assessments/{assessment_id}/pending-grading | PASS |
| GET | /assessments/{}/questions | frontend/pwa/src/services/appService.js:94 | GET /assessments/{assessment_id}/questions | PASS |
| GET | /attempts/{} | frontend/pwa/src/services/appService.js:118 | GET /attempts/{attempt_id} | PASS |
| GET | /attempts/{}/questions | frontend/pwa/src/services/appService.js:124 | GET /attempts/{attempt_id}/questions | PASS |
| GET | /attempts/{}/status | frontend/pwa/src/services/appService.js:121 | GET /attempts/{attempt_id}/status | PASS |
| GET | /auth/2fa/status | frontend/pwa/src/services/appService.js:33 | GET /auth/2fa/status | PASS |
| GET | /auth/me | frontend/pwa/src/context/AuthContext.jsx:43 | GET /auth/me | PASS |
| GET | /auth/me/roles | frontend/pwa/src/context/AuthContext.jsx:44 | GET /auth/me/roles | PASS |
| GET | /auth/registered-external-users | frontend/pwa/src/services/adminService.js:192 | GET /auth/registered-external-users | PASS |
| GET | /auth/sessions | frontend/pwa/src/services/appService.js:40 | GET /auth/sessions | PASS |
| GET | /break-glass/status | frontend/pwa/src/services/adminService.js:232 | GET /break-glass/status | PASS |
| GET | /classes | frontend/pwa/src/services/appService.js:49 | GET /classes | PASS |
| GET | /classes/{}/attendance/view | frontend/pwa/src/services/appService.js:53 | GET /classes/{class_id}/attendance/view | PASS |
| GET | /clubs/regional/pending | frontend/pwa/src/pages/admin/RegionalApprovals.jsx:18 | GET /clubs/regional/pending | PASS |
| GET | /events | frontend/pwa/src/services/appService.js:216 | GET /events | PASS |
| GET | /events/mine | frontend/pwa/src/services/appService.js:220 | GET /events/mine | PASS |
| GET | /external/me | frontend/pwa/src/services/appService.js:197 | GET /external/me | PASS |
| GET | /external/me/dashboard | frontend/pwa/src/services/appService.js:205 | GET /external/me/dashboard | PASS |
| GET | /institutions/{}/entitlement | frontend/pwa/src/services/adminService.js:261 | GET /institutions/{institution_id}/entitlement | PASS |
| GET | /institutions/{}/subscription | frontend/pwa/src/services/adminService.js:257 | GET /institutions/{institution_id}/subscription | PASS |
| GET | /institutions/{}/subscriptions | frontend/pwa/src/services/adminService.js:259 | GET /institutions/{institution_id}/subscriptions | PASS |
| GET | /lecturers/me/affiliations | frontend/pwa/src/services/appService.js:46 | GET /lecturers/me/affiliations | PASS |
| GET | /me/appeals | frontend/pwa/src/services/appService.js:141 | GET /me/appeals | PASS |
| GET | /me/assessments | frontend/pwa/src/services/appService.js:57 | GET /me/assessments | PASS |
| GET | /me/assessments/{}/summary | frontend/pwa/src/services/appService.js:60 | GET /me/assessments/{assessment_id}/summary | PASS |
| GET | /me/results | frontend/pwa/src/services/appService.js:134 | GET /me/results | PASS |
| GET | /mentors | frontend/pwa/src/services/appService.js:252 | GET /mentors | PASS |
| GET | /mentorships | frontend/pwa/src/services/appService.js:258 | GET /mentorships | PASS |
| GET | /notifications | frontend/pwa/src/services/appService.js:182 | GET /notifications | PASS |
| GET | /notifications/count | frontend/pwa/src/services/appService.js:184 | GET /notifications/count | PASS |
| GET | /opportunities | frontend/pwa/src/services/appService.js:208 | GET /opportunities | PASS |
| GET | /opportunities/for-me | frontend/pwa/src/services/appService.js:211 | GET /opportunities/for-me | PASS |
| GET | /productivity/insights | frontend/pwa/src/services/appService.js:247 | GET /productivity/insights | PASS |
| GET | /productivity/sessions | frontend/pwa/src/services/appService.js:238 | GET /productivity/sessions | PASS |
| GET | /productivity/tasks | frontend/pwa/src/services/appService.js:225 | GET /productivity/tasks | PASS |
| GET | /productivity/time-blocks | frontend/pwa/src/services/appService.js:233 | GET /productivity/time-blocks | PASS |
| GET | /projects | frontend/pwa/src/services/appService.js:262 | GET /projects | PASS |
| GET | /projects/{} | frontend/pwa/src/services/appService.js:264 | GET /projects/{project_id} | PASS |
| GET | /results/{} | frontend/pwa/src/services/appService.js:136 | GET /results/{result_id} | PASS |
| GET | /unit-proposals | frontend/pwa/src/pages/admin/RegionalApprovals.jsx:19 | GET /unit-proposals | PASS |
| PATCH | /assessments/{} | frontend/pwa/src/services/appService.js:77 | PATCH /assessments/{assessment_id} | PASS |
| PATCH | /assessments/{}/questions/{} | frontend/pwa/src/services/appService.js:100 | PATCH /assessments/{assessment_id}/questions/{question_id} | PASS |
| PATCH | /classes/{}/reschedule | frontend/pwa/src/services/appService.js:51 | PATCH /classes/{class_id}/reschedule | PASS |
| PATCH | /external/me | frontend/pwa/src/services/appService.js:200 | PATCH /external/me | PASS |
| PATCH | /productivity/tasks/{} | frontend/pwa/src/services/appService.js:231 | PATCH /productivity/tasks/{task_id} | PASS |
| PATCH | /unit-proposals/{}/items/{} | frontend/pwa/src/services/adminService.js:310 | PATCH /unit-proposals/{proposal_id}/items/{item_id} | PASS |
| POST | /assessment-catalog/{}/rate | frontend/pwa/src/services/appService.js:177 | POST /assessment-catalog/{assessment_id}/rate | PASS |
| POST | /assessment-catalog/{}/start | frontend/pwa/src/services/appService.js:116 | POST /assessment-catalog/{assessment_id}/start | PASS |
| POST | /assessments/directed | frontend/pwa/src/services/appService.js:71 | POST /assessments/directed | PASS |
| POST | /assessments/system-wide | frontend/pwa/src/services/appService.js:74 | POST /assessments/system-wide | PASS |
| POST | /assessments/{}/archive | frontend/pwa/src/services/appService.js:88 | POST /assessments/{assessment_id}/archive | PASS |
| POST | /assessments/{}/attempts | frontend/pwa/src/services/appService.js:113 | POST /assessments/{assessment_id}/attempts | PASS |
| POST | /assessments/{}/close | frontend/pwa/src/services/appService.js:85 | POST /assessments/{assessment_id}/close | PASS |
| POST | /assessments/{}/publish | frontend/pwa/src/services/appService.js:80 | POST /assessments/{assessment_id}/publish | PASS |
| POST | /assessments/{}/questions | frontend/pwa/src/services/appService.js:97 | POST /assessments/{assessment_id}/questions | PASS |
| POST | /assessments/{}/questions/reorder | frontend/pwa/src/services/appService.js:106 | POST /assessments/{assessment_id}/questions/reorder | PASS |
| POST | /attempts/{}/auto-grade | frontend/pwa/src/services/appService.js:152 | POST /attempts/{attempt_id}/auto-grade | PASS |
| POST | /attempts/{}/finalise | frontend/pwa/src/services/appService.js:155 | POST /attempts/{attempt_id}/finalise | PASS |
| POST | /attempts/{}/responses | frontend/pwa/src/services/appService.js:127 | POST /attempts/{attempt_id}/responses | PASS |
| POST | /attempts/{}/submit | frontend/pwa/src/services/appService.js:130 | POST /attempts/{attempt_id}/submit | PASS |
| POST | /auth/2fa/resend-challenge | frontend/pwa/src/pages/auth/LoginPage.jsx:157 | POST /auth/2fa/resend-challenge | PASS |
| POST | /auth/2fa/setup | frontend/pwa/src/pages/auth/LoginPage.jsx:104 | POST /auth/2fa/setup | PASS |
| POST | /auth/2fa/verify-login | frontend/pwa/src/pages/auth/LoginPage.jsx:136 | POST /auth/2fa/verify-login | PASS |
| POST | /auth/2fa/verify-setup | frontend/pwa/src/pages/auth/LoginPage.jsx:121 | POST /auth/2fa/verify-setup | PASS |
| POST | /auth/change-password | frontend/pwa/src/services/appService.js:23 | POST /auth/change-password | PASS |
| POST | /auth/forgot-password | frontend/pwa/src/services/appService.js:17 | POST /auth/forgot-password | PASS |
| POST | /auth/login | frontend/pwa/src/pages/auth/LoginPage.jsx:48 | POST /auth/login | PASS |
| POST | /auth/logout | frontend/pwa/src/context/AuthContext.jsx:95 | POST /auth/logout | PASS |
| POST | /auth/pending-approvals/{} | frontend/pwa/src/services/adminService.js:194 | POST /auth/pending-approvals/{user_id} | PASS |
| POST | /auth/register/{} | frontend/pwa/src/services/appService.js:8 | POST /auth/register/alumni | PASS |
| POST | /auth/resend-otp | frontend/pwa/src/services/appService.js:14 | POST /auth/resend-otp | PASS |
| POST | /auth/reset-password | frontend/pwa/src/services/appService.js:20 | POST /auth/reset-password | PASS |
| POST | /auth/send-phone-otp | frontend/pwa/src/services/appService.js:29 | POST /auth/send-phone-otp | PASS |
| POST | /auth/step-up | frontend/pwa/src/services/adminService.js:14 | POST /auth/step-up | PASS |
| POST | /auth/verify-email | frontend/pwa/src/services/appService.js:11 | POST /auth/verify-email | PASS |
| POST | /auth/verify-phone | frontend/pwa/src/services/appService.js:31 | POST /auth/verify-phone | PASS |
| POST | /break-glass/regenerate | frontend/pwa/src/services/adminService.js:239 | POST /break-glass/regenerate | PASS |
| POST | /break-glass/setup | frontend/pwa/src/services/adminService.js:235 | POST /break-glass/setup | PASS |
| POST | /classes | frontend/pwa/src/services/appService.js:50 | POST /classes | PASS |
| POST | /classes/{}/cancel | frontend/pwa/src/services/appService.js:52 | POST /classes/{class_id}/cancel | PASS |
| POST | /clubs/{}/regional-rep/{} | frontend/pwa/src/pages/admin/RegionalApprovals.jsx:39 | POST /clubs/{club_id}/regional-rep/approve | PASS |
| POST | /events/{}/join | frontend/pwa/src/services/appService.js:218 | POST /events/{event_id}/join | PASS |
| POST | /external/me/verification | frontend/pwa/src/services/appService.js:203 | POST /external/me/verification | PASS |
| POST | /external/opportunities | frontend/pwa/src/services/appService.js:214 | POST /external/opportunities | PASS |
| POST | /institutions/{}/subscription | frontend/pwa/src/services/adminService.js:263 | POST /institutions/{institution_id}/subscription | PASS |
| POST | /lecturers/me/affiliations | frontend/pwa/src/services/appService.js:47 | POST /lecturers/me/affiliations | PASS |
| POST | /mentorships | frontend/pwa/src/services/appService.js:255 | POST /mentorships | PASS |
| POST | /notifications/read | frontend/pwa/src/services/appService.js:187 | POST /notifications/read | PASS |
| POST | /notifications/{}/acknowledge | frontend/pwa/src/services/appService.js:193 | POST /notifications/{notification_id}/acknowledge | PASS |
| POST | /notifications/{}/dismiss | frontend/pwa/src/services/appService.js:190 | POST /notifications/{notification_id}/dismiss | PASS |
| POST | /productivity/sessions/start | frontend/pwa/src/services/appService.js:241 | POST /productivity/sessions/start | PASS |
| POST | /productivity/sessions/{}/end | frontend/pwa/src/services/appService.js:244 | POST /productivity/sessions/{session_id}/end | PASS |
| POST | /productivity/tasks | frontend/pwa/src/services/appService.js:228 | POST /productivity/tasks | PASS |
| POST | /productivity/time-blocks | frontend/pwa/src/services/appService.js:236 | POST /productivity/time-blocks | PASS |
| POST | /projects | frontend/pwa/src/services/appService.js:266 | POST /projects | PASS |
| POST | /responses/{}/grade | frontend/pwa/src/services/appService.js:149 | POST /responses/{response_id}/grade | PASS |
| POST | /results/{}/appeals | frontend/pwa/src/services/appService.js:139 | POST /results/{result_id}/appeals | PASS |
| POST | /results/{}/correct | frontend/pwa/src/services/appService.js:163 | POST /results/{result_id}/correct | PASS |
| POST | /results/{}/finalise | frontend/pwa/src/services/appService.js:160 | POST /results/{result_id}/finalise | PASS |
| POST | /unit-proposals/escalate-sweep | frontend/pwa/src/services/adminService.js:311 | POST /unit-proposals/escalate-sweep | PASS |
| POST | /unit-proposals/{}/approve | frontend/pwa/src/pages/admin/RegionalApprovals.jsx:41 | POST /unit-proposals/{proposal_id}/approve | PASS |
| POST | /unit-proposals/{}/reject | frontend/pwa/src/pages/admin/RegionalApprovals.jsx:43 | POST /unit-proposals/{proposal_id}/reject | PASS |

## App/PWA boundary (not scored against Flutter)

| Feature | Document allocation |
| --- | --- |
| Formal assessment execution | Full_Implementation.txt section 2 assessment boundary |
| Lecturer and senior academic engagement | Full_Implementation.txt section 2 App/PWA split |
| Alumni, mentor, specialist, researcher and industry participation | Full_Implementation.txt section 2 App/PWA split |
| Project and innovation showcases | Full_Implementation.txt section 2 App/PWA split |
| External project review and expert evaluation | Full_Implementation.txt section 2 App/PWA split |
| Mentor evaluation and certification | Full_Implementation.txt section 2 App/PWA split |
| Approved external opportunities | Full_Implementation.txt section 2 App/PWA split |
| Administration, approvals, moderation and content management | Full_Implementation.txt section 4 |
| Institution subscription administration | docs/IMPLEMENTATION_AUDIT.md section 5 |
| Payments and financial operations | Full_Implementation.txt section 3 boundary |

## Unused student-facing backend routes

487 of 553 heuristic student-facing routes are not called by a literal Flutter API call. This is not automatically a defect: some are admin, PWA, future or helper routes. It is the backlog for the full route appendix.

<details><summary>Show first 40</summary>

- `DELETE /auth/sessions`
- `DELETE /auth/sessions/{session_id}`
- `DELETE /clubs/{club_id}/members/{target_user_id}`
- `DELETE /communities/messages/{message_id}`
- `DELETE /files/{file_id}`
- `DELETE /groups/officials/{official_id}`
- `DELETE /groups/{group_id}/members/me`
- `DELETE /mentorships/{relationship_id}/close`
- `DELETE /portfolio/items/{item_id}`
- `DELETE /productivity/tasks/{task_id}`
- `DELETE /productivity/time-blocks/{block_id}`
- `DELETE /projects/{project_id}/members/{user_id}`
- `DELETE /topics/{topic_id}`
- `DELETE /unit-networks/{network_id}/messages/{message_id}`
- `DELETE /unit-offerings/{unit_offering_id}/announcements/{announcement_id}`
- `DELETE /unit-offerings/{unit_offering_id}/discussions/{discussion_id}`
- `GET /academic/academic-years`
- `GET /academic/cascade/options`
- `GET /academic/counties`
- `GET /academic/courses`
- `GET /academic/institution-transition-requests`
- `GET /academic/institutions`
- `GET /academic/institutions/main-campuses`
- `GET /academic/institutions/{institution_id}`
- `GET /academic/institutions/{institution_id}/transitions`
- `GET /academic/regions`
- `GET /academic/registration-statistics`
- `GET /academic/schools`
- `GET /academic/student-enrollments`
- `GET /academic/units`
- `GET /announcements/mine`
- `GET /announcements/{announcement_id}/audience`
- `GET /auth/2fa/status`
- `GET /auth/notification-preferences`
- `GET /auth/pending-approvals`
- `GET /auth/registered-external-users`
- `GET /auth/sessions`
- `GET /awards/verify/{code}`
- `GET /clubs`
- `GET /clubs/regional/pending`

</details>

## Runtime smoke

| Method | Path | HTTP | Result | Detail |
| --- | --- | --- | --- | --- |
| GET | /health | 200 | PASS |  |
| GET | /auth/me | 200 | PASS |  |
| GET | /notifications | 200 | PASS |  |
| GET | /announcements | 200 | PASS |  |
| GET | /events | 200 | PASS |  |
| GET | /opportunities | 200 | PASS |  |
| GET | /projects | 200 | PASS |  |
| GET | /groups | 200 | PASS |  |
| GET | /academic/units | 200 | PASS |  |
| GET | /productivity/week | 200 | PASS |  |
| GET | /awards | 200 | PASS |  |
| GET | /elections | 200 | PASS |  |
| GET | /conversations | 200 | PASS |  |
| GET | /academic/unit-memberships | 200 | PASS |  |
| GET | /me/assessments | 200 | PASS |  |
| GET | /unit-representatives | 200 | PASS |  |
| GET | /portfolio/items | 200 | PASS |  |
| GET | /showcase | 200 | PASS |  |
| GET | /forums | 200 | PASS |  |
| GET | /institutions/me/entitlement | 200 | PASS |  |
| GET | /financial/subscriptions/me | 200 | PASS |  |
| GET | /auth/notification-preferences | 200 | PASS |  |

Runtime smoke uses the seeded student fixture, then logs out. It is read-only apart from the session record.

## How to run

```bash
cd backend
venv/Scripts/python.exe scripts/conformance_test.py
venv/Scripts/python.exe scripts/conformance_test.py --runtime
```

The catalog is `docs/conformance/requirements.json`. Add a requirement there, then re-run. `--strict` exits non-zero on hard contract failures, catalog backend gaps or UI screen/route gaps.
