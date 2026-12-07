import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  fetchJson, processImage, sampleUrl,
  type CategoryInfo, type ParamValue, type ProcessResponse, type SampleImage,
} from '../api'
import CompareViewer from '../components/CompareViewer'
import ImageSelector from '../components/ImageSelector'
import ParamControls from '../components/ParamControls'

const defaults = (t: CategoryInfo['techniques'][number]) =>
  Object.fromEntries(t.params.map((p) => [p.name, p.default])) as Record<string, ParamValue>

export default function Playground() {
  const [categories, setCategories] = useState<CategoryInfo[]>([])
  const [samples, setSamples] = useState<SampleImage[]>([])
  const [categoryId, setCategoryId] = useState<string>('enhancement')
  const [techId, setTechId] = useState<string>('')
  const [params, setParams] = useState<Record<string, ParamValue>>({})
  const [sample, setSample] = useState<SampleImage | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [fileUrl, setFileUrl] = useState<string | null>(null)
  const [auto, setAuto] = useState(true)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ProcessResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const abort = useRef<AbortController | null>(null)

  useEffect(() => {
    fetchJson<CategoryInfo[]>('/api/techniques').then(setCategories).catch((e) => setError(String(e)))
    fetchJson<SampleImage[]>('/api/images').then(setSamples).catch((e) => setError(String(e)))
  }, [])

  const category = categories.find((c) => c.id === categoryId)
  const tech = category?.techniques.find((t) => t.id === techId) ?? category?.techniques[0]
  const catSamples = useMemo(() => samples.filter((s) => s.category === categoryId), [samples, categoryId])

  // Al cambiar de categoría/técnica: parámetros por defecto, limpiar resultado.
  useEffect(() => {
    if (tech) {
      setTechId(tech.id)
      setParams(defaults(tech))
      setResult(null)
      setError(null)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [categoryId, tech?.id])

  useEffect(() => {
    if (!file) return setFileUrl(null)
    const u = URL.createObjectURL(file)
    setFileUrl(u)
    return () => URL.revokeObjectURL(u)
  }, [file])

  // Primera imagen de ejemplo de la categoría si no hay ninguna válida.
  useEffect(() => {
    if (!file && (!sample || sample.category !== categoryId) && catSamples.length) setSample(catSamples[0])
  }, [categoryId, catSamples, file, sample])

  const originalUrl = fileUrl ?? (sample ? sampleUrl(sample) : null)

  const run = useCallback(
    async (p: Record<string, ParamValue>) => {
      if (!tech || (!file && !sample)) return
      abort.current?.abort()
      const ctl = new AbortController()
      abort.current = ctl
      setLoading(true)
      setError(null)
      try {
        const r = await processImage(tech.id, p, file ? { file } : { sample: sample! }, ctl.signal)
        setResult(r)
      } catch (e) {
        if ((e as Error).name === 'AbortError') return
        setError(e instanceof Error ? e.message : 'Falló el procesamiento')
        setResult(null)
      } finally {
        if (abort.current === ctl) setLoading(false)
      }
    },
    [tech, file, sample],
  )

  // Reaplicar al mover los parámetros (con debounce) una vez que ya hay un resultado.
  useEffect(() => {
    if (!auto || !result) return
    const t = setTimeout(() => run(params), 350)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params, auto])

  const pickSample = (s: SampleImage) => { setFile(null); setSample(s); setResult(null) }
  const upload = (f: File) => { setFile(f); setResult(null) }

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      <header className="border-b border-gray-800 px-6 py-4">
        <h1 className="text-xl font-semibold">Fotografía Mejorada</h1>
        <p className="text-sm text-gray-400">Playground de visión artificial: compara la imagen original con el resultado de cada técnica.</p>
      </header>

      <div className="grid gap-6 p-6 lg:grid-cols-[340px_minmax(0,1fr)]">
        <aside className="space-y-5">
          <section>
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400">1 · Categoría</h2>
            <div className="grid grid-cols-3 gap-1">
              {categories.map((c) => (
                <button
                  key={c.id}
                  onClick={() => { setCategoryId(c.id); setTechId('') }}
                  className={`rounded px-2 py-2 text-xs leading-tight ${categoryId === c.id ? 'bg-blue-600' : 'bg-gray-800 hover:bg-gray-700'}`}
                >
                  {c.title}
                </button>
              ))}
            </div>
            {category && <p className="mt-2 text-xs text-gray-500">{category.description}</p>}
          </section>

          {tech && (
            <section>
              <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400">2 · Técnica</h2>
              <select
                className="w-full rounded border border-gray-700 bg-gray-800 px-2 py-2 text-sm"
                value={tech.id}
                onChange={(e) => setTechId(e.target.value)}
              >
                {category?.techniques.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
              </select>
              <p className="mt-2 text-sm text-gray-300">{tech.description}</p>
              {tech.formula && <code className="mt-2 block rounded bg-gray-800 px-2 py-1.5 text-xs text-amber-300">{tech.formula}</code>}
              <p className="mt-1 text-[11px] text-gray-500">Origen: {tech.origin}</p>
            </section>
          )}

          {tech && (
            <section>
              <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400">3 · Parámetros</h2>
              <ParamControls specs={tech.params} values={params} onChange={(n, v) => setParams((p) => ({ ...p, [n]: v }))} />
              <div className="mt-3 flex gap-2">
                <button
                  onClick={() => setParams(defaults(tech))}
                  className="rounded border border-gray-700 px-3 py-1.5 text-xs text-gray-300 hover:bg-gray-800"
                >
                  Valores por defecto
                </button>
                <label className="flex items-center gap-1.5 text-xs text-gray-400">
                  <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} />
                  Reaplicar al ajustar
                </label>
              </div>
            </section>
          )}

          <section>
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400">4 · Imagen</h2>
            <ImageSelector samples={catSamples} selectedId={sample?.id ?? null} uploadName={file?.name ?? null} onSelect={pickSample} onUpload={upload} />
          </section>

          <button
            onClick={() => run(params)}
            disabled={loading || !originalUrl || !tech}
            className="w-full rounded bg-blue-600 py-2.5 font-medium hover:bg-blue-500 disabled:opacity-50"
          >
            {loading ? 'Procesando…' : 'Aplicar técnica'}
          </button>
        </aside>

        <main className="min-w-0">
          <CompareViewer originalUrl={originalUrl} result={result} loading={loading} error={error} />
        </main>
      </div>
    </div>
  )
}
