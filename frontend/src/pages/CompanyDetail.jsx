import React, { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { useCompanies } from '@/hooks/useCompanies'
import { Loading, EmptyState } from '@/components/Loading'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { formatDate, getSectorColor } from '@/utils/formatters'
import { Building2, ArrowLeft, Globe, FileText } from 'lucide-react'

export default function CompanyDetail() {
  const { ticker } = useParams()
  const navigate = useNavigate()
  const { getCompany, loading, error } = useCompanies()
  const [company, setCompany] = useState(null)

  useEffect(() => {
    if (ticker) {
      getCompany(ticker).then(setCompany).catch(() => {})
    }
  }, [ticker, getCompany])

  const goBack = () => navigate(-1)

  if (loading) return <Loading message="Loading company..." />
  if (!company)
    return (
      <EmptyState
        title="Company not found"
        description={`No company found with ticker "${ticker}".`}
        action={goBack}
        actionLabel="Back to companies"
      />
    )

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <Link to="/companies">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4 mr-2" /> Back
            </Button>
          </Link>
          <div className="flex items-center gap-2 mt-2 md:mt-0">
            <Badge
              variant={company.sector ? 'outline' : 'outline'}
              className={getSectorColor(company.sector)}
            >
              {company.sector || 'N/A'}
            </Badge>
            <Badge variant="outline">{company.exchange}</Badge>
          </div>
          <h1 className="text-3xl font-bold tracking-tight">{company.name}</h1>
          <p className="text-muted-foreground mt-1">
            {company.ticker} • {company.industry || 'Industry not specified'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {company.website && (
            <a href={company.website} target="_blank" rel="noopener noreferrer" className="btn-outline hidden sm:block">
              <Globe className="h-4 w-4 mr-2" /> Website
            </a>
          )}
          <Button variant="primary">
            <FileText className="h-4 w-4 mr-2" /> Research Report
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card className="col-span-1 md:col-span-2">
          <CardHeader>
            <CardTitle>Company Profile</CardTitle>
          </CardHeader>
          <CardContent>
            <dl className="space-y-4 text-sm">
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Company ID</dt>
                <dd className="font-mono">{company.company_id}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Ticker</dt>
                <dd className="font-medium">{company.ticker}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Exchange</dt>
                <dd>{company.exchange}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">ISIN</dt>
                <dd>{company.isin || 'Data unavailable'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">BSE Code</dt>
                <dd>{company.bse_code || 'Data unavailable'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">NSE Symbol</dt>
                <dd>{company.nse_symbol || 'Data unavailable'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Status</dt>
                <dd>
                  <Badge variant={company.is_active ? 'success' : 'danger'} className="h-7 w-7 flex items-center justify-center px-0">
                    {company.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                </dd>
              </div>
              {company.description && (
                <div>
                  <dt className="text-muted-foreground mb-1">Description</dt>
                  <dd className="text-muted-foreground">{company.description}</dd>
                </div>
              )}
              {company.business_overview && (
                <div>
                  <dt className="text-muted-foreground mb-1">Business Overview</dt>
                  <dd className="text-muted-foreground">{company.business_overview}</dd>
                </div>
              )}
              {company.key_products_services && (
                <div>
                  <dt className="text-muted-foreground mb-1">Key Products &amp; Services</dt>
                  <dd className="text-muted-foreground">{company.key_products_services}</dd>
                </div>
              )}
            </dl>
          </CardContent>
        </Card>

        <Card className="col-span-1 md:col-span-2">
          <CardHeader>
            <CardTitle>Metadata</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex justify-between items-center">
              <span className="text-sm text-muted-foreground">Created</span>
              <span className="text-sm font-mono">{formatDate(company.created_at)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-muted-foreground">Updated</span>
              <span className="text-sm font-mono">{formatDate(company.updated_at)}</span>
            </div>
            <div className="pt-4 border-t border-border">
              <p className="text-xs text-muted-foreground mb-3">
                Financial statements, ratios, and documents will appear here once data
                ingestion is implemented (Phase 3-4).
              </p>
              <Button variant="outline" size="sm" onClick={goBack}>
                <ArrowLeft className="h-4 w-4 mr-2" /> Back to Companies
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
