# Screen register

Generated 2026-11-24 19:56 UTC by `backend/scripts/generate_screen_catalog.py`.

Every row is a screen backed by a registered `GET` collection route and loads that real collection. Nothing in this register is a placeholder.

| Application | Screens |
| --- | ---: |
| Flutter student application | 175 |
| Administrative PWA | 227 |
| **Total** | **402** |

## Flutter student application

| # | Screen | Endpoint | Parent reference |
| ---: | --- | --- | --- |
| 1 | Academic years | `GET /academic/academic-years` | — |
| 2 | Options | `GET /academic/cascade/options` | — |
| 3 | Counties | `GET /academic/counties` | — |
| 4 | Courses | `GET /academic/courses` | — |
| 5 | Institution transition requests | `GET /academic/institution-transition-requests` | — |
| 6 | Institutions | `GET /academic/institutions` | — |
| 7 | Transitions | `GET /academic/institutions/{institution_id}/transitions` | institution_id |
| 8 | Main campuses | `GET /academic/institutions/main-campuses` | — |
| 9 | Regions | `GET /academic/regions` | — |
| 10 | Registration statistics | `GET /academic/registration-statistics` | — |
| 11 | Schools | `GET /academic/schools` | — |
| 12 | Semesters | `GET /academic/semesters` | — |
| 13 | Student enrollments | `GET /academic/student-enrollments` | — |
| 14 | Unit memberships | `GET /academic/unit-memberships` | — |
| 15 | Units | `GET /academic/units` | — |
| 16 | Announcements | `GET /announcements` | — |
| 17 | Audience | `GET /announcements/{announcement_id}/audience` | announcement_id |
| 18 | Announcements (mine) | `GET /announcements/mine` | — |
| 19 | Assessment catalog | `GET /assessment-catalog` | — |
| 20 | Assessments | `GET /assessments` | — |
| 21 | Analytics | `GET /assessments/{assessment_id}/analytics` | assessment_id |
| 22 | Audience | `GET /assessments/{assessment_id}/audience` | assessment_id |
| 23 | Pending grading | `GET /assessments/{assessment_id}/pending-grading` | assessment_id |
| 24 | Questions | `GET /assessments/{assessment_id}/questions` | assessment_id |
| 25 | Questions | `GET /attempts/{attempt_id}/questions` | attempt_id |
| 26 | Status | `GET /attempts/{attempt_id}/status` | attempt_id |
| 27 | Status | `GET /auth/2fa/status` | — |
| 28 | Auth (me) | `GET /auth/me` | — |
| 29 | Roles | `GET /auth/me/roles` | — |
| 30 | Notification preferences | `GET /auth/notification-preferences` | — |
| 31 | Pending approvals | `GET /auth/pending-approvals` | — |
| 32 | Registered external users | `GET /auth/registered-external-users` | — |
| 33 | Sessions | `GET /auth/sessions` | — |
| 34 | Clubs | `GET /clubs` | — |
| 35 | Approval events | `GET /clubs/{club_id}/approval-events` | club_id |
| 36 | Cycles | `GET /clubs/{club_id}/cycles` | club_id |
| 37 | Candidates | `GET /clubs/{club_id}/cycles/{cycle_id}/candidates` | club_id, cycle_id |
| 38 | Dissolution events | `GET /clubs/{club_id}/dissolution-events` | club_id |
| 39 | Members | `GET /clubs/{club_id}/members` | club_id |
| 40 | Milestones | `GET /clubs/{club_id}/milestones` | club_id |
| 41 | Reports | `GET /clubs/{club_id}/milestones/reports` | club_id |
| 42 | Positions | `GET /clubs/{club_id}/positions` | club_id |
| 43 | Proposals | `GET /clubs/{club_id}/positions/proposals` | club_id |
| 44 | Revival petitions | `GET /clubs/{club_id}/revival-petitions` | club_id |
| 45 | Regional (pending) | `GET /clubs/regional/pending` | — |
| 46 | Communities | `GET /communities` | — |
| 47 | Admin (all) | `GET /communities/admin/all` | — |
| 48 | Messages | `GET /communities/{community_id}/messages` | community_id |
| 49 | Stats | `GET /communities/{community_id}/stats` | community_id |
| 50 | Conversations | `GET /conversations` | — |
| 51 | Messages | `GET /conversations/{conversation_id}/messages` | conversation_id |
| 52 | Elections | `GET /elections` | — |
| 53 | Appeals | `GET /elections/{election_id}/appeals` | election_id |
| 54 | Audit | `GET /elections/{election_id}/audit` | election_id |
| 55 | Candidates | `GET /elections/{election_id}/candidates` | election_id |
| 56 | Status | `GET /elections/{election_id}/candidates/{candidate_id}/status` | election_id, candidate_id |
| 57 | Dashboard | `GET /elections/{election_id}/dashboard` | election_id |
| 58 | Disputes | `GET /elections/{election_id}/disputes` | election_id |
| 59 | No payer events | `GET /elections/{election_id}/no-payer-events` | election_id |
| 60 | Reschedules | `GET /elections/{election_id}/reschedules` | election_id |
| 61 | Results | `GET /elections/{election_id}/results` | election_id |
| 62 | Roll | `GET /elections/{election_id}/roll` | election_id |
| 63 | Events | `GET /events` | — |
| 64 | Analytics | `GET /events/{event_id}/analytics` | event_id |
| 65 | Approval | `GET /events/{event_id}/approval` | event_id |
| 66 | Attendance | `GET /events/{event_id}/attendance` | event_id |
| 67 | Attendance (me) | `GET /events/{event_id}/attendance/me` | event_id |
| 68 | Audience | `GET /events/{event_id}/eligibility/audience` | event_id |
| 69 | Eligibility (me) | `GET /events/{event_id}/eligibility/me` | event_id |
| 70 | Eligibility rules | `GET /events/{event_id}/eligibility-rules` | event_id |
| 71 | History | `GET /events/{event_id}/history` | event_id |
| 72 | Hosting charges | `GET /events/{event_id}/hosting-charges` | event_id |
| 73 | Messages | `GET /events/{event_id}/messages` | event_id |
| 74 | Polls | `GET /events/{event_id}/polls` | event_id |
| 75 | Programme | `GET /events/{event_id}/programme` | event_id |
| 76 | Questions | `GET /events/{event_id}/questions` | event_id |
| 77 | Recording governance | `GET /events/{event_id}/recording-governance` | event_id |
| 78 | Recordings | `GET /events/{event_id}/recordings` | event_id |
| 79 | Region approvals | `GET /events/{event_id}/region-approvals` | event_id |
| 80 | Reminders | `GET /events/{event_id}/reminders` | event_id |
| 81 | Events (mine) | `GET /events/mine` | — |
| 82 | Pending approval | `GET /events/pending-approval` | — |
| 83 | Files | `GET /files` | — |
| 84 | Versions | `GET /files/{file_id}/versions` | file_id |
| 85 | Forums | `GET /forums` | — |
| 86 | Approval | `GET /forums/{forum_id}/approval` | forum_id |
| 87 | Participants | `GET /forums/{forum_id}/participants` | forum_id |
| 88 | Topics | `GET /forums/{forum_id}/topics` | forum_id |
| 89 | Groups | `GET /groups` | — |
| 90 | Activities | `GET /groups/{group_id}/activities` | group_id |
| 91 | Announcements | `GET /groups/{group_id}/announcements` | group_id |
| 92 | Eligibility | `GET /groups/{group_id}/eligibility` | group_id |
| 93 | Join requests | `GET /groups/{group_id}/join-requests` | group_id |
| 94 | Meetings | `GET /groups/{group_id}/meetings` | group_id |
| 95 | Members | `GET /groups/{group_id}/members` | group_id |
| 96 | Officials | `GET /groups/{group_id}/officials` | group_id |
| 97 | Subscription | `GET /groups/{group_id}/subscription` | group_id |
| 98 | Calculate | `GET /groups/{group_id}/subscription/calculate` | group_id |
| 99 | Timetables | `GET /groups/{group_id}/timetables` | group_id |
| 100 | Units | `GET /groups/{group_id}/units` | group_id |
| 101 | Impeachments | `GET /impeachments` | — |
| 102 | Committee | `GET /impeachments/{case_id}/committee` | case_id |
| 103 | Sessions | `GET /impeachments/{case_id}/hearing/sessions` | case_id |
| 104 | Petition | `GET /impeachments/{case_id}/petition` | case_id |
| 105 | Verdict | `GET /impeachments/{case_id}/verdict` | case_id |
| 106 | Voting status | `GET /impeachments/{case_id}/verdict/voting-status` | case_id |
| 107 | Appeals | `GET /me/appeals` | — |
| 108 | Assessments | `GET /me/assessments` | — |
| 109 | Deep link | `GET /me/assessments/{assessment_id}/deep-link` | assessment_id |
| 110 | Summary | `GET /me/assessments/{assessment_id}/summary` | assessment_id |
| 111 | Results | `GET /me/results` | — |
| 112 | Mentors | `GET /mentors` | — |
| 113 | Profile | `GET /mentors/me/profile` | — |
| 114 | Ai economy | `GET /mentors/{mentor_profile_id}/ai-economy` | mentor_profile_id |
| 115 | Feedback summary | `GET /mentors/{mentor_profile_id}/feedback-summary` | mentor_profile_id |
| 116 | Access | `GET /mentorship/access` | — |
| 117 | Analytics | `GET /mentorship/analytics` | — |
| 118 | Mentorship goals | `GET /mentorship-goals` | — |
| 119 | Mentorship sessions | `GET /mentorship-sessions` | — |
| 120 | Notes | `GET /mentorship-sessions/{session_id}/notes` | session_id |
| 121 | Mentorships | `GET /mentorships` | — |
| 122 | Feedback | `GET /mentorships/{relationship_id}/feedback` | relationship_id |
| 123 | Messages (me) | `GET /messages/me` | — |
| 124 | Notifications | `GET /notifications` | — |
| 125 | Count | `GET /notifications/count` | — |
| 126 | Opportunities | `GET /opportunities` | — |
| 127 | For me | `GET /opportunities/for-me` | — |
| 128 | Matches | `GET /opportunities/{opportunity_id}/matches` | opportunity_id |
| 129 | Results | `GET /polls/{poll_id}/results` | poll_id |
| 130 | Items | `GET /portfolio/items` | — |
| 131 | Problems | `GET /problems` | — |
| 132 | Access | `GET /productivity/access` | — |
| 133 | Insights | `GET /productivity/insights` | — |
| 134 | Missed classes | `GET /productivity/missed-classes` | — |
| 135 | Sessions | `GET /productivity/sessions` | — |
| 136 | Tasks | `GET /productivity/tasks` | — |
| 137 | Time blocks | `GET /productivity/time-blocks` | — |
| 138 | Week | `GET /productivity/week` | — |
| 139 | Versions | `GET /project-documentation/{documentation_id}/versions` | documentation_id |
| 140 | Projects | `GET /projects` | — |
| 141 | Context | `GET /projects/{project_id}/context` | project_id |
| 142 | Discussions | `GET /projects/{project_id}/discussions` | project_id |
| 143 | Documentation | `GET /projects/{project_id}/documentation` | project_id |
| 144 | Evaluations | `GET /projects/{project_id}/evaluations` | project_id |
| 145 | Files | `GET /projects/{project_id}/files` | project_id |
| 146 | Members | `GET /projects/{project_id}/members` | project_id |
| 147 | Milestones | `GET /projects/{project_id}/milestones` | project_id |
| 148 | Progress | `GET /projects/{project_id}/progress` | project_id |
| 149 | Submissions | `GET /projects/{project_id}/submissions` | project_id |
| 150 | Tasks | `GET /projects/{project_id}/tasks` | project_id |
| 151 | Team history | `GET /projects/{project_id}/team-history` | project_id |
| 152 | Test runs | `GET /projects/{project_id}/test-runs` | project_id |
| 153 | Questions | `GET /question-banks/{bank_id}/questions` | bank_id |
| 154 | Reports (mine) | `GET /reports/mine` | — |
| 155 | Showcase | `GET /showcase` | — |
| 156 | Discover | `GET /solo/discover` | — |
| 157 | Sessions | `GET /solo/sessions` | — |
| 158 | Subscription | `GET /solo/subscription` | — |
| 159 | Replies | `GET /topics/{topic_id}/replies` | topic_id |
| 160 | Unit offerings | `GET /unit-offerings` | — |
| 161 | Coverage | `GET /unit-offerings/{unit_offering_id}/analytics/coverage` | unit_offering_id |
| 162 | Announcements | `GET /unit-offerings/{unit_offering_id}/announcements` | unit_offering_id |
| 163 | Assessment analytics | `GET /unit-offerings/{unit_offering_id}/assessment-analytics` | unit_offering_id |
| 164 | Discussions | `GET /unit-offerings/{unit_offering_id}/discussions` | unit_offering_id |
| 165 | Replies | `GET /unit-offerings/{unit_offering_id}/discussions/{discussion_id}/replies` | unit_offering_id, discussion_id |
| 166 | Issues | `GET /unit-offerings/{unit_offering_id}/issues` | unit_offering_id |
| 167 | Escalations | `GET /unit-offerings/{unit_offering_id}/issues/{issue_id}/escalations` | unit_offering_id, issue_id |
| 168 | Public | `GET /unit-offerings/{unit_offering_id}/issues/public` | unit_offering_id |
| 169 | Questions | `GET /unit-offerings/{unit_offering_id}/questions` | unit_offering_id |
| 170 | Resources | `GET /unit-offerings/{unit_offering_id}/resources` | unit_offering_id |
| 171 | Public | `GET /unit-offerings/{unit_offering_id}/resources/public` | unit_offering_id |
| 172 | Unit representatives | `GET /unit-representatives` | — |
| 173 | By group offering | `GET /unit-representatives/by-group-offering` | — |
| 174 | Activity | `GET /unit-representatives/{representative_id}/analytics/activity` | representative_id |
| 175 | Question banks | `GET /units/{unit_id}/question-banks` | unit_id |

