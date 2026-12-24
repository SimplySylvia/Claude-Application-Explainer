/** The band and the panel: what they say for each stage, and that they only appear once a script names a status file. */
import { expect, test } from 'claude-code/testing'

import { band, counts, fileHref, lines, parseStatus, partLine, sectionsOf, statusPath } from '../../hooks/panel/model'

const FILE = '/guides/shop/qa/status.json'
const WRITING = {
  stage: 'writing', app: 'Shopfront', repo: { name: 'shopfront', commit: 'a1b2c3d' }, guide: '/guides/shop', page: '/guides/shop/shop guide.html',
  parts: [
    { id: 'product', title: 'Product', questions: ['What is it?'], sections: [{ id: 'overview', title: 'Overview', state: 'checked' }, { id: 'features', title: 'Features', state: 'checked' }] },
    { id: 'eng', title: 'Engineering', questions: [], sections: [{ id: 'arch', title: 'Architecture', state: 'written' }, { id: 'stack', title: 'Stack', state: 'waiting' }] },
    { id: 'ops', title: 'Operations', questions: [], sections: [{ id: 'envs', title: 'Environments', state: 'waiting' }] },
  ],
  agents: [{ role: 'Verifier', what: 'Architecture' }], fixed: ['The port is 3000, not 8080'],
}
const BAND = {
  plugin: 'engram', component: 'AbovePrompt', requestId: 'band', surface: 'terminal',
  props: { bodyColumns: 140, hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 6, scroll: { offset: 0, bodyRows: 6 }, view: {} },
} as const
const PANE = {
  plugin: 'engram', component: 'Pane', requestId: 'engram', surface: 'terminal',
  props: { title: 'Guide', isFocused: false, bodyColumns: 50, placement: 'dock', scroll: { offset: 0, bodyRows: 40 }, view: {} },
} as const
const status = (over = {}) => parseStatus(JSON.stringify({ ...WRITING, ...over }))!

test('the last status file named in a result is the one read', () => {
  expect(statusPath({ result: { stdout: 'explainer-status: /a/status.json\nexplainer-status: /b c/qa/status.json\nDone' } })).toBe('/b c/qa/status.json')
  expect(statusPath({ result: {} })).toBe(null)
  expect(statusPath(undefined)).toBe(null)
})

test('a file that is not a status is refused, and one with lists missing gets them', () => {
  expect(parseStatus('not json')).toBe(null)
  expect(parseStatus('{"stage":"later","app":"x"}')).toBe(null)
  expect(status({ agents: undefined }).agents).toEqual([])
})

test('written and checked are counted apart', () => {
  expect(counts(sectionsOf(status()))).toEqual({ all: 5, written: 3, checked: 2 })
  expect(status().parts.map(p => partLine(p).text)).toEqual([
    '✓ Product · 2 written, 2 checked', '● Engineering · 1 of 2 written, 0 checked', '○ Operations · not started',
  ])
})

test('the band has a word, a mark for each stage and one line', () => {
  expect(band(status())).toEqual({ word: 'WRITING', tone: 'claude', marks: '✓ ✓ ● ○', line: 'Shopfront · 3 of 5 written, 2 checked', button: "Open what's there" })
  expect(band(status({ stage: 'scope', parts: [] })).line).toBe('Shopfront · 2 answers from you, then I work alone')
  expect(band(status({ stage: 'ready' })).marks).toBe('✓ ✓ ✓ ✓')
})

test('every tab says something at every stage', () => {
  for (const stage of ['scope', 'outline', 'writing', 'ready']) {
    for (const tab of ['Now', 'Pages', 'Checks'] as const) expect(lines(status({ stage }), tab).length > 0).toBe(true)
  }
  expect(lines(status({ parts: [], fixed: [] }), 'Checks')[0]!.text).toBe('Nothing to report yet. What checking finds shows here.')
})

test('the statements an answer came from are listed with their mark and lines', () => {
  const s = status({ stage: 'ready', answer: [{ mark: '✓ True', section: 'features', text: 'An empty cart gets a 400.', rests: ['server/orders.js:5'] }] })
  expect(lines(s, 'Now').map(l => l.text)).toEqual(['Answered from', '✓ True · An empty cart gets a 400.', '  features · server/orders.js:5'])
})

test('a finished guide says when it is behind, and when there is an update to approve', () => {
  const behind = [{ id: 'a.1', mark: '◆ To read again', section: 'arch', text: 'It crashes.', rests: ['server/orders.js:4-8'] }]
  const after = { from: 'a4812ee', to: '4677b9f1', fixed: [{ section: 'usage', was: 'server/orders.js:10', now: 'server/orders.js:14' }] }
  const late = status({ stage: 'ready', behind, after })
  expect([band(late).word, band(late).line]).toEqual(['BEHIND', 'Shopfront · 1 statement to read again'])
  expect(lines(late, 'Now').map(l => l.text)).toContain('✓ usage: server/orders.js:10 is now server/orders.js:14')
  expect(band(status({ stage: 'ready', behind: [{ ...behind[0], mark: '✗ Now wrong' }] })).line).toBe('Shopfront · 1 statement now wrong')
  const update = [{ section: 'Architecture', before: 'It crashes.', after: 'It answers 500.', rests: ['server/orders.js:9-11'] }]
  const asked = status({ stage: 'ready', behind, update })
  expect([band(asked).word, band(asked).line]).toEqual(['UPDATE', 'Shopfront · 1 change to approve'])
  expect(lines(asked, 'Now').map(l => l.text)).toContain('After: It answers 500.')
})

test('a path becomes a link on every system', () => {
  expect(fileHref('/guides/shop guide.html')).toBe('file:///guides/shop%20guide.html')
  expect(fileHref('C:\\guides\\a.html')).toBe('file:///C:/guides/a.html')
})

test('the band and the panel appear once a script names its status file', async ($, on) => {
  const opened: string[] = []
  on('fs.read', (_, e) => {
    if (e.path.replace(/\\/g, '/').endsWith(FILE)) return { value: JSON.stringify(WRITING) }
    throw new Error(`ENOENT: ${e.path}`)
  })
  on('ui.open', (_, e) => { opened.push(e.id); return { value: { isPlaced: true as const } } })
  on('tool.call', (_, e) => ({ result: { stdout: 'command' in e && String(e.command).includes('progress.py') ? `explainer-status: ${FILE}\n● Writing` : 'ok' } }))

  await $.tool.call({ tool: 'Bash', command: 'ls' })
  let pane = await $.ui.mount(PANE)
  expect(await pane.find({ type: 'Text', text: /No guide in this session yet/ })).toBeDefined()
  await pane.unmount()
  expect(opened).toEqual([])

  await $.tool.call({ tool: 'Bash', command: 'python3 progress.py /guides/shop' })
  await $.tool.call({ tool: 'Bash', command: 'python3 progress.py /guides/shop' })
  expect(opened).toEqual(['engram'])
  const strip = await $.ui.mount(BAND)
  expect(await strip.find({ type: 'Text', text: /^WRITING$/ })).toBeDefined()
  expect(await strip.find({ type: 'Text', text: /3 of 5 written, 2 checked/ })).toBeDefined()
  await strip.unmount()

  pane = await $.ui.mount(PANE)
  expect(await pane.find({ type: 'Text', text: /Verifier: Architecture/ })).toBeDefined()
  await pane.press({ key: 'tab-Pages' })
  await pane.unmount()
  pane = await $.ui.mount(PANE)
  expect(await pane.find({ type: 'Text', text: /written, not checked · Architecture/ })).toBeDefined()
  await pane.unmount()
})
