#!/usr/bin/env bash
# Read the release a version bump makes: the version, its CHANGELOG notes, and whether they are fit to publish.
#
#   assets/src/release-notes.sh version [ROOT]                     print .claude-plugin/plugin.json's version
#   assets/src/release-notes.sh notes VERSION [CHANGELOG] [--repo OWNER/NAME]
#                                                                  print VERSION's notes; --repo adds a diff link
#   assets/src/release-notes.sh check [ROOT] [--version V] [--changelog FILE]   check plugin.json's (or V's) notes
#
# ROOT is the repository (default: the current folder), CHANGELOG its CHANGELOG.md. A version's notes run from its
# `## X.Y.Z (YYYY-MM-DD)` heading to the next `## `, printed with hard-wrapped lines joined, as GitHub shows every
# newline; --repo adds a Full diff link from the last version that has a tag. check holds them to CONTRIBUTING.md's rules, and a link
# pinned to vX.Y.Z must name a file and heading at that tag. Both exit 1 naming each problem on stderr. Bash 3.2 ok.
set -u

HELP_LINES='2,12'
die() { printf 'release-notes: %s\n' "$1" >&2; exit "${2:-1}"; }
usage() { sed -n "${HELP_LINES}s/^# \{0,1\}//p" "$0" >&2; exit 2; }

version_of() {
  local root="$1" v
  [ -f "$root/.claude-plugin/plugin.json" ] || die "no $root/.claude-plugin/plugin.json"
  v=$(jq -r '.version // empty' "$root/.claude-plugin/plugin.json") || die "can't read $root/.claude-plugin/plugin.json"
  [ -n "$v" ] || die "plugin.json has no version"
  printf '%s\n' "$v" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || die "plugin.json's version $v isn't X.Y.Z"
  printf '%s\n' "$v"
}

# notes_of VERSION CHANGELOG: the section's body on stdout; exits 1 with the reason on stderr.
notes_of() {
  local v="$1" log="$2" out rc
  [ -f "$log" ] || die "no $log"
  out=$(awk -v h="## $v (" '
    function trim_print(   i, a, b) {
      for (a = 1; a <= n && body[a] ~ /^[ \t]*$/; a++) ;
      for (b = n; b >= a && body[b] ~ /^[ \t]*$/; b--) ;
      for (i = a; i <= b; i++) print body[i]
      return b - a + 1
    }
    /^## / {
      inside = 0
      if (substr($0, 1, length(h)) == h) {
        found++
        if ($0 !~ /\([0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]\)$/) bad = $0
        inside = 1
        next
      }
    }
    inside { body[++n] = $0 }
    END {
      if (found == 0) exit 3
      if (found > 1) exit 4
      if (bad != "") { print bad; exit 5 }
      if (trim_print() <= 0) exit 6
    }
  ' "$log")
  rc=$?
  case $rc in
    0) printf '%s\n' "$out" ;;
    3) die "$log has no \`## $v (YYYY-MM-DD)\` section" ;;
    4) die "$log has more than one \`## $v\` section" ;;
    5) die "$log's heading \`$out\` isn't \`## $v (YYYY-MM-DD)\`" ;;
    6) die "$log's \`## $v\` section is empty" ;;
    *) die "awk failed reading $log" ;;
  esac
}

