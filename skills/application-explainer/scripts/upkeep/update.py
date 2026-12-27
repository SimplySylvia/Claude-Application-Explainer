#!/usr/bin/env python3
"""Review the statements that a change to the code left behind, and put new wording in the guide once someone said yes.

    python3 update.py <guide>                                  # what to read again: the code then, and the code now
    python3 update.py <guide> true <id> [...]                  # read again, and it's still true. Gives it its new lines
    python3 update.py <guide> true <id> --src "a.js:4-12"      # the same, with other lines (or --absent "pattern in folder/").
                                                              # --src also corrects one that isn't behind any more
                                    [--ran "…"]                # it was run again. Without this, an earlier run is taken off
    python3 update.py <guide> wrong <id> [...]                 # it isn't true any more. The page says so until it's changed.
                                                              # Also for one that nothing marked, so that it can be drafted
    python3 update.py <guide> draft <id> <file>                # new wording for it, as HTML with its data-src. - reads stdin
    python3 update.py <guide> drop <id> [...]                  # nothing replaces it: take it out
    python3 update.py <guide> agreed <id> [...]                # a second reader checked the draft against the code
    python3 update.py <guide> show                             # the update to approve: before, after, and the code behind it
    python3 update.py <guide> apply [<id> ...]                 # someone said yes: put all of it in, or only these
                                    [--title "…"]              # what the update is about, for the guide's history
    python3 update.py <guide> apply --by-rule                  # the same, when they said to stop asking
    python3 update.py <guide> stop-asking                      # they said rewordings can go in by themselves; ask-again undoes it

keep_current.py finds what is behind. A code quote is drafted here, because its text is copied from the file, but it waits
for the same yes. For a diagram box, a draft is plain text: its title on the first line, then its lines, with --src for its
source. Drafts are in <guide>/update.json until they go in. The guide is built again after each step.
"""
import argparse
import difflib
import html
import json
import os
import re
import shutil
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from checks import progress  # noqa: E402
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, parts, read, repo_of, section_text, settings, write  # noqa: E402
from upkeep import anchors, history, loose_ends  # noqa: E402
from upkeep import keep_current  # noqa: E402
from upkeep.check_statements import Change, guides_for, key_of_line  # noqa: E402
from upkeep.ledger import SECRET, Repo, key_of, load, make, plain_ref, row_for, save  # noqa: E402
from evidence.statements import in_section, places  # noqa: E402

ACTIONS = ('list', 'true', 'wrong', 'draft', 'drop', 'agreed', 'show', 'apply', 'stop-asking', 'ask-again')
SHOWN = 24      # how many lines of code one source prints
# Words of a statement that something added can make false
COUNTS = re.compile(r'\b(every|each|all|only|both|whole|no|none|nothing|never|always|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d\d?(?= [a-z]))\b', re.I)
AROUND = 2      # how many lines that stayed the same are printed on each side of a change
LONG = 24000    # how many characters a list can have before it's put in files, one for each section. Claude Code cuts longer output


def bare(rows):
    """Take the spacing, the line breaks and the comment signs that start a line out of some code.

    Parameters
    ----------
    rows : list of str
        The code's lines.

    Returns
    -------
    list of str
        Its words. A comment that was only wrapped again has the same ones.
    """
    return ' '.join(re.sub(r'^\s*(?:#+|//+|\*)(?=\s|$)', '', x) for x in rows).split()


def draft_text(draft):
    """Read a draft's words.

    Parameters
    ----------
    draft : dict
        The draft.

    Returns
    -------
    str
        Its text without markup. Nothing for one that takes the statement out.
    """
    return ' '.join(r['text'] for r in draft['rows'])


