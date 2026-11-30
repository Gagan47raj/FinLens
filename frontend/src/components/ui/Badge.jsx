export function Badge({ className, variant = 'outline', children }) {
  const base = 'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold leading-none'
  const variants = {
    outline: 'border-transparent bg-muted text-muted-foreground',
    primary: 'bg-finlens-600 text-white',
    success: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    warning: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200',
    danger: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
  }
  return (
    <span className={`${base} ${variants[variant]} ${className || ''}`}>{children}</span>
  )
}
