#!/usr/bin/env bash
# Device config gate of a finished build. A check that cannot run fails the
# job: the release notes say every kernel was checked.
set -euo pipefail
: "${COMMON_KERNEL_FOLDER:?}" "${OP_MODEL:?}" "${RUNNER_TEMP:?}"
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base="$here/../known-good/$OP_MODEL.config"
allow="$here/../known-good/$OP_MODEL.allow"
built="$COMMON_KERNEL_FOLDER/out/.config"

if [ ! -s "$base" ]; then
  s="no known-good baseline for $OP_MODEL, skipped"
  echo "Config gate: $s"
  echo "summary=$s" >> "$GITHUB_OUTPUT"
  echo "CONFIG_GATE_SUMMARY=$s" >> "$GITHUB_ENV"
  exit 0
fi

# Self-test first: a gate that silently stops catching changes is worse than
# no gate. Any failing synthetic case fails the job.
selftest=$(python3 -I "$here/config_gate.py" --selftest 2>&1) || {
  echo "$selftest"
  echo "::error::Config gate self-test failed"
  exit 1
}
echo "Config gate self-test: ${selftest##*$'\n'}"

report="$RUNNER_TEMP/config_gate_report.txt"
rm -f "$report"
rc=0
if [ ! -s "$built" ]; then
  s="could not run (no $built)"
  rc=2
else
  s=$(python3 -I "$here/config_gate.py" "$base" "$built" "$allow" "$report") || rc=$?
  case "$rc" in 0|3) ;; *) s="could not run (checker failed on $built)" ;; esac
fi

echo "Config gate: $s"
if [ -s "$report" ]; then cat "$report"; fi
echo "summary=$s" >> "$GITHUB_OUTPUT"
echo "CONFIG_GATE_SUMMARY=$s" >> "$GITHUB_ENV"
{
  echo "### Config gate ($OP_MODEL)"
  echo ""
  echo "$s"
  if [ "$rc" = 3 ] && [ -s "$report" ]; then
    echo ""
    echo '~~~'
    grep '^UNLISTED' "$report" | head -100
    echo '~~~'
  fi
} >> "$GITHUB_STEP_SUMMARY"

case "$rc" in
  0) ;;
  3) echo "::error::Config gate: $s. List the option in .github/known-good/$OP_MODEL.allow (or drop the config change) before shipping this build."; exit 1 ;;
  *) echo "::error::Config gate $s on $OP_MODEL"; exit 1 ;;
esac
