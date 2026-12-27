export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches

type Opts = { from: number; to: number; velocity?: number; damping?: number; response?: number; eps?: number; update: (x: number) => void; done?: () => void }
export type Spring = { stop(): void; readonly value: number; readonly velocity: number }

/** Spring described Apple's way: damping ratio (1 = no bounce) and response in seconds. Can be stopped and reversed at any moment. */
export function spring({ from, to, velocity = 0, damping = 1, response = 0.35, eps = 0.25, update, done }: Opts): Spring {
  let x = from
  let v = velocity
  let raf = 0
  if (reduced()) {
    x = to
    update(to)
    done?.()
  } else {
    const k = (2 * Math.PI / response) ** 2
    const c = damping * 2 * Math.sqrt(k)
    let last = performance.now()
    const step = (now: number) => {
      const dt = Math.min(0.064, (now - last) / 1000)
      last = now
      const n = Math.max(1, Math.ceil(dt / 0.004))
      for (let i = 0; i < n; i++) {
        v += (-k * (x - to) - c * v) * (dt / n)
        x += v * (dt / n)
      }
      if (Math.abs(x - to) < eps && Math.abs(v) < eps * 20) {
        update((x = to))
        done?.()
      } else {
        update(x)
        raf = requestAnimationFrame(step)
      }
    }
    raf = requestAnimationFrame(step)
  }
  return { stop: () => cancelAnimationFrame(raf), get value() { return x }, get velocity() { return v } }
}

/** Where a flick would come to rest, and resistance past an edge (Apple, Designing Fluid Interfaces). */
export const project = (v: number, d = 0.998) => (v / 1000) * (d / (1 - d))
export const rubber = (over: number, size: number, c = 0.55) => (over * size * c) / (size + c * Math.abs(over))
