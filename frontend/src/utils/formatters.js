export function formatCurrency(value, options = {}) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'Data unavailable'
  }
  const num = Number(value)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: options.minimumFractionDigits ?? 0,
    maximumFractionDigits: options.maximumFractionDigits ?? 2,
    ...options,
  }).format(num)
}

export function formatNumber(value, options = {}) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'Data unavailable'
  }
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: options.minimumFractionDigits ?? 0,
    maximumFractionDigits: options.maximumFractionDigits ?? 2,
    ...options,
  }).format(Number(value))
}

export function formatPercent(value, options = {}) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'Data unavailable'
  }
  return new Intl.NumberFormat('en-IN', {
    style: 'percent',
    minimumFractionDigits: options.minimumFractionDigits ?? 1,
    maximumFractionDigits: options.maximumFractionDigits ?? 2,
    signDisplay: 'always',
    ...options,
  }).format(Number(value) / 100)
}

export function formatDate(value) {
  if (!value) return 'Data unavailable'
  return new Date(value).toLocaleDateString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export function formatLargeNumber(value, options = {}) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'Data unavailable'
  }
  const num = Number(value)
  const abs = Math.abs(num)
  const suffixes = ['', 'k', 'L', 'Cr'] // thousand, lakh, crore (Indian numbering)
  let suffixNum = abs
  let suffix = ''
  if (abs >= 10000000) {
    suffixNum = abs / 10000000
    suffix = 'Cr'
  } else if (abs >= 100000) {
    suffixNum = abs / 100000
    suffix = 'L'
  } else if (abs >= 1000) {
    suffixNum = abs / 1000
    suffix = 'k'
  }
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: options.minimumFractionDigits ?? 2,
    maximumFractionDigits: options.maximumFractionDigits ?? 2,
    ...options,
  }).format((num < 0 ? -1 : 1) * suffixNum) + (suffix ? ` ${suffix}` : '')
}

export function getSectorColor(sector) {
  const colors = {
    Energy: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
    'Information Technology': 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
    Financials: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200',
    Industrials: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200',
    'Consumer Staples': 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    'Health Care': 'bg-pink-100 text-pink-800 dark:bg-pink-900 dark:text-pink-200',
    'Communication Services': 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
    Materials: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
  }
  return colors[sector] || 'bg-muted text-muted-foreground'
}

export function capitalize(str) {
  if (!str) return ''
  return str.charAt(0).toUpperCase() + str.slice(1)
}
