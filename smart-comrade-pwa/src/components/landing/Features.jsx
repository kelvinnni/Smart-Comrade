import { BookOpen, Code, Share2, TrendingUp, Check, Users } from 'lucide-react'

export default function Features() {
  const features = [
    {
      icon: <BookOpen size={28} />,
      title: "Learn Together",
      description: "Access quality study resources, collaborate across groups, and engage in peer-to-peer learning and mentorship."
    },
    {
      icon: <Code size={28} />,
      title: "Build Projects",
      description: "Work on real-world projects, participate in innovation challenges, and showcase your ideas to the wider community."
    },
    {
      icon: <Share2 size={28} />,
      title: "Share Resources",
      description: "Upload and access notes, tutorials, and academic materials in a structured, unit-level environment."
    },
    {
      icon: <TrendingUp size={28} />,
      title: "Grow Together",
      description: "Develop practical skills, receive feedback, and progress toward becoming recognized academic mentors."
    }
  ]

  return (
    <div className="w-full bg-background py-16 border-t border-border font-serif">
      <div className="max-w-7xl mx-auto px-6">
        
        {/* Section Header */}
        <div className="text-center mb-12">
          <h2 className="text-2xl md:text-3xl font-bold text-text-primary mb-3">
            Our Mission & Vision
          </h2>
          <p className="text-text-secondary text-md max-w-3xl mx-auto">
            To establish a connected digital academic environment that supports students throughout their academic experience by integrating collaboration, communication, learning, and practical development.
          </p>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((feature, index) => (
            <div 
              key={index} 
              className="bg-surface p-6 rounded-2xl border border-border shadow-sm hover:shadow-md transition-shadow group"
            >
              <div className="w-12 h-12 bg-brand-teal/10 text-brand-teal rounded-xl flex items-center justify-center mb-4 group-hover:bg-brand-teal group-hover:text-white transition-colors">
                {feature.icon}
              </div>
              <h3 className="text-lg font-bold text-text-primary mb-2">
                {feature.title}
              </h3>
              <p className="text-text-secondary text-sm leading-relaxed">
                {feature.description}
              </p>
            </div>
          ))}
        </div>
        
        {/* (Optional) Keep the bottom section from the previous code if you still want it, 
            otherwise you can leave it out for a cleaner look. I've removed it here 
            to keep the page lighter as requested. */}
            
      </div>
    </div>
  )
}