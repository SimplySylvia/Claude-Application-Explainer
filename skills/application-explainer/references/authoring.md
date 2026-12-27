# Authoring: sections, diagrams, styling

Contents: [Section files](#section-files) · [Sources](#sources) · [Building blocks](#building-blocks) · [Diagrams](#diagrams-diagramspy) · [Styling and branding](#styling-and-branding) · [Collapse defaults](#collapse-defaults-guide_configpy) · [Glossary naming](#glossary-naming-auto-linking) · [Writing style](#writing-style)

## Section files

Write one file per section: `sections/<id>.html`. The build depends on this skeleton:

```html
<!-- ============ TITLE IN CAPS ============ -->
<section id="<id>">
  <h2>Section title</h2>
  <p class="sub">One- or two-sentence summary. Sources: <code>path</code>, <code>path</code>.</p>

  <h3>First subsection title</h3>
  ...content...

  <h3 style="margin-top:24px">Second subsection title</h3>
  ...content...
</section>
```

- **Collapsible subsections:** subsection `<h3>` tags must be indented exactly 2 spaces, on their own line, and be direct children of `<section>`. Those become collapsible. An `<h3>` inside a card is indented deeper and stays a card title.
- **Headings and scripts:** use one `<h2>` only, the first line. No inline `<script>` and no external assets. Everything must be self-contained.
- **Escaping:** write `&` as `&amp;`, `<` as `&lt;`, and `>` as `&gt;` in text.
- **Cross-links:** link to other sections with `<a href="#<id>">Title</a>`. Any element id works, and the page switches automatically. Link a whole deep dive with `#topic-<slug>`.
- **Topic groups:** a part's items in `PARTS` can include groups shaped like a part, `('express', 'Express', 'One-line blurb.', [(id, label), …])`. Each renders as a "Topic · Express" banner before its sections and a labeled group in the sidebar. The topic explainer puts deep dives on a Topics part this way.

## Sources

A **statement** is one paragraph, bullet, table row, quoted code block or diagram box. Each says what it rests on, on its own tag. Readers can open those lines beside the text, and a script uses them to notice when the code changes.

| Attribute | For | Example |
|---|---|---|
| `data-src` | Lines, a whole file, or a folder ending in `/`. Separate files with `;`. A folder means which files are in it, so give lines when what a file says matters | `<li data-src="server/routes/orders.js:4-8,10; server/index.js:9">` |
| `data-absent` | "Nothing does this": the search that finds nothing, as a `git grep -E` pattern and where | `<li data-absent="try \{\|\.catch\( in server/">` |
| `data-said` | What a person told you and the code can't show: who and when | `<p data-said="Dana, 14 Dec 2026">` |
| `data-ran` | What you saw when you ran it, and when, next to the `data-src` lines that ran. Only for what you ran yourself | `<li data-src="server/auth.js:2-3" data-ran="Sent the header by hand on a local copy, 14 Dec 2026: let in">` |
| `data-src="none"` | A sentence that says nothing about the app, such as "Links checked 13 October" or how a technology works in general | `<p data-src="none">` |

- **Name the fewest lines that would have to change for the statement to become false.** A whole file is flagged by every edit to it, so use one only when the statement is about the whole file.
- **"No", "nothing", "never", "every" and "only" need a `data-absent`** as well as the lines: the lines can stay the same while something is added elsewhere. Search for what would make it false.
- **A statement that counts or lists needs the lines around the list too.** "Three routers" becomes false when a fourth is added, and none of the three lines changes. Use one unbroken range, from the line before the first to the line after the last, or the whole file when more could be added anywhere in it.
- A quote needs nothing: its `data-title` has the lines. A diagram box takes `src='…'` on `node()`.
- Without an attribute, the paths in the statement's `<code>` are used, and a link to an outside page counts as a web source. Glossary rows can do without: a general term needs no source. When a definition names nothing in `<code>` and gives no number, the file in its Where column only says where to look: the row is read again only when that file is gone.
- `|` in a pattern is fine in HTML. Write `"` as `&quot;`. Two searches are separated by `; `.

After each section, run `python3 SKILL_DIR/scripts/upkeep/ledger.py GUIDE --list`. It writes `statements.json`, names each statement with no source, and refuses lines that aren't there and searches that find something. Lines marked `?` are there but may be the wrong ones: open them, and fix the source or leave it if it's right. `ledger.py GUIDE --show <section>` prints each statement above its lines, so you can read them together. Then build: the page takes its sources from that file.

A statement that rests on nothing you can name is one to leave out.

## Building blocks

**Grouped reference table.** Preferred for lists. Group rows are collapsible and show a preview of their items.

```html
<table class="stack">
  <colgroup><col style="width:22%"><col><col style="width:26%"></colgroup>
  <tr><th>Thing</th><th>What it is / does</th><th>Where (repo path)</th></tr>
  <tr class="group" style="--accent: var(--c-run)"><td colspan="3"><span class="row-icon" data-icon="server"></span>Group name</td></tr>
  <tr><td><b>Item</b></td><td>Description</td><td><code>path/to/file</code></td></tr>
</table>
```

`colspan` must equal the column count. Add `data-screens` to the `<table>` tag to get a Screen column fed by `FEATURE_SHOTS`, keyed by each row's first `<b>` text.

**Plain table:**

```html
<table><tr><th>…</th></tr><tr><td>…</td></tr></table>
```

**Cards grid.** At most two per row. An odd last card spans the full row and its list flows into two columns.

```html
<div class="grid">
  <div class="card" style="--accent: var(--c-edge)">
    <h3 class="card-title"><span class="card-icon"><svg viewBox="0 0 24 24" data-card-icon="shield"></svg></span>Card title</h3>
    <ul><li>…</li></ul>
  </div>
</div>
```

**Smaller pieces:**

- Chips: `<span class="chip">Vendor</span>`
- Pills: `<span class="pill p-purple">featureFlag</span>` (`p-green`, `p-gray`, `p-blue`, `p-teal`, `p-purple`)
- Caption: `<p class="caption">…</p>`
- Inline code: `<code>…</code>`

**Code block.** Syntax-highlighted at build time, with a language label, optional title, and a Copy button:

```html
<pre class="code" data-lang="js" data-title="server/routes/orders.js:4-8"><code>async function createOrder(req, res) {
  if (!Array.isArray(req.body.items)) return res.status(400).json({ error: 'empty cart' });
}</code></pre>
```

- Put it at block level (not inside a `<p>`), and escape `&`, `<`, `>` in the code as in any HTML. Common leading indentation is removed.
- `data-lang`: `js` (also `jsx`, `ts`, `tsx`), `python`, `bash` (`sh`, `shell`, `console`), `json`, `sql`, `yaml`, `http`, `graphql`, or `text`. The build warns on unknown languages and on a bare `<pre>`.
- `data-title`: where it came from. Use `path:lines` for code quoted from the repo: the block then shows those line numbers. A title that starts with "Example", such as "Example (v6 docs)", marks an illustration. It gets a dashed edge and an **Example** tag, so nobody takes it for the app's own code. Link its source in the text next to it. Add `data-example` to mark any other block the same way.
- `data-mark="5,7-8"`: lights the lines that the text is about. Use the repo's line numbers for a quote; otherwise count from 1.
- Keep blocks short (about 15 lines). Point to the file for the rest. Never put secrets, tokens, or real data in examples: use placeholders like `<your-token>` and `42`.

**Walkthrough.** Subsections whose titles start with a number and a dot, `<h3>1 · The shopper presses Pay</h3>`, become steps down a line. With three or more, the section gets **Previous** and **Next**. Put a diagram first in the section and give its boxes the same numbers (`num=1`): the box for the step being read lights up. One box can cover several steps, `num=(2, 3)`.

**Route tree** (site map):

```html
<div class="sitemap">
  <details open><summary><code>/path</code> <span>What it is</span></summary>
    <ul><li><code>child</code> <span>note</span></li></ul>
    <details><summary><code>/nested</code> <span>…</span></summary>…</details>
  </details>
</div>
```

**Placeholders:**

- Screenshot gallery: `<!-- SCREEN GALLERY -->` on its own line inside a section, usually `sitemap`. It's replaced by the gallery and the "Not captured" table, and removed when there are no screenshots.
- Diagram: `<div class="diagram" data-diagram="name"></div>`.

**Accent and icon variables:**

- **Accents:** `--c-client` (purple), `--c-edge` (blue), `--c-run` (teal), `--c-data` (orange), `--c-ext` (pink), `--c-ci` (yellow).
- **Icon keys** for `data-icon`, `data-card-icon`, diagram nodes, and gallery areas: admin ai apps book build calendar chart chat check clock cloud code cog dash db eye filter fn folder globe hospital hub inbox key layers link list lock member merge monitor package person play pulse puzzle radio rocket search server shield sync table terminal tree upload users zap. Add more [Lucide icons](https://lucide.dev/icons/) with `scripts/start/fetch_icons.py`.

## Diagrams (`diagrams.py`)

```python
from diagram import Diagram, diagram, mid

@diagram('request')
def request():
    d = Diagram('request', 1100, 360)                 # canvas in SVG units; renders responsive
    d.zone(16, 20, 400, 320, 'BROWSER')               # dashed group box with a label pill
    a = d.node('ui', 32, 70, 200, 'client', 'monitor', 'Web app', ['React', 'Apollo'], num=1)
    b = d.node('api', 460, 70, 220, 'run', 'server', 'API', ['Express'], num=2)
    d.edge([mid(a, 'r'), mid(b, 'l')], 'sync', label='POST /graphql')   # 'sync' solid, 'async' dashed
    d.edge([(570, 150), (570, 220), (760, 220)], 'async')              # orthogonal segments only
    return d, 'Request lifecycle'                     # aria label
```

- **Canvas width:** at most 1100. A diagram shrinks to fit the page until its text would be hard to read, and scrolls sideways after that. 1100 still fits a window 1280 px wide.
- **Node size and text:** node height is `50` with no lines, otherwise `46 + 16 × lines`. Keep each line short; the build warns on overflow.
- **On phones** a diagram turns into a list of its boxes, top to bottom. That needs an order: number the boxes with `num=`, or pass `rows=True` to `Diagram` when it reads row by row instead of left to right.
- **Categories:** `client`, `edge`, `run`, `data`, `ext`, `ci`. They set the node color and build the legend automatically.
- **Connecting nodes:** `mid(rect, 'l'|'r'|'t'|'b', offset)` gives a node's edge midpoint. Edges must be horizontal or vertical segments. A connection between nodes of different heights produces a diagonal, so align them.
- **Fix every warning the build prints:** overlaps, labels on nodes, edges through nodes, text overflow. Each diagram gets a fullscreen viewer with pan and zoom for free.

## Styling and branding

- **Brand:** `LOGO_SVG` in `guide_config.py` is the app's logo, as a white glyph on a tile. Without one, the header shows the plugin's mark. `BRAND_COLOR` colors the tile, the ring around the open part and the rule under a part's title. On a guide hub, a topic guide's `BRAND_COLOR` is also its marker, so keep it distinct from the other guides' (`new_hub.py --connect` picks one).
- **What colors mean:** teal is for what you can press or have picked. Everything else is neutral, except a diagram's boxes and the brand color.
- **Design tokens:** `build/styles/tokens.css`. To match the app's look instead, copy its token CSS into the guide and set `TOKENS_CSS`. `build/styles/bridge.css` then takes its colors from these names, so the app's file must define them, or map them to its own:
  - `--color-bg`, `--color-bg-light`, `--color-text`, `--color-text-light`, `--color-link`, `--color-icon`
  - `--color-border`, `--color-border-light`, `--color-button-primary`, `--color-button-primary-text`
  - color families blue, purple, teal, orange, pink and gray: `--color-<name>`, with `-bg` and `-fg`
  - the same names under `[data-theme="dark"]`

  `build/styles/aliases.css` lists every name with its default.
- **Fonts:** Urbanist and Atkinson Hyperlegible Mono are built in. `FONTS = [('Family', 400, 'fonts/x.woff2'), …]` embeds more. The tokens' `--font-family` must name the family.
- **Light and dark:** a guide opens dark, and remembers a reader's choice.

## Collapse defaults (`guide_config.py`)

- `COLLAPSED_SECTIONS`: section ids that start collapsed (deep dives, reference).
- `COLLAPSED_SUBSECTIONS`: `{('section-id', 'Exact h3 title')}`.
- `COLLAPSED_GROUP_SECTIONS`: sections whose table group rows start collapsed, showing a preview. Good for long tables (stack, features, glossary). `OPEN_TABLE_GROUPS` keeps specific groups open.
- Readers' own choices are remembered per browser; the **Reset** button restores these defaults.

## Glossary naming (auto-linking)

- **One row per concept:** `<tr><td><b>Main name / Other name (expansion)</b></td><td>Meaning.</td><td><code>path</code></td></tr>`
- **How names are matched:**
  - Names are split on ` / ` (with spaces); a bare `/` inside a name doesn't split it.
  - Parenthetical text is another name unless it starts with "as " (context).
  - Acronyms and mixed-case identifiers match exactly; plain words ignore case and match plurals.
- **What gets linked:** the first mention per section and per glossary definition, so definitions link to each other and hover cards stack.
- **Avoid broad names:** don't use everyday words or ambiguous acronyms as names (e.g. "service", "model", "IP" vs IP address). Rename them, e.g. "Services layer (as in src/services)".

## Writing style

- Plain, direct, present tense. Lead with what the reader needs.
- Tables and short bullets over prose. Specifics (paths, flags, commands) over adjectives.
- Every claim verifiable in the repo. Say "about" for counts.
- No personal data (names, contact details, health or financial records) or credential values. Schema and table names are fine.
