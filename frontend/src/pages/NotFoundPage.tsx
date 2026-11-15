import { Link } from 'react-router-dom'
import { PageHeader } from '@/components/PageHeader'
import { usePageTitle } from '@/hooks/usePageTitle'

export function NotFoundPage() {
  usePageTitle('Page not found')
  return (
    <>
      <PageHeader title="Page not found" description="This address does not match any page in the application." />
      <Link
        to="/"
        className="inline-block rounded-md bg-accent-600 px-4 py-2 text-sm font-medium text-white hover:bg-accent-700"
      >
        Go to the dashboard
      </Link>
    </>
  )
}
