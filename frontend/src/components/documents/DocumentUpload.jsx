import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, X, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { documentsApi } from '../../api/documents'
import clsx from 'clsx'

const ACCEPTED = {
  'application/pdf': ['.pdf'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
  'text/plain': ['.txt'],
}
const MAX_SIZE = 20 * 1024 * 1024 // 20 MB

function FileRow({ file, progress, status, error, onRemove }) {
  const icons = {
    idle:      <Upload className="w-4 h-4 text-gray-400" />,
    uploading: <Loader2 className="w-4 h-4 text-brand-500 animate-spin" />,
    success:   <CheckCircle2 className="w-4 h-4 text-green-500" />,
    error:     <AlertCircle className="w-4 h-4 text-red-500" />,
  }

  return (
    <div className="flex items-center gap-3 py-2">
      <FileText className="w-8 h-8 text-brand-400 shrink-0" />
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-800 truncate">{file.name}</p>
        <div className="flex items-center gap-2 mt-1">
          {status === 'uploading' && (
            <div className="flex-1 h-1 bg-gray-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-brand-500 transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
          )}
          {error && <p className="text-xs text-red-500">{error}</p>}
          {status === 'success' && <p className="text-xs text-green-600">Indexed and ready</p>}
          {status === 'idle' && (
            <p className="text-xs text-gray-400">{(file.size / 1024).toFixed(0)} KB</p>
          )}
        </div>
      </div>
      <div className="shrink-0 flex items-center gap-2">
        {icons[status]}
        {status !== 'uploading' && (
          <button onClick={() => onRemove(file.name)} className="text-gray-300 hover:text-gray-500">
            <X className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  )
}

export default function DocumentUpload({ onUploaded }) {
  const [fileStates, setFileStates] = useState([])

  const setFileStatus = (name, update) =>
    setFileStates((prev) =>
      prev.map((f) => (f.file.name === name ? { ...f, ...update } : f))
    )

  const uploadFile = async (file) => {
    setFileStatus(file.name, { status: 'uploading', progress: 0 })
    try {
      const fd = new FormData()
      fd.append('file', file)
      const res = await documentsApi.upload(fd, (pct) =>
        setFileStatus(file.name, { progress: pct })
      )
      setFileStatus(file.name, { status: 'success', progress: 100 })
      toast.success(`"${file.name}" uploaded successfully`)
      onUploaded?.(res.data)
    } catch (err) {
      const msg = err.response?.data?.detail || 'Upload failed'
      setFileStatus(file.name, { status: 'error', error: msg })
      toast.error(msg)
    }
  }

  const onDrop = useCallback(
    (accepted, rejected) => {
      if (rejected.length) {
        rejected.forEach(({ file, errors }) => {
          toast.error(`${file.name}: ${errors[0]?.message || 'Rejected'}`)
        })
      }
      const newFiles = accepted
        .filter((f) => !fileStates.find((fs) => fs.file.name === f.name))
        .map((file) => ({ file, progress: 0, status: 'idle', error: null }))
      setFileStates((prev) => [...prev, ...newFiles])
      accepted.forEach(uploadFile)
    },
    [fileStates]
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxSize: MAX_SIZE,
    multiple: true,
  })

  const removeFile = (name) =>
    setFileStates((prev) => prev.filter((f) => f.file.name !== name))

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={clsx(
          'relative border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200',
          isDragActive
            ? 'border-brand-400 bg-brand-50'
            : 'border-gray-200 hover:border-brand-300 hover:bg-gray-50'
        )}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center gap-3">
          <div className={clsx(
            'w-12 h-12 rounded-xl flex items-center justify-center transition-colors',
            isDragActive ? 'bg-brand-100' : 'bg-gray-100'
          )}>
            <Upload className={clsx('w-6 h-6', isDragActive ? 'text-brand-600' : 'text-gray-400')} />
          </div>
          <div>
            <p className="text-sm font-medium text-gray-700">
              {isDragActive ? 'Drop your files here' : 'Drag & drop files here'}
            </p>
            <p className="text-xs text-gray-400 mt-1">or click to browse</p>
          </div>
          <p className="text-xs text-gray-400">PDF, DOCX, TXT — up to 20 MB each</p>
        </div>
      </div>

      {fileStates.length > 0 && (
        <div className="card divide-y divide-gray-50 px-4">
          {fileStates.map(({ file, progress, status, error }) => (
            <FileRow
              key={file.name}
              file={file}
              progress={progress}
              status={status}
              error={error}
              onRemove={removeFile}
            />
          ))}
        </div>
      )}
    </div>
  )
}
