/**
 * What the panel and the band say, worked out from the status file. Nothing here draws or reads: register.tsx does that.
 * Every line that shows a state has a mark and a word, so it reads the same with no colour.
 */
import type { Part, Section, Status, Tab } from '../../types'

/** The stages in order, with the word the band shows for each. */
export const STAGES = ['scope', 'outline', 'writing', 'ready'] as const
export const TABS: readonly Tab[] = ['Now', 'Pages', 'Checks']

/** One line of the panel. `kind` says how it's drawn: a heading, plain text, or text that matters less. */
export type Line = { kind: 'head' | 'text' | 'quiet'; text: string; tone?: 'success' | 'warning' | 'claude' }

const LISTS = ['found', 'parts', 'agents', 'fixed', 'dropped', 'left_out', 'unanswered', 'look', 'receipt', 'answer', 'behind', 'update'] as const

/**
 * Write a count.
 *
 * Parameters
 * ----------
 * n : number
 *     How many.
 * word : string
 *     One of them.
 *
 * Returns
 * -------
 * string
 *     Such as `1 section`.
 */
export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? '' : 's'}`
}

/**
 * Find the status file a script named in what it printed.
 *
 * Parameters
 * ----------
 * result : unknown
 *     What the Bash call gave back, in any shape.
 *
 * Returns
 * -------
 * string or null
 *     The last path named, or null when there's none.
 */
export function statusPath(result: unknown): string | null {
  const text = JSON.stringify(result) ?? ''
  const all = [...text.matchAll(/explainer-status: (.+?status\.json)/g)]
  return all.length > 0 ? all[all.length - 1]![1]! : null
}

/**
 * Read a status file's text.
 *
 * Parameters
 * ----------
 * text : string
 *     The file.
 *
 * Returns
 * -------
 * Status or null
 *     The status with every list there, or null when the text isn't one.
 */
export function parseStatus(text: string): Status | null {
  try {
    const data = JSON.parse(text)
    if (!data || !STAGES.includes(data.stage) || typeof data.app !== 'string') return null
    const s = { guide: '', page: '', repo: { name: '', commit: '' }, after: null, ...data }
    if (s.after !== null && !Array.isArray(s.after?.fixed)) s.after = null
    for (const key of LISTS) if (!Array.isArray(s[key])) s[key] = []
    return s as Status
  } catch {
    return null
  }
}

/**
 * List every section of a guide.
 *
 * Parameters
 * ----------
 * s : Status
 *     The status.
 *
 * Returns
 * -------
 * array of Section
 *     In the guide's order.
 */
export function sectionsOf(s: Status): Section[] {
  return s.parts.flatMap(p => p.sections)
}

/**
 * Count what is written and what is checked. A checked section is written too.
 *
 * Parameters
 * ----------
 * sections : array of Section
 *     The sections.
 *
 * Returns
 * -------
 * object
 *     `all`, `written` and `checked`.
 */
export function counts(sections: Section[]): { all: number; written: number; checked: number } {
  return {
    all: sections.length,
    written: sections.filter(x => x.state !== 'waiting').length,
    checked: sections.filter(x => x.state === 'checked').length,
  }
}

/**
 * Say what the band says.
 *
 * Parameters
 * ----------
 * s : Status
 *     The status.
 *
 * Returns
 * -------
 * object
 *     `word`, the stage, or what has happened to a finished guide since; its `tone`; `marks`, one for each stage; `line`; and
 *     `button`, the name of the button.
 */
export function band(s: Status): { word: string; tone: 'success' | 'warning' | 'claude'; marks: string; line: string; button: string } {
  const at = STAGES.indexOf(s.stage)
  const n = counts(sectionsOf(s))
  const line = {
    scope: `${s.app} · 2 answers from you, then I work alone`,
    outline: `${s.app} · ${plural(s.parts.length, 'part')}, ${plural(n.all, 'section')} · waiting for your yes`,
    writing: `${s.app} · ${n.written} of ${n.all} written, ${n.checked} checked`,
    ready: `${s.app} · ${plural(n.all, 'section')}, every one checked`,
  }[s.stage]
  if (s.stage === 'ready' && (s.update.length > 0 || s.behind.length > 0)) {
    const wrong = s.behind.filter(b => b.mark.startsWith('✗')).length
    const isUpdate = s.update.length > 0
    return {
      word: isUpdate ? 'UPDATE' : 'BEHIND',
      tone: isUpdate ? 'claude' : 'warning',
      marks: isUpdate ? '●' : wrong > 0 ? '✗' : '◆',
      line: `${s.app} · ${isUpdate ? `${plural(s.update.length, 'change')} to approve` : wrong > 0 ? `${plural(wrong, 'statement')} now wrong` : `${plural(s.behind.length, 'statement')} to read again`}`,
      button: 'Open the guide',
    }
  }
  return {
    word: s.stage.toUpperCase(),
    tone: s.stage === 'ready' ? 'success' : 'claude',
    marks: STAGES.map((_, i) => (i < at || s.stage === 'ready' ? '✓' : i === at ? '●' : '○')).join(' '),
    line,
    button: s.stage === 'ready' ? 'Open the guide' : "Open what's there",
  }
}

/**
 * Say how far a part is.
 *
 * Parameters
 * ----------
 * p : Part
 *     The part.
 *
 * Returns
 * -------
 * Line
 *     Its mark, name and words.
 */
export function partLine(p: Part): Line {
  const n = counts(p.sections)
  if (n.written === 0) return { kind: 'quiet', text: `○ ${p.title} · not started` }
  const done = n.checked === n.all
  const words = n.written < n.all ? `${n.written} of ${n.all} written` : `${n.written} written`
  return { kind: 'text', tone: done ? 'success' : undefined, text: `${done ? '✓' : '●'} ${p.title} · ${words}, ${n.checked} checked` }
}

/**
 * List the lines of the Now tab.
 *
 * Parameters
 * ----------
 * s : Status
 *     The status.
 *
 * Returns
 * -------
 * array of Line
 *     What is happening, then what comes next.
 */
function nowLines(s: Status): Line[] {
  const n = counts(sectionsOf(s))
  if (s.answer.length > 0) {
    return [
      { kind: 'head', text: 'Answered from' },
      ...s.answer.flatMap((a): Line[] => [
        { kind: 'text', tone: a.mark.startsWith('◆') ? 'warning' : undefined, text: `${a.mark} · ${a.text}` },
        { kind: 'quiet', text: `  ${[a.section, ...a.rests].join(' · ')}` },
      ]),
    ]
  }
  if (s.stage === 'scope') {
    return [
      ...list('What I found', s.found.map(([label, text]) => `${label}: ${text}`)),
      ...list('What happens next', ['1 You say what the guide is for', '2 You approve the outline', '3 I write, check and test it without stopping']),
    ]
  }
  if (s.stage === 'outline') {
    return [
      ...list('The outline', s.parts.map((p, i) => `${i + 1} ${p.title} · ${p.questions.join(' ') || plural(p.sections.length, 'section')}`)),
      ...asides(s),
      ...list('What happens next', ['Answer in the chat. After that I write, check and test it without stopping']),
    ]
  }
  if (s.stage === 'ready' && s.update.length > 0) {
    return [
      { kind: 'text', tone: 'claude', text: `● ${plural(s.update.length, 'change')} to approve. Answer in the chat` },
      ...s.update.flatMap((u): Line[] => [
        { kind: 'head', text: u.section },
        { kind: 'quiet', text: `Before: ${u.before}` },
        { kind: 'text', text: `After: ${u.after}` },
        { kind: 'quiet', text: `  ${u.rests.join(' · ') || 'no lines'}` },
      ]),
    ]
  }
  if (s.stage === 'ready' && (s.behind.length > 0 || (s.after?.fixed.length ?? 0) > 0)) {
    return [
      { kind: 'text', tone: s.behind.length > 0 ? 'warning' : 'success', text: s.behind.length > 0 ? `◆ ${plural(s.behind.length, 'statement')} behind the code` : '✓ Every statement matches the code' },
      ...list(`Fixed by the script${s.after ? `, after ${s.after.to.slice(0, 7)}` : ''}`, (s.after?.fixed ?? []).map(f => `✓ ${f.section}: ${f.was} is now ${f.now}`)),
      ...list('To read again', s.behind.map(b => `${b.mark} · ${b.section}: ${b.text}`)),
      ...list('Next, if you want it', s.behind.length > 0 ? ['Say “update the guide”. Its wording only changes after you say yes'] : [`Ask me anything about ${s.app}`]),
    ]
  }
  if (s.stage === 'ready') {
    return [
      { kind: 'text', tone: 'success', text: `✓ Ready · ${plural(s.parts.length, 'part')}, ${plural(n.all, 'section')}` },
      ...list('Receipt', s.receipt.map(([label, text]) => `${label}: ${text}`)),
      ...asides(s),
      ...list('Next, if you want it', [`Ask me anything about ${s.app}`]),
    ]
  }
  return [
    { kind: 'text', tone: 'claude', text: `● ${n.written} of ${n.all} written, ${n.checked} checked` },
    ...list('Working now', s.agents.map(a => `● ${a.role}: ${a.what}`)),
    ...list('Fixed by checking', s.fixed.map(f => `· ${f}`)),
    { kind: 'quiet', text: 'You can close this. Say “carry on with the guide” to pick it up again.' },
  ]
}

/**
 * List what isn't in the guide, and what is worth a look.
 *
 * Parameters
 * ----------
 * s : Status
 *     The status.
 *
 * Returns
 * -------
 * array of Line
 *     Three lists, each left out when it's empty.
 */
function asides(s: Status): Line[] {
  return [
    ...list('Left out, and why', s.left_out.map(x => `· ${x.what}: ${x.why}`)),
    ...list("I couldn't work these out", s.unanswered.map(x => `· ${x.question} (${x.where})`)),
    ...list('Worth a look in your code', s.look.map(x => `· ${x.what} (${x.where})`)),
  ]
}

/**
 * Put a heading over some lines.
 *
 * Parameters
 * ----------
 * head : string
 *     The heading.
 * rows : array of string
 *     The lines.
 *
 * Returns
 * -------
 * array of Line
 *     Nothing when there are no lines.
 */
function list(head: string, rows: string[]): Line[] {
  return rows.length === 0 ? [] : [{ kind: 'head', text: head }, ...rows.map(text => ({ kind: 'text' as const, text }))]
}

/**
 * List the lines of a tab.
 *
 * Parameters
 * ----------
 * s : Status
 *     The status.
 * tab : Tab
 *     The tab.
 *
 * Returns
 * -------
 * array of Line
 *     Never empty: a tab with nothing yet says so.
 */
export function lines(s: Status, tab: Tab): Line[] {
  if (tab === 'Now') return nowLines(s)
  if (tab === 'Pages') {
    if (s.parts.length === 0) return [{ kind: 'quiet', text: 'No pages yet. They show here once there is an outline.' }]
    const words = { waiting: '○ not written', written: '● written, not checked', checked: '✓ checked' }
    return s.parts.flatMap(p => [
      { ...partLine(p), kind: 'head' as const },
      ...p.sections.map((x): Line => ({ kind: x.state === 'waiting' ? 'quiet' : 'text', text: `  ${words[x.state]} · ${x.title}` })),
    ])
  }
  const rows = [
    ...list('Not checked yet', sectionsOf(s).filter(x => x.state === 'written').map(x => `● ${x.title}`)),
    ...list('Fixed by checking', s.fixed.map(f => `· ${f}`)),
    ...list("Left out because the code doesn't show it", s.dropped.map(d => `· ${d.what} (${d.why})`)),
    ...list('Receipt', s.receipt.map(([label, text]) => `✓ ${label}: ${text}`)),
  ]
  return rows.length > 0 ? rows : [{ kind: 'quiet', text: 'Nothing to report yet. What checking finds shows here.' }]
}

/**
 * Turn a file's path into a link.
 *
 * Parameters
 * ----------
 * path : string
 *     The absolute path, with either slash.
 *
 * Returns
 * -------
 * string
 *     A `file:` address.
 */
export function fileHref(path: string): string {
  const p = path.replace(/\\/g, '/')
  return `file://${p.startsWith('/') ? '' : '/'}${p.split('/').map((x, i) => (i === 0 && /^[A-Za-z]:$/.test(x) ? x : encodeURIComponent(x))).join('/')}`
}