class Update:
    """A guide's statements that are behind, and what is drafted for them.

    Parameters
    ----------
    guide : str
        The guide's folder.
    """

    def __init__(self, guide):
        self.guide, self.cfg, self.ledger = guide, settings(guide), load(guide)
        if not self.ledger:
            sys.exit(f'{guide} has no statements.json. Run ledger.py on it first.')
        self.repo = Repo(repo_of(guide, self.cfg), self.ledger['commit'])
        self.path = os.path.join(guide, 'update.json')
        self.drafts = json.loads(read(self.path) or '{}')
        self.behind = {s['id']: s for s in self.ledger['statements'] if s.get('behind')}
        self.titles = {sid: title for part in parts(self.cfg) for sid, title in part['sections']}
        self.drafts = {k: v for k, v in self.drafts.items() if k in self.behind}
        for draft in self.drafts.values():      # the code moved on since it was written: it has to be read again
            if draft['marks'] != self.marks(draft['rows']):
                draft['agreed'] = draft['shown'] = False
                draft['problem'] = 'the code changed again since this was drafted'
        self._changes, self.unsure = {}, {}
        self.stayed = {}                       # how often the code of a statement changed while it stayed true
        self.changes, self.again = [], []      # for the guide's history
        self.over = []                         # headings over what was put in

    def marks(self, rows):
        """Fingerprint what a draft rests on, as it is at the guide's commit.

        Parameters
        ----------
        rows : list of dict
            The draft's statements, as the ledger has them.

        Returns
        -------
        dict
            A fingerprint for each source, and how many each search finds.
        """
        out = {}
        for row in rows:
            for ref in row.get('rests', []):
                out[ref] = self.repo.fingerprint(*places(ref)[0])
            for a in row.get('absent', []):
                out[f'no {a["pattern"]} in {" ".join(a["in"])}'] = len(self.repo.matches(a['pattern'], a['in']))
        return out

    def change(self, commit):
        """Find what changed since a statement was last right.

        Parameters
        ----------
        commit : str
            Its commit.

        Returns
        -------
        Change
            The change up to the guide's commit.
        """
        if commit not in self._changes:
            known = git(self.repo.path, 'rev-parse', '-q', '--verify', commit + '^{commit}', check=False)
            self._changes[commit] = Change(Repo(self.repo.path, commit) if known else None, self.repo)
        return self._changes[commit]

    def now(self, s):
        """Guess where the lines of a statement are now.

        Parameters
        ----------
        s : dict
            The statement.

        Returns
        -------
        dict
            A place for each source, or None where there is nothing to guess from. A place that has little of the old code
            is put in ``unsure``, by the statement's id and the source, with what is wrong with it. So is one that leaves out
            a line that the statement seems to be about.
        """
        change, out = self.change(s['behind']['at']), {}
        for ref in s.get('rests', []):
            (path, first, last), = places(plain_ref(ref))
            mark = self.ledger['lines'][ref]['hash']
            same = first and change.place(path, first, last, mark)
            place, sure, lost = (same, True, []) if same else change.likely(path, first, last)
            out[plain_ref(ref)] = place
            if not sure:
                self.unsure[s['id'], plain_ref(ref)] = 'has little of the old code'
            elif lost:
                rows = self.repo.lines(places(place)[0][0])
                about = [n for n in lost if s['kind'] == 'quote' or set(re.findall(r'[a-z]{3,}', key_of_line(rows[n - 1]).lower())) & set(re.findall(r'[a-z]{3,}', s['text'].lower()))]
                if about:
                    self.unsure[s['id'], plain_ref(ref)] = f'leaves out what is on line {", ".join(map(str, about))} now'
        for name in {n for a in s.get('absent', []) for n in a['in']}:
            if name in change.renamed and not self.repo.find(name):
                out[name] = change.renamed[name]
        return out

    def code(self, ref):
        """Read some lines at the guide's commit.

        Parameters
        ----------
        ref : str
            Their path and lines.

        Returns
        -------
        list of str
            The lines with their numbers. For a whole file, only what it is.
        """
        (path, first, last), = places(ref)
        if not first:
            return ['(the whole folder)' if path.endswith('/') else '(the whole file)']
        rows = [f'{first + i:>5}  ' + ('(left out: this line may hold a secret)' if SECRET.search(x) else x)
                for i, x in enumerate(self.repo.lines(path)[first - 1:last])]
        return rows[:SHOWN] + ([f'       … {len(rows) - SHOWN} more'] if len(rows) > SHOWN else [])

    def difference(self, ref, at, now):
        """Compare some lines then and now.

        Parameters
        ----------
        ref : str
            Their place in the ledger, with its commit.
        at : str
            The commit they were read at.
        now : str or None
            Their place now.

        Returns
        -------
        list of str
            The lines that went, with ``-``, the ones that came, with ``+`` and their number, and a few around them. When only
            the spacing or the line breaks changed, it says so and shows the lines as they are now.
        """
        (path, first, last), = places(plain_ref(ref))
        before = self.change(at).old
        old = before.lines(path)[first - 1:last] if before and path in before.files else self.ledger['lines'][ref].get('code', [])
        (to, start, end), = places(now) if now else ((path, 1, 0),)
        new = self.repo.lines(to)[start - 1:end]
        if now and old == new:
            return [f'      the same lines, in {to} now. What the statement says around them may not be true there:', *(f'    {x}' for x in self.code(now))]
        if now and bare(old) == bare(new):
            return ['      only the spacing or the line breaks changed:', *(f'    {x}' for x in self.code(now))]
        old, new = (['(left out: this line may hold a secret)' if SECRET.search(x) else x for x in rows] for rows in (old, new))
        out = []
        for group in difflib.SequenceMatcher(None, old, new, False).get_grouped_opcodes(AROUND):
            out += ['       …'] if out or group[0][1] else []
            for tag, a, b, c, d in group:
                if tag == 'equal':
                    out += [f'      {start + i:>5}  {new[i]}' for i in range(c, d)]
                else:
                    out += [f'    -        {x}' for x in old[a:b]] + [f'    + {start + i:>5}  {new[i]}' for i in range(c, d)]
        return out[:2 * SHOWN] + ([f'       … {len(out) - 2 * SHOWN} more: read {now or "the old lines with git show"}'] if len(out) > 2 * SHOWN else [])

    def pick(self, ids):
        """Find statements by id.

        Parameters
        ----------
        ids : list of str
            The ids.

        Returns
        -------
        list of dict
            The statements. Stops at an id that isn't behind.
        """
        for i in ids:
            if i not in self.behind:
                sys.exit(f'{i} is not one of the statements that are behind. Run update.py {self.guide} to list them, or "wrong {i}" first if it isn\'t true.')
        return [self.behind[i] for i in ids]

    def found_wrong(self, ids):
        """Put statements behind that a reader found wrong, though none of their lines changed.

        Parameters
        ----------
        ids : list of str
            The statements. Those that are behind already are passed over. Stops at one that can't be, with nothing changed.
        """
        rows = {s['id']: s for s in self.ledger['statements']}
        new = [i for i in ids if i not in self.behind]
        for i in new:
            if i not in rows:
                sys.exit(f'{i} is not a statement of this guide. check_statements.py {self.guide} --json has their ids.')
            if rows[i]['kind'] == 'quote':
                sys.exit(f'{i} is a code quote, and its lines didn\'t change. Change it in the guide\'s files, then run ledger.py.')
        at = self.ledger['commit']
        for s in (rows[i] for i in new):
            keys = {ref: key_of(ref, at) for ref in s.get('rests', [])}
            self.ledger['lines'].update({key: self.ledger['lines'][ref] for ref, key in keys.items()})
            s.update(behind=dict(at=at, seen=at, broke=[], wrong=True, found=True), **(dict(rests=list(keys.values())) if keys else {}))
        if new:
            self.release(set())

    def try_out(self, found, section):
        """Check the sources of new wording.

        Parameters
        ----------
        found : list of dict
            Its statements, as ``in_section()`` gives them.
        section : str
            The section it's for.

        Returns
        -------
        list of dict
            Their entries for the ledger. Stops if a source can't be right.
        """
        rows, wrong = [], []
        for s in found:
            row, bad = row_for(dict(s, section=section), self.repo, {})
            rows.append(row)
            wrong += bad + ([f'“{s["text"][:70]}” has no source'] if row['source'] == 'unsourced' else [])
        if wrong:
            sys.exit('Not drafted:\n' + '\n'.join(f'  ✗ {w}' for w in wrong))
        return rows

    def draft(self, s, after, src=None):
        """Keep new wording for a statement.

        Parameters
        ----------
        s : dict
            The statement.
        after : str
            The new wording. Nothing takes the statement out.
        src : str, optional
            A diagram box's source.
        """
        after = after.strip()
        if s['kind'] == 'box':
            words = after.split('\n')
            if not after or not src:
                sys.exit('A diagram box needs its title and lines, and --src. To take one out, edit diagrams.py.')
            rows = self.try_out([dict(id=s['id'], kind='box', text=' · '.join(words), src=src, absent='', said='', ran='', codes=words[1:], links=[])], s['section'])
        else:
            found = in_section(after, s['section']) if after else []
            tag = dict(paragraph='p', bullet='li', row='tr', quote='pre')[s['kind']]
            if after and (not found or not re.match(rf'<{tag}\b', after) or found[0]['at'] or found[0]['stop'] != len(after)):
                sys.exit(f'The draft for {s["id"]} has to be one whole <{tag}>, with its data-src.')
            rows = self.try_out(found, s['section'])
        self.drafts[s['id']] = dict(after=after, rows=rows, marks=self.marks(rows), agreed=False, shown=False, **(dict(src=src) if src else {}))
        s['behind']['wrong'] = True

    def quotes(self):
        """Draft every code quote that is behind and has a place to be copied from."""
        for sid, s in self.behind.items():
            if s['kind'] != 'quote' or (sid in self.drafts and not self.drafts[sid].get('problem')):
                continue
            to = self.now(s).get(plain_ref(s['rests'][0]))
            if not to or not places(to)[0][1] or (sid, plain_ref(s['rests'][0])) in self.unsure:
                continue            # a draft that only copies code counts as agreed, so it has to be the right code
            path, first, last = places(to)[0]
            code = self.repo.lines(path)[first - 1:last]
            if any(SECRET.search(x) for x in code):
                continue
            text = section_text(self.guide, s['section'])
            was = next(x for x in in_section(text, s['section']) if x['id'] == sid)
            block = text[was['at']:was['stop']]
            shifted = textwrap.dedent('\n'.join(code))
            old = html.unescape(re.sub(r'<[^>]+>', '', block[block.index('>') + 1:])).split('\n')
            start = places(s['rests'][0].split('@')[0])[0][1]
            blocks = difflib.SequenceMatcher(None, [x.strip() for x in old], [x.strip() for x in code], False).get_matching_blocks()
            same = {start + m.a + i: first + m.b + i for m in blocks for i in range(m.size)}
            head = re.sub(r'(data-title=")[^"]*', lambda m: m.group(1) + html.escape(anchors.respec(html.unescape(was['text']), {plain_ref(s['rests'][0]): to})), block[:block.index('>') + 1])
            head = anchors.relight(head, same.get)
            self.draft(s, f'{head}<code>{html.escape(shifted, quote=False)}</code></pre>')
            # Copied, so there's nothing for a second reader to judge, unless it was changed on its way to another file.
            self.drafts[sid]['agreed'] = path == self.change(s['behind']['at']).now(places(plain_ref(s['rests'][0]))[0][0])

    def cannot(self, s, src=None, absent=None):
        """Say why a statement can't be called true as it was asked. Nothing is written before every statement passes this.

        Parameters
        ----------
        s : dict
            The statement.
        src, absent : str, optional
            Its sources, as for ``still_true()``.

        Returns
        -------
        str
            The reason, or nothing.
        """
        if s['kind'] == 'quote' and s['id'] not in self.drafts:
            return f'{s["id"]} is a code quote, and it isn\'t clear which lines took its place. Draft the whole <pre> with the right ones, or drop it.'
        if s['kind'] == 'quote':
            return f'{s["id"]} is a code quote. Its new text is drafted already: see show.'
        move = self.now(s)
        gone = [] if src else [ref for ref, now in move.items() if not now]
        if s['kind'] == 'box' and (src or gone):
            return f'{s["id"]} is a diagram box. To give it another source, draft the same words with it: update.py <guide> draft {s["id"]} - --src "…"'
        if gone:
            left = '; '.join(now for now in move.values() if now)
            return f'{s["id"]}: say what it rests on now, with --src. {", ".join(gone)} is gone' + (f', and it still has {left}.' if left else '.')
        unsure = [] if src else [ref for ref in s['behind']['broke'] if (s['id'], ref) in self.unsure]
        if unsure:
            return f'{s["id"]}: say what it rests on now, with ' + ('a draft of the same words and --src' if s['kind'] == 'box' else '--src') + \
                '. ' + ' '.join(f'{ref} went to {move[ref]}, but that {self.unsure[s["id"], ref]}.' for ref in unsure)
        if not absent and any(x.startswith('no ') for x in s['behind']['broke']):
            return f'{s["id"]}: say what it rests on now, with --absent. A search it relied on finds something, or looks in a file that is gone.'
        if src or absent:
            said = dict(id=s['id'], section=s['section'], kind=s['kind'], text=s['text'], src=src or '', absent=absent or '', said='', ran='', codes=[], links=[])
            return '\n'.join(row_for(said, self.repo, {})[1])
        return ''

    def still_true(self, s, src=None, absent=None, ran=None):
        """Give a statement that is still true the lines it rests on now.

        Parameters
        ----------
        s : dict
            The statement.
        src, absent : str, optional
            Its sources, when they aren't simply the lines that took the old ones' place.
        ran : str, optional
            What running the code as it is now showed. An earlier run was of other code, so it doesn't stay without this.
        """
        move = self.now(s)
        moves = {k: v for k, v in move.items() if v and v != k}
        if (src or absent or ran or s.get('ran')) and s['kind'] != 'box':
            path = os.path.join(self.guide, 'sections', s['section'] + '.html')
            if not src and not absent:
                was = next(x for x in in_section(read(path), s['section']) if x['id'] == s['id'])
                src, absent = was['src'], was['absent']
            attrs = {k: v for k, v in (('data-src', src), ('data-absent', absent), ('data-ran', ran)) if v}
            write(path, anchors.set_source(read(path), s['section'], s['id'], attrs))
        if moves:
            keep_current.rewrite(self.guide, [s], {s['id']: moves})
        at = [x['id'] for x in self.ledger['statements']].index(s['id'])
        self.release({s['id']})
        # Its id is another one when its text names the lines.
        self.again.append(dict(id=s['id'], now=[self.ledger['statements'][at]['id']], section=s['section'], text=s['text']))

    def point(self, sid, src):
        """Give a statement that isn't behind another source, as when the one it got from ``true`` was not the right one.

        Parameters
        ----------
        sid : str
            Its id.
        src : str
            Where its lines are.

        Returns
        -------
        dict
            The statement. Stops, with nothing changed, when it can't be done.
        """
        s = next((x for x in self.ledger['statements'] if x['id'] == sid), None)
        if not s:
            self.pick([sid])
        if s['kind'] in ('quote', 'box'):
            sys.exit(f'{sid} is a {"code quote" if s["kind"] == "quote" else "diagram box"}, and it isn\'t behind. Change its lines in the guide\'s files, then run ledger.py.')
        path = os.path.join(self.guide, 'sections', s['section'] + '.html')
        was = next(x for x in in_section(read(path), s['section']) if x['id'] == sid)
        wrong = row_for(dict(was, section=s['section'], src=src, absent='', ran=''), self.repo, {})[1]
        if wrong:
            sys.exit('Nothing was changed.\n' + '\n'.join(f'  ✗ {w}' for w in wrong))
        attrs = {k: v for k, v in (('data-src', src), ('data-absent', was['absent']), ('data-said', was['said']), ('data-ran', was['ran'])) if v}
        write(path, anchors.set_source(read(path), s['section'], sid, attrs))
        at = [x['id'] for x in self.ledger['statements']].index(sid)
        self.release(set())
        self.again.append(dict(id=sid, now=[self.ledger['statements'][at]['id']], section=s['section'], text=s['text']))
        return s

    def release(self, ids):
        """Read some statements from the code again, and keep the rest behind.

        Parameters
        ----------
        ids : set of str
            The ones that aren't behind any more.
        """
        rows = [s for s in self.ledger['statements'] if s.get('behind') and s['id'] not in ids]
        ledger, wrong = make(self.guide, dict(statements=rows, lines=self.ledger['lines']))
        if wrong:
            sys.exit('The sources are not right yet:\n' + '\n'.join(f'  ✗ {w}' for w in wrong))
        save(self.guide, ledger)
        self.ledger = ledger
        self.behind = {s['id']: s for s in ledger['statements'] if s.get('behind')}
        self.drafts = {k: v for k, v in self.drafts.items() if k in self.behind}

    def apply(self, ids):
        """Put drafts in the guide.

        Parameters
        ----------
        ids : list of str
            Which ones.

        Returns
        -------
        list of str
            A line for each change.
        """
        notes, texts = [], {}
        self.changes += self.tell(ids)
        code = read(os.path.join(self.guide, 'diagrams.py'))
        boxes = keep_current.boxes_of(self.guide, self.cfg)
        for sid in {self.behind[i]['section'] for i in ids if self.behind[i]['kind'] != 'box'}:
            text = section_text(self.guide, sid)
            for s in sorted((x for x in in_section(text, sid) if x['id'] in ids), key=lambda x: -x['at']):
                text = text[:s['at']] + self.drafts[s['id']]['after'] + text[s['stop']:]
            texts[os.path.join(self.guide, 'sections', sid + '.html')] = text
        edits = []
        for i in ids:
            s, draft = self.behind[i], self.drafts[i]
            now = draft_text(draft)
            if draft.get('same'):      # read again on a branch, and still true
                self.again.append(dict(id=i, now=[r['id'] for r in draft['rows']], section=s['section'], text=s['text']))
            notes.append(f'{s["section"]}: “{s["text"][:160]}” ' + ('is still true' if draft.get('same') else f'became “{now[:160]}”' if now else 'was taken out'))
            if s['kind'] == 'box':
                edits += self._box_edits(code, boxes[i], draft)
        data = code.encode()
        for start, end, new in sorted(edits, reverse=True):
            data = data[:start] + repr(new).encode() + data[end:]
        if edits:
            texts[os.path.join(self.guide, 'diagrams.py')] = data.decode()
        for path, text in texts.items():
            write(path, text)
        self.release(set(ids))
        return notes

    def tell(self, ids):
        """Describe what some drafts change, for the guide's history and for a pull request.

        Parameters
        ----------
        ids : list of str
            The statements with those drafts. One that keeps its words is left out.

        Returns
        -------
        list of dict
            The changes, in the guide's order.
        """
        out = []
        for i, s in self.behind.items():
            if i not in ids or self.drafts[i].get('same'):
                continue
            if s['kind'] == 'box':
                out.append(self._told(i, html.escape(s['text']), html.escape(draft_text(self.drafts[i]))))
                continue
            text = section_text(self.guide, s['section'])
            was = next(x for x in in_section(text, s['section']) if x['id'] == i)
            out.append(self._told(i, history.wording(text[was['at']:was['stop']]), history.wording(self.drafts[i]['after']), history.place(text, was['at'])))
        return out

    def _told(self, i, before, after, at=''):
        """Describe one change for the guide's history.

        Parameters
        ----------
        i : str
            The statement's id.
        before, after : str
            Its wording, as HTML.
        at : str, optional
            The heading it's under.

        Returns
        -------
        dict
            The change. A quote has no words of its own, so it's only named.
        """
        s = self.behind[i]
        words = {} if s['kind'] == 'quote' else dict(at=at, before=before, after=after)
        found = dict(found=True) if s['behind'].get('found') else {}
        return dict(id=i, section=s['section'], kind=s['kind'], since=s['behind']['at'], now=[r['id'] for r in self.drafts[i]['rows']], **words, **found)

    def _box_edits(self, code, box, draft):
        """Work out the changes to diagrams.py for one box.

        Parameters
        ----------
        code : str
            The text of diagrams.py.
        box : tuple
            Its diagram and node id.
        draft : dict
            Its draft.

        Returns
        -------
        list of tuple
            ``(start, end, value)`` for each text. Stops when the box isn't written out in a way that can be changed here.
        """
        have, (title, *lines) = anchors.box_strings(code).get(box, {}), draft['after'].split('\n')
        if len(have.get('title', [])) != 1 or len(have.get('src', [])) != 1 or len(have.get('lines', [])) != len(lines):
            sys.exit(f'The box {box[1]} in {box[0]} can\'t be changed from here: edit diagrams.py, then run update.py true on it.')
        return [(a, b, new) for (a, b, _), new in zip(have['title'] + have['lines'] + have['src'], [title, *lines, draft['src']])]

    def keep(self):
        """Write the drafts and the ledger."""
        save(self.guide, self.ledger)
        if self.drafts:
            write(self.path, json.dumps(self.drafts, indent=1, ensure_ascii=False) + '\n')
        elif os.path.exists(self.path):
            os.remove(self.path)

    def ready(self):
        """List the drafts that can go in.

        Returns
        -------
        list of str
            Ids, in the guide's order.
        """
        return [i for i in self.behind if i in self.drafts and self.drafts[i]['agreed']]

    def listing(self):
        """Write what has to be read again. A list too long to print goes in files that a reader can open, one for each section.

        Returns
        -------
        list of str
            Its lines, or where the files are.
        """
        folder = os.path.join(self.guide, 'qa', 'to-read')
        shutil.rmtree(folder, ignore_errors=True)
        head = f'{progress.plural(len(self.behind), "statement")} behind, at {self.ledger["commit"][:7]}'
        out = self.behind_in(self.behind)
        if len('\n'.join(out)) <= LONG:
            return [head, *out, *self.loose()]
        os.makedirs(folder)
        out = []
        for section in dict.fromkeys(s['section'] for s in self.behind.values()):
            ids = [i for i, s in self.behind.items() if s['section'] == section]
            path = os.path.join(folder, section + '.txt')
            write(path, '\n'.join([f'{self.titles.get(section, section)}: {len(ids)} behind, at {self.ledger["commit"][:7]}', *self.behind_in(ids)]) + '\n')
            out.append(f'  {len(ids):>3} · {self.titles.get(section, section)} · {path}')
        return [head + '. That is too much to print, so each section has a file with its statements and what changed in their code:', '', *out, *self.loose()]

    def too_wide(self, s):
        """Ask for fewer lines, when the code of a statement changed before and it stayed true.

        Parameters
        ----------
        s : dict
            A statement that is behind.

        Returns
        -------
        str
            What to do about it. Nothing the first time, or when each source that changed is a single line.
        """
        n = self.stayed.get(s['id'], 0)
        wide = []
        for ref in s['behind']['broke']:
            if not ref.startswith('no '):
                (_, first, last), = places(ref)
                wide += [] if first and first == last else [ref]
        if not n or not wide or s['kind'] == 'quote':
            return ''
        how = f'draft {s["id"]} - --src "…", with the same words' if s['kind'] == 'box' else f'true {s["id"]} --src "…"'
        counts = COUNTS.search(s['text'])
        less = 'give it only the lines that would have to change for it to become false'
        if counts:
            less = (f'give it fewer lines. It says “{counts[0]}”, so something added can make it false too: use one unbroken range, from the '
                    'line before the first thing it is about to the line after the last. Leave it as it is when more could be added anywhere in the file')
        return f'{", ".join(wide)} changed before, and this stayed true ({n} time{"s" * (n > 1)}). If it\'s still true, {less}: {how}'

    def behind_in(self, ids):
        """Write some of the statements that have to be read again.

        Parameters
        ----------
        ids : iterable of str
            Their ids.

        Returns
        -------
        list of str
            Its lines.
        """
        out, shown = [], set()
        for sid in ids:
            s = self.behind[sid]
            state = '✎ Drafted' if sid in self.drafts else '✗ Now wrong' if s['behind'].get('wrong') else '◆ To read again'
            out += ['', f'{state} · {sid} · {self.titles.get(s["section"], s["section"])} ({s["kind"]})', f'  {s["text"][:600]}']
            now, wide = self.now(s), self.too_wide(s)
            if wide:
                out.append(f'  ! {wide}')
            if s['behind'].get('found'):
                out.append(f'  a reader found it wrong at {s["behind"]["at"][:7]}. It rests on {", ".join(map(plain_ref, s.get("rests", []))) or "no lines"}')
            for ref in s.get('rests', []):
                was = plain_ref(ref)
                if was not in s['behind']['broke']:
                    continue
                out.append(f'  was {was} at {s["behind"]["at"][:7]}, now {now[was] or "gone"}' + (f', which {self.unsure[sid, was]}. Look for the right lines' if (sid, was) in self.unsure else '') + (' (shown above)' if ref in shown else ''))
                if ref in shown:
                    continue
                shown.add(ref)
                if places(was)[0][1]:
                    out += self.difference(ref, s['behind']['at'], now[was])
                elif was.endswith('/') and now[was] and self.change(s['behind']['at']).old:
                    then, have = ({p for p in repo.files if p.startswith(was)} for repo in (self.change(s['behind']['at']).old, self.repo))
                    rows = [f'    - {p}' for p in sorted(then - have)] + [f'    + {p}' for p in sorted(have - then)]
                    out += rows[:SHOWN] + ([f'      … {len(rows) - SHOWN} more'] if len(rows) > SHOWN else [])
                elif now[was]:
                    out.append(f'    see: git -C {self.repo.path} diff {s["behind"]["at"][:7]} {self.ledger["commit"][:7]} -- {" ".join(dict.fromkeys([was, now[was]]))}')
            for a in s.get('absent', []):
                hits = self.repo.matches(a['pattern'], a['in'])
                if hits:
                    out.append(f'  searched {" ".join(a["in"]) or "."} for {a["pattern"]}: found {len(hits)}, first in {hits[0]}')
                gone = [n for n in a['in'] if n.strip('./') and not now.get(n) and not self.repo.find(n)]      # . is the whole repo
                if gone:
                    out.append(f'  searched {" ".join(gone)} for {a["pattern"]}, which is gone')
        return out

    def headings(self, ids):
        """Find the headings over some drafts, which nothing else watches.

        Parameters
        ----------
        ids : list of str
            The statements with those drafts. Copied quotes, and statements that keep their words, change no heading.

        Returns
        -------
        list of dict
            As ``loose_ends.over()`` gives them, with their ``section``.
        """
        changes, boxes = {}, None
        for i in ids:
            s, draft = self.behind[i], self.drafts[i]
            if s['kind'] == 'quote' or draft.get('same'):
                continue
            text = section_text(self.guide, s['section'])
            if s['kind'] == 'box':
                boxes = boxes or keep_current.boxes_of(self.guide, self.cfg)
                at, becomes = text.find(f'data-diagram="{boxes[i][0]}"'), 1
            else:
                at, becomes = next(x['at'] for x in in_section(text, s['section']) if x['id'] == i), len(draft['rows'])
            changes.setdefault(s['section'], []).append((at, s['text'], ' '.join(r['text'] for r in draft['rows']), becomes))
        return [dict(h, section=sid) for sid, rows in changes.items() for h in loose_ends.over(section_text(self.guide, sid), sid, rows)]

    def to_check(self, found):
        """Write those headings, to be read with the new wording.

        Parameters
        ----------
        found : list of dict
            What ``headings()`` gave.

        Returns
        -------
        list of str
            Its lines. None when there is no heading.
        """
        out = []
        for h in found:
            text = section_text(self.guide, h['section'])
            at = next((x['at'] for x in loose_ends.headings(text) if x['text'] == h['heading']), 0)
            line = text.count('\n', 0, at) + 1
            why = [f'over {progress.plural(h["changes"], "change")}'] if h['changes'] else []
            why += ['it has a number, and {} statements under it become {}'.format(*h['counts'])] if h['counts'] else []
            out.append(f'  sections/{h["section"]}.html:{line} “{h["heading"]}” ({"; ".join(why)})')
        return ['', 'Headings over this. Read each with the new wording, and change one that doesn\'t fit any more by hand, after the yes:', *out] if out else []

    def loose(self):
        """List what may be out of date outside the statements. It's changed by hand.

        Returns
        -------
        list of str
            Its lines. None when there is nothing.
        """
        listed = [f'  {p["what"]} ({p["where"]}, changed after {p["changed"]})' for p in loose_ends.problems(self.guide) if p.get('changed')]
        names = [f'  {line}' for line in loose_ends.gone_names(self.guide, self.cfg, self.repo)]
        return (['', 'Problems on the receipt whose code changed. In outline.json, take out the ones that are fixed, and "changed" from the rest:', *listed] if listed else []) + \
               (['', 'Headings and other words with a file that is gone:', *names] if names else [])

    def review(self):
        """Write the update to approve.

        Returns
        -------
        list of str
            Its lines.
        """
        ready = self.ready()
        out = [f'{progress.plural(len(ready), "change")} to approve, in {progress.plural(len({self.behind[i]["section"] for i in ready}), "section")}']
        for i in ready:
            s, draft = self.behind[i], self.drafts[i]
            rests = list(dict.fromkeys(r for row in draft['rows'] for r in row.get('rests', [])))
            out += ['', f'{self.titles.get(s["section"], s["section"])}' + (' · code quote, copied from the file' if s['kind'] == 'quote' else ''),
                    f'  Before · {s["behind"]["at"][:7]}', *(f'    {x}' for x in textwrap.wrap(s['text'], 100)),
                    f'  After · {", ".join(rests) or "no lines"}',
                    *(f'    {x}' for x in textwrap.wrap(' '.join(r['text'] for r in draft['rows']) or '(taken out)', 100))]
            if s['kind'] == 'quote' and rests:
                (_, first, last), (_, start, end) = places(plain_ref(s['rests'][0]))[0], places(rests[0])[0]
                if end - start + 1 > max(SHOWN, last - first + 1):
                    out.append(f'  ! The quote had {last - first + 1} lines and would have {end - start + 1}. Draft a shorter one, or drop it.')
            for ref in rests if s['kind'] != 'quote' else rests[:1]:
                out += [f'  {ref}'] + [f'  {x}' for x in self.code(ref)]
        read_by = sum(self.behind[i]['kind'] != 'quote' for i in ready)
        rest = [i for i in self.behind if i not in ready]
        out += ['', 'Checked before you see it', '  ✓ Every source and every quoted line is in the repo at ' + self.ledger['commit'][:7]]
        out += [f'  ✓ A second reader checked {progress.plural(read_by, "draft")} against the code'] if read_by else []
        out.append('  ✓ No other statement rests on lines that changed' if not rest else
                   f'  ◆ {progress.plural(len(rest), "more statement")} still to read again or to be agreed')
        return out + self.to_check(self.headings(ready)) + self.loose()


