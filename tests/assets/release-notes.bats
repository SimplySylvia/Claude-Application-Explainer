#!/usr/bin/env bats
load ../helpers
bats_require_minimum_version 1.5.0

SCRIPT="$REPO_ROOT/assets/src/release-notes.sh"
# has TEXT: fails unless $output contains TEXT. A plain command, since bash 3.2 does not stop a test on a failed
# [[ ]] that is not its last line.
has() { case "$output" in *"$1"*) ;; *) printf 'output lacks: %s\n%s\n' "$1" "$output"; return 1 ;; esac; }

setup() {
  R="$(mktemp -d)"
  mkdir -p "$R/.claude-plugin"
  printf '{ "name": "engram", "version": "1.2.3" }\n' > "$R/.claude-plugin/plugin.json"
  cat > "$R/CHANGELOG.md" <<'EOF'
# Changelog

Intro.

## Unreleased

### Added

- **Next.** Not yet.

## 1.2.3 (2026-12-10)

One fix. No action needed.

### Fixed

- **A fix.** It works now.

## 1.2.30 (2026-12-01)

### Added

- **Not this one.** A version that starts the same.

## 1.2.2 (2026-11-30)

### Changed

- **Older.** Before.
EOF
}
teardown() { rm -rf "$R"; }

@test "version prints plugin.json's version" {
  run "$SCRIPT" version "$R"
  [ "$status" -eq 0 ]
  [ "$output" = "1.2.3" ]
}

@test "version refuses a missing, empty or malformed version" {
  printf '{ "name": "engram" }\n' > "$R/.claude-plugin/plugin.json"
  run "$SCRIPT" version "$R"
  [ "$status" -eq 1 ]
  has "has no version"
  for v in 1.2 1.2.3.4 v1.2.3 1.2.x; do
    printf '{ "version": "%s" }\n' "$v" > "$R/.claude-plugin/plugin.json"
    run "$SCRIPT" version "$R"
    [ "$status" -eq 1 ]
    has "isn't X.Y.Z"
  done
  rm "$R/.claude-plugin/plugin.json"
  run "$SCRIPT" version "$R"
  [ "$status" -eq 1 ]
}

@test "notes prints only the version's section, without its heading or the blank lines around it" {
  run --separate-stderr "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md"
  [ "$status" -eq 0 ]
  [ "$output" = "$(printf 'One fix. No action needed.\n\n### Fixed\n\n- **A fix.** It works now.')" ]
  # 1.2.30 starts with 1.2.3 but is another version
  run "$SCRIPT" notes 1.2.30 "$R/CHANGELOG.md"
  [ "$status" -eq 0 ]
  [ "$output" = "$(printf '### Added\n\n- **Not this one.** A version that starts the same.')" ]
  # the last section runs to the end of the file
  run "$SCRIPT" notes 1.2.2 "$R/CHANGELOG.md"
  [ "$output" = "$(printf '### Changed\n\n- **Older.** Before.')" ]
}

@test "notes fails on a missing, undated, repeated or empty section" {
  run "$SCRIPT" notes 9.9.9 "$R/CHANGELOG.md"
  [ "$status" -eq 1 ]
  has 'no `## 9.9.9 (YYYY-MM-DD)` section'
  sed -i.bak 's/^## 1.2.3 (2026-12-10)$/## 1.2.3 (soon)/' "$R/CHANGELOG.md"
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md"
  [ "$status" -eq 1 ]
  has "isn't \`## 1.2.3 (YYYY-MM-DD)\`"
  mv "$R/CHANGELOG.md.bak" "$R/CHANGELOG.md"
  printf '\n## 1.2.3 (2026-12-11)\n\n- Again.\n' >> "$R/CHANGELOG.md"
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md"
  [ "$status" -eq 1 ]
  has "more than one"
  printf '## 1.2.3 (2026-12-10)\n\n\n## 1.2.2 (2026-11-30)\n\n- x\n' > "$R/CHANGELOG.md"
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md"
  [ "$status" -eq 1 ]
  has "is empty"
}

@test "check passes a bump with its notes and fails one without" {
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
  [ "$output" = "release-notes: 1.2.3 has publishable CHANGELOG notes" ]
  printf '{ "version": "1.2.4" }\n' > "$R/.claude-plugin/plugin.json"
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has 'no `## 1.2.4 (YYYY-MM-DD)` section'
}

@test "this repository's version has its CHANGELOG notes" {
  run "$SCRIPT" check "$REPO_ROOT"
  [ "$status" -eq 0 ]
}

