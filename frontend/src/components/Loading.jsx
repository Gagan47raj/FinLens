export function Loading({ message = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 animate-fade-in">
      <div className="h-8 w-8 border-4 border-border border-t-finlens-600 rounded-full animate-[spin_1s_linear_infinite]" />
      <p className="mt-4 text-sm text-muted-foreground">{message}</p>
    </div>
  )
}

export function EmptyState({ title, description, action, actionLabel }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-center animate-fade-in">
      <div className="h-12 w-12 rounded-full border border-border bg-muted flex items-center justify-center mb-4">
        <span className="text-muted-foreground">-</span>
      </div>
      <h3 className="text-lg font-semibold text-foreground">{title}</h3>
      {description && <p className="mt-2 text-sm text-muted-foreground">{description}</p>}
      {action && actionLabel && (
        <button className="mt-6 btn-primary" onClick={action}>
          {actionLabel}
        </button>
      )}
    </div>
  )
}
