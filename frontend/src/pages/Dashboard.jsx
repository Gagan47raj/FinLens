import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTheme } from '@/context/ThemeContext'
import { healthApi } from '@/services/companies'
import { Loading, EmptyState } from '@/components/Loading'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { formatLargeNumber, formatDate, getSectorColor } from '@/utils/formatters'
import { ArrowRight, TrendingUp, TrendingDown, Banknote, ShieldAlert, Building2, BarChart3 } from 'lucide-react'

export default function Dashboard() {
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const { toggleTheme } = useTheme()

  useEffect(() => {
    healthApi
      .health()
      .then((data) => {
        setHealth(data)
        setLoading(false)
      })
      .catch((err) => {
        setError(err.message || 'Failed to load health')
        setLoading(false)
      })
  }, [])

  if (loading) return <Loading message="Checking system status..." />
  if (error) return <EmptyState title="Unable to connect" description={error} />

  const dbConnected = health?.database === 'connected'

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground mt-1">
          Financial research platform for Indian stock markets (NSE/BSE)
        </p>
      </div>

      {/* System status cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4">
        <Card className="stat-card">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm">System Status</CardTitle>
                <p className="text-xs text-muted-foreground">Backend API</p>
              </div>
              <Badge
                variant={dbConnected ? 'success' : 'danger'}
                className="h-8 w-8 flex items-center justify-center px-0"
              >
                {dbConnected ? 'Online' : 'Offline'}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="pt-0">
            <div className="text-2xl font-bold">{dbConnected ? 'Operational' : 'Degraded'}</div>
            <p className="text-xs text-muted-foreground mt-1">
              Database: {health?.database}
            </p>
          </CardContent>
        </Card>

        <Card className="stat-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm">Environment</CardTitle>
          </CardHeader>
          <CardContent className="pt-0 pb-3">
            <div className="text-sm font-medium capitalize">{health?.environment}</div>
            <div className="text-xs text-muted-foreground mt-1">
              v{health?.version}
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm">Theme</CardTitle>
          </CardHeader>
          <CardContent className="pt-0 pb-3 flex items-center justify-between">
            <div>
              <div className="text-sm font-medium">{health ? (document.documentElement.classList.contains('dark') ? 'Dark' : 'Light') : '-'}</div>
            </div>
            <Button variant="outline" size="sm" onClick={toggleTheme}>
              <ArrowRight className="h-4 w-4 ml-1" />
            </Button>
          </CardContent>
        </Card>

        <Card className="stat-card">
          <CardHeader>
            <CardTitle className="text-sm">Data Sources</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <p className="text-xs text-muted-foreground">Company master seeded</p>
            <p className="text-xs font-medium mt-1">10 companies</p>
          </CardContent>
        </Card>
      </div>

      {/* Quick actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <Card className="p-5 hover:shadow-md transition-shadow cursor-pointer" onClick={() => {}}>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-blue-100 dark:bg-blue-900 text-blue-600 dark:text-blue-400 flex items-center justify-center">
              <Building2 className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-semibold">Company Research</h3>
              <p className="text-sm text-muted-foreground">Research Indian companies</p>
            </div>
            <ArrowRight className="h-4 w-4 text-muted-foreground" />
          </div>
        </Card>

        <Card className="p-5 hover:shadow-md transition-shadow cursor-pointer" onClick={() => {}}>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-purple-100 dark:bg-purple-900 text-purple-600 dark:text-purple-400 flex items-center justify-center">
              <BarChart3 className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-semibold">Stock Comparison</h3>
              <p className="text-sm text-muted-foreground">Compare companies side by side</p>
            </div>
            <ArrowRight className="h-4 w-4 text-muted-foreground" />
          </div>
        </Card>

        <Card className="p-5 hover:shadow-md transition-shadow cursor-pointer" onClick={() => {}}>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-amber-100 dark:bg-amber-900 text-amber-600 dark:text-amber-400 flex items-center justify-center">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-semibold">Risk Scanner</h3>
              <p className="text-sm text-muted-foreground">Financial red flag detection</p>
            </div>
            <ArrowRight className="h-4 w-4 text-muted-foreground" />
          </div>
        </Card>
      </div>

      {/* Recent companies placeholder */}
      <Card>
        <CardHeader>
          <CardTitle>Company Universe</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Seed the initial company master to view the research universe.
          </p>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              window.location.href = '/companies'
            }}
          >
            Go to Companies
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
