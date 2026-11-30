import { describe, it, expect } from 'vitest'
import {
  formatCurrency,
  formatNumber,
  formatPercent,
  formatDate,
  formatLargeNumber,
  getSectorColor,
} from '@/utils/formatters'

describe('formatters', () => {
  describe('formatCurrency', () => {
    it('formats a number as INR currency', () => {
      expect(formatCurrency(123456.78)).toContain('₹')
    })

    it('returns Data unavailable for null', () => {
      expect(formatCurrency(null)).toBe('Data unavailable')
    })

    it('returns Data unavailable for undefined', () => {
      expect(formatCurrency(undefined)).toBe('Data unavailable')
    })
  })

  describe('formatNumber', () => {
    it('formats with Indian grouping', () => {
      expect(formatNumber(1234567)).toContain('12,34,567')
    })

    it('returns Data unavailable for null', () => {
      expect(formatNumber(null)).toBe('Data unavailable')
    })
  })

  describe('formatPercent', () => {
    it('formats a percent with sign', () => {
      expect(formatPercent(15.5)).toBe('+15.5%')
    })

    it('returns Data unavailable for null', () => {
      expect(formatPercent(null)).toBe('Data unavailable')
    })
  })

  describe('formatDate', () => {
    it('formats an ISO date string', () => {
      expect(formatDate('2026-01-15T10:00:00Z')).toContain('2026')
    })

    it('returns Data unavailable for empty', () => {
      expect(formatDate('')).toBe('Data unavailable')
    })
  })

  describe('formatLargeNumber', () => {
    it('formats crores', () => {
      expect(formatLargeNumber(50000000)).toContain('Cr')
    })

    it('formats lakhs', () => {
      expect(formatLargeNumber(500000)).toContain('L')
    })

    it('formats thousands', () => {
      expect(formatLargeNumber(5000)).toContain('k')
    })

    it('returns Data unavailable for null', () => {
      expect(formatLargeNumber(null)).toBe('Data unavailable')
    })
  })

  describe('getSectorColor', () => {
    it('returns a color class for a known sector', () => {
      expect(getSectorColor('Energy')).toContain('orange')
    })

    it('returns a default muted class for unknown sector', () => {
      expect(getSectorColor('Unknown')).toContain('muted')
    })
  })
})
