#!/usr/bin/env bats
load ../helpers

# assets/src/release.sh works on the folder two levels above itself, so every test runs a copy of it in a scratch
# root under $BATS_TEST_TMPDIR with its own CHANGELOG.md, plugin.json and fragments. No test reads or writes this
# repo's CHANGELOG.md, plugin.json or changelog.d/.

# new_root [DIR]: make the scratch root (default $BATS_TEST_TMPDIR/root), set T to it, and snapshot it.
new_root() {
  T=${1:-$BATS_TEST_TMPDIR/root}
  mkdir -p "$T/assets/src" "$T/.claude-plugin" "$T/changelog.d"
  cp "$REPO_ROOT/assets/src/release.sh" "$T/assets/src/release.sh"
  printf '# Changelog\n\nIntro line.\n\n## 1.0.0 (2026-01-01)\n\n### Fixed\n\n- old note\n' > "$T/CHANGELOG.md"
  printf '{\n  "name": "x",\n  "version": "1.0.0",\n  "keywords": ["a",   "b"]\n}\n' > "$T/.claude-plugin/plugin.json"
  # a.md: no blank line after its heading and no newline at the end of the file.
  printf '### Added\n- a add' > "$T/changelog.d/a.md"
  # "b note.md": a space in its name, Fixed before Added, a two-line note, a blank line inside a section,
  # non-ASCII text, and blank lines at the end.
  printf '### Fixed\n\n- b fix — ünïcode ✓\n\n  after a blank line\n\n### Added\n\n- b add\n  second line\n\n\n' > "$T/changelog.d/b note.md"
  snap
}

# set_version V: the fixture plugin.json at version V.
set_version() {
  printf '{\n  "name": "x",\n  "version": "%s",\n  "keywords": ["a",   "b"]\n}\n' "$1" > "$T/.claude-plugin/plugin.json"
}

# Every file the script may read or write, with its checksum.
state() {
  (
    cd "$T" || exit 1
    for f in CHANGELOG.md .claude-plugin/plugin.json; do
      if [ -f "$f" ]; then cksum "$f"; else echo "missing $f"; fi
    done
    if [ -d changelog.d ]; then
      find changelog.d -type f | LC_ALL=C sort | while IFS= read -r f; do cksum "$f"; done
    else
      echo "missing changelog.d"
    fi
  )
}
snap() { state > "$T.before"; }
same() { state | diff "$T.before" -; }

# rel ARGS: run the scratch root's copy; stdout to $T.out, stderr to $T.err. Call it through `run`.
rel() { bash "$T/assets/src/release.sh" "$@" > "$T.out" 2> "$T.err"; }

