import { Outlet } from 'react-router-dom'
import Navbar from './Navbar'

export default function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-background font-serif">
      <Navbar />
      <main className="flex-grow">
        <Outlet />
      </main>
    </div>
  )
}
