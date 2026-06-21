import { useLayoutEffect, useRef, useState } from 'react'
import type { OverlayBox } from '../lib/api'
import { assetUrl } from '../lib/api'
import { fieldStatusTokens } from '../lib/format'

interface Props {
  sourceUri: string
  boxes: OverlayBox[]
  /** key of the currently active/hovered field */
  activeKey: string | null
  onHover: (key: string | null) => void
  onSelect: (key: string) => void
}

interface Size {
  w: number
  h: number
}

/**
 * Renders the invoice image with a bounding-box overlay.
 *
 * GEOMETRY: bbox coords are normalized 0-1000 for BOTH axes. We overlay an
 * absolutely-positioned SVG with viewBox="0 0 1000 1000" and
 * preserveAspectRatio="none", sized to EXACTLY cover the rendered <img>.
 * That makes the 0-1000 coordinate space map 1:1 onto whatever pixel size
 * the image happens to render at — no dependence on image_w / image_h.
 */
export default function InvoiceOverlay({
  sourceUri,
  boxes,
  activeKey,
  onHover,
  onSelect,
}: Props) {
  const imgRef = useRef<HTMLImageElement>(null)
  const [size, setSize] = useState<Size | null>(null)
  const [loaded, setLoaded] = useState(false)

  // Measure the rendered image so the SVG can be sized to it exactly.
  useLayoutEffect(() => {
    const el = imgRef.current
    if (!el) return

    const measure = () => {
      const rect = el.getBoundingClientRect()
      if (rect.width > 0 && rect.height > 0) {
        setSize({ w: rect.width, h: rect.height })
      }
    }

    measure()
    const ro = new ResizeObserver(measure)
    ro.observe(el)
    window.addEventListener('resize', measure)
    return () => {
      ro.disconnect()
      window.removeEventListener('resize', measure)
    }
  }, [loaded])

  return (
    <div className="relative inline-block w-full">
      <img
        ref={imgRef}
        src={assetUrl(sourceUri)}
        alt="Invoice document"
        onLoad={() => setLoaded(true)}
        className="block w-full select-none rounded-lg"
        draggable={false}
      />

      {/* Skeleton while the image loads */}
      {!loaded && (
        <div className="absolute inset-0 animate-pulse rounded-lg bg-slate-100" />
      )}

      {/* Overlay sized to exactly cover the rendered image */}
      {size && loaded && (
        <svg
          className="pointer-events-none absolute left-0 top-0"
          style={{ width: size.w, height: size.h }}
          viewBox="0 0 1000 1000"
          preserveAspectRatio="none"
          aria-hidden
        >
          {boxes.map((box) => {
            const [x0, y0, x1, y1] = box.bbox
            const w = Math.max(0, x1 - x0)
            const h = Math.max(0, y1 - y0)
            const t = fieldStatusTokens(box.status)
            const isActive = activeKey === box.key
            const dimmed = activeKey !== null && !isActive
            return (
              <rect
                key={box.key}
                x={x0}
                y={y0}
                width={w}
                height={h}
                rx={6}
                fill={t.hex}
                fillOpacity={isActive ? 0.18 : 0.07}
                stroke={t.hex}
                strokeWidth={isActive ? 5 : 2.5}
                strokeOpacity={dimmed ? 0.3 : 1}
                vectorEffect="non-scaling-stroke"
                style={{
                  cursor: 'pointer',
                  pointerEvents: 'all',
                  transition: 'fill-opacity 120ms, stroke-opacity 120ms',
                }}
                onMouseEnter={() => onHover(box.key)}
                onMouseLeave={() => onHover(null)}
                onClick={() => onSelect(box.key)}
              />
            )
          })}
        </svg>
      )}
    </div>
  )
}
