import { FolderKanban, Lightbulb, Users, Target } from 'lucide-react'

export default function PublicProjectsPage() {
  return (
    <div className="max-w-5xl mx-auto px-6 py-16 font-serif">
      <div className="text-center mb-16">
        <h1 className="text-4xl font-bold text-brand-teal mb-4 font-heading">Public Project Showcase</h1>
        <p className="text-lg text-text-secondary max-w-3xl mx-auto">
          A window into the innovation and practical application happening within the Smart Comrade community. 
          Approved projects, ideas, and portfolios are presented here for external review and exposure.
        </p>
      </div>

      <div className="space-y-8">
        {/* Info Block */}
        <div className="bg-surface p-8 rounded-2xl border border-border">
          <h2 className="text-2xl font-bold text-text-primary mb-4 font-heading flex items-center gap-3">
            <Lightbulb className="text-brand-teal" /> Bridging Theory and Practice
          </h2>
          <p className="text-text-secondary leading-relaxed mb-6">
            Smart Comrade recognizes that academic theory must be paired with practical application. Students undertake collaborative projects, innovation challenges, and real-world problem-solving activities. This page serves as the mechanism through which those efforts reach the wider academic and professional community.
          </p>
        </div>

        {/* Showcase Categories */}
        <div className="space-y-6">
          <div className="border-l-4 border-brand-teal pl-6 py-2">
            <h3 className="text-xl font-bold text-text-primary mb-2 font-heading flex items-center gap-2">
              <Target size={20} className="text-brand-teal"/> Innovation Challenges
            </h3>
            <p className="text-text-secondary">
              Student teams tackle specific, real-world problems, developing creative solutions and prototypes that are showcased here for industry professionals, investors, and researchers to review.
            </p>
          </div>

          <div className="border-l-4 border-brand-teal pl-6 py-2">
            <h3 className="text-xl font-bold text-text-primary mb-2 font-heading flex items-center gap-2">
              <FolderKanban size={20} className="text-brand-teal"/> Collaborative Portfolios
            </h3>
            <p className="text-text-secondary">
              Comprehensive portfolios built by student project teams, detailing their development process, technical implementation, and the practical competencies they have demonstrated.
            </p>
          </div>

          <div className="border-l-4 border-brand-teal pl-6 py-2">
            <h3 className="text-xl font-bold text-text-primary mb-2 font-heading flex items-center gap-2">
              <Users size={20} className="text-brand-teal"/> Community Impact Initiatives
            </h3>
            <p className="text-text-secondary">
              Projects developed in partnership with communities or student organizations, highlighting the platform's commitment to community-service activities and social responsibility.
            </p>
          </div>
        </div>

        {/* Placeholder for actual projects (No Mock Data) */}
        <div className="mt-12 bg-background border-2 border-dashed border-border rounded-2xl p-12 text-center">
          <FolderKanban size={48} className="mx-auto text-text-secondary/50 mb-4" />
          <h3 className="text-xl font-bold text-text-primary mb-2 font-heading">Approved Projects Will Appear Here</h3>
          <p className="text-text-secondary max-w-lg mx-auto">
            Student projects, ideas, and innovations are currently under review. Once approved by the relevant academic authorities, they will be displayed in this showcase for external viewing.
          </p>
        </div>
      </div>
    </div>
  )
}