# refused WORD...: the last `run rel` exited 1, printed nothing on stdout, its message has every WORD, and
# CHANGELOG.md, plugin.json and changelog.d/ are as last snapped.
refused() {
  [ $# -ge 1 ] || return 1
  [ "$status" -eq 1 ] || return 1
  [ ! -s "$T.out" ] || return 1
  local w
  for w in "$@"; do
    grep -q -F -e "$w" "$T.err" || { echo "no '$w' in: $(cat "$T.err")"; return 1; }
  done
  same
}

# want VERSION: the CHANGELOG.md a release of the untouched scratch root must produce.
want() {
  printf '# Changelog\n\nIntro line.\n\n## %s (%s)\n\n' "$1" "$(date +%Y-%m-%d)"
  printf '### Added\n\n- a add\n- b add\n  second line\n\n'
  printf '### Fixed\n\n- b fix — ünïcode ✓\n\n  after a blank line\n\n'
  printf '## 1.0.0 (2026-01-01)\n\n### Fixed\n\n- old note\n'
}

@test "a release writes the section before the first ## line and leaves the rest as it was" {
  new_root
  run rel 1.0.1
  [ "$status" -eq 0 ]
  want 1.0.1 > "$T.want"
  cmp "$T.want" "$T/CHANGELOG.md"
  [ "$(ls -A "$T" | LC_ALL=C sort | tr '\n' ' ')" = ".claude-plugin CHANGELOG.md assets changelog.d " ]
  [ "$(ls -A "$T/.claude-plugin")" = "plugin.json" ]
}

@test "the old part and a note's trailing spaces come through byte for byte" {
  new_root
  printf '# Changelog\n\nIntro line.\n\n## 1.0.0 (2026-01-01)\n\n### Fixed\n\n- old note  \n\n\n' > "$T/CHANGELOG.md"
  printf '### Added\n- c one  \n- c two\n' > "$T/changelog.d/c.md"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  {
    printf '# Changelog\n\nIntro line.\n\n## 1.0.1 (%s)\n\n' "$(date +%Y-%m-%d)"
    printf '### Added\n\n- a add\n- b add\n  second line\n- c one  \n- c two\n\n'
    printf '### Fixed\n\n- b fix — ünïcode ✓\n\n  after a blank line\n\n'
    printf '## 1.0.0 (2026-01-01)\n\n### Fixed\n\n- old note  \n\n\n'
  } > "$T.want"
  cmp "$T.want" "$T/CHANGELOG.md"
}

@test "with no ## line the section goes at the end after one blank line" {
  local d; d=$(date +%Y-%m-%d)
  for tail in '\n\n\n\n' ''; do
    new_root
    printf '# Changelog\n\nIntro line.'"$tail" > "$T/CHANGELOG.md"
    run rel 1.0.1
    [ "$status" -eq 0 ]
    {
      printf '# Changelog\n\nIntro line.\n\n## 1.0.1 (%s)\n\n' "$d"
      printf '### Added\n\n- a add\n- b add\n  second line\n\n'
      printf '### Fixed\n\n- b fix — ünïcode ✓\n\n  after a blank line\n'
    } > "$T.want"
    cmp "$T.want" "$T/CHANGELOG.md"
    rm -rf "$T"
  done
}

@test "sections come as Added, Changed, Fixed and fragments in byte order of their names" {
  new_root
  printf '### Changed\n- B changed\n### Added\n- B add\n' > "$T/changelog.d/B.md"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  {
    printf '# Changelog\n\nIntro line.\n\n## 1.0.1 (%s)\n\n' "$(date +%Y-%m-%d)"
    printf '### Added\n\n- B add\n- a add\n- b add\n  second line\n\n'
    printf '### Changed\n\n- B changed\n\n'
    printf '### Fixed\n\n- b fix — ünïcode ✓\n\n  after a blank line\n\n'
    printf '## 1.0.0 (2026-01-01)\n\n### Fixed\n\n- old note\n'
  } > "$T.want"
  cmp "$T.want" "$T/CHANGELOG.md"
}

@test "a CRLF fragment gives the LF output" {
  new_root
  printf '### Added  \r\n\r\n- a add\r\n   \r\n' > "$T/changelog.d/a.md"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  want 1.0.1 > "$T.want"
  cmp "$T.want" "$T/CHANGELOG.md"
  [ "$(tr -d '\r' < "$T/CHANGELOG.md" | cksum)" = "$(cksum < "$T/CHANGELOG.md")" ]
}

@test "only the version line of plugin.json changes" {
  new_root
  run rel 1.0.1
  [ "$status" -eq 0 ]
  printf '{\n  "name": "x",\n  "version": "1.0.1",\n  "keywords": ["a",   "b"]\n}\n' > "$T.want"
  cmp "$T.want" "$T/.claude-plugin/plugin.json"
  [ "$(jq -r .version "$T/.claude-plugin/plugin.json")" = "1.0.1" ]

  # No comma after the version and no newline at the end of the file: both stay.
  new_root "$BATS_TEST_TMPDIR/bare"
  printf '{\n  "name": "x",\n  "version": "1.0.0"\n}' > "$T/.claude-plugin/plugin.json"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  printf '{\n  "name": "x",\n  "version": "1.0.1"\n}' > "$T.want"
  cmp "$T.want" "$T/.claude-plugin/plugin.json"
}

@test "the fragments are deleted, and changelog.d stays" {
  new_root
  run rel 1.0.1
  [ "$status" -eq 0 ]
  [ -d "$T/changelog.d" ]
  [ -z "$(ls -A "$T/changelog.d")" ]

  new_root "$BATS_TEST_TMPDIR/keep"
  echo keep > "$T/changelog.d/keep.txt"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  [ "$(ls -A "$T/changelog.d")" = "keep.txt" ]
  [ "$(cat "$T/changelog.d/keep.txt")" = "keep" ]
}

@test "a README.md in changelog.d is not a fragment: it and the folder stay" {
  new_root
  printf '# Changelog fragments\n\nA fragment is changelog.d/<slug>.md.\n' > "$T/changelog.d/README.md"
  cp "$T/changelog.d/README.md" "$T.readme"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  want 1.0.1 > "$T.want"
  cmp "$T.want" "$T/CHANGELOG.md"
  [ -d "$T/changelog.d" ]
  cmp "$T.readme" "$T/changelog.d/README.md"
  [ "$(ls -A "$T/changelog.d")" = "README.md" ]
  grep -q -F 'gathered 2 fragments' "$T.out"
  if grep -q -F 'README.md' "$T.out"; then return 1; fi
}

@test "a changelog.d with only README.md is no fragment to release" {
  new_root
  rm "$T/changelog.d/a.md" "$T/changelog.d/b note.md"
  printf '# Changelog fragments\n\nA fragment is changelog.d/<slug>.md.\n' > "$T/changelog.d/README.md"
  snap
  run rel 1.0.1
  refused "no fragment to release" README.md
}

@test "it runs no git command and says the commit is yours and the workflow tags" {
  new_root
  git -C "$T" init -q
  git -C "$T" add -A
  git -C "$T" -c user.name=t -c user.email=t@example.com -c commit.gpgsign=false commit -q -m base
  local old_path=$PATH
  git_shim "$BATS_TEST_TMPDIR/shim"
  export GIT_LOG="$BATS_TEST_TMPDIR/git.log"
  : > "$GIT_LOG"
  PATH="$BATS_TEST_TMPDIR/shim:$PATH"
  run rel 1.0.1
  PATH=$old_path
  unset GIT_LOG
  [ "$status" -eq 0 ]
  [ ! -s "$BATS_TEST_TMPDIR/git.log" ]
  [ "$(git -C "$T" rev-list --count HEAD)" = "1" ]
  [ -z "$(git -C "$T" tag)" ]
  [ -z "$(git -C "$T" diff --cached --name-only)" ]
  grep -q -F '1.0.1' "$T.out"
  grep -q -F 'gathered 2 fragments' "$T.out"
  grep -q -x -F '  changelog.d/a.md' "$T.out"
  grep -q -x -F '  changelog.d/b note.md' "$T.out"
  grep -q -F 'commit' "$T.out"
  grep -q -F 'tag' "$T.out"
  [ ! -s "$T.err" ]

  new_root "$BATS_TEST_TMPDIR/one"
  rm "$T/changelog.d/b note.md"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  grep -q -F 'gathered 1 fragment into' "$T.out"
  grep -q -x -F '  changelog.d/a.md' "$T.out"
  if grep -q -F 'b note.md' "$T.out"; then return 1; fi
}

@test "refuses when there is no fragment" {
  new_root
  rm -r "$T/changelog.d"
  snap
  run rel 1.0.1
  refused fragment

  mkdir "$T/changelog.d"
  echo x > "$T/changelog.d/notes.txt"
  snap
  run rel 1.0.1
  refused fragment
}

@test "refuses a malformed version" {
  new_root
  local v
  for v in 1.0 1.0.1.0 v1.0.1 01.0.1 1.0.x 1.0.-1; do
    run rel "$v"
    refused X.Y.Z "$v"
  done
}

@test "a version with a v in front is refused with the hint to leave the v out" {
  new_root
  local v
  for v in v1.0.1 V1.0.1; do
    run rel "$v"
    refused X.Y.Z "$v" 'leave the v out: 1.0.1'
  done
  # The hint is only for a version that is right without its v.
  for v in 1.0 v1.0 vx; do
    run rel "$v"
    refused X.Y.Z "$v"
    if grep -q -F 'leave the v out' "$T.err"; then return 1; fi
  done
}

@test "refuses a version that is not higher, and names both" {
  new_root
  local v
  for v in 1.0.0 0.9.9 0.11.9; do
    run rel "$v"
    refused "$v" 1.0.0 higher
  done
  set_version 0.12.1
  snap
  for v in 0.12.1 0.11.9; do
    run rel "$v"
    refused "$v" 0.12.1 higher
  done
}

@test "the version plugin.json already has is refused as already there, a lower one is not" {
  new_root
  run rel 1.0.0
  refused 'plugin.json is already at 1.0.0'
  run rel 0.9.9
  refused '0.9.9 is not higher than 1.0.0'
  if grep -q -F 'already at' "$T.err"; then return 1; fi
}

@test "accepts a higher version in any of the three positions" {
  local pair new old n=0
  for pair in 0.12.10:0.12.9 1.1.0:1.0.5 2.0.0:1.9.9 0.13.0:0.12.1; do
    new=${pair%%:*} old=${pair##*:} n=$((n + 1))
    new_root "$BATS_TEST_TMPDIR/up$n"
    set_version "$old"
    run rel "$new"
    [ "$status" -eq 0 ]
    [ "$(jq -r .version "$T/.claude-plugin/plugin.json")" = "$new" ]
  done
}

@test "refuses a version CHANGELOG.md already has" {
  new_root
  printf '\n## 1.0.1 (2026-02-02)\n\n- x\n' >> "$T/CHANGELOG.md"
  snap
  run rel 1.0.1
  refused 1.0.1 CHANGELOG.md

  new_root "$BATS_TEST_TMPDIR/bare"
  printf '\n## 1.0.1\n\n- x\n' >> "$T/CHANGELOG.md"
  snap
  run rel 1.0.1
  refused 1.0.1 CHANGELOG.md
}

@test "a heading that only looks like the version doesn't stop the release" {
  new_root
  printf '\n## 1.0.10 (2026-02-02)\n\n- x\n\n## 1x0.1 (2026-02-03)\n\n- y\n' >> "$T/CHANGELOG.md"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  [ "$(grep -c -F '## 1.0.1 (' "$T/CHANGELOG.md")" = "1" ]
}

@test "refuses a fragment with text before the first heading" {
  new_root
  printf 'stray\n### Added\n- n\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 1" "before the first"
}

@test "refuses a fragment with an unknown heading" {
  new_root
  printf '### Added\n- n\n### Removed\n- n\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 3" "### Removed"

  printf '### Added\n- n\n###Added\n- n\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 3" "###Added"
}

@test "refuses a fragment with a heading twice" {
  new_root
  printf '### Added\n- n\n### Added\n- m\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 3" twice
}

@test "refuses a fragment with an empty heading before another" {
  new_root
  printf '### Added\n\n### Fixed\n- n\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 1" "no note"
}

@test "refuses a fragment with no heading" {
  new_root
  printf '' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "no section heading"

  printf '\n   \n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "no section heading"
}

@test "refuses a fragment whose last heading is empty" {
  new_root
  printf '### Added\n- n\n### Fixed\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 3" "no note"

  printf '### Added\n- n\n### Fixed\n   \n\r\n\t\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 3" "no note"
}

@test "refuses when CHANGELOG.md is missing" {
  new_root
  rm "$T/CHANGELOG.md"
  snap
  run rel 1.0.1
  refused CHANGELOG.md missing
}

@test "refuses when plugin.json is missing" {
  new_root
  rm "$T/.claude-plugin/plugin.json"
  snap
  run rel 1.0.1
  refused plugin.json missing
}

@test "refuses when plugin.json has no version line" {
  new_root
  printf '{\n  "name": "x"\n}\n' > "$T/.claude-plugin/plugin.json"
  snap
  run rel 1.0.1
  refused plugin.json "no version line"
}

@test "refuses when plugin.json has two version lines" {
  new_root
  printf '{\n  "version": "1.0.0",\n  "a": {\n    "version": "2.0.0"\n  }\n}\n' > "$T/.claude-plugin/plugin.json"
  snap
  run rel 1.0.1
  refused plugin.json "more than one version line"
}

@test "refuses when plugin.json has a version that is not X.Y.Z" {
  new_root
  printf '{\n  "version": "abc"\n}\n' > "$T/.claude-plugin/plugin.json"
  snap
  run rel 1.0.1
  refused plugin.json X.Y.Z abc
}

@test "a bad last fragment leaves the earlier ones and both files untouched" {
  new_root
  printf '### Added\n- n\n## 9.9.9\n' > "$T/changelog.d/z.md"
  snap
  run rel 1.0.1
  refused z.md "line 3"
  [ "$(cat "$T/changelog.d/a.md")" = "$(printf '### Added\n- a add')" ]
  [ -f "$T/changelog.d/b note.md" ]
}

@test "usage: no argument and two exit 2 on stderr, -h and --help exit 0 on stdout" {
  new_root
  run rel
  [ "$status" -eq 2 ]
  [ "$(head -n 1 "$T.err")" = 'release.sh: expected one argument, the version, and got none' ]
  grep -q -F 'assets/src/release.sh <version>' "$T.err"
  [ ! -s "$T.out" ]
  run rel 1.0.1 1.0.2
  [ "$status" -eq 2 ]
  [ "$(head -n 1 "$T.err")" = 'release.sh: expected one argument, the version, and got 2' ]
  grep -q -F 'assets/src/release.sh <version>' "$T.err"
  [ ! -s "$T.out" ]
  local flag
  for flag in -h --help; do
    run rel "$flag"
    [ "$status" -eq 0 ]
    grep -q -F 'assets/src/release.sh <version>' "$T.out"
    grep -q -F 'CHANGELOG.md' "$T.out"
    grep -q -F 'does not commit, tag or push' "$T.out"
    [ ! -s "$T.err" ]
  done
  same
}

@test "usage: an unknown option exits 2 and is named, not read as a version" {
  new_root
  local opt
  for opt in --bogus --hlep -x -1.0.1; do
    run rel "$opt"
    [ "$status" -eq 2 ]
    [ "$(head -n 1 "$T.err")" = "release.sh: unknown option: $opt (the options are -h and --help)" ]
    grep -q -F 'assets/src/release.sh <version>' "$T.err"
    if grep -q -F 'X.Y.Z, three numbers' "$T.err"; then return 1; fi
    [ ! -s "$T.out" ]
  done
  same
}

@test "works when the repo root's path has a space" {
  new_root "$BATS_TEST_TMPDIR/sp ace/root"
  run rel 1.0.1
  [ "$status" -eq 0 ]
  want 1.0.1 > "$T.want"
  cmp "$T.want" "$T/CHANGELOG.md"
  [ -d "$T/changelog.d" ]
  [ -z "$(ls -A "$T/changelog.d")" ]
}

@test "the output and --help give the command that undoes an uncommitted release, and it does" {
  new_root
  git -C "$T" init -q
  git -C "$T" config core.autocrlf false
  git -C "$T" add -A
  git -C "$T" -c user.name=t -c user.email=t@example.com -c commit.gpgsign=false commit -q -m base
  local undo='git checkout HEAD -- CHANGELOG.md .claude-plugin/plugin.json changelog.d'
  run rel 1.0.1
  [ "$status" -eq 0 ]
  [ -d "$T/changelog.d" ]
  [ -z "$(ls -A "$T/changelog.d")" ]
  grep -q -F 'To undo this release before you commit it' "$T.out"
  grep -q -F 'only fragments that were committed' "$T.out"
  # The command is on a line of its own, and running that line puts all three back.
  local cmd
  cmd=$(grep -F 'git checkout' "$T.out" | sed 's/^ *//')
  [ "$cmd" = "$undo" ]
  (cd "$T" && eval "$cmd")
  same

  local flag
  for flag in -h --help; do
    run rel "$flag"
    [ "$status" -eq 0 ]
    grep -q -F 'Commit the fragments before you release' "$T.out"
    grep -q -x -F "  $undo" "$T.out"
  done
  grep -q -F 'Commit the fragments before you release' "$REPO_ROOT/CONTRIBUTING.md"
  grep -q -x -F "$undo" "$REPO_ROOT/CONTRIBUTING.md"
}

@test "CONTRIBUTING.md and --help name the same refusals" {
  new_root
  run rel --help
  [ "$status" -eq 0 ]
  # Each on one line, without the quoting each one uses.
  tr -d '`"' < "$T.out" | tr -s ' \n' '  ' > "$T.help"
  sed -n '/^## Releasing/,$p' "$REPO_ROOT/CONTRIBUTING.md" | tr -d '`"' | tr -s ' \n' '  ' > "$T.doc"
  local p
  for p in 'there is no fragment' '<version> is not X.Y.Z' 'no v in front' \
    'is not higher than the current version' 'CHANGELOG.md already has a ## <version> section' \
    'no heading at all' 'text above its first heading' 'a heading other than the three' 'a heading twice' \
    'a heading with no note under it' 'the file, and the line where there is one' \
    'CHANGELOG.md or .claude-plugin/plugin.json is missing' 'plugin.json has no single version line' \
    'a version there that is not X.Y.Z'; do
    grep -q -F -e "$p" "$T.help" || { echo "--help lacks: $p"; return 1; }
    grep -q -F -e "$p" "$T.doc" || { echo "CONTRIBUTING.md lacks: $p"; return 1; }
  done
}
