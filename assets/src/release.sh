#!/usr/bin/env bash
# Make a release from the changelog fragments.
#
#   assets/src/release.sh <version>
#
# Gathers every changelog.d/*.md but changelog.d/README.md (a fragment: notes under `### Added`, `### Changed` and
# `### Fixed`) into a new `## <version> (<date>)` section of CHANGELOG.md, placed before the first line that starts
# with `## `, sets the version line of .claude-plugin/plugin.json to <version>, and deletes the fragments; the folder
# and its README.md stay. It checks everything before it writes anything, and on a refusal (exit 1) leaves every
# file as it was. It runs no git command: the commit is left to the person running it (the Release workflow tags a
# version bump once it lands on main), and so is
# undoing a release (the usage and the output give the git command; it brings back only fragments that were
# committed). The repo root is the folder two levels above this file, whatever the current directory is. Bash 3.2
# compatible.
set -euo pipefail
export LC_ALL=C

die() { echo "release.sh: $*" >&2; exit 1; }
# A wrong command line: the reason in one line, then the usage, and exit 2.
bad_usage() { echo "release.sh: $*" >&2; echo >&2; usage >&2; exit 2; }

usage() {
  cat <<'EOF'
usage: assets/src/release.sh <version>
       assets/src/release.sh -h | --help

Makes release <version> (X.Y.Z, higher than the version in .claude-plugin/plugin.json) from the changelog
fragments, the files changelog.d/*.md other than changelog.d/README.md.

It writes:
  - CHANGELOG.md: a new "## <version> (<date>)" section above the last release, holding the fragments' notes
    under "### Added", "### Changed" and "### Fixed", fragments in the order of their file names;
  - .claude-plugin/plugin.json: the version line, set to <version>. Nothing else in the file changes.
It then deletes the fragments; changelog.d/ and its README.md stay.

It refuses, and changes nothing, when:
  - there is no fragment;
  - <version> is not X.Y.Z (no "v" in front), or is not higher than the current version;
  - CHANGELOG.md already has a "## <version>" section;
  - a fragment has no heading at all, text above its first heading, a heading other than the three, a heading
    twice, or a heading with no note under it (the message names the file, and the line where there is one);
  - CHANGELOG.md or .claude-plugin/plugin.json is missing, or plugin.json has no single version line, or a
    version there that is not X.Y.Z.

It does not commit, tag or push: add the summary, run assets/src/release-notes.sh check, then commit.
The Release workflow tags the version once the bump lands on main.

Commit the fragments before you release. The release deletes them, and git can bring back only a file that was
committed. To undo a release you have not committed yet, run this in the repo root:
  git checkout HEAD -- CHANGELOG.md .claude-plugin/plugin.json changelog.d
If nothing in changelog.d was ever committed, leave changelog.d out of that command: git has none to bring back.
EOF
}

if [ $# -eq 0 ]; then bad_usage "expected one argument, the version, and got none"; fi
if [ $# -ne 1 ]; then bad_usage "expected one argument, the version, and got $#"; fi
case "$1" in
  -h|--help) usage; exit 0 ;;
  -*) bad_usage "unknown option: $1 (the options are -h and --help)" ;;
esac
version=$1

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
changelog="$root/CHANGELOG.md"
plugin="$root/.claude-plugin/plugin.json"

# --- Checks: every one runs before the first byte is written. ---

re='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'
if ! [[ $version =~ $re ]]; then
  hint=""
  bare=${version#[vV]}
  if [ "$bare" != "$version" ] && [[ $bare =~ $re ]]; then hint=" (leave the v out: $bare)"; fi
  die "the version must be X.Y.Z, three numbers without leading zeros: $version$hint"
fi

[ -f "$changelog" ] || die "CHANGELOG.md is missing"
[ -f "$plugin" ] || die ".claude-plugin/plugin.json is missing"

# grep -c exits 1 on a count of 0, which is an answer here.
line_re='^[[:space:]]*"version": "[^"]*",?[[:space:]]*$'
count=$(grep -c -E "$line_re" "$plugin" || true)
[ "$count" -ne 0 ] || die ".claude-plugin/plugin.json has no version line (\"version\": \"X.Y.Z\" on a line of its own)"
[ "$count" -eq 1 ] || die ".claude-plugin/plugin.json has more than one version line ($count)"
version_line=$(grep -n -E "$line_re" "$plugin" | cut -d: -f1)
current=$(sed -n 's/^[[:space:]]*"version": "\([^"]*\)",\{0,1\}[[:space:]]*$/\1/p' "$plugin")
[[ $current =~ $re ]] || die "the version in .claude-plugin/plugin.json is not X.Y.Z: $current"

IFS=. read -r n1 n2 n3 <<< "$version"
IFS=. read -r c1 c2 c3 <<< "$current"
if [ "$n1" -gt "$c1" ]; then higher=1
elif [ "$n1" -lt "$c1" ]; then higher=0
elif [ "$n2" -gt "$c2" ]; then higher=1
elif [ "$n2" -lt "$c2" ]; then higher=0
elif [ "$n3" -gt "$c3" ]; then higher=1
else higher=0
fi
if [ "$version" = "$current" ]; then
  die ".claude-plugin/plugin.json is already at $version: if that release is made, there is nothing to do; a new release needs a higher version"
fi
[ "$higher" -eq 1 ] || die "$version is not higher than $current, the version in .claude-plugin/plugin.json"

# A fixed-string match: a `.` in the version matches only a `.`.
if awk -v h="## $version" '$0 == h || index($0, h " ") == 1 { f = 1 } END { exit !f }' "$changelog"; then
  die "CHANGELOG.md already has a section for $version"
fi

frags=()
for f in "$root/changelog.d"/*.md; do
  # The folder's README.md says what a fragment is; it is not one.
  if [ -f "$f" ] && [ "${f##*/}" != README.md ]; then frags[${#frags[@]}]=$f; fi