@test "--help prints the header comment, and a bad command prints usage and exits 2" {
  run "$SCRIPT" --help
  [ "$status" -eq 0 ]
  [ "$output" = "$(sed -n '2,12s/^# \{0,1\}//p' "$SCRIPT")" ]
  has "--repo OWNER/NAME"
  has "release-notes.sh check [ROOT]"
  run "$SCRIPT" publish
  [ "$status" -eq 2 ]
  run "$SCRIPT"
  [ "$status" -eq 2 ]
}

# with_notes BODY: make 1.2.3's notes BODY (printf format), for check to judge.
with_notes() {
  { printf '# Changelog\n\n## 1.2.3 (2026-12-10)\n\n'; printf "$1"; printf '\n## 1.2.2 (2026-11-30)\n\nOld. No action needed.\n\n### Fixed\n\n- **Old.** Gone.\n'; } > "$R/CHANGELOG.md"
}

@test "check passes notes that follow every rule" {
  with_notes 'Adds a thing and fixes two. No action needed.\n\n### Added\n\n- **You can do X.** With `x`. See [the guide](https://example.com/g).\n  Wrapped line.\n\n### Fixed\n\n- **Y no longer happens.** Short.\n- **Z no longer happens.**\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
  with_notes 'Renames a setting.\n\n### Action needed\n\n- **Rename `a` to `b`** in `.claude/quorum.json`.\n\n### Changed\n\n- **Breaking:** **The `a` setting is now `b`.**\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
}

@test "check names each rule the notes break" {
  with_notes '### Fixed\n\n- **A fix.**\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has "not a one- or two-sentence summary"
  has "no Action needed group"
  with_notes 'Sum. No action needed.\n\n### Fixed\n\n- **A.**\n\n### Changed\n\n- **B.**\n\n### Fixed\n\n- **C.**\n\n### Notes\n\n- **D.**\n\n### Removed\n\n#### Deep\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has "the Changed group comes after a group it should precede"
  has "the Fixed group appears twice"
  has 'group "Notes" is not one of'
  has "the Removed group has no entries"
  has "heading #### Deep is not a ### group"
  with_notes 'Sum. No action needed.\n\n### Fixed\n\n- A plain entry.\n- **Fixed a bug** in the thing.\n- **See** [here](guides/x.md) and [there][ref].\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has "does not open with a bold lead-in"
  has 'opens with "Fixed a bug"'
  has "link guides/x.md is not an https:// URL"
  has "reference-style link"
}

@test "check limits the summary to 300 characters and an entry to 800" {
  long=$(printf 'word %.0s' $(seq 1 70))
  with_notes "$long. No action needed.\n\n### Fixed\n\n- **Long.** $long $long $long\n"
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has "the summary is"
  has "over 300"
  has "over 800"
  # an entry wrapped over several lines counts as one, its indents squeezed
  with_notes "Sum. No action needed.\n\n### Fixed\n\n- **Wrapped.** $(printf 'word %.0s' $(seq 1 40))\n  $(printf 'word %.0s' $(seq 1 40))\n"
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
}

@test "notes --repo ends with a Full diff link from the last version that has a tag" {
  git -C "$R" init -q && git -C "$R" add -A && git -C "$R" -c user.name=t -c user.email=t@t commit -qm old
  # no version is tagged yet, so there is nothing to compare with
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md" --repo acme/tool
  [ "$status" -eq 0 ]
  [ "$(printf '%s\n' "$output" | tail -1)" = "- **A fix.** It works now." ]
  # 1.2.30 comes first but was never tagged
  git -C "$R" tag v1.2.2
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md" --repo acme/tool
  [ "$(printf '%s\n' "$output" | tail -1)" = "[Full diff](https://github.com/acme/tool/compare/v1.2.2...v1.2.3)" ]
  git -C "$R" tag v1.2.30
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md" --repo acme/tool
  [ "$(printf '%s\n' "$output" | tail -1)" = "[Full diff](https://github.com/acme/tool/compare/v1.2.30...v1.2.3)" ]
  # the oldest version has no previous one, so no link
  run "$SCRIPT" notes 1.2.2 "$R/CHANGELOG.md" --repo acme/tool
  [ "$(printf '%s\n' "$output" | tail -1)" = "- **Older.** Before." ]
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md" --repo 'acme/tool; rm -rf /'
  [ "$status" -eq 1 ]
  has "isn't OWNER/NAME"
}

