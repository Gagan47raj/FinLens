import { createContext, useContext, useEffect, useState, useCallback } from 'react'

const ThemeContext = createContext(undefined)

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState('light')
  const [mounted, setMounted] = useState(false)

  // Read saved theme or system preference on mount
  useEffect(() => {
    const saved = localStorage.getItem('finlens-theme')
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    const initial = saved || (prefersDark ? 'dark' : 'light')
    setThemeState(initial)
    setMounted(true)
  }, [])

  const setTheme = useCallback((next) => {
    setThemeState(next)
    if (next === 'dark') {
      document.documentElement.classList.add('dark')
      localStorage.setItem('finlens-theme', 'dark')
    } else {
      document.documentElement.classList.remove('dark')
      localStorage.setItem('finlens-theme', 'light')
    }
  }, [])

  const toggleTheme = useCallback(() => {
    setTheme(theme === 'light' ? 'dark' : 'light')
  }, [theme, setTheme])

  // Apply theme class whenever theme changes (after mount)
  useEffect(() => {
    if (!mounted) return
    if (theme === 'dark') {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [theme, mounted])

  const value = { theme, toggleTheme, setTheme }

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  )
}

export function useTheme() {
  const context = useContext(ThemeContext)
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider')
  }
  return context
}
