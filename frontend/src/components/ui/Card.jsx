import { forwardRef } from 'react'

export const Card = forwardRef(({ className, children, ...props }, ref) => (
  <div
    ref={ref}
    className={`rounded-xl border border-border bg-card shadow-sm text-card-foreground ${className || ''}`}
    {...props}
  >
    {children}
  </div>
))

Card.displayName = 'Card'

export const CardHeader = ({ className, children }) => (
  <div className={`flex flex-col space-y-1.5 p-6 ${className || ''}`}>{children}</div>
)

export const CardTitle = ({ className, children }) => (
  <h3 className={`text-2xl font-semibold leading-none tracking-tight ${className || ''}`}>{children}</h3>
)

export const CardContent = ({ className, children }) => (
  <div className={`p-6 pt-0 ${className || ''}`}>{children}</div>
)

export const CardFooter = ({ className, children }) => (
  <div className={`flex items-center p-6 pt-0 ${className || ''}`}>{children}</div>
)
