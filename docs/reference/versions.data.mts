// versions.env as data for the hand-written pages (#7 step 2.2): `{{ v.GCC }}` in a page's text reads the pin at
// build time, so no page states a version by hand. `mm` holds the major.minor of each pin (the images' tags use it).
//
//   <script setup>
//   import { data as v } from './versions.data.mts'
//   </script>
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const file = fileURLToPath(new URL('../../versions.env', import.meta.url))

export interface Versions {
  [pin: string]: string | Record<string, string>
  mm: Record<string, string>
}

declare const data: Versions
export { data }

export default {
  watch: [file],
  load(): Versions {
    const pins: Record<string, string> = {}
    for (const line of readFileSync(file, 'utf8').split('\n')) {
      const m = line.match(/^([A-Z][A-Z0-9_]*)=(.*)$/)
      if (m) pins[m[1]] = m[2]
    }
    const mm: Record<string, string> = {}
    for (const [k, v] of Object.entries(pins)) mm[k] = v.split('.').slice(0, 2).join('.')
    return { ...pins, mm }
  },
}
