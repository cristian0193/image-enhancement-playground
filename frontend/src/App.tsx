import { useEffect, useState } from 'react'
import { API } from './api'
import Playground from './pages/Playground'

export default function App() {
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading')

  useEffect(() => {
    fetch(`${API}/health`)
      .then((r) => setStatus(r.ok ? 'ok' : 'error'))
      .catch(() => setStatus('error'))
  }, [])

  if (status === 'loading')
    return <div className="min-h-screen flex items-center justify-center text-gray-400">Conectando con el backend…</div>

  if (status === 'error')
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <div className="max-w-md rounded-lg border border-red-500/40 bg-gray-800 p-6 text-gray-200">
          <h1 className="text-lg font-semibold text-red-400 mb-2">No se pudo conectar con el backend</h1>
          <p className="text-sm mb-3">Inícialo en otra terminal:</p>
          <pre className="text-xs bg-gray-900 rounded p-3 overflow-x-auto">cd backend{'\n'}venv\Scripts\python run.py</pre>
        </div>
      </div>
    )

  return <Playground />
}