@test "notes joins hard-wrapped lines but keeps headings, list items, HTML and code on their own lines" {
  printf '# Changelog\n\n## 1.2.3 (2026-12-10)\n\nA summary that\nwraps. No action needed.\n\n### Added\n\n- **A thing.** It wraps\n  onto two lines.\n  - a sub-item\n  - another\n- **Another.**\n\n<picture>\n  <img src="https://example.com/a.png" alt="A">\n</picture>\n\n```\nkeep\nthese\n```\n' > "$R/CHANGELOG.md"
  run "$SCRIPT" notes 1.2.3 "$R/CHANGELOG.md"
  [ "$status" -eq 0 ]
  [ "$output" = "$(printf 'A summary that wraps. No action needed.\n\n### Added\n\n- **A thing.** It wraps onto two lines.\n  - a sub-item\n  - another\n- **Another.**\n\n<picture>\n  <img src="https://example.com/a.png" alt="A">\n</picture>\n\n```\nkeep\nthese\n```')" ]
}

@test "check wants alt text and absolute sources on every image, and leaves an image block out of an entry's length" {
  alt=$(printf 'word %.0s' $(seq 1 200))
  with_notes "Sum. No action needed.\n\n### Changed\n\n- **The page looks new.** Short.\n\n<picture>\n  <source media=\"(prefers-color-scheme: dark)\" srcset=\"https://example.com/d.svg\">\n  <img src=\"https://example.com/l.svg\" alt=\"$alt\" width=\"880\">\n</picture>\n"
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
  with_notes 'Sum. No action needed.\n\n### Changed\n\n- **A.** ![](https://example.com/a.png)\n- **B.**\n\n<img src="../assets/b.png">\n<img src="https://example.com/c.png" alt="">\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has "an image has no alt text"
  has "image ../assets/b.png is not an https:// URL"
  has "an <img> has no alt text: <img src=\"../assets/b.png\">"
  has "an <img> has no alt text: <img src=\"https://example.com/c.png\" alt=\"\">"
}

@test "check holds a link pinned to the release tag to a file and heading in this commit" {
  mkdir -p "$R/guides" "$R/assets"
  printf '# Guide\n\n## Running a task\n\n## Running a task\n\n### The `plan.html` page\n\n```\n# not a heading\n```\n' > "$R/guides/g.md"
  : > "$R/assets/shot.png"
  u=https://github.com/acme/tool
  with_notes "Sum. No action needed.\n\n### Added\n\n- **A.** See [g]($u/blob/v1.2.3/guides/g.md#running-a-task-1) and [h]($u/blob/v1.2.3/guides/g.md#the-planhtml-page). ![Shot]($u/raw/v1.2.3/assets/shot.png)\n- **B.** An older tag is not checked: [o]($u/blob/v1.0.0/gone.md).\n"
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
  with_notes "Sum. No action needed.\n\n### Added\n\n- **A.** See [g]($u/blob/v1.2.3/guides/missing.md) and [h]($u/blob/v1.2.3/guides/g.md#not-a-heading). ![Shot]($u/raw/v1.2.3/assets/gone.png)\n"
  run "$SCRIPT" check "$R"
  [ "$status" -eq 1 ]
  has "link to guides/missing.md names no file in this commit"
  has "guides/g.md has no heading for #not-a-heading"
  has "link to assets/gone.png names no file in this commit"
}

@test "check --version holds an older version's pinned links to its own git tag, and --changelog reads a draft" {
  mkdir -p "$R/guides"
  printf '# Old\n\n## Old section\n' > "$R/guides/old.md"
  git -C "$R" init -q && git -C "$R" add -A && git -C "$R" -c user.name=t -c user.email=t@t commit -qm old && git -C "$R" tag v1.2.2
  git -C "$R" rm -q guides/old.md && git -C "$R" -c user.name=t -c user.email=t@t commit -qm gone
  u=https://github.com/acme/tool/blob/v1.2.2
  printf '# Changelog\n\n## 1.2.2 (2026-11-30)\n\nOld. No action needed.\n\n### Added\n\n- **A.** See [o](%s/guides/old.md#old-section).\n' "$u" > "$R/draft.md"
  run "$SCRIPT" check "$R" --version 1.2.2 --changelog "$R/draft.md"
  [ "$status" -eq 0 ]
  printf '# Changelog\n\n## 1.2.2 (2026-11-30)\n\nOld. No action needed.\n\n### Added\n\n- **A.** See [o](%s/guides/old.md#gone) and [n](%s/guides/new.md).\n' "$u" "$u" > "$R/draft.md"
  run "$SCRIPT" check "$R" --version 1.2.2 --changelog "$R/draft.md"
  [ "$status" -eq 1 ]
  has "guides/old.md has no heading for #gone"
  has "link to guides/new.md names no file in v1.2.2"
}

@test "check finds \"No action needed.\" when wrapping splits it across lines" {
  with_notes 'A summary long enough that the phrase wraps, so no\n  action needed. is split.\n\n### Fixed\n\n- **A.**\n'
  run "$SCRIPT" check "$R"
  [ "$status" -eq 0 ]
}
