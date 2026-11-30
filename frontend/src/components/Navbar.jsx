import React from 'react'
import { ThemeToggle } from './ThemeToggle';

import { Link, useLocation } from 'react-router-dom'
import { useTheme } from '@/context/ThemeContext'
import {
  Menu,
  X,
  Banknote,
  Building2,
  BarChart3,
  Search,
  ShieldAlert,
  MessageCircle,
  Watch,
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', href: '/', icon: Banknote },
  { name: 'Companies', href: '/companies', icon: Building2 },
  { name: 'Research', href: '/research', icon: BarChart3 },
  { name: 'Risk Signals', href: '/risk', icon: ShieldAlert },
  { name: 'Screener', href: '/screener', icon: Search },
  { name: 'Watchlists', href: '/watchlists', icon: Watch },
  { name: 'Research Assistant', href: '/chat', icon: MessageCircle },
]

export default function Navbar() {
  const { theme, toggleTheme } = useTheme()
  const location = useLocation()
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false)

  return (
    <React.Fragment>
      <nav className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-md">
        <div className="flex flex-1 items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-finlens-600 text-white text-sm font-bold">
              F
            </div>
            <Link to="/" className="text-xl font-bold tracking-tight">
              FinLens AI
            </Link>
          </div>

          <div className="hidden md:flex items-center gap-8">
            {navigation.map((item) => {
              const Icon = item.icon
              const isActive =
                location.pathname === item.href ||
                location.pathname.startsWith(item.href + '/')
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={`flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-finlens-50 text-finlens-600 dark:bg-finlens-900 dark:text-finlens-400'
                      : 'text-foreground hover:bg-accent hover:text-accent-foreground'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.name}
                </Link>
              )
            })}
          </div>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            <button className="btn-primary hidden md:block">Sign in</button>
          </div>

          <button
            className="md:hidden p-2 text-foreground"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Open menu"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden border-t border-border bg-background px-4 py-4 space-y-2 animate-slide-in">
            {navigation.map((item) => {
              const Icon = item.icon
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium text-foreground hover:bg-accent"
                >
                  <Icon className="h-4 w-4" /> {item.name}
                </Link>
              )
            })}
            <ThemeToggle />
          </div>
        )}
      </nav>
    </React.Fragment>
  )
}
