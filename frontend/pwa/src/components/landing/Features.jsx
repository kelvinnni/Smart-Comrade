import { BookOpen, Code, Share2, TrendingUp } from 'lucide-react'

export default function Features() {
  const features = [
    { icon: BookOpen, title: 'Evaluate academic work', description: 'Run scheduled assessments, grade submissions and release results through a controlled workspace.' },
    { icon: Code, title: 'Review projects and portfolios', description: 'Examine submitted projects, practical evidence and competency records from assigned teams.' },
    { icon: Share2, title: 'Engage as an approved external participant', description: 'Lecturers, alumni, specialists, researchers, industry and investors connect through verified relationships.' },
    { icon: TrendingUp, title: 'Publish opportunities', description: 'Share scholarships, internships, mentorship and industry opportunities with eligible students.' },
  ]

  return (
    <section className="w-full border-t border-border bg-background py-14 font-serif">
      <div className="mx-auto w-full max-w-4xl px-6">
        <header className="mb-8 max-w-2xl">
          <p className="sc-eyebrow mb-2">The external environment</p>
          <h2 className="text-2xl font-bold text-text-primary md:text-3xl">One academic ecosystem, two working environments</h2>
          <p className="mt-2 text-text-secondary">
            Smart Comrade separates student operations in the mobile app from formal evaluation, external engagement and
            administration in this PWA. Both share one identity, one backend and one permission model.
          </p>
        </header>
        <div className="sc-no-grid">
          {features.map(({ icon: Icon, title, description }) => (
            <div key={title} className="flex items-start gap-4 py-5">
              <span className="mt-0.5 text-brand-teal"><Icon size={22} /></span>
              <div>
                <h3 className="font-heading text-lg font-bold text-text-primary">{title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-text-secondary">{description}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
