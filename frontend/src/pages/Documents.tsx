import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../lib/api'
import type { DocumentSummary } from '../lib/api'
import PageHeader from '../components/PageHeader'
import DocumentsTable from '../components/DocumentsTable'
import { ErrorState, LoadingState, Spinner } from '../components/Feedback'
import { UploadIcon } from '../components/Icons'

export default function Documents() {
  const navigate = useNavigate()
  const [docs, setDocs] = useState<DocumentSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      setDocs(await api.documents())
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function handleFile(file: File | undefined) {
    if (!file) return
    setUploading(true)
    setUploadError(null)
    try {
      const doc = await api.uploadDocument(file)
      navigate(`/documents/${doc.id}`)
    } catch (e) {
      setUploadError((e as Error).message)
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  return (
    <>
      <PageHeader
        title="Documents"
        subtitle="Every invoice the autopilot has processed."
        actions={
          <>
            <input
              ref={fileRef}
              type="file"
              accept="image/*,.pdf"
              className="hidden"
              onChange={(e) => handleFile(e.target.files?.[0])}
            />
            <button
              className="btn-primary"
              onClick={() => fileRef.current?.click()}
              disabled={uploading}
            >
              {uploading ? (
                <>
                  <Spinner className="h-4 w-4" /> Uploading…
                </>
              ) : (
                <>
                  <UploadIcon className="h-4 w-4" /> Upload invoice
                </>
              )}
            </button>
          </>
        }
      />

      {uploadError && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          {uploadError}
        </div>
      )}

      {loading ? (
        <LoadingState label="Loading documents…" />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : (
        <div className="card overflow-hidden">
          <DocumentsTable
            documents={docs}
            emptyLabel="No documents yet — run a demo from the Dashboard or upload an invoice."
          />
        </div>
      )}
    </>
  )
}
