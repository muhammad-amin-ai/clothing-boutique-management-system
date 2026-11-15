import { Link } from 'react-router-dom'

/** Shown by the router when a page throws while rendering. */
export function RouteErrorPage() {
  return (
    <div className="mx-auto max-w-md px-6 py-24">
      <h1 className="text-2xl font-semibold tracking-tight text-ink-950">Something went wrong</h1>
      <p className="mt-2 text-sm leading-6 text-muted">
        This page could not be displayed. Reload the page, or return to the dashboard and try again.
      </p>
      <Link
        to="/"
        className="mt-6 inline-block rounded-md bg-accent-600 px-4 py-2 text-sm font-medium text-white hover:bg-accent-700"
      >
        Go to the dashboard
      </Link>
    </div>
  )
}