def finish(update, log):
    """Build the guide after a step, and hand the panel its status.

    Parameters
    ----------
    update : Update
        The update.
    log : dict
        What was recorded in progress.json.

    Returns
    -------
    str
        What went wrong with the build, or nothing.
    """
    problem = keep_current.build(update.guide)
    status = progress.view(update.guide, log)
    status['update'] = [dict(section=update.titles.get(update.behind[i]['section'], ''), before=update.behind[i]['text'][:300],
                             after=' '.join(r['text'] for r in update.drafts[i]['rows'])[:300] or '(taken out)',
                             rests=[r for row in update.drafts[i]['rows'] for r in row.get('rests', [])]) for i in update.ready()]
    path = os.path.join(update.guide, 'qa', 'status.json')
    progress.dump(path, status)
    print('explainer-status: ' + path.replace(os.sep, '/'))
    return problem


def let_go(s, src):
    """Say which files a statement doesn't rest on any more, once it has the sources that someone gave.

    Parameters
    ----------
    s : dict
        The statement, with the sources it had.
    src : str or None
        The ones it got.

    Returns
    -------
    str
        The end of a sentence. Nothing when every file is still there, or nothing was given.
    """
    if not src:
        return ''
    new = [path for path, _, _ in places(src)]
    old = dict.fromkeys(places(plain_ref(r))[0][0] for r in s.get('rests', []))
    lost = [path for path in old if not any(path == n or path.endswith('/' + n) for n in new)]
    return f'. It no longer rests on {", ".join(lost)}: --src takes the place of all its sources, so give those too if it still does' if lost else ''


