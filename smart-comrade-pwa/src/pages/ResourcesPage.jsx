export default function ResourcesPage() {
  return (
    <div className="max-w-4xl mx-auto px-6 py-16 font-serif">
      
      <div className="text-center mb-16">
        <h1 className="text-4xl font-bold text-brand-teal mb-4 font-heading">External Engagement Privileges</h1>
        <p className="text-lg text-text-secondary max-w-2xl mx-auto">
          Smart Comrade provides structured mechanisms for approved external participants to engage with the student academic community, bridging the gap between academia and the professional world.
        </p>
      </div>

      <div className="space-y-12">
        
        {/* Section: Lecturers & Senior Lecturers */}
        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading border-b border-border pb-2">
            For Lecturers & Senior Lecturers
          </h2>
          <div className="text-text-secondary space-y-4 leading-relaxed">
            <p>
              As academic facilitators, Lecturers and Senior Lecturers are provided with specific privileges to support the academic journey of students. Through the platform, you can participate in formal assessment processes, providing expert academic oversight.
            </p>
            <p>
              You are empowered to review student project portfolios, evaluate practical activities, and provide structured feedback on problem-solving initiatives. Additionally, you can participate in the formal evaluation and certification of student mentors, ensuring that only those who meet the required competency standards progress to mentorship roles.
            </p>
          </div>
        </section>

        {/* Section: Organizations & Investors */}
        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading border-b border-border pb-2">
            For Organizations & Investors
          </h2>
          <div className="text-text-secondary space-y-4 leading-relaxed">
            <p>
              Organizations and Investors have the opportunity to access a pipeline of emerging talent and innovative ideas. The platform allows you to browse approved innovation showcases and project reviews, seeing firsthand how students are applying academic concepts to real-world scenarios.
            </p>
            <p>
              You can identify high-potential projects for further development, offer approved external opportunities, and connect with students who have demonstrated strong practical, collaborative, and problem-solving competencies. This provides a direct channel for industry and investment to engage with the next generation of professionals.
            </p>
          </div>
        </section>

        {/* Section: Alumni, Mentors & Specialists */}
        <section>
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading border-b border-border pb-2">
            For Alumni, Mentors, and Specialists
          </h2>
          <div className="text-text-secondary space-y-4 leading-relaxed">
            <p>
              Alumni, Mentors, and Specialists serve as vital links between current students and the broader professional community. Your primary privilege is to provide expert participation and community engagement. 
            </p>
            <p>
              You can participate in the formal evaluation of projects, offer specialized feedback on student portfolios, and engage in peer-review activities. Mentors can also participate in the structured development of student competencies, helping to identify and nurture the next generation of academic and professional leaders.
            </p>
          </div>
        </section>

        {/* Section: Engagement Flow */}
        <section className="bg-surface p-8 rounded-2xl border border-border mt-12">
          <h2 className="text-2xl font-bold text-brand-teal mb-6 font-heading text-center">
            How External Engagement Works
          </h2>
          <div className="space-y-6">
            <div className="flex gap-4 items-start">
              <div className="w-8 h-8 rounded-full bg-brand-teal text-white flex items-center justify-center font-bold flex-shrink-0">1</div>
              <div>
                <h4 className="font-bold text-text-primary">Controlled Access</h4>
                <p className="text-sm text-text-secondary">Access is strictly determined by authorized roles. External participants only access student activities and services for authorized purposes.</p>
              </div>
            </div>
            <div className="flex gap-4 items-start">
              <div className="w-8 h-8 rounded-full bg-brand-teal text-white flex items-center justify-center font-bold flex-shrink-0">2</div>
              <div>
                <h4 className="font-bold text-text-primary">Structured Review</h4>
                <p className="text-sm text-text-secondary">Engage with projects, portfolios, and innovations that have been approved for external viewing, ensuring a high standard of academic integrity.</p>
              </div>
            </div>
            <div className="flex gap-4 items-start">
              <div className="w-8 h-8 rounded-full bg-brand-teal text-white flex items-center justify-center font-bold flex-shrink-0">3</div>
              <div>
                <h4 className="font-bold text-text-primary">Meaningful Impact</h4>
                <p className="text-sm text-text-secondary">Provide feedback, mentorship, and real-world opportunities that directly contribute to the development of student competencies.</p>
              </div>
            </div>
          </div>
        </section>

      </div>
    </div>
  )
}