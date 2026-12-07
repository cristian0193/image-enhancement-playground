import { useRef } from 'react'
import { sampleUrl, type SampleImage } from '../api'

interface Props {
  samples: SampleImage[]
  selectedId: string | null
  uploadName: string | null
  onSelect: (s: SampleImage) => void
  onUpload: (f: File) => void
}

export default function ImageSelector({ samples, selectedId, uploadName, onSelect, onUpload }: Props) {
  const input = useRef<HTMLInputElement>(null)
  return (
    <div>
      <div className="grid grid-cols-3 gap-2">
        {samples.map((s) => (
          <button
            key={s.id}
            onClick={() => onSelect(s)}
            title={`${s.name} — ${s.description}`}
            className={`relative aspect-square overflow-hidden rounded border-2 ${
              selectedId === s.id && !uploadName ? 'border-blue-500' : 'border-gray-700 hover:border-gray-500'
            }`}
          >
            <img src={sampleUrl(s)} alt={s.name} loading="lazy" className="h-full w-full object-cover" />
            <span className="absolute inset-x-0 bottom-0 bg-black/60 px-1 text-[10px] leading-tight text-gray-200 truncate">{s.name}</span>
          </button>
        ))}
      </div>
      <button
        onClick={() => input.current?.click()}
        className="mt-2 w-full rounded border border-dashed border-gray-600 py-2 text-sm text-gray-300 hover:border-blue-500 hover:text-white"
      >
        {uploadName ? `Imagen propia: ${uploadName}` : '+ Subir nueva imagen'}
      </button>
      <input
        ref={input}
        type="file"
        accept="image/png,image/jpeg,image/webp,image/bmp,image/tiff"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0]
          if (f) onUpload(f)
          e.target.value = ''
        }}
      />
    </div>
  )
}
