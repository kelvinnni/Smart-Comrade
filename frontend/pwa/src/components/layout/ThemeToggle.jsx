import { useEffect, useState } from 'react';
import { Moon, Sun } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const STORAGE_KEY = 'smart_comrade_theme';

export default function ThemeToggle() {
  const { isAuthenticated, isLoading } = useAuth();
  const [dark, setDark] = useState(false);

  useEffect(() => {
    if (isLoading) return;
    if (!isAuthenticated) {
      setDark(false);
      document.documentElement.dataset.theme = 'light';
      localStorage.setItem(STORAGE_KEY, 'light');
      return;
    }
    setDark(localStorage.getItem(STORAGE_KEY) === 'dark');
  }, [isAuthenticated, isLoading]);

  useEffect(() => {
    if (isLoading || !isAuthenticated) return;
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    localStorage.setItem(STORAGE_KEY, dark ? 'dark' : 'light');
  }, [dark, isAuthenticated, isLoading]);

  if (!isAuthenticated) return null;

  return (
    <button
      type="button"
      onClick={() => setDark((value) => !value)}
      className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm font-bold text-text-primary hover:bg-background"
      aria-label={dark ? 'Switch to light theme' : 'Switch to dark theme'}
      title={dark ? 'Switch to light theme' : 'Switch to dark theme'}
    >
      {dark ? <Sun size={16} /> : <Moon size={16} />}
      <span>{dark ? 'Light theme' : 'Dark theme'}</span>
    </button>
  );
}
