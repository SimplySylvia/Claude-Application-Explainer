/**
 * What the panel keeps in a session, and the shape of the status file it reads. progress.py and scan_repo.py write that
 * file (skills/application-explainer/scripts/); the panel never does.
 */

/** Where a section is: not written, written, or read against the code by someone else. */
export type SectionState = 'waiting' | 'written' | 'checked'

/** One section of a guide. */
export type Section = { id: string; title: string; state: SectionState }

/** One part of a guide, with the questions it answers. */
export type Part = { id: string; title: string; questions: string[]; sections: Section[] }

/** The status file. A guide that is only being talked about (`scope`) has `found` and no parts. */
export type Status = {
  stage: 'scope' | 'outline' | 'writing' | 'ready'
  app: string
  repo: { name: string; commit: string }
  guide: string
  page: string
  found: [string, string][]
  parts: Part[]
  agents: { role: string; what: string }[]
  fixed: string[]
  dropped: { what: string; why: string }[]
  left_out: { what: string; why: string }[]
  unanswered: { question: string; where: string }[]
  look: { what: string; where: string }[]
  receipt: [string, string][]
  /** The statements that the last question was answered from. */
  answer: { mark: string; section: string; text: string; rests: string[] }[]
  /** What the last commit check did by itself, or null before any. */
  after: { from: string; to: string; fixed: { section: string; was: string; now: string }[] } | null
  /** The statements that a commit may have broken. */
  behind: { id: string; mark: string; section: string; text: string; rests: string[] }[]
  /** The new wording that waits for a yes. */
  update: { section: string; before: string; after: string; rests: string[] }[]
}

/** The panel's three tabs. */
export type Tab = 'Now' | 'Pages' | 'Checks'

declare module 'claude-code' {
  interface PluginState {
    engram: {
      /** The status last read, or null before any. */
      status: Shaped<Status | null>
      /** The tab on show. */
      tab: Shaped<Tab>
    }
  }
}
