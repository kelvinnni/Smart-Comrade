import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import heroBg from '../../assets/images/jooust1.jpeg'
// Make sure you save the students image in the same folder with this exact name
import studentsImage from '../../assets/images/student-studying.jpeg' 

export default function Hero() {
  return (
    <div className="relative w-full min-h-[70vh] flex items-center bg-brand-teal-dark overflow-hidden font-serif">
      
      {/* Full Background Image (JOOUST) */}
      <div 
        className="absolute inset-0 z-0 opacity-20 bg-cover bg-center"
        style={{ backgroundImage: `url(${heroBg})` }}
      />

      {/* Top Right Image (Students) merging into background */}
      <div 
        className="hidden md:block absolute top-0 right-0 w-1/2 h-full z-10 bg-cover bg-center"
        style={{
          backgroundImage: `url(${studentsImage})`,
          // This mask makes the left side of the image transparent so it merges with the background
          maskImage: 'linear-gradient(to left, black 40%, transparent 100%)',
          WebkitMaskImage: 'linear-gradient(to left, black 40%, transparent 100%)'
        }}
      />
      
      {/* Content Container */}
      <div className="relative z-20 max-w-7xl mx-auto px-6 py-16 md:py-24 w-full">
        
        {/* Text Container (Restricted width so it doesn't overlap the image too much) */}
        <div className="w-full md:w-3/5 text-left">
          
          <div className="inline-block bg-brand-accent/20 text-brand-accent font-bold px-3 py-1 rounded-full text-sm mb-6 border border-brand-accent/30">
            Greetings from N.O.U Digital Systems
          </div>
          
          {/* Smaller font sizes as requested */}
          <h1 className="text-3xl md:text-4xl lg:text-5xl font-bold text-white leading-tight mb-6">
            Elevating Education Through<br />
            <span className="text-brand-accent">Seamless Digital Collaboration</span>
          </h1>
          
          <p className="text-lg md:text-xl text-slate-100 mb-8 max-w-xl leading-relaxed">
            At N.O.U Digital Systems, we believe education extends beyond the classroom. 
            We are proud to introduce Smart Comrade—a platform built to connect students, 
            foster collaborative learning, and bridge the gap between academic theory and 
            real-world application.
          </p>

          <div className="flex flex-col sm:flex-row gap-4">
            <Link to="/register" className="flex items-center justify-center gap-2 px-6 py-2.5 text-md font-bold text-brand-teal bg-brand-accent rounded-full hover:bg-white transition-all shadow-lg">
              Join the Community <ArrowRight size={18} />
            </Link>
            <Link to="/about" className="flex items-center justify-center gap-2 px-6 py-2.5 text-md font-bold text-white border-2 border-white/50 rounded-full hover:bg-white/10 transition-all">
              Learn More
            </Link>
          </div>
        </div>

      </div>
    </div>
  )
}