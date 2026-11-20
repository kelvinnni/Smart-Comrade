export default function PrivacyPage() {
  return (
    <div className="max-w-5xl mx-auto px-6 py-16 font-serif text-text-secondary leading-relaxed">
      <div className="text-center mb-12 border-b border-border pb-8">
        <h1 className="text-4xl font-bold text-brand-teal mb-4 font-heading">Privacy Policy</h1>
        <p className="text-lg text-text-primary font-bold">Data Protection and Information Handling</p>
        <p className="text-sm mt-2">Last Updated: October 2024 | Version 1.0</p>
      </div>

      <div className="space-y-12">
        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">1. Introduction and Data Controller</h2>
          <p className="mb-4">
            N.O.U Digital Systems ("we", "us", "our") is committed to protecting the privacy and security of your personal information. This Privacy Policy describes how we collect, use, share, and protect the information you provide when you access or use the Smart Comrade platform (both the Native App and the PWA). 
          </p>
          <p>
            For the purposes of applicable data protection laws, including the Kenya Data Protection Act, N.O.U Digital Systems is the Data Controller. If you have any questions about this policy or our data practices, please contact us at support@smartcomrade.com.
          </p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">2. Information We Collect</h2>
          <p className="mb-4">
            We collect information to provide a structured, secure, and academically enriching environment. The types of information we collect depend on your role within the Smart Comrade ecosystem (Student, Lecturer, External, etc.).
          </p>
          <p className="mb-2"><strong>2.1 Identity and Registration Data:</strong> We collect your first name, last name, email address, phone number (required for specific external roles, optional for students/alumni), password hash, and institutional affiliation. For Lecturers, we collect your title, department, and referee details. For Investors and Organizations, we collect organizational details, investment focus, and contact information.</p>
          <p className="mb-2"><strong>2.2 Academic and Competency Data:</strong> We collect information related to your academic structure, including your course, academic year, semester, unit enrollments, and group memberships. We also collect data related to your competency development, peer reviews, project evaluations, and mentor certification progress.</p>
          <p className="mb-2"><strong>2.3 User-Generated Content:</strong> We store the content you upload, including learning materials, notes, documents, discussion posts, project portfolios, and innovation showcases.</p>
          <p><strong>2.4 Usage and Technical Data:</strong> We automatically collect technical data such as IP addresses, browser types, device types, operating systems, environment detection data (App vs. PWA), and usage patterns. This data is crucial for security, session management, and platform optimization.</p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">3. How We Use Your Information</h2>
          <p className="mb-4">
            We process your personal data under the lawful bases of contract performance, legitimate interest, and explicit consent (where required).
          </p>
          <p className="mb-2"><strong>3.1 Providing Platform Services:</strong> To create and manage your account, facilitate academic collaboration, enable group and unit coordination, and provide access to learning materials and scheduling.</p>
          <p className="mb-2"><strong>3.2 Competency and Mentor Development:</strong> To evaluate student capabilities, track peer reviews, and facilitate the structured development and certification of mentors. This data is shared with authorized academic staff and evaluators.</p>
          <p className="mb-2"><strong>3.3 External Engagement:</strong> In the PWA, approved external participants can view authorized project portfolios and innovation showcases. We share only the necessary data required for the specific engagement service.</p>
          <p><strong>3.4 Security and Administration:</strong> To enforce account status gates, manage login attempts, detect new devices, prevent fraud, and conduct system administration and moderation. We use IP addresses and User-Agent strings to bind sessions and enhance security.</p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">4. Information Sharing and Disclosure</h2>
          <p className="mb-4">
            We do not sell your personal data. We share your information only in the following circumstances:
          </p>
          <p className="mb-2"><strong>4.1 Within the Academic Community:</strong> Depending on your privacy settings (`profile_visibility`), your basic profile information is visible to other students, group members, and Unit Representatives to facilitate collaboration.</p>
          <p className="mb-2"><strong>4.2 With External Participants (PWA):</strong> If you submit a project or portfolio to the PWA showcase, authorized Lecturers, Investors, and Organizations will be able to view the content. We implement strict access controls to ensure only approved external users can access specific information.</p>
          <p className="mb-2"><strong>4.3 With Administrators and Moderators:</strong> Authorized administrators can access user data to manage the platform, approve registrations, resolve disputes, and enforce our Terms of Service.</p>
          <p><strong>4.4 Legal Requirements:</strong> We may disclose your information if required to do so by law, court order, or to protect the rights, property, or safety of N.O.U Digital Systems, our users, or the public.</p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">5. Data Security and Retention</h2>
          <p className="mb-4">
            <strong>5.1 Security Measures:</strong> We implement robust security measures, including password hashing, session management, and role-based access control. We use IP and User-Agent binding for sessions and support Two-Factor Authentication (2FA). However, no method of transmission over the internet or electronic storage is 100% secure.
          </p>
          <p>
            <strong>5.2 Data Retention:</strong> We retain your personal information only for as long as necessary to fulfill the purposes outlined in this Privacy Policy. Account data is retained while your account is active. If you deactivate your account, data is retained for a 30-day grace period before permanent deletion, unless institutional academic retention policies require longer storage.
          </p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">6. Your Data Protection Rights</h2>
          <p className="mb-4">
            Depending on your jurisdiction, you may have the following rights regarding your personal data:
          </p>
          <p className="mb-2"><strong>Right of Access:</strong> You can request a copy of the personal data we hold about you.</p>
          <p className="mb-2"><strong>Right to Rectification:</strong> You can update or correct inaccurate information through your account settings or by contacting support.</p>
          <p className="mb-2"><strong>Right to Erasure:</strong> You can request the deletion of your account and personal data, subject to institutional retention rules.</p>
          <p className="mb-2"><strong>Right to Restrict Processing:</strong> You can request that we limit the processing of your data under certain circumstances.</p>
          <p><strong>Right to Data Portability:</strong> You can request a structured, machine-readable export of your data.</p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">7. Cookies and Tracking Technologies</h2>
          <p>
            The PWA uses essential cookies and local storage to maintain your session, remember your preferences, and ensure the platform functions correctly. We do not use third-party advertising cookies. You can control the use of cookies at the individual browser level, but disabling essential cookies may limit your ability to use the platform.
          </p>
        </section>

        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading">8. Changes to this Privacy Policy</h2>
          <p>
            We may update this Privacy Policy from time to time. We will notify you of any changes by posting the new Privacy Policy on this page and updating the "Last Updated" date. You are advised to review this Privacy Policy periodically for any changes.
          </p>
        </section>
      </div>
    </div>
  )
}