# unwrap: join each hard-wrapped line onto the text it continues, since GitHub turns a release body's every newline into
# a line break. Headings, list items, HTML lines, fenced code and blank lines start a new line.
unwrap() {
  awk '
    /^[ \t]*```/ { flush(); print; fence = !fence; next }
    fence { print; next }
    /^[ \t]*$/ || /^#/ || /^[ \t]*</ { flush(); print; next }
    /^[ \t]*([-*]|[0-9]+\.) / { flush(); cur = $0; next }
    { t = $0; sub(/^[ \t]+/, "", t); if (cur == "") cur = t; else cur = cur " " t }
    function flush() { if (cur != "") print cur; cur = "" }
    END { flush() }
  '
}

# prev_of VERSION CHANGELOG: the version of the newest dated `## X.Y.Z (` heading below VERSION's that has a tag in
# CHANGELOG's repository, or nothing. A version that was never tagged is passed over: a diff from it would lead nowhere.
prev_of() {
  local dir p
  dir=$(dirname "$2")
  awk -v h="## $1 (" '
    substr($0, 1, length(h)) == h { seen = 1; next }
    seen && /^## [0-9]+\.[0-9]+\.[0-9]+ \(/ { print $2 }
  ' "$2" | while IFS= read -r p; do
    if git -C "$dir" rev-parse -q --verify "refs/tags/v$p^{commit}" > /dev/null 2>&1; then printf '%s\n' "$p"; break; fi
  done
}

# lint VERSION: read notes on stdin; print one line per broken rule (CONTRIBUTING.md, Writing release notes).
lint() {
  awk -v v="$1" '
    function flush(   t) {
      if (entry == "") return
      t = entry; gsub(/[ \t]+/, " ", t)
      if (t ~ /[Nn]o action needed/) no_action = 1
      if (length(t) > 800) bad("an entry is " length(t) " characters, over 800: " substr(t, 1, 60) "...")
      if (group == "Fixed" && tolower(t) ~ /^- \*\*fixed (a|an) (bug|issue)/) bad("a Fixed entry opens with \"Fixed a bug\"; say what no longer happens: " substr(t, 1, 60))
      entry = ""
    }
    function end_summary() {
      if (length(summary) > 300) bad("the summary is " length(summary) " characters, over 300")
      if (summary ~ /[Nn]o action needed/) no_action = 1
    }
    function bad(s) { printf "release-notes: %s: %s\n", v, s; problems++ }
    function link_check(s,   rest, target) {
      rest = s
      while (match(rest, /\]\([^)]*\)/)) {
        target = substr(rest, RSTART + 2, RLENGTH - 3)
        if (target !~ /^https:\/\//) bad("link " target " is not an https:// URL; release notes need absolute links")
        rest = substr(rest, RSTART + RLENGTH)
      }
      if (s ~ /\]\[[^]]*\]/ || s ~ /^ *\[[^]]+\]: /) bad("reference-style link in: " substr(s, 1, 60))
      rest = s
      while (match(rest, /(src|srcset)="[^"]*"/)) {
        target = substr(rest, RSTART, RLENGTH); sub(/^[a-z]+="/, "", target); sub(/"$/, "", target)
        if (target !~ /^https:\/\//) bad("image " target " is not an https:// URL; release notes need absolute links")
        rest = substr(rest, RSTART + RLENGTH)
      }
      if (s ~ /!\[\]\(/) bad("an image has no alt text: " substr(s, 1, 60))
      if (s ~ /<img[ >]/ && s !~ /alt="[^"]*[^" ][^"]*"/) bad("an <img> has no alt text: " substr(s, 1, 60))
    }
    BEGIN {
      split("Action needed|Added|Changed|Deprecated|Removed|Fixed|Security", names, "|")
      for (i = 1; i in names; i++) rank[names[i]] = i
      last = 0
    }
    {
      line = $0
      link_check(line)
      if (NR == 1) {
        if (line ~ /^#/ || line ~ /^[-*] /) bad("the notes open with a heading or a list, not a one- or two-sentence summary")
        else in_summary = 1
      }
      if (in_summary) {
        if (line ~ /^[ \t]*$/) { in_summary = 0; end_summary() }
        else { t = line; sub(/^[ \t]+/, "", t); summary = summary (summary == "" ? "" : " ") t; next }
      }
      if (line ~ /[Nn]o action needed/) no_action = 1
      if (line ~ /^#/) {
        flush()
        if (group != "" && entries == 0) bad("the " group " group has no entries")
        if (line !~ /^### /) { bad("heading " line " is not a ### group"); group = ""; next }
        group = substr(line, 5)
        if (!(group in rank)) bad("group \"" group "\" is not one of Action needed, Added, Changed, Deprecated, Removed, Fixed, Security")
        else {
          if (group in used) bad("the " group " group appears twice")
          else if (rank[group] < last) bad("the " group " group comes after a group it should precede (order: Action needed, Added, Changed, Deprecated, Removed, Fixed, Security)")
          used[group] = 1; if (rank[group] > last) last = rank[group]
          if (group == "Action needed") action = 1
        }
        entries = 0
        next
      }
      if (line ~ /^[-*] /) {
        flush()
        entries++
        if (line !~ /^- \*\*[^*]/) bad("an entry does not open with a bold lead-in (- **...**): " substr(line, 1, 60))
        entry = line
        next
      }
      if (line ~ /^[ \t]*$/) { flush(); next }
      # An image block under an entry is not part of its 800 characters.
      if (line ~ /^[ \t]*</) next
      if (entry != "") entry = entry " " line
    }
    END {
      if (in_summary) end_summary()
      flush()
      if (group != "" && entries == 0) bad("the " group " group has no entries")
      if (!action && !no_action) bad("there is no Action needed group, and the summary does not say \"No action needed.\"")
      exit problems > 0
    }
  '
}

# slugs: GitHub's anchor for each heading in the Markdown on stdin, one per line: lower case, punctuation dropped, spaces to
# hyphens, and -1, -2 on repeats.
slugs() {
  awk '
    /^[ \t]*```/ { fence = !fence; next }
    fence || !/^#+ / { next }
    {
      t = $0; sub(/^#+ +/, "", t); sub(/[ \t#]+$/, "", t); t = tolower(t)
      gsub(/[^a-z0-9 _-]/, "", t); gsub(/ /, "-", t)
      if (t in seen) { seen[t]++; print t "-" seen[t] } else { seen[t] = 0; print t }
    }
  '
}

# pinned ROOT VERSION: read notes on stdin; a link or image pinned to vVERSION in any github.com repository must name
# a file, and a #heading in a Markdown file one of its headings: in ROOT's git tag vVERSION when it has one (an older
# release), else in ROOT's files (the commit being released). Prints one line per problem.
pinned() {
  local root="$1" v="$2" url path anchor rc=0 at=
  git -C "$root" rev-parse -q --verify "refs/tags/v$v^{commit}" > /dev/null 2>&1 && at="v$v"
  has_file() { if [ -n "$at" ]; then git -C "$root" cat-file -e "$at:$1" 2> /dev/null; else [ -f "$root/$1" ]; fi; }
  read_file() { if [ -n "$at" ]; then git -C "$root" show "$at:$1"; else cat "$root/$1"; fi; }
  grep -oE "https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(blob|raw)/v$v/[^)\" ]+" | sort -u > "$TMP/links" || true
  while IFS= read -r url; do
    path="${url#*/v"$v"/}"; anchor=
    case "$path" in *'#'*) anchor="${path#*#}"; path="${path%%#*}" ;; esac
    if ! has_file "$path"; then
      printf 'release-notes: %s: link to %s names no file in %s\n' "$v" "$path" "${at:-this commit}"; rc=1; continue
    fi
    if [ -n "$anchor" ]; then
      case "$path" in
        *.md) read_file "$path" | slugs | grep -qxF -- "$anchor" ||
          { printf 'release-notes: %s: %s has no heading for #%s\n' "$v" "$path" "$anchor"; rc=1; } ;;
      esac
    fi
  done < "$TMP/links"
  return $rc
}

TMP=$(mktemp -d) || die "can't make a temporary folder"
trap 'rm -rf "$TMP"' EXIT

[ $# -ge 1 ] || usage
cmd="$1"; shift
case "$cmd" in
  version)
    [ $# -le 1 ] || usage
    version_of "${1:-.}" ;;
  notes)
    repo=
    args=()
    while [ $# -gt 0 ]; do
      case "$1" in
        --repo) [ $# -ge 2 ] || usage; repo="$2"; shift 2 ;;
        --repo=*) repo="${1#--repo=}"; shift ;;
        -*) usage ;;
        *) args+=("$1"); shift ;;
      esac
    done
    [ ${#args[@]} -ge 1 ] && [ ${#args[@]} -le 2 ] || usage
    v="${args[0]}"; log="${args[1]:-CHANGELOG.md}"
    body=$(notes_of "$v" "$log") || exit 1
    printf '%s\n' "$body" | unwrap
    if [ -n "$repo" ]; then
      printf '%s\n' "$repo" | grep -Eq '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$' || die "--repo $repo isn't OWNER/NAME"
      prev=$(prev_of "$v" "$log")
      [ -z "$prev" ] || printf '\n[Full diff](https://github.com/%s/compare/v%s...v%s)\n' "$repo" "$prev" "$v"
    fi ;;
  check)
    root=. v='' log=''
    while [ $# -gt 0 ]; do
      case "$1" in
        --version) [ $# -ge 2 ] || usage; v="$2"; shift 2 ;;
        --changelog) [ $# -ge 2 ] || usage; log="$2"; shift 2 ;;
        -*) usage ;;
        *) root="$1"; shift ;;
      esac
    done
    [ -n "$v" ] || { v=$(version_of "$root") || exit 1; }
    body=$(notes_of "$v" "${log:-$root/CHANGELOG.md}") || exit 1
    ok=0
    printf '%s\n' "$body" | lint "$v" >&2 || ok=1
    printf '%s\n' "$body" | pinned "$root" "$v" >&2 || ok=1
    [ $ok -eq 0 ] || exit 1
    printf 'release-notes: %s has publishable CHANGELOG notes\n' "$v" ;;
  -h | --help) sed -n "${HELP_LINES}s/^# \{0,1\}//p" "$0"; exit 0 ;;
  *) usage ;;
esac
