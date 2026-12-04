import { Link, useLocation } from 'react-router-dom'
import { Home, FolderKanban, BookOpen, Users } from 'lucide-react'
import ThemeToggle from './ThemeToggle'

export default function Navbar() {
  const location = useLocation();
  
  const isActive = (path) => location.pathname === path;

  return (
    <nav className="w-full bg-brand-teal border-b border-brand-teal-dark px-6 py-4 flex items-center justify-between shadow-sm font-serif">
      {/* Logo Area */}
      <div className="flex items-center gap-3">
        <ThemeToggle />
        <div className="w-10 h-10 bg-white rounded-md flex items-center justify-center text-brand-teal font-bold text-xl font-heading">
          SC
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white leading-tight tracking-tight font-heading">
            SMART <span className="text-brand-accent">COMRADE</span>
          </h1>
        </div>
      </div>

      {/* Navigation Links */}
      <div className="hidden md:flex items-center gap-8 text-sm font-bold text-white/90">
        <Link to="/" className={`flex items-center gap-2 pb-1 transition-colors ${isActive('/') ? 'text-white border-b-2 border-brand-accent' : 'hover:text-brand-accent'}`}>
          <Home size={16} /> Home
        </Link>
        <Link to="/projects" className={`flex items-center gap-2 pb-1 transition-colors ${isActive('/projects') ? 'text-white border-b-2 border-brand-accent' : 'hover:text-brand-accent'}`}>
          <FolderKanban size={16} /> Public Projects
        </Link>
        <Link to="/resources" className={`flex items-center gap-2 pb-1 transition-colors ${isActive('/resources') ? 'text-white border-b-2 border-brand-accent' : 'hover:text-brand-accent'}`}>
          <BookOpen size={16} /> Resources
        </Link>
      </div>

      {/* Action Buttons */}
      <div className="flex items-center gap-3">
        <Link 
          to="/login" 
          className="px-5 py-2 text-sm font-bold text-white border border-white/50 rounded-full hover:bg-white hover:text-brand-teal transition-all font-serif"
        >
          Sign In
        </Link>
        <Link 
          to="/register" 
          className="px-5 py-2 text-sm font-bold text-brand-teal bg-brand-accent rounded-full hover:bg-white transition-all shadow-md font-serif"
        >
          Join Community
        </Link>
      </div>
    </nav>
  )
}