def take(u, a, log):
    """Do what one action asks of the statements and their drafts.

    Parameters
    ----------
    u : Update
        The review so far. Changed in place.
    a : argparse.Namespace
        The command line.
    log : dict
        The guide's progress. ``trust`` is changed in place.

    Returns
    -------
    notes : list of str
        What changed in the guide, one line for each.
    title : str
        The first line of its commit, or an empty string.
    """
    notes, title = [], ''
    if a.action == 'true' and a.src and len(a.ids) == 1 and a.ids[0] not in u.behind:
        s = u.point(a.ids[0], a.src)
        u.stayed.pop(s['id'], None)
        notes.append(f'{s["section"]}: “{s["text"][:160]}” rests on {a.src} now' + let_go(s, a.src))
        title = 'Give a statement its right lines'
    elif a.action == 'true':
        chosen = u.pick(a.ids)
        why = [w for w in (u.cannot(s, a.src, a.absent) for s in chosen) if w]
        if why:
            sys.exit('Nothing was changed.\n' + '\n'.join(f'  ✗ {w}' for w in why))
        for s in chosen:
            guessed = [] if a.src else [now for was, now in u.now(s).items() if was in s['behind']['broke']]
            u.still_true(s, a.src, a.absent, a.ran)
            times = u.stayed.pop(s['id'], 0) + 1
            if not a.src:
                u.stayed[u.again[-1]['now'][0]] = times
            notes.append(f'{s["section"]}: “{s["text"][:160]}” is still true' + (f', and rests on {", ".join(guessed)} now' if guessed else '') + let_go(s, a.src))
            counts = COUNTS.search(s['text'])
            if a.src and times > 1 and counts:
                notes[-1] += f'. It says “{counts[0]}”: check that one more, added before, between or after the others, would change a line in {a.src}'
        title = f'Read again: {progress.plural(len(a.ids), "statement")} still true'
    elif a.action == 'wrong':
        u.found_wrong(a.ids)
        for s in u.pick(a.ids):
            s['behind']['wrong'] = True
    elif a.action == 'draft':
        if len(a.ids) != 2:
            sys.exit('draft takes an id and a file, or - for stdin')
        s, = u.pick(a.ids[:1])
        words = sys.stdin.read() if a.ids[1] == '-' else read(os.path.expanduser(a.ids[1]))
        if not words.strip():
            sys.exit(f'{"What came in" if a.ids[1] == "-" else a.ids[1]} is empty. To take the statement out, use drop.')
        u.draft(s, words, a.src)
    elif a.action == 'drop':
        for s in u.pick(a.ids):
            u.draft(s, '')
    elif a.action == 'agreed':
        for s in u.pick(a.ids):
            if s['id'] not in u.drafts:
                sys.exit(f'{s["id"]} has no draft to agree with.')
            draft = u.drafts[s['id']]
            draft.update(agreed=True, marks=u.marks(draft['rows']))
            draft.pop('problem', None)
    elif a.action in ('stop-asking', 'ask-again'):
        log['trust'] = a.action == 'stop-asking'
    elif a.action == 'apply':
        if a.by_rule and not log['trust']:
            sys.exit('Nobody said to stop asking. Show the update, and wait for a yes.')
        ids = a.ids or u.ready()
        u.pick(ids)
        late = [i for i in ids if i not in u.ready()]
        unseen = [i for i in ids if i not in late and not u.drafts[i]['shown']]
        if late or not ids:
            sys.exit('Not put in. ' + (f'No second reader has agreed with: {", ".join(late)}' if late else 'There is no draft that a second reader agreed with.'))
        if unseen and not a.by_rule:
            sys.exit('Not put in. Nobody has seen these yet, so nobody can have said yes to them. Run show first: ' + ', '.join(unseen))
        u.over = u.headings(ids)
        notes = u.apply(ids)
        for i in ids:
            u.stayed.pop(i, None)
        title = a.title or f'Update {progress.plural(len(ids), "statement")} for {u.ledger["commit"][:7]}'
    return notes, title


