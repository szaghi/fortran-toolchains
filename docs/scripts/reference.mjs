#!/usr/bin/env node
// The reference pages generated from the files they describe (#7 step 2.1, D6): run by `npm run docs:ref` before every
// build and dev server, written into gitignored paths, never edited by hand.
//
//   node docs/scripts/reference.mjs              write the pages
//   node docs/scripts/reference.mjs --callers D  check the workflow callers in D/*.yml: every `with:` key of a call of
//                                                one of this repository's workflows or actions is one of its inputs,
//                                                and every required input is given (exit 1 otherwise)
//
// Writes, under docs/reference/:
//   workflows/<name>.md   each reusable workflow (.github/workflows/*.yml with workflow_call): its header comment, a
//                         caller skeleton, its inputs and outputs
//   actions/<name>.md     each setup action (.github/actions/*/action.yml): description, inputs, outputs
//   pins.md               versions.env, block by block with the comment that explains it; CI-only pins flagged
//                         (ci_only in scripts/wsl-versions.sh)
//   tags.md               every image build.yml builds (its matrix minus its excludes), tagged by scripts/build.sh
//                         --tag; every toolchain id resolved by scripts/plan.sh, with and without --display
//   _sidebar.json         the Reference sidebar's generated groups (read by .vitepress/config.mts)
// Exits 1 when an input or output has no description: the page would say nothing about it.
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import YAML from 'yaml'

const docs = join(dirname(fileURLToPath(import.meta.url)), '..')
const root = join(docs, '..')
const out = join(docs, 'reference')
const repo = 'szaghi/fortran-toolchains'
const blob = `https://github.com/${repo}/blob/main`
const errors = []

// ------------------------------------------------------------------------------------------------------------ Markdown
// text for a table cell or a paragraph: HTML-escaped outside code spans (a `<vendor>` would open a tag), pipes escaped
// everywhere (a cell boundary otherwise), one line
function md(s) {
  return String(s ?? '').replace(/\s*\n\s*/g, ' ').trim()
    .split(/(`[^`]*`)/)
    .map((part, i) => (i % 2 ? part : part.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'))
      .replace(/\|/g, '\\|'))
    .join('')
}

function code(v) {
  if (v === undefined) return ''
  const s = typeof v === 'string' ? v.replace(/\s*\n\s*/g, ' ').trim() : JSON.stringify(v)
  return s === '' ? "`''`" : '`' + s.replace(/\|/g, '\\|').replace(/`/g, "'") + '`'
}

// a header comment (the `# ` lines after `name:`) as Markdown: prose paragraphs, and the lines indented by two or more
// spaces after the `#` (the callers' examples) as YAML code blocks
function comment(lines) {
  const body = []
  let block = null
  for (const raw of lines) {
    const line = raw.replace(/^#( |$)/, '')
    const isCode = /^ {2,}\S/.test(line) || (block !== null && line.trim() !== '' && /^ /.test(line))
    if (isCode) {
      if (block === null) block = []
      block.push(line)
      continue
    }
    if (block !== null) {
      const indent = Math.min(...block.filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length))
      body.push('', '```yaml', ...block.map((l) => l.slice(indent)), '```', '')
      block = null
    }
    body.push(line)
  }
  if (block !== null) {
    const indent = Math.min(...block.filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length))
    body.push('', '```yaml', ...block.map((l) => l.slice(indent)), '```')
  }
  // paragraphs: consecutive prose lines joined, escaped as text
  const outLines = []
  let para = []
  let inCode = false
  const flush = () => { if (para.length) outLines.push(md(para.join(' ')), ''); para = [] }
  for (const l of body) {
    if (l.startsWith('```')) { flush(); inCode = !inCode; outLines.push(l); if (!inCode) outLines.push(''); continue }
    if (inCode) { outLines.push(l); continue }
    if (l.trim() === '') flush()
    else para.push(l.trim())
  }
  flush()
  return outLines.join('\n').replace(/\n{3,}/g, '\n\n').trim()
}

