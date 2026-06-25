import { useState, useEffect, useRef } from 'react'
import { documentsApi } from '../api/documents'

/**
 * Polls /documents/:id/status every `interval` ms until status is 'ready' or 'failed'.
 * Returns { status, pageCount, chunkCount }.
 */
export function useDocumentStatus(documentId, interval = 3000) {
  const [status, setStatus] = useState('processing')
  const [meta, setMeta] = useState({ chunk_count: null })
  const timerRef = useRef(null)

  useEffect(() => {
    if (!documentId) return

    const poll = async () => {
      try {
        const res = await documentsApi.get(documentId)
        const { status: s, chunk_count } = res.data
        setStatus(s)
        setMeta({ chunk_count })
        if (s === 'ready' || s === 'failed') {
          clearInterval(timerRef.current)
        }
      } catch {
        clearInterval(timerRef.current)
      }
    }

    poll()
    timerRef.current = setInterval(poll, interval)
    return () => clearInterval(timerRef.current)
  }, [documentId, interval])

  return { status, ...meta }
}
