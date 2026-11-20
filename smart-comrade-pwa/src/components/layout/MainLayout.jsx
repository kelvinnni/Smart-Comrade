import { Outlet, Link } from 'react-router-dom'
import Navbar from './Navbar'

export default function MainLayout() {
  return (
    <div className="min-h-screen flex flex-col font-serif bg-background">
      <Navbar />
      <main className="flex-grow">
        <Outlet /> {/* This is where the individual pages will render */}
      </main>
      
      {/* Footer */}
      <footer className="bg-brand-teal text-white py-12 border-t-4 border-brand-teal-dark font-serif">
        <div className="max-w-7xl mx-auto px-6 grid grid-cols-1 md:grid-cols-3 gap-8 text-center md:text-left">
          
          <div>
            <h4 className="text-2xl font-bold mb-4 font-heading">SMART COMRADE</h4>
            <p className="text-teal-100 text-sm mb-4 italic">Learn. Collaborate. Excel.</p>
            <p className="text-teal-100 text-sm leading-relaxed">
              The primary student-facing academic and collaborative environment. 
              A digital system within the broader N.O.U. Digital Systems ecosystem.
            </p>
          </div>
          
          <div>
            <h4 className="text-lg font-bold mb-4 font-heading">Platform Links</h4>
            <ul className="space-y-2 text-teal-100 text-sm">
              <li><Link to="/projects" className="hover:text-white transition-colors">Public Projects</Link></li>
              <li><Link to="/resources" className="hover:text-white transition-colors">External Engagement</Link></li>
              <li><Link to="/privacy" className="hover:text-white transition-colors">Privacy Policy</Link></li>
              <li><Link to="/terms" className="hover:text-white transition-colors">Terms of Service</Link></li>
            </ul>
          </div>
          
          <div>
            <h4 className="text-lg font-bold mb-4 font-heading">Institutional Context</h4>
            <p className="text-teal-100 text-sm mb-2">Jaramogi Oginga Odinga University of Science and Technology (JOOUST)</p>
            <p className="text-teal-100 text-sm mb-4">Bondo, Kenya</p>
          </div>
          
        </div>
        <div className="max-w-7xl mx-auto px-6 mt-12 pt-8 border-t border-white/20 text-center text-teal-200 text-sm">
          &copy; {new Date().getFullYear()} Smart Comrade & N.O.U Digital Systems. All rights reserved.
        </div>
      </footer>
    </div>
  )
}