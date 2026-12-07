import { useEffect, useState } from 'react'
import { fetchJson } from './api'

interface ApiState<T> {
  data?: T
  error?: string
  loading: boolean
}

/** Fetches `url` whenever it changes; `null` means nothing to fetch yet. */
export function useApi<T>(url: string | null): ApiState<T> {
  const [state, setState] = useState<ApiState<T> & { url: string | null }>({
    url: null,
    loading: false,
  })

  useEffect(() => {
    if (!url) return
    const controller = new AbortController()
    fetchJson<T>(url, controller.signal)
      .then((data) => setState({ url, data, loading: false }))
      .catch((error: Error) => {
        if (!controller.signal.aborted) setState({ url, error: error.message, loading: false })
      })
    return () => controller.abort() // a newer request replaces this one
  }, [url])

  if (!url) return { loading: false }
  return state.url === url ? state : { loading: true }
}
