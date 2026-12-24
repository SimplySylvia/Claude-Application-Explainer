/**
 * The panel beside the chat, and the band above the prompt. Both show one status file, which the plugin's scripts write
 * and name in what they print (`explainer-status: <path>`). The panel only reads. Without it, the same words are in the chat.
 */
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import { TABS, band, counts, fileHref, lines, parseStatus, sectionsOf, statusPath } from './model'

const PANE = 'application-explainer'
const COMMAND = 'guide-progress'
// Change a tag when its value's fields change: it declines what an earlier version stored.
const status = atom({ plugin: 'application-explainer', key: 'status' } as const, null, { shape: 'status-1' })
const tab = atom({ plugin: 'application-explainer', key: 'tab' } as const, 'Now', { shape: 'tab-1' })

/**
 * Read the status file and redraw.
 *
 * Parameters
 * ----------
 * $ : EngineInterface
 *     Claude Code.
 * path : string
 *     The file.
 *
 * Returns
 * -------
 * boolean
 *     True if it held a status. What was on show stays when it didn't.
 */
async function load($: EngineInterface, path: string): Promise<boolean> {
  const next = parseStatus(await $.fs.read(path).catch(() => ''))
  if (next === null) return false
  await update($, status, () => next)
  $.ui.invalidate('ui.render')
  return true
}

/**
 * Hook the band, the panel and its command into Claude Code.
 *
 * Parameters
 * ----------
 * on : function
 *     Adds a hook.
 */
export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: COMMAND, description: 'Show how far the guide is, beside the chat' })
    return next(e)
  }).catch(($, e, next) => next(e))

  // A guide's scripts run through Bash, and name their status file. The first one of a session opens the panel.
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)
    try {
      const path = statusPath(ran)
      const isFirst = path !== null && (await read($, status)) === null
      if (path !== null && (await load($, path)) && isFirst) void $.ui.open({ id: PANE, title: 'Guide' }).catch(() => undefined)
    } catch {
      // The panel only watches: the call's own result goes back whatever happens here.
    }
    return ran
  }).catch(($, e, next) => next(e))

  on('command.run', { command: COMMAND }, async $ => {
    if ((await read($, status)) === null) return { text: 'No guide in this session yet. Ask for one, such as “make a guide to this app”.' }
    await $.ui.open({ id: PANE, title: 'Guide', focus: true })
    return { text: 'The guide’s progress is open beside the chat.' }
  }).catch(() => ({ text: 'The guide’s progress could not open. Ask “where is the guide?” to see it here.' }))

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const s = await read($, status)
    if (s === null || e.props.hasSurvey) return next(e)
    const { Box, Button, Link, Text } = $.ui.resolve(e)
    const b = band(s)
    const hasPage = s.page !== '' && (s.stage === 'ready' || counts(sectionsOf(s)).written > 0)
    return (
      <Box flexDirection="row" columnGap={1}>
        <Text bold color={s.stage === 'ready' ? 'success' : 'claude'}>{b.word}</Text>
        {e.props.bodyColumns >= 80 ? <Text dimColor>{b.marks}</Text> : null}
        <Text>{b.line}</Text>
        {hasPage ? <Link href={fileHref(s.page)} label={b.button} /> : null}
        <Button key="open" label="Progress" onPress={() => void $.ui.open({ id: PANE, title: 'Guide', focus: true }).catch(() => undefined)} />
      </Box>
    )
  }).catch(($, e, next) => next(e))

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Link, Text } = $.ui.resolve(e)
    const s = await read($, status)
    if (s === null) return <Text dimColor>No guide in this session yet.</Text>
    const shown = await read($, tab)
    const pick = (name: (typeof TABS)[number]) => async () => {
      await update($, tab, () => name)
      $.ui.invalidate('ui.render')
    }
    return (
      <Box flexDirection="column">
        <Text bold>{s.app} guide</Text>
        <Text dimColor>{band(s).marks}  {s.stage}</Text>
        <Box key="tabs" flexDirection="row" columnGap={1}>
          {TABS.map(name => <Button key={`tab-${name}`} variant={name === shown ? 'primary' : undefined} label={name === shown ? `● ${name}` : name} onPress={pick(name)} />)}
        </Box>
        {lines(s, shown).map((l, i) => (
          <Box key={`line-${i}`} marginTop={l.kind === 'head' ? 1 : 0}>
            <Text bold={l.kind === 'head'} dimColor={l.kind === 'quiet'} color={l.tone}>{l.text}</Text>
          </Box>
        ))}
        {s.stage === 'ready' ? <Box marginTop={1}><Link href={fileHref(s.page)} label="Open the guide" /></Box> : null}
      </Box>
    )
  })
}
