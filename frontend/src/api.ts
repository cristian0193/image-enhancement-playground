// Base del API: vacío = rutas relativas (proxy de Vite en dev). Para otro host: VITE_API_URL.
export const API: string = import.meta.env.VITE_API_URL ?? ''

export type ParamValue = number | boolean | string

export interface ParamSpec {
  name: string
  label: string
  type: 'float' | 'int' | 'bool' | 'select'
  default: ParamValue
  min?: number | null
  max?: number | null
  step?: number | null
  options?: string[] | null
  help: string
}

export interface TechniqueInfo {
  id: string
  category: string
  title: string
  description: string
  formula: string
  origin: string
  params: ParamSpec[]
}

export interface CategoryInfo {
  id: string
  title: string
  description: string
  techniques: TechniqueInfo[]
}

export interface SampleImage {
  id: string
  category: string
  name: string
  description: string
}

export interface ExtraImage {
  label: string
  image_b64: string
}

export interface ProcessResponse {
  technique: string
  category: string
  params: Record<string, ParamValue>
  result_b64: string
  extras: ExtraImage[]
  metrics: Record<string, string | number>
  width: number
  height: number
}

export const sampleUrl = (s: SampleImage) => `${API}/api/images/${s.category}/${s.id}/file`
export const pngUrl = (b64: string) => `data:image/png;base64,${b64}`

export async function fetchJson<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`)
  if (!r.ok) throw new Error(`Error del servidor (${r.status})`)
  return r.json()
}

export async function processImage(
  technique: string,
  params: Record<string, ParamValue>,
  source: { file: File } | { sample: SampleImage },
  signal?: AbortSignal,
): Promise<ProcessResponse> {
  const fd = new FormData()
  fd.append('technique', technique)
  fd.append('params', JSON.stringify(params))
  if ('file' in source) fd.append('file', source.file)
  else {
    fd.append('category', source.sample.category)
    fd.append('image_id', source.sample.id)
  }
  const r = await fetch(`${API}/api/process`, { method: 'POST', body: fd, signal })
  if (!r.ok) {
    let detail = `Error del servidor (${r.status})`
    try {
      const j = await r.json()
      if (typeof j.detail === 'string') detail = j.detail
    } catch { /* sin cuerpo JSON */ }
    throw new Error(detail)
  }
  return r.json()
}
