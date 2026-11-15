import { useEffect, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getBusinessProfile, updateBusinessProfile } from '@/api/businessProfile'
import { ApiError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { BusinessProfileUpdate } from '@/types/api'

interface FormState {
  business_name: string
  business_type: string
  logo_url: string
  phone: string
  email: string
  address: string
  currency: string
  timezone: string
}

const developmentDefaults: FormState = {
  business_name: 'Luxe Threads Boutique',
  business_type: 'Clothing Boutique',
  logo_url: '',
  phone: '',
  email: '',
  address: '',
  currency: 'PKR',
  timezone: 'Asia/Karachi',
}

function toFormState(profile: Awaited<ReturnType<typeof getBusinessProfile>>): FormState {
  return {
    business_name: profile.business_name,
    business_type: profile.business_type,
    logo_url: profile.logo_url ?? '',
    phone: profile.phone ?? '',
    email: profile.email ?? '',
    address: profile.address ?? '',
    currency: profile.currency,
    timezone: profile.timezone,
  }
}

function toPayload(form: FormState): BusinessProfileUpdate {
  return {
    ...form,
    logo_url: form.logo_url.trim() || null,
    phone: form.phone.trim() || null,
    email: form.email.trim() || null,
    address: form.address.trim() || null,
    currency: form.currency.trim().toUpperCase(),
  }
}

export function BusinessProfilePage() {
  usePageTitle('Business settings')
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const canEdit = user?.role === 'owner' || user?.role === 'admin'
  const [form, setForm] = useState<FormState>(developmentDefaults)
  const [saved, setSaved] = useState(false)

  const profileQuery = useQuery({
    queryKey: ['business-profile'],
    queryFn: getBusinessProfile,
  })
  const updateMutation = useMutation({
    mutationFn: updateBusinessProfile,
    onSuccess: (profile) => {
      setForm(toFormState(profile))
      setSaved(true)
      void queryClient.invalidateQueries({ queryKey: ['business-profile'] })
    },
  })

  useEffect(() => {
    if (profileQuery.data) setForm(toFormState(profileQuery.data))
  }, [profileQuery.data])

  function updateField(field: keyof FormState, value: string) {
    setSaved(false)
    setForm((current) => ({ ...current, [field]: value }))
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaved(false)
    updateMutation.mutate(toPayload(form))
  }

  const error = updateMutation.error ?? profileQuery.error
  return (
    <>
      <PageHeader
        title="Business settings"
        description="Configure the boutique identity and contact details used throughout the application."
      />
      <div className="space-y-6">
        {!canEdit && (
          <p className="rounded-lg border border-line bg-wait-bg px-5 py-4 text-sm leading-6 text-muted">
            You have read-only access to business settings. Only Owners and Admins can edit this profile.
          </p>
        )}
        {error && (
          <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm leading-6 text-bad">
            {error instanceof ApiError ? error.message : 'Business settings could not be loaded.'}
          </p>
        )}
        {saved && <p className="rounded-lg border border-line bg-ok-bg px-5 py-4 text-sm text-ok">Business settings saved.</p>}
        <form onSubmit={onSubmit} className="rounded-lg border border-line bg-white p-5 sm:p-7">
          <div className="grid gap-5 sm:grid-cols-2">
            <label className="text-sm font-medium text-ink-800">
              Business name
              <input required minLength={2} maxLength={160} value={form.business_name} onChange={(event) => updateField('business_name', event.target.value)} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
            </label>
            <label className="text-sm font-medium text-ink-800">
              Business type
              <input required minLength={2} maxLength={100} value={form.business_type} onChange={(event) => updateField('business_type', event.target.value)} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
            </label>
            <label className="text-sm font-medium text-ink-800">
              Currency
              <input required minLength={3} maxLength={3} value={form.currency} onChange={(event) => updateField('currency', event.target.value.toUpperCase())} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal uppercase text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
              <span className="mt-1 block text-xs font-normal text-muted">Use a three-letter currency code, such as PKR.</span>
            </label>
            <label className="text-sm font-medium text-ink-800">
              Timezone
              <input required maxLength={64} value={form.timezone} onChange={(event) => updateField('timezone', event.target.value)} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
            </label>
            <label className="text-sm font-medium text-ink-800">
              Phone / contact
              <input maxLength={32} value={form.phone} onChange={(event) => updateField('phone', event.target.value)} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
            </label>
            <label className="text-sm font-medium text-ink-800">
              Email
              <input type="email" maxLength={320} value={form.email} onChange={(event) => updateField('email', event.target.value)} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
            </label>
            <label className="text-sm font-medium text-ink-800 sm:col-span-2">
              Address
              <textarea maxLength={500} rows={3} value={form.address} onChange={(event) => updateField('address', event.target.value)} disabled={!canEdit} className="mt-2 w-full resize-y rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
            </label>
            <label className="text-sm font-medium text-ink-800 sm:col-span-2">
              Logo URL or storage path
              <input type="text" maxLength={2048} placeholder="https://example.com/logo.png or /uploads/logo.png" value={form.logo_url} onChange={(event) => updateField('logo_url', event.target.value)} disabled={!canEdit} className="mt-2 w-full rounded-md border border-line px-3 py-2.5 font-normal text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper" />
              <span className="mt-1 block text-xs font-normal text-muted">Logo upload/storage is represented by this foundation field; managed file uploads are a later infrastructure concern.</span>
            </label>
          </div>
          {form.logo_url && <img src={form.logo_url} alt="Business logo preview" className="mt-6 max-h-24 max-w-56 rounded border border-line object-contain p-2" />}
          {canEdit && (
            <button type="submit" disabled={updateMutation.isPending || profileQuery.isPending} className="mt-7 rounded-md bg-accent-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-accent-700 disabled:cursor-not-allowed disabled:opacity-60">
              {updateMutation.isPending ? 'Saving…' : 'Save business settings'}
            </button>
          )}
        </form>
      </div>
    </>
  )
}
