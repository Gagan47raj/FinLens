import { forwardRef } from 'react'

export const Button = forwardRef(({ className, variant = 'primary', size = 'md', disabled, ...props }, ref) => {
  const base = 'inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors disabled:opacity-50 disabled:pointer-events-none focus:outline-none focus:ring-2 focus:ring-offset-2'
  const variants = {
    primary: 'bg-finlens-600 text-white border-transparent hover:bg-finlens-500 focus:ring-finlens-500 shadow-sm',
    outline: 'border border-input bg-transparent text-foreground hover:bg-accent hover:text-accent-foreground focus:ring-ring',
    ghost: 'text-foreground hover:bg-accent hover:text-accent-foreground focus:ring-ring',
    danger: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 hover:bg-red-200 dark:hover:bg-red-800 focus:ring-red-500',
  }
  const sizes = {
    sm: 'h-8 px-2 text-xs',
    md: 'h-10 px-3 py-2',
    lg: 'h-11 px-6 text-base',
  }

  return (
    <button
      ref={ref}
      className={`${base} ${variants[variant]} ${sizes[size]} ${className || ''}`}
      disabled={disabled}
      {...props}
    />
  )
})

Button.displayName = 'Button'
