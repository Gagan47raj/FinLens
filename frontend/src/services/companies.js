import api from '@/services/api'

export const companyApi = {
  async seedCompanies() {
    const response = await api.post('/v1/companies/seed')
    return response.data
  },

  async listCompanies(params = {}) {
    const response = await api.get('/v1/companies', { params })
    return response.data
  },

  async getCompany(ticker) {
    const response = await api.get(`/v1/companies/${encodeURIComponent(ticker)}`)
    return response.data
  },

  async createCompany(data) {
    const response = await api.post('/v1/companies', data)
    return response.data
  },

  async updateCompany(companyId, data) {
    const response = await api.put(`/v1/companies/${companyId}`, data)
    return response.data
  },

  async deleteCompany(companyId) {
    await api.delete(`/v1/companies/${companyId}`)
  },
}

export const healthApi = {
  async health() {
    const response = await api.get('/v1/health')
    return response.data
  },
}
