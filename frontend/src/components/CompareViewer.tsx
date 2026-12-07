import { useState } from 'react'
import { TransformComponent, TransformWrapper, useControls } from 'react-zoom-pan-pinch'
import { pngUrl, type ProcessResponse } from '../api'

interface Props {
  originalUrl: string | null
  result: ProcessResponse | null
  loading: boolean
  error: string | null
}

function ZoomBar() {
  const { zoomIn, zoomOut, resetTransform } = useControls()
  const b = 'rounded bg-gray-800 border border-gray-700 px-2.5 py-1 text-sm hover:bg-gray-700'
  return (
    <div className="flex gap-1">
      <button className={b} onClick={() => zoomOut()} aria-label="Alejar">−</button>
      <button className={b} onClick={() => zoomIn()} aria-label="Acercar">+</button>
      <button className={b} onClick={() => resetTransform()}>Restablecer</button>
    </div>
  )
}

export default function CompareViewer({ originalUrl, result, loading, error }: Props) {
  const [mode, setMode] = useState<'side' | 'slider'>('side')
  const [split, setSplit] = useState(50)
  const resultUrl = result ? pngUrl(result.result_b64) : null

  if (!originalUrl)
    return <div className="flex h-full min-h-[300px] items-center justify-center text-gray-500">Selecciona o sube una imagen para comenzar</div>

  const tab = (m: typeof mode, label: string) => (
    <button
      onClick={() => setMode(m)}
      className={`rounded px-3 py-1 text-sm ${mode === m ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-300 hover:bg-gray-700'}`}
    >
      {label}
    </button>
  )

  return (
    <div className="space-y-4">
      {error && <div className="rounded border border-red-500/40 bg-red-950/40 px-3 py-2 text-sm text-red-300">{error}</div>}

      <TransformWrapper minScale={0.5} maxScale={8} centerOnInit wheel={{ activationKeys: ["Control"] }}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="w-full text-[11px] text-gray-500">Ctrl + rueda para acercar · arrastra para mover</p><div className="flex gap-1">{tab('side', 'Lado a lado')}{tab('slider', 'Deslizador')}</div>
          <ZoomBar />
        </div>

        <div className="relative mt-2 overflow-hidden rounded-lg border border-gray-700 bg-black">
          {loading && (
            <div className="absolute inset-0 z-20 flex items-center justify-center bg-black/50 text-sm text-gray-200">Procesando…</div>
          )}
          <TransformComponent wrapperStyle={{ width: '100%' }} contentStyle={{ width: '100%' }}>
            {mode === 'side' || !resultUrl ? (
              <div className="grid w-full grid-cols-[repeat(2,minmax(0,1fr))] gap-1">
                <figure className="relative">
                  <img src={originalUrl} alt="Imagen original" className="block w-full" draggable={false} />
                  <figcaption className="absolute left-2 top-2 rounded bg-black/70 px-2 py-0.5 text-xs text-white">Original</figcaption>
                </figure>
                <figure className="relative">
                  {resultUrl ? (
                    <img src={resultUrl} alt="Imagen resultante" className="block w-full" draggable={false} />
                  ) : (
                    <div className="flex aspect-[4/3] items-center justify-center text-xs text-gray-500">Aplica una técnica</div>
                  )}
                  <figcaption className="absolute left-2 top-2 rounded bg-blue-600/90 px-2 py-0.5 text-xs text-white">Resultado</figcaption>
                </figure>
              </div>
            ) : (
              <div className="relative w-full">
                <img src={originalUrl} alt="Imagen original" className="block w-full" draggable={false} />
                <img
                  src={resultUrl}
                  alt="Imagen resultante"
                  className="absolute inset-0 block h-full w-full"
                  style={{ clipPath: `inset(0 0 0 ${split}%)` }}
                  draggable={false}
                />
                <div className="pointer-events-none absolute inset-y-0 w-0.5 bg-white/80" style={{ left: `${split}%` }} />
                <span className="absolute left-2 top-2 rounded bg-black/70 px-2 py-0.5 text-xs text-white">Original</span>
                <span className="absolute right-2 top-2 rounded bg-blue-600/90 px-2 py-0.5 text-xs text-white">Resultado</span>
              </div>
            )}
          </TransformComponent>
        </div>

        {mode === 'slider' && resultUrl && (
          <input type="range" min={0} max={100} value={split} onChange={(e) => setSplit(Number(e.target.value))} className="mt-2 w-full" aria-label="Comparar original y resultado" />
        )}
      </TransformWrapper>

      {result && (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-4">
            {Object.entries(result.metrics).map(([k, v]) => (
              <div key={k} className="rounded border border-gray-700 bg-gray-800 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-gray-400">{k}</div>
                <div className="font-mono text-sm text-white">{String(v)}</div>
              </div>
            ))}
          </div>

          {result.extras.length > 0 && (
            <div className="grid gap-3 md:grid-cols-2">
              {result.extras.map((e) => (
                <figure key={e.label} className="rounded border border-gray-700 bg-gray-800 p-2">
                  <img src={pngUrl(e.image_b64)} alt={e.label} className="w-full rounded" />
                  <figcaption className="mt-1 text-xs text-gray-400">{e.label}</figcaption>
                </figure>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
