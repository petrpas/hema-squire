#!/usr/bin/env bash
# Stop hook: basedpyright over the backend, skipped when nothing it reads has
# changed since the last run that passed. A failing run leaves no stamp, so the
# stop stays refused until the errors are gone.
cd "${CLAUDE_PROJECT_DIR:-.}/backend" || exit 0

# taken before the run: a file edited while it runs must not pass for checked
fingerprint=$(
  {
    find . ../scripts \( -name .venv -o -name __pycache__ \) -prune -o -type f -name '*.py' -print0
    printf '%s\0' pyproject.toml uv.lock
  } | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
)
stamp=$(git rev-parse --git-path basedpyright-passed 2>/dev/null)

if [ -n "$stamp" ] && [ "$(cat "$stamp" 2>/dev/null)" = "$fingerprint" ]; then
  exit 0
fi

out=$(env -u VIRTUAL_ENV uv run basedpyright 2>&1) || {
  printf '%s\n' "$out" | tail -30 >&2
  exit 2
}
[ -n "$stamp" ] && printf '%s\n' "$fingerprint" >"$stamp"
exit 0