def report(u, action, notes, clean):
    """Print where the review stands after an action.

    Parameters
    ----------
    u : Update
        The review.
    action : str
        What was done.
    notes : list of str
        What changed in the guide.
    clean : bool
        The guide had no changes of its own, so this was committed.
    """
    if action == 'list':
        print('\n'.join(u.listing()))
    elif action == 'show':
        print('\n'.join(u.review()))
    else:
        for n in notes:
            print('✓', n)
        print('\n'.join([*u.to_check(u.over), '']) if u.over else '', end='')
        left = [i for i in u.behind if i not in u.drafts]
        print(f'{len(u.behind)} behind: {len(left)} to read again or draft, {len(u.drafts) - len(u.ready())} to be agreed, {len(u.ready())} to approve'
              if u.behind else f'Every statement matches the code at {u.ledger["commit"][:7]}.')
        if notes and not clean and not os.path.exists(os.path.join(u.guide, 'pr.json')):
            print('Not committed: the guide had changes of its own. Commit it when they are done.')


def main():
    """Take one step of the review."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide')
    ap.add_argument('action', nargs='?', default='list', choices=ACTIONS)
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--src')
    ap.add_argument('--absent')
    ap.add_argument('--ran')
    ap.add_argument('--by-rule', action='store_true')
    ap.add_argument('--title')
    a = ap.parse_intermixed_args()
    guides = guides_for(a.guide)
    if len(guides) > 1:
        sys.exit('More than one guide is next to it. Name one:\n' + '\n'.join(guides))
    guide = guides[0]
    if a.action in ('true', 'wrong', 'draft', 'drop', 'agreed') and not a.ids:
        ap.error(f'{a.action} takes the ids that update.py {a.guide} lists')
    record = os.path.join(guide, 'progress.json')
    log = progress.load(record, progress.EMPTY)
    if not os.path.exists(record):
        log['stage'] = 'ready'      # a guide without a record was finished before there were any
    stood = progress.standing(guide, log)
    clean, u = keep_current.is_clean(guide), Update(guide)
    u.stayed = log.setdefault('stayed', {})
    notes, title = take(u, a, log)
    by = 'script' if a.action != 'apply' else 'rule' if a.by_rule else 'person'
    if a.action == 'show':
        for i in u.ready():
            u.drafts[i]['shown'] = True
    elif a.action not in ('stop-asking', 'ask-again'):
        u.quotes()
    u.keep()
    if notes:
        progress.stamp(guide, log, stood)
    if notes or a.action in ('stop-asking', 'ask-again'):
        progress.dump(record, log)
    entry = ''
    if u.changes or u.again:
        since = u.changes[0]['since'] if u.changes else u.ledger['commit']
        entry = history.add(guide, {'title': title, 'from': since, 'to': u.ledger['commit'], 'by': by, 'changes': u.changes, 'again': u.again})
    problem = finish(u, log)
    if clean and not keep_current.is_clean(guide):
        keep_current.commit(guide, title or f'Update under way: {a.action}', by, notes, entry)
    report(u, a.action, notes, clean)
    if problem:
        sys.exit(f'✗ The page did not build: {problem}')


if __name__ == '__main__':
    main()
