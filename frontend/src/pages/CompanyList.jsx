import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useCompanies } from '@/hooks/useCompanies'
import { Loading, EmptyState } from '@/components/Loading'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Building2, RefreshCw, Plus, Search, ArrowRight } from 'lucide-react'
import { formatLargeNumber, getSectorColor } from '@/utils/formatters'

export default function CompanyList() {
  const { companies, pagination, loading, error, loadCompanies, seedCompanies } = useCompanies()
  const navigate = useNavigate()
  const [search, setSearch] = useState('')

  useEffect(() => {
    loadCompanies({ limit: 50 })
  }, [loadCompanies])

  const handleSeed = async () => {
    try {
      await seedCompanies()
      await loadCompanies({ limit: 50 })
    } catch {
      // error handled by hook
    }
  }

  const filtered = companies.filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.ticker.toLowerCase().includes(search.toLowerCase()),
  )

  const isSeeded = companies.length > 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Companies</h1>
          <p className="text-muted-foreground mt-1">
            Research universe of Indian listed companies (NSE/BSE)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={handleSeed} disabled={loading}>
            <RefreshCw className="h-4 w-4 mr-2" /> {loading ? 'Seeding...' : 'Seed Universe'}
          </Button>
          <Link to="/companies/new">
            <Button variant="primary" size="sm">
              <Plus className="h-4 w-4 mr-2" /> Add Company
            </Button>
          </Link>
        </div>
      </div>

      {!isSeeded && (
        <EmptyState
          title="No companies seeded"
          description="The company master is empty. Seed the initial ten-company universe to get started."
          action={handleSeed}
          actionLabel="Seed Universe"
        />
      )}

      {isSeeded && (
        <div className="flex flex-col">
          <div className="relative">
            <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search by name or ticker..."
              className="pl-10"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>Ticker</th>
                  <th>Company</th>
                  <th>Sector</th>
                  <th>Industry</th>
                  <th>Exchange</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="animate-fade-in">
                {filtered.map((company) => (
                  <tr key={company.id}>
                    <td className="font-mono font-medium">
                      {company.ticker}
                    </td>
                    <td>
                      <Link to={`/companies/${company.ticker}`} className="text-foreground hover:text-finlens-600 dark:hover:text-finlens-400 font-medium">
                        {company.name}
                      </Link>
                    </td>
                    <td>
                      {company.sector ? (
                        <Badge variant="outline" className={getSectorColor(company.sector)}>
                          {company.sector}
                        </Badge>
                      ) : (
                        <span className="text-muted-foreground text-xs">-</span>
                      )}
                    </td>
                    <td className="text-muted-foreground text-sm">{company.industry || '-'}</td>
                    <td className="text-muted-foreground text-sm">{company.exchange}</td>
                    <td className="text-right">
                      <Link
                        to={`/companies/${company.ticker}`}
                        className="text-sm text-finlens-600 dark:text-finlens-400 hover:underline"
                      >
                        Research <ArrowRight className="h-3 w-3 inline ml-1" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between text-xs text-muted-foreground mt-4">
            <span>
              Showing {filtered.length} of {pagination.total} companies
            </span>
            <div className="flex gap-2">
              <Badge variant="outline">Total: {pagination.total}</Badge>
              <Badge variant="outline">Pages: {pagination.pages}</Badge>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
