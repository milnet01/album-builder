#!/usr/bin/env bash
# Local mirror of GitHub CI (.github/workflows/ci.yml).
#
# CI runs THIS script as its single check step, so whatever runs here IS the
# CI gate. The workflow's other steps only build the environment this script
# assumes is already present (checkout, Python, the WeasyPrint/Qt system libs,
# and a `.venv/` with the dev dependencies). A local run first upgrades
# `.venv/` to the versions CI would install, so the two test the same code.
#
# Run it locally exactly as CI does:
#     ./local-CI.sh
#
# Documentation-only mode, chosen by the pre-push hook when every pushed path
# matches `git config ants.gate.docsGlob` ('*.md|docs/*|LICENSE'):
#     ./local-CI.sh --docs
# It checks relative Markdown links and nothing else. That is every check a
# docs edit can reach: no test reads a .md file and ruff reads only Python.
# GitHub skips the same paths (ci.yml `paths-ignore`).
#
# It invokes tools via `python -m <tool>` (not the `.venv/bin/<tool>` console
# scripts) because those scripts carry an absolute shebang that broke when the
# repo moved drives; `python -m` is path-independent.
set -euo pipefail
cd "$(dirname "$0")"

PY=.venv/bin/python
if [[ ! -x "$PY" ]]; then
  # The pre-push hook gates a commit in a detached worktree, and `.venv/` is
  # gitignored -- so it is absent there even though the checkout is fine. Fall
  # back to the main worktree's venv, which is the same interpreter CI builds.
  main_worktree=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)" 2>/dev/null || true)
  if [[ -n "$main_worktree" && -x "$main_worktree/.venv/bin/python" ]]; then
    PY="$main_worktree/.venv/bin/python"
    echo "note: no ./.venv here; using $PY" >&2
  else
    echo "error: .venv/bin/python not found." >&2
    echo "Create it with:" >&2
    echo "    python -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt" >&2
    exit 1
  fi
fi

if [[ "${1:-}" == "--docs" ]]; then
  echo "== markdown links (documentation-only push) =="
  "$PY" tools/check_md_links.py
  echo "== local-CI --docs: PASSED =="
  exit 0
fi

# Tell `quiet-machine queue` how far this run is. It does nothing in CI, on a
# machine without the tool, or outside a queued job.
tasks() { command -v quiet-machine >/dev/null && quiet-machine tasks "$1" || true; }
tasks 4

# CI builds a fresh venv from requirements-dev.txt on every run, and those
# carry floors only, so CI always tests the newest release of every
# dependency. Bring the local venv to the same versions first, or a new
# release (a ruff rule, a Qt patch) breaks CI without breaking this run.
# Owner's choice, 2026-10-10. Skipped in CI, whose venv is minutes old.
# Offline, it warns and tests what is installed.
if [[ -z "${CI:-}" ]]; then
  echo "== dependencies (bring to CI's versions) =="
  before=$("$PY" -m pip freeze 2>/dev/null || true)
  # Offline, pip still exits 0 (the installed versions satisfy the floors)
  # and only prints connection warnings, so read those too.
  if upgrade_out=$("$PY" -m pip install --upgrade --upgrade-strategy eager \
        --disable-pip-version-check --timeout 15 --retries 1 -q \
        -r requirements-dev.txt 2>&1) \
     && [[ "$upgrade_out" != *"Retrying"* && "$upgrade_out" != *"Could not fetch"* ]]; then
    after=$("$PY" -m pip freeze 2>/dev/null || true)
    changed=$(diff <(printf '%s\n' "$before") <(printf '%s\n' "$after") \
        | sed -n 's/^> /  now /p' || true)
    echo "${changed:-  already current}"
  else
    echo "local-CI: WARNING - could not update the venv (offline?), so this"
    echo "local-CI:   run tests the installed versions and CI may use newer ones."
    printf '%s\n' "$upgrade_out" | tail -n 3
  fi
fi
tasks +1

echo "== environment =="
"$PY" --version
"$PY" -m ruff --version

echo "== ruff (lint: E,F,W,I,B,UP,RUF) =="
"$PY" -m ruff check src/ tests/ tools/
tasks +1

# Cheap, and a code push can move a file that a doc links to.
echo "== markdown links =="
"$PY" tools/check_md_links.py
tasks +1

echo "== pytest (full suite) =="
# tests/conftest.py sets QT_QPA_PLATFORM=offscreen via setdefault at import
# time; export it here too so a headless runner is covered even before that
# module is imported, and so the intent is visible at the call site.
#
# The MPRIS wire-signature test is gated behind AB_INTEGRATION_DBUS because it
# needs a session bus. dbus-run-session gives the suite a private one, so it
# runs here instead of skipping: it is the only guard on the D-Bus type pins,
# and a wrongly-typed Metadata return once aborted the process on client read.
#
# Tests run on 4 cores (pytest-xdist): 15 s -> 6 s locally, 10 of 10 repeat
# runs green, about 230 MB for all four workers (2026-11-05). Four, not every
# core, so a push leaves the machine usable; GitHub's runner has 4 too.
# AB_TEST_WORKERS overrides. Without xdist every test still runs, serially.
pytest_args=()
if "$PY" -c "import xdist" 2>/dev/null; then
    pytest_args=(-n "${AB_TEST_WORKERS:-4}")
else
    echo "local-CI: WARNING - pytest-xdist missing, so the suite runs on one"
    echo "local-CI:   core (slower, same tests). It is in requirements-dev.txt."
fi
# Test scratch stays in /tmp, which is RAM (tmpfs) here and ext4 on GitHub.
# tmpfs never reuses a deleted folder's inode and ext4 does, so a test that
# leaned on that passed here and failed on CI (fixed in 82f17b6). Moving
# scratch to the checkout's ext4 disk catches that, but measured 2026-11-05
# it took pytest from 5.5 s to 27 s (a spinning disk, and the app fsyncs
# every save), so it is not done.
if command -v dbus-run-session >/dev/null 2>&1; then
    QT_QPA_PLATFORM=offscreen AB_INTEGRATION_DBUS=1 \
        dbus-run-session -- "$PY" -m pytest "${pytest_args[@]}"
else
    echo "local-CI: WARNING - dbus-run-session not found, so the MPRIS"
    echo "local-CI:   wire-signature test will SKIP and the D-Bus type pins"
    echo "local-CI:   go unchecked. Install the dbus package to close this."
    QT_QPA_PLATFORM=offscreen "$PY" -m pytest "${pytest_args[@]}"
fi
tasks +1

echo "== local-CI: PASSED =="