## Administrative PWA

| # | Screen | Endpoint | Parent reference |
| ---: | --- | --- | --- |
| 176 | Academic years | `GET /academic/academic-years` | — |
| 177 | Access | `GET /mentorship/access` | — |
| 178 | Access | `GET /productivity/access` | — |
| 179 | Activities | `GET /groups/{group_id}/activities` | group_id |
| 180 | Activity | `GET /unit-networks/{network_id}/analytics/activity` | network_id |
| 181 | Activity | `GET /unit-representatives/{representative_id}/analytics/activity` | representative_id |
| 182 | Admin (all) | `GET /communities/admin/all` | — |
| 183 | Affiliations | `GET /lecturers/me/affiliations` | — |
| 184 | Affiliations (pending) | `GET /lecturers/affiliations/pending` | — |
| 185 | Ai economy | `GET /mentors/{mentor_profile_id}/ai-economy` | mentor_profile_id |
| 186 | Analytics | `GET /assessments/{assessment_id}/analytics` | assessment_id |
| 187 | Analytics | `GET /events/{event_id}/analytics` | event_id |
| 188 | Analytics | `GET /mentorship/analytics` | — |
| 189 | Announcements | `GET /announcements` | — |
| 190 | Announcements | `GET /groups/{group_id}/announcements` | group_id |
| 191 | Announcements | `GET /unit-offerings/{unit_offering_id}/announcements` | unit_offering_id |
| 192 | Announcements (mine) | `GET /announcements/mine` | — |
| 193 | Appeals | `GET /elections/{election_id}/appeals` | election_id |
| 194 | Appeals | `GET /me/appeals` | — |
| 195 | Approval | `GET /events/{event_id}/approval` | event_id |
| 196 | Approval | `GET /forums/{forum_id}/approval` | forum_id |
| 197 | Approval events | `GET /clubs/{club_id}/approval-events` | club_id |
| 198 | Assessment analytics | `GET /institutions/{institution_id}/assessment-analytics` | institution_id |
| 199 | Assessment analytics | `GET /unit-offerings/{unit_offering_id}/assessment-analytics` | unit_offering_id |
| 200 | Assessment catalog | `GET /assessment-catalog` | — |
| 201 | Assessments | `GET /assessments` | — |
| 202 | Assessments | `GET /me/assessments` | — |
| 203 | Attendance | `GET /classes/{class_id}/attendance` | class_id |
| 204 | Attendance | `GET /events/{event_id}/attendance` | event_id |
| 205 | Attendance (me) | `GET /events/{event_id}/attendance/me` | event_id |
| 206 | Audience | `GET /announcements/{announcement_id}/audience` | announcement_id |
| 207 | Audience | `GET /assessments/{assessment_id}/audience` | assessment_id |
| 208 | Audience | `GET /events/{event_id}/eligibility/audience` | event_id |
| 209 | Audit | `GET /elections/{election_id}/audit` | election_id |
| 210 | Audit | `GET /external-relationships/{relationship_id}/audit` | relationship_id |
| 211 | Audit | `GET /financial/audit` | — |
| 212 | Awards | `GET /awards` | — |
| 213 | Batches | `GET /financial/reconciliation/batches` | — |
| 214 | Blocks | `GET /blocks` | — |
| 215 | By group offering | `GET /unit-representatives/by-group-offering` | — |
| 216 | Calculate | `GET /groups/{group_id}/subscription/calculate` | group_id |
| 217 | Candidates | `GET /clubs/{club_id}/cycles/{cycle_id}/candidates` | club_id, cycle_id |
| 218 | Candidates | `GET /elections/{election_id}/candidates` | election_id |
| 219 | Capabilities | `GET /external/{external_user_id}/capabilities` | external_user_id |
| 220 | Classes | `GET /classes` | — |
| 221 | Clubs | `GET /clubs` | — |
| 222 | Combinations | `GET /combinations` | — |
| 223 | Committee | `GET /impeachments/{case_id}/committee` | case_id |
| 224 | Communities | `GET /communities` | — |
| 225 | Conflicts | `GET /classes/{class_id}/conflicts` | class_id |
| 226 | Consent | `GET /external/consent` | — |
| 227 | Consents (me) | `GET /classes/consents/me` | — |
| 228 | Context | `GET /projects/{project_id}/context` | project_id |
| 229 | Conversation requests (incoming) | `GET /conversation-requests/incoming` | — |
| 230 | Conversation requests (outgoing) | `GET /conversation-requests/outgoing` | — |
| 231 | Conversations | `GET /conversations` | — |
| 232 | Count | `GET /notifications/count` | — |
| 233 | Counties | `GET /academic/counties` | — |
| 234 | Courses | `GET /academic/courses` | — |
| 235 | Coverage | `GET /unit-offerings/{unit_offering_id}/analytics/coverage` | unit_offering_id |
| 236 | Cycles | `GET /clubs/{club_id}/cycles` | club_id |
| 237 | Dashboard | `GET /elections/{election_id}/dashboard` | election_id |
| 238 | Dashboard | `GET /external/me/dashboard` | — |
| 239 | Dashboard | `GET /sponsorships/{sponsorship_id}/dashboard` | sponsorship_id |
| 240 | Deep link | `GET /me/assessments/{assessment_id}/deep-link` | assessment_id |
| 241 | Discover | `GET /solo/discover` | — |
| 242 | Discussions | `GET /projects/{project_id}/discussions` | project_id |
| 243 | Discussions | `GET /unit-offerings/{unit_offering_id}/discussions` | unit_offering_id |
| 244 | Disputes | `GET /elections/{election_id}/disputes` | election_id |
| 245 | Dissolution events | `GET /clubs/{club_id}/dissolution-events` | club_id |
| 246 | Documentation | `GET /projects/{project_id}/documentation` | project_id |
| 247 | Due for renewal | `GET /financial/subscriptions/due-for-renewal` | — |
| 248 | Elections | `GET /elections` | — |
| 249 | Eligibility | `GET /groups/{group_id}/eligibility` | group_id |
| 250 | Eligibility (me) | `GET /events/{event_id}/eligibility/me` | event_id |
| 251 | Eligibility rules | `GET /events/{event_id}/eligibility-rules` | event_id |
| 252 | Entitlement | `GET /institutions/{institution_id}/entitlement` | institution_id |
| 253 | Entitlement | `GET /institutions/me/entitlement` | — |
| 254 | Escalations | `GET /unit-offerings/{unit_offering_id}/issues/{issue_id}/escalations` | unit_offering_id, issue_id |
| 255 | Evaluations | `GET /projects/{project_id}/evaluations` | project_id |
| 256 | Events | `GET /cascade/events` | — |
| 257 | Events | `GET /events` | — |
| 258 | Events (mine) | `GET /events/mine` | — |
| 259 | External (me) | `GET /external/me` | — |
| 260 | External moderation | `GET /external-moderation` | — |
| 261 | External relationships | `GET /external-relationships` | — |
| 262 | Extracted | `GET /uploads/{upload_id}/extracted` | upload_id |
| 263 | Feedback | `GET /mentorships/{relationship_id}/feedback` | relationship_id |
| 264 | Feedback summary | `GET /mentors/{mentor_profile_id}/feedback-summary` | mentor_profile_id |
| 265 | Files | `GET /files` | — |
| 266 | Files | `GET /projects/{project_id}/files` | project_id |
| 267 | Files | `GET /uploads/{upload_id}/files` | upload_id |
| 268 | For me | `GET /opportunities/for-me` | — |
| 269 | Forums | `GET /forums` | — |
| 270 | Group mentorships | `GET /group-mentorships` | — |
| 271 | Group transfers | `GET /group-transfers` | — |
| 272 | Groups | `GET /groups` | — |
| 273 | History | `GET /events/{event_id}/history` | event_id |
| 274 | Hosting charges | `GET /events/{event_id}/hosting-charges` | event_id |
| 275 | Impeachments | `GET /impeachments` | — |
| 276 | Insights | `GET /productivity/insights` | — |
| 277 | Institution transition requests | `GET /academic/institution-transition-requests` | — |
| 278 | Institutions | `GET /academic/institutions` | — |
| 279 | Invoices | `GET /financial/invoices` | — |
| 280 | Issues | `GET /unit-offerings/{unit_offering_id}/issues` | unit_offering_id |
| 281 | Items | `GET /portfolio/items` | — |
| 282 | Join requests | `GET /groups/{group_id}/join-requests` | group_id |
| 283 | Main campuses | `GET /academic/institutions/main-campuses` | — |
| 284 | Matches | `GET /opportunities/{opportunity_id}/matches` | opportunity_id |
| 285 | Meetings | `GET /groups/{group_id}/meetings` | group_id |
| 286 | Members | `GET /clubs/{club_id}/members` | club_id |
| 287 | Members | `GET /groups/{group_id}/members` | group_id |
| 288 | Members | `GET /projects/{project_id}/members` | project_id |
| 289 | Mentor evaluations | `GET /mentor-evaluations` | — |
| 290 | Mentors | `GET /mentors` | — |
| 291 | Mentorship goals | `GET /mentorship-goals` | — |
| 292 | Mentorship sessions | `GET /mentorship-sessions` | — |
| 293 | Mentorships | `GET /mentorships` | — |
| 294 | Messages | `GET /communities/{community_id}/messages` | community_id |
| 295 | Messages | `GET /conversations/{conversation_id}/messages` | conversation_id |
| 296 | Messages | `GET /events/{event_id}/messages` | event_id |
| 297 | Messages | `GET /external-relationships/{relationship_id}/messages` | relationship_id |
| 298 | Messages | `GET /unit-networks/{network_id}/messages` | network_id |
| 299 | Messages (me) | `GET /messages/me` | — |
| 300 | Milestones | `GET /clubs/{club_id}/milestones` | club_id |
| 301 | Milestones | `GET /projects/{project_id}/milestones` | project_id |
| 302 | Missed classes | `GET /productivity/missed-classes` | — |
| 303 | No payer events | `GET /elections/{election_id}/no-payer-events` | election_id |
| 304 | Notes | `GET /mentorship-sessions/{session_id}/notes` | session_id |
| 305 | Notification preferences | `GET /auth/notification-preferences` | — |
| 306 | Notifications | `GET /financial/notifications` | — |
| 307 | Notifications | `GET /notifications` | — |
| 308 | Officials | `GET /groups/{group_id}/officials` | group_id |
| 309 | Opportunities | `GET /opportunities` | — |
| 310 | Options | `GET /academic/cascade/options` | — |
| 311 | Pages | `GET /uploads/{upload_id}/files/{file_id}/pages` | upload_id, file_id |
| 312 | Participants | `GET /forums/{forum_id}/participants` | forum_id |
| 313 | Payments | `GET /financial/analytics/payments` | — |
| 314 | Pending approval | `GET /events/pending-approval` | — |
| 315 | Pending approvals | `GET /auth/pending-approvals` | — |
| 316 | Pending grading | `GET /assessments/{assessment_id}/pending-grading` | assessment_id |
| 317 | Periods | `GET /verification/periods` | — |
| 318 | Petition | `GET /impeachments/{case_id}/petition` | case_id |
| 319 | Polls | `GET /events/{event_id}/polls` | event_id |
| 320 | Positions | `GET /clubs/{club_id}/positions` | club_id |
| 321 | Problems | `GET /problems` | — |
| 322 | Profile | `GET /mentors/me/profile` | — |
| 323 | Programme | `GET /events/{event_id}/programme` | event_id |
| 324 | Progress | `GET /mentor-candidates/{candidate_id}/progress` | candidate_id |
| 325 | Progress | `GET /projects/{project_id}/progress` | project_id |
| 326 | Projects | `GET /projects` | — |
| 327 | Proposals | `GET /clubs/{club_id}/positions/proposals` | club_id |
| 328 | Public | `GET /unit-offerings/{unit_offering_id}/issues/public` | unit_offering_id |
| 329 | Public | `GET /unit-offerings/{unit_offering_id}/resources/public` | unit_offering_id |
| 330 | Question banks | `GET /units/{unit_id}/question-banks` | unit_id |
| 331 | Questions | `GET /assessments/{assessment_id}/questions` | assessment_id |
| 332 | Questions | `GET /attempts/{attempt_id}/questions` | attempt_id |
| 333 | Questions | `GET /events/{event_id}/questions` | event_id |
| 334 | Questions | `GET /question-banks/{bank_id}/questions` | bank_id |
| 335 | Questions | `GET /unit-offerings/{unit_offering_id}/questions` | unit_offering_id |
| 336 | Quote | `GET /hosting/quote` | — |
| 337 | Receipts | `GET /financial/receipts` | — |
| 338 | Recording governance | `GET /events/{event_id}/recording-governance` | event_id |
| 339 | Recordings | `GET /events/{event_id}/recordings` | event_id |
| 340 | Refunds | `GET /financial/refunds` | — |
| 341 | Refunds (me) | `GET /financial/refunds/me` | — |
| 342 | Region approvals | `GET /events/{event_id}/region-approvals` | event_id |
| 343 | Regional (pending) | `GET /clubs/regional/pending` | — |
| 344 | Regions | `GET /academic/regions` | — |
| 345 | Registered external users | `GET /auth/registered-external-users` | — |
| 346 | Registration statistics | `GET /academic/registration-statistics` | — |
| 347 | Reminders | `GET /events/{event_id}/reminders` | event_id |
| 348 | Replies | `GET /topics/{topic_id}/replies` | topic_id |
| 349 | Replies | `GET /unit-offerings/{unit_offering_id}/discussions/{discussion_id}/replies` | unit_offering_id, discussion_id |
| 350 | Reports | `GET /clubs/{club_id}/milestones/reports` | club_id |
| 351 | Reports (mine) | `GET /reports/mine` | — |
| 352 | Reschedules | `GET /elections/{election_id}/reschedules` | election_id |
| 353 | Resources | `GET /unit-offerings/{unit_offering_id}/resources` | unit_offering_id |
| 354 | Results | `GET /elections/{election_id}/results` | election_id |
| 355 | Results | `GET /me/results` | — |
| 356 | Results | `GET /polls/{poll_id}/results` | poll_id |
| 357 | Revenue | `GET /financial/analytics/revenue` | — |
| 358 | Revival petitions | `GET /clubs/{club_id}/revival-petitions` | club_id |
| 359 | Roll | `GET /elections/{election_id}/roll` | election_id |
| 360 | Roster | `GET /verification/periods/{period_id}/roster` | period_id |
| 361 | Schools | `GET /academic/schools` | — |
| 362 | Semesters | `GET /academic/semesters` | — |
| 363 | Sessions | `GET /auth/sessions` | — |
| 364 | Sessions | `GET /impeachments/{case_id}/hearing/sessions` | case_id |
| 365 | Sessions | `GET /productivity/sessions` | — |
| 366 | Sessions | `GET /solo/sessions` | — |
| 367 | Showcase | `GET /showcase` | — |
| 368 | Stats | `GET /communities/{community_id}/stats` | community_id |
| 369 | Status | `GET /attempts/{attempt_id}/status` | attempt_id |
| 370 | Status | `GET /break-glass/status` | — |
| 371 | Status | `GET /elections/{election_id}/candidates/{candidate_id}/status` | election_id, candidate_id |
| 372 | Student enrollments | `GET /academic/student-enrollments` | — |
| 373 | Submissions | `GET /projects/{project_id}/submissions` | project_id |
| 374 | Subscription | `GET /groups/{group_id}/subscription` | group_id |
| 375 | Subscription | `GET /institutions/{institution_id}/subscription` | institution_id |
| 376 | Subscription | `GET /solo/subscription` | — |
| 377 | Subscriptions | `GET /financial/analytics/subscriptions` | — |
| 378 | Subscriptions | `GET /institutions/{institution_id}/subscriptions` | institution_id |
| 379 | Subscriptions (me) | `GET /financial/subscriptions/me` | — |
| 380 | Suggestions | `GET /mentor-match-requests/{request_id}/suggestions` | request_id |
| 381 | Summary | `GET /me/assessments/{assessment_id}/summary` | assessment_id |
| 382 | Tasks | `GET /productivity/tasks` | — |
| 383 | Tasks | `GET /projects/{project_id}/tasks` | project_id |
| 384 | Team history | `GET /projects/{project_id}/team-history` | project_id |
| 385 | Test runs | `GET /projects/{project_id}/test-runs` | project_id |
| 386 | Time blocks | `GET /productivity/time-blocks` | — |
| 387 | Timetables | `GET /groups/{group_id}/timetables` | group_id |
| 388 | Topics | `GET /forums/{forum_id}/topics` | forum_id |
| 389 | Transactions | `GET /financial/transactions` | — |
| 390 | Transitions | `GET /academic/institutions/{institution_id}/transitions` | institution_id |
| 391 | Unit memberships | `GET /academic/unit-memberships` | — |
| 392 | Unit offerings | `GET /unit-offerings` | — |
| 393 | Unit proposals | `GET /unit-proposals` | — |
| 394 | Unit representatives | `GET /unit-representatives` | — |
| 395 | Units | `GET /academic/units` | — |
| 396 | Units | `GET /groups/{group_id}/units` | group_id |
| 397 | Verdict | `GET /impeachments/{case_id}/verdict` | case_id |
| 398 | Versions | `GET /files/{file_id}/versions` | file_id |
| 399 | Versions | `GET /project-documentation/{documentation_id}/versions` | documentation_id |
| 400 | View | `GET /classes/{class_id}/attendance/view` | class_id |
| 401 | Voting status | `GET /impeachments/{case_id}/verdict/voting-status` | case_id |
| 402 | Week | `GET /productivity/week` | — |
