import type { ParamSpec, ParamValue } from '../api'

interface Props {
  specs: ParamSpec[]
  values: Record<string, ParamValue>
  onChange: (name: string, value: ParamValue) => void
}

export default function ParamControls({ specs, values, onChange }: Props) {
  if (!specs.length) return <p className="text-xs text-gray-500">Esta técnica no tiene parámetros.</p>
  return (
    <div className="space-y-3">
      {specs.map((p) => {
        const v = values[p.name] ?? p.default
        return (
          <div key={p.name} title={p.help || undefined}>
            {p.type === 'bool' ? (
              <label className="flex items-start gap-2 text-sm text-gray-300 cursor-pointer">
                <input type="checkbox" className="mt-1" checked={Boolean(v)} onChange={(e) => onChange(p.name, e.target.checked)} />
                <span>{p.label}</span>
              </label>
            ) : p.type === 'select' ? (
              <label className="block text-sm text-gray-300">
                {p.label}
                <select
                  className="mt-1 w-full rounded bg-gray-800 border border-gray-700 px-2 py-1.5 text-sm"
                  value={String(v)}
                  onChange={(e) => onChange(p.name, e.target.value)}
                >
                  {p.options?.map((o) => <option key={o}>{o}</option>)}
                </select>
              </label>
            ) : (
              <label className="block text-sm text-gray-300">
                <span className="flex justify-between gap-2">
                  <span>{p.label}</span>
                  <span className="font-mono text-blue-400">{String(v)}</span>
                </span>
                <input
                  type="range"
                  className="w-full"
                  min={p.min ?? 0}
                  max={p.max ?? 1}
                  step={p.step ?? 0.01}
                  value={Number(v)}
                  onChange={(e) => onChange(p.name, Number(e.target.value))}
                />
              </label>
            )}
            {p.help && <p className="text-[11px] text-gray-500 mt-0.5 leading-snug">{p.help}</p>}
          </div>
        )
      })}
    </div>
  )
}