done
[ "${#frags[@]}" -gt 0 ] || die "no fragment to release: there is no changelog.d/*.md file other than README.md"

# Prints why a fragment can't be placed and exits 1, or prints nothing and exits 0.
# shellcheck disable=SC2016
check='
  function empty_heading() { print "line " at ": " cur " has no note under it"; bad = 1 }
  {
    raw = $0; sub(/\r$/, "", raw)
    key = raw; sub(/ +$/, "", key)
    rest = raw; sub(/[ \t]+$/, "", rest)
    if (rest == "") next
    if (key == "### Added" || key == "### Changed" || key == "### Fixed") {
      if (cur != "" && !noted) { empty_heading(); exit }
      if (key in seen) { print "line " NR ": " key " is there twice"; bad = 1; exit }
      seen[key] = 1; cur = key; at = NR; noted = 0
      next
    }
    if (substr(raw, 1, 1) == "#") {
      print "line " NR ": a line starting with # must be ### Added, ### Changed or ### Fixed: " rest
      bad = 1; exit
    }
    if (cur == "") { print "line " NR ": text before the first section heading"; bad = 1; exit }
    noted = 1
  }
  END {
    if (bad) exit 1
    if (cur == "") { print "no section heading (### Added, ### Changed or ### Fixed)"; exit 1 }
    if (!noted) { empty_heading(); exit 1 }
  }
'
for f in "${frags[@]}"; do
  if ! msg=$(awk "$check" "$f"); then die "changelog.d/${f##*/}: $msg"; fi
done

# --- Build the new section. ---

# Prints the lines under the heading `want`, less a trailing carriage return each, without the blank lines that
# lead and trail them; a blank line between two notes is kept as written. Always exits 0.
# shellcheck disable=SC2016
extract='
  {
    raw = $0; sub(/\r$/, "", raw)
    key = raw; sub(/ +$/, "", key)
    if (key == "### Added" || key == "### Changed" || key == "### Fixed") { on = (key == want); held = 0; started = 0; next }
    if (!on) next
    rest = raw; sub(/[ \t]+$/, "", rest)
    if (rest == "") { if (started) blank[++held] = raw; next }
    for (i = 1; i <= held; i++) print blank[i]
    held = 0; started = 1
    print raw
  }
'
nl='
'
section="## $version ($(date +%Y-%m-%d))$nl"
for h in "### Added" "### Changed" "### Fixed"; do
  notes=""
  for f in "${frags[@]}"; do
    text=$(awk -v want="$h" "$extract" "$f")
    if [ -n "$text" ]; then notes="$notes$text$nl"; fi
  done
  if [ -n "$notes" ]; then section="$section$nl$h$nl$nl$notes"; fi
done

# --- Write: each file is built beside its target, then moved into place. ---

tmp_c="" tmp_p=""
trap 'rm -f "$tmp_c" "$tmp_p"' EXIT
tmp_c=$(mktemp "$root/CHANGELOG.md.XXXXXX")
tmp_p=$(mktemp "$root/.claude-plugin/plugin.json.XXXXXX")
cp -p "$changelog" "$tmp_c"
cp -p "$plugin" "$tmp_p"

first=$(awk 'index($0, "## ") == 1 { print NR; exit }' "$changelog")
if [ -n "$first" ]; then
  {
    awk -v n="$first" 'NR >= n { exit } { print }' "$changelog"
    printf '%s\n' "$section"
    tail -n +"$first" "$changelog"
  } > "$tmp_c"
else
  # No release yet: the section goes at the end, one blank line after the last non-blank line.
  awk '
    {
      rest = $0; sub(/\r$/, "", rest); sub(/[ \t]+$/, "", rest)
      if (rest == "") { blank[++held] = $0; next }
      for (i = 1; i <= held; i++) print blank[i]
      held = 0
      print
    }
  ' "$changelog" > "$tmp_c"
  if [ -s "$tmp_c" ]; then printf '\n' >> "$tmp_c"; fi
  printf '%s' "$section" >> "$tmp_c"
fi

# A missing final newline stays missing.
if [ -n "$(tail -c 1 "$plugin")" ]; then final=0; else final=1; fi
awk -v n="$version_line" -v v="$version" -v final="$final" '
  NR == n {
    key = "\"version\": \""
    i = index($0, key) + length(key)
    rest = substr($0, i)
    $0 = substr($0, 1, i - 1) v substr(rest, index(rest, "\""))
  }
  NR > 1 { printf "\n" }
  { printf "%s", $0 }
  END { if (final) printf "\n" }
' "$plugin" > "$tmp_p"

mv "$tmp_c" "$changelog"
mv "$tmp_p" "$plugin"
for f in "${frags[@]}"; do rm -f "$f"; done

if [ "${#frags[@]}" -eq 1 ]; then noun=fragment; else noun=fragments; fi
echo "Released $version: gathered ${#frags[@]} $noun into CHANGELOG.md and set the version in .claude-plugin/plugin.json."
echo "Gathered, then deleted:"
for f in "${frags[@]}"; do echo "  changelog.d/${f##*/}"; done
echo "Nothing is committed or tagged: add the summary, run assets/src/release-notes.sh check, then commit."
echo "The Release workflow tags the version once the bump lands on main."
echo "To undo this release before you commit it, run this in the repo root:"
echo "  git checkout HEAD -- CHANGELOG.md .claude-plugin/plugin.json changelog.d"
echo "git brings back only fragments that were committed; if nothing in changelog.d was, leave changelog.d out."
