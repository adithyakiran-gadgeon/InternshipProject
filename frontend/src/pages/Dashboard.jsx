import { useEffect, useState } from 'react'
import { Upload, FileSearch, X } from 'lucide-react'
import toast from 'react-hot-toast'
import Navbar from '../components/layout/Navbar'
import DocumentCard from '../components/documents/DocumentCard'
import DocumentUpload from '../components/documents/DocumentUpload'
import { documentsApi } from '../api/documents'

export default function DashboardPage() {
  const [docs, setDocs] = useState([])
  const [loading, setLoading] = useState(true)
  const [showUpload, setShowUpload] = useState(false)
  const [search, setSearch] = useState('')

  const fetchDocs = async () => {
    try {
      const res = await documentsApi.list()
      setDocs(res.data)
    } catch {
      toast.error('Failed to load documents')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDocs()
    // Poll every 5s to catch processing → ready transitions
    const interval = setInterval(fetchDocs, 5000)
    return () => clearInterval(interval)
  }, [])

  const handleDelete = async (id) => {
    if (!confirm('Delete this document and all its data?')) return
    try {
      await documentsApi.delete(id)
      setDocs((prev) => prev.filter((d) => d.id !== id))
      toast.success('Document deleted')
    } catch {
      toast.error('Failed to delete document')
    }
  }

  const handleUploaded = (newDoc) => {
    setDocs((prev) => [newDoc, ...prev])
    setShowUpload(false)
  }

  const filtered = docs.filter((d) =>
    d.original_name.toLowerCase().includes(search.toLowerCase())
  )

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-14 max-w-6xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold text-gray-900">My Documents</h1>
            <p className="text-sm text-gray-500 mt-0.5">
              {docs.length} document{docs.length !== 1 ? 's' : ''} uploaded
            </p>
          </div>
          <button
            onClick={() => setShowUpload(!showUpload)}
            className={showUpload ? 'btn-secondary' : 'btn-primary'}
          >
            {showUpload ? <X className="w-4 h-4" /> : <Upload className="w-4 h-4" />}
            {showUpload ? 'Cancel' : 'Upload document'}
          </button>
        </div>

        {/* Upload panel */}
        {showUpload && (
          <div className="mb-6 animate-slide-up">
            <DocumentUpload onUploaded={handleUploaded} />
          </div>
        )}

        {/* Search */}
        {docs.length > 0 && (
          <div className="relative mb-6">
            <FileSearch className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              className="input pl-9 max-w-sm"
              placeholder="Search documents…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        )}

        {/* Doc grid */}
        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="card p-5 animate-pulse h-48">
                <div className="flex gap-3 mb-4">
                  <div className="w-10 h-10 bg-gray-100 rounded-xl" />
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-gray-100 rounded w-3/4" />
                    <div className="h-3 bg-gray-100 rounded w-1/2" />
                  </div>
                </div>
                <div className="h-3 bg-gray-100 rounded mb-6 w-1/3" />
                <div className="flex gap-2">
                  <div className="h-8 bg-gray-100 rounded-lg flex-1" />
                  <div className="h-8 bg-gray-100 rounded-lg flex-1" />
                </div>
              </div>
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-24 text-center">
            <div className="w-16 h-16 bg-brand-50 rounded-2xl flex items-center justify-center mb-4">
              <Upload className="w-8 h-8 text-brand-300" />
            </div>
            <h3 className="text-gray-700 font-semibold mb-1">
              {search ? 'No documents match your search' : 'No documents yet'}
            </h3>
            <p className="text-sm text-gray-400 max-w-xs">
              {search
                ? 'Try a different search term'
                : 'Upload a PDF, Word doc, or text file to get started'}
            </p>
            {!search && (
              <button onClick={() => setShowUpload(true)} className="btn-primary mt-4">
                <Upload className="w-4 h-4" />
                Upload your first document
              </button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {filtered.map((doc) => (
              <DocumentCard key={doc.id} doc={doc} onDelete={handleDelete} />
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