function headerComment(text) {
  const lines = text.split('\n')
  const start = lines.findIndex((l) => /^name:/.test(l)) + 1
  const end = lines.findIndex((l, i) => i >= start && /^\S/.test(l) && !l.startsWith('#'))
  return lines.slice(start, end < 0 ? undefined : end).filter((l, i, a) => l.startsWith('#') || (l === '' && i > 0 && i < a.length - 1))
}

function generatedFrom(file) {
  return `::: info Generated\nThis page is generated from [\`${file}\`](${blob}/${file}) by \`docs/scripts/reference.mjs\` at every build: edit the file, not the page.\n:::`
}

function table(head, rows) {
  if (!rows.length) return '_None._'
  return [`| ${head.join(' | ')} |`, `|${head.map(() => '---').join('|')}|`, ...rows.map((r) => `| ${r.join(' | ')} |`)].join('\n')
}

function write(rel, text) {
  const p = join(out, rel)
  mkdirSync(dirname(p), { recursive: true })
  writeFileSync(p, text.replace(/\n{3,}/g, '\n\n').trimEnd() + '\n')
}

// ------------------------------------------------------------------------------------------------------------ sources
function workflows() {
  const dir = join(root, '.github/workflows')
  return readdirSync(dir).filter((f) => f.endsWith('.yml')).sort().map((f) => {
    const file = `.github/workflows/${f}`
    const text = readFileSync(join(dir, f), 'utf8')
    const doc = YAML.parse(text)
    const call = doc.on && typeof doc.on === 'object' ? doc.on.workflow_call : undefined
    if (call === undefined) return null
    return { file, base: f.replace(/\.yml$/, ''), name: doc.name, text, inputs: call?.inputs ?? {}, outputs: call?.outputs ?? {} }
  }).filter(Boolean)
}

function actions() {
  const dir = join(root, '.github/actions')
  return readdirSync(dir).sort().filter((d) => existsSync(join(dir, d, 'action.yml'))).map((d) => {
    const file = `.github/actions/${d}/action.yml`
    const doc = YAML.parse(readFileSync(join(root, file), 'utf8'))
    return { file, base: d, name: doc.name, description: doc.description, inputs: doc.inputs ?? {}, outputs: doc.outputs ?? {} }
  })
}

function described(kind, owner, items) {
  for (const [k, v] of Object.entries(items)) {
    if (!v || typeof v.description !== 'string' || v.description.trim() === '') errors.push(`${owner}: ${kind} ${k} has no description`)
  }
}

// ------------------------------------------------------------------------------------------------------------ pages
function inputRows(inputs) {
  return Object.entries(inputs).map(([k, v]) => [
    '`' + k + '`' + (v?.required ? ' (required)' : ''),
    v?.type ? '`' + v.type + '`' : '',
    v?.required ? '' : code(v?.default),
    md(v?.description),
  ])
}

function outputRows(outputs) {
  return Object.entries(outputs).map(([k, v]) => ['`' + k + '`', md(v?.description)])
}

function workflowPage(w) {
  described('input', w.file, w.inputs)
  described('output', w.file, w.outputs)
  const required = Object.entries(w.inputs).filter(([, v]) => v?.required)
  const skeleton = ['jobs:', `  ${w.base}:`, `    uses: ${repo}/${w.file}@v1`]
  if (required.length) skeleton.push('    with:', ...required.map(([k]) => `      ${k}: ...`))
  return [
    `# \`${w.base}.yml\`: ${md(w.name)}`,
    generatedFrom(w.file),
    '::: v-pre',
    comment(headerComment(w.text)),
    '',
    '## Call',
    '',
    '```yaml', ...skeleton, '```',
    '',
    `## Inputs`,
    '',
    table(['Input', 'Type', 'Default', 'Meaning'], inputRows(w.inputs)),
    '',
    '## Outputs',
    '',
    table(['Output', 'Meaning'], outputRows(w.outputs)),
    ':::',
  ].join('\n')
}

