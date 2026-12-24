# Shared by the bats tests that run a script on a scratch repo.
REPO_ROOT="$(cd "$BATS_TEST_DIRNAME/../.." && pwd)"

# Git for Windows turns core.autocrlf on and then warns on stderr about LF line ends, which a test that wants no stderr
# would take for the script's own output.
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.autocrlf GIT_CONFIG_VALUE_0=false

# git_shim DIR: write DIR/git, a counting git that appends its arguments to $GIT_LOG as one line, then runs the git
# that was on PATH when the shim was made. Put DIR first on PATH to count git calls.
git_shim() {
  local real; real=$(command -v git)
  mkdir -p "$1"
  printf '#!/bin/sh\nprintf "%%s\\n" "$*" >> "${GIT_LOG:-/dev/null}"\nexec "%s" "$@"\n' "$real" > "$1/git"
  chmod +x "$1/git"
}
