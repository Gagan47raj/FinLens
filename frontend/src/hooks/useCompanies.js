import { useState, useCallback } from 'react'
import { companyApi } from '@/services/companies'

export function useCompanies() {
  const [companies, setCompanies] = useState([])
  const [pagination, setPagination] = useState({
    total: 0,
    page: 1,
    page_size: 50,
    pages: 0,
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const loadCompanies = useCallback(async (params = {}) => {
    setLoading(true)
    setError(null)
    try {
      const data = await companyApi.listCompanies(params)
      setCompanies(data.items || [])
      setPagination({
        total: data.total || 0,
        page: data.page || 1,
        page_size: data.page_size || 50,
        pages: data.pages || 0,
      })
      return data
    } catch (err) {
      setError(
        err.response?.data?.detail || err.message || 'Failed to load companies',
      )
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  const getCompany = useCallback(async (ticker) => {
    setLoading(true)
    setError(null)
    try {
      const data = await companyApi.getCompany(ticker)
      return data
    } catch (err) {
      setError(
        err.response?.data?.detail || err.message || 'Failed to load company',
      )
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  const seedCompanies = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await companyApi.seedCompanies()
      return data
    } catch (err) {
      setError(
        err.response?.data?.detail || err.message || 'Failed to seed companies',
      )
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  return {
    companies,
    pagination,
    loading,
    error,
    loadCompanies,
    getCompany,
    seedCompanies,
  }
}