function actionPage(a) {
  described('input', a.file, a.inputs)
  described('output', a.file, a.outputs)
  return [
    `# \`${a.base}\`: ${md(a.name)}`,
    generatedFrom(a.file),
    '::: v-pre',
    md(a.description),
    '',
    '## Use',
    '',
    '```yaml', `- uses: ${repo}/.github/actions/${a.base}@v1`, '```',
    '',
    '## Inputs',
    '',
    table(['Input', 'Default', 'Meaning'], inputRows(a.inputs).map(([n, , d, m]) => [n, d, m])),
    '',
    '## Outputs',
    '',
    table(['Output', 'Meaning'], outputRows(a.outputs)),
    ':::',
  ].join('\n')
}

function pinsPage() {
  const text = readFileSync(join(root, 'versions.env'), 'utf8')
  const ciOnly = (readFileSync(join(root, 'scripts/wsl-versions.sh'), 'utf8').match(/^ci_only='([^']*)'/m)?.[1] ?? '')
    .trim().split(/\s+/)
  const blocks = []
  let comments = []
  let pins = []
  const flush = () => {
    if (pins.length) blocks.push({ comments, pins })
    else if (comments.length && !blocks.length) blocks.push({ comments, pins: [], preamble: true })
    comments = []
    pins = []
  }
  for (const line of text.split('\n')) {
    if (/^\s*$/.test(line)) { flush(); continue }
    if (line.startsWith('#')) { if (pins.length) flush(); comments.push(line.replace(/^# ?/, '')); continue }
    const m = line.match(/^([A-Z][A-Z0-9_]*)=(.*)$/)
    if (m) pins.push(m)
  }
  flush()
  const parts = ['# Pins', generatedFrom('versions.env'), '::: v-pre']
  for (const b of blocks) {
    if (b.preamble) { parts.push(md(b.comments.join(' ')), ''); continue }
    parts.push(md(b.comments.join(' ')) || '_No comment._', '')
    parts.push(table(['Pin', 'Value', 'Source'], b.pins.map(([, k, v]) => ['`' + k + '`', code(v), ciOnly.includes(k) ? 'CI-only' : 'WSL'])), '')
  }
  const n = blocks.reduce((s, b) => s + b.pins.length, 0)
  parts.push(`${n} pins, ${ciOnly.filter(Boolean).length} of them CI-only (\`ci_only\` in [\`scripts/wsl-versions.sh\`](${blob}/scripts/wsl-versions.sh): not on the WSL box, never checked against it).`, ':::')
  return { text: parts.join('\n'), n }
}

function sh(cmd, args) {
  return execFileSync(cmd, args, { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim()
}

function tagsPage() {
  const build = YAML.parse(readFileSync(join(root, '.github/workflows/build.yml'), 'utf8'))
  const job = Object.values(build.jobs).find((j) => j.strategy?.matrix?.vendor)
  const { vendor, flavour, exclude = [] } = job.strategy.matrix
  const rows = []
  for (const v of vendor) {
    for (const f of flavour) {
      if (exclude.some((e) => e.vendor === v && e.flavour === f)) continue
      rows.push(['`' + v + '`', '`' + f + '`', '`' + sh('bash', ['scripts/build.sh', v, f, '--tag']) + '`'])
    }
  }
  const ids = [...vendor.map((v) => `linux-${v}`), 'macos-gnu', 'windows-gnu']
  const idRows = ids.map((id) => {
    const resolve = (args) => {
      let text
      try {
        text = sh('bash', ['scripts/plan.sh', ...args, id])
      } catch (e) {
        // exit 2 is plan.sh's "no such image" (--display for a vendor without gui); anything else is a broken plan
        if (e.status === 2) return 'none (exit 2)'
        errors.push(`scripts/plan.sh ${[...args, id].join(' ')}: exit ${e.status}: ${String(e.stderr).trim()}`)
        return '?'
      }
      const line = text.split('\n').find((l) => l.startsWith('linux='))
      if (!line) { errors.push(`scripts/plan.sh ${[...args, id].join(' ')}: no linux= line`); return '?' }
      const linux = JSON.parse(line.slice(6))
      return linux.length ? '`' + linux[0].image + '`' : 'its setup action'
    }
    return ['`' + id + '`', resolve([]), id.startsWith('linux-') ? resolve(['--display']) : '']
  })
  return {
    n: rows.length,
    text: [
      '# Image tags and toolchain ids',
      `::: info Generated\nThis page is generated from [\`.github/workflows/build.yml\`](${blob}/.github/workflows/build.yml)'s matrix, [\`scripts/build.sh\`](${blob}/scripts/build.sh) \`--tag\` and [\`scripts/plan.sh\`](${blob}/scripts/plan.sh), with the pins of [\`versions.env\`](${blob}/versions.env), by \`docs/scripts/reference.mjs\` at every build.\n:::`,
      '## The images Build publishes',
      '',
      `Each is also tagged \`<tag>-YYYYMMDD\` with its build date. ${rows.length} images:`,
      '',
      table(['Vendor', 'Flavour', 'Tag'], rows),
      '',
      '## Toolchain ids',
      '',
      'What a reusable workflow runs for each id: the image (`scripts/plan.sh`), and with `--display` (the `display: true` input of `matrix`) the image with a display server.',
      '',
      table(['Id', 'Runs in', 'With `--display`'], idRows),
    ].join('\n'),
  }
}

// ------------------------------------------------------------------------------------------------------------ callers
function checkCallers(dir) {
  const known = new Map()
  for (const w of workflows()) known.set(`${repo}/${w.file}`, w)
  for (const a of actions()) known.set(`${repo}/.github/actions/${a.base}`, a)
  let calls = 0
  for (const f of readdirSync(dir).filter((x) => x.endsWith('.yml')).sort()) {
    const doc = YAML.parse(readFileSync(join(dir, f), 'utf8'))
    const uses = []
    for (const [jn, job] of Object.entries(doc.jobs ?? {})) {
      if (job.uses) uses.push([`${f} job ${jn}`, job.uses, job.with ?? {}])
      for (const [i, step] of (job.steps ?? []).entries()) if (step.uses) uses.push([`${f} job ${jn} step ${i + 1}`, step.uses, step.with ?? {}])
    }
    for (const [where, u, withs] of uses) {
      const target = u.replace(/@.*$/, '')
      if (!target.startsWith(repo + '/')) continue
      const t = known.get(target)
      calls++
      if (!t) { errors.push(`${where}: ${u} is no workflow or action of ${repo}`); continue }
      for (const k of Object.keys(withs)) if (!(k in t.inputs)) errors.push(`${where}: ${u} has no input ${k}`)
      for (const [k, v] of Object.entries(t.inputs)) if (v?.required && !(k in withs)) errors.push(`${where}: ${u} needs input ${k}`)
    }
  }
  return calls
}

// ------------------------------------------------------------------------------------------------------------ main
const args = process.argv.slice(2)
if (args[0] === '--callers') {
  const calls = checkCallers(args[1])
  if (errors.length) { console.error(errors.join('\n')); process.exit(1) }
  console.log(`reference.mjs: ${calls} calls in ${relative(process.cwd(), args[1]) || '.'}, every input known`)
  process.exit(0)
}

for (const d of ['workflows', 'actions']) rmSync(join(out, d), { recursive: true, force: true })
const ws = workflows()
const as = actions()
for (const w of ws) write(`workflows/${w.base}.md`, workflowPage(w))
for (const a of as) write(`actions/${a.base}.md`, actionPage(a))
const pins = pinsPage()
write('pins.md', pins.text)
const tags = tagsPage()
write('tags.md', tags.text)
const sidebar = [
  { text: 'Generated', items: [{ text: 'Image tags and ids', link: '/reference/tags' }, { text: 'Pins', link: '/reference/pins' }] },
  { text: 'Reusable workflows', items: ws.map((w) => ({ text: `${w.base}.yml`, link: `/reference/workflows/${w.base}` })) },
  { text: 'Setup actions', items: as.map((a) => ({ text: a.base, link: `/reference/actions/${a.base}` })) },
]
writeFileSync(join(out, '_sidebar.json'), JSON.stringify(sidebar, null, 2) + '\n')
if (errors.length) { console.error(errors.join('\n')); process.exit(1) }
console.log(`reference.mjs: ${ws.length} workflows (${ws.map((w) => `${w.base} ${Object.keys(w.inputs).length}`).join(', ')} inputs), ${as.length} actions, ${pins.n} pins, ${tags.n} image tags`)
