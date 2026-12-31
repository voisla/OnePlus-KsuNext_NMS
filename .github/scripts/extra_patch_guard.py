#!/usr/bin/env python3
"""Hygiene guard for the OP13r extra patch series.

Why this exists: the external kernel_patches repository moves forward on its
own and has more than once shipped a CVE backport that was already carried in
our extra series under a different file name. The CVE step applies it first,
then the extra loop trips over "Reversed (or previously applied) patch
detected" and the whole build dies minutes before it would have finished
(run 52841511035 and the 30 Dec 2026 breakage).

The guard compares patch subjects instead of file names:

  --check-dir DIR   sanity of the series itself: every patch is non-empty,
                    has a Subject:, a unique 4-digit prefix and a unique
                    normalised subject.
  --plan DIR RESULTS
                    prints one line per extra patch that must be skipped
                    because the CVE step already applied the same commit
                    (RESULTS is the cve_results.txt written by that step:
                    <cve>\t<result>\t<subject>).
  --selftest        synthetic cases for both modes; exit 0 when all pass.

Exit codes: 0 ok, 1 hygiene problem, 2 bad usage / unreadable input.
"""
from __future__ import annotations

import os
import re
import sys
import tempfile

# RFC 2822 header: the Subject may be folded over several lines; the
# continuation lines start with whitespace and end at the first blank line.
# Truncating at the first line made unrelated patches (e.g. two ext4 fast
# commit fixes) look like duplicates and would also break the CVE dedup.
PATCH_RE = re.compile(r"^Subject:[ \t]*(.*(?:\r?\n[ \t]+\S.*)*)", re.M)
PREFIX_RE = re.compile(r"^(\d{4})-")


def normalise_subject(text: str) -> str:
    """Canonical form of a patch subject: no [PATCH ...] tags, single spaces, lower case."""
    # Collapse folded lines first: the tag regex below uses .* and would not
    # match a subject that still contains a newline.
    s = " ".join(text.split())
    while True:
        m = re.match(r"^\[[^\]]*\]\s*(.*)$", s)
        if not m:
            break
        s = m.group(1)
    return s.lower()


def read_subject(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return None
    m = PATCH_RE.search(text)
    if not m:
        return None
    return normalise_subject(m.group(1))


def read_subject_firstline(path: str) -> str | None:
    """Subject truncated at the first line, the way the CVE step records it."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return None
    m = PATCH_RE.search(text)
    if not m:
        return None
    return normalise_subject(m.group(1).splitlines()[0])


def list_patches(directory: str) -> list[str]:
    if not os.path.isdir(directory):
        return []
    return sorted(n for n in os.listdir(directory) if n.endswith(".patch"))


def check_dir(directory: str) -> int:
    names = list_patches(directory)
    if not names:
        print("extra patch guard: no *.patch files in %s" % directory)
        return 1
    problems = 0
    prefixes: dict[str, str] = {}
    subjects: dict[str, str] = {}
    for name in names:
        path = os.path.join(directory, name)
        if os.path.getsize(path) == 0:
            print("GUARD empty patch: %s" % name)
            problems += 1
            continue
        subj = read_subject(path)
        if subj is None:
            print("GUARD missing Subject: %s" % name)
            problems += 1
            continue
        m = PREFIX_RE.match(name)
        if not m:
            print("GUARD name without 4-digit prefix: %s" % name)
            problems += 1
        else:
            pref = m.group(1)
            if pref in prefixes:
                print("GUARD duplicate prefix %s: %s and %s" % (pref, prefixes[pref], name))
                problems += 1
            prefixes[pref] = name
        if subj in subjects:
            print("GUARD duplicate subject: %s and %s (%s)" % (subjects[subj], name, subj))
            problems += 1
        else:
            subjects[subj] = name
    if problems:
        print("extra patch guard: %d problem(s) in %s (%d patches)" % (problems, directory, len(names)))
        return 1
    print("extra patch guard: %d patches, unique prefixes and subjects" % len(names))
    return 0


def read_results(path: str) -> dict[str, tuple[str, str]]:
    """subject -> (cve, result) for CVE patches that are in the tree."""
    out: dict[str, tuple[str, str]] = {}
    if not os.path.isfile(path):
        return out
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            cve, result, subject = parts[0], parts[1], "\t".join(parts[2:])
            if not (result.startswith("applied") or result.startswith("already present")):
                continue
            # The CVE step records only the first Subject line (sed | head -1),
            # so index that form too. Otherwise a folded CVE subject would not
            # match the unfolded extra subject and the duplicate gets applied
            # twice.
            keys = {normalise_subject(subject)}
            first_line = normalise_subject(subject.splitlines()[0] if subject else "")
            if first_line:
                keys.add(first_line)
            for key in keys:
                if key:
                    out.setdefault(key, (cve, result))
    return out


def plan(directory: str, results: str) -> int:
    if not os.path.isfile(results):
        print("extra patch guard: no %s, nothing to compare" % results, file=sys.stderr)
        return 0
    applied = read_results(results)
    for name in list_patches(directory):
        subj = read_subject(os.path.join(directory, name))
        if subj is None:
            continue
        hit = applied.get(subj)
        if hit is None:
            # Extra patch with a folded subject: also try its first line.
            hit = applied.get(read_subject_firstline(os.path.join(directory, name)) or "")
        if hit:
            cve, result = hit
            print("%s\t%s\t%s" % (name, cve, result))
    return 0


def selftest() -> int:
    cases: list[tuple[str, dict[str, str], str, int, list[str]]] = [
        (
            "clean series",
            {
                "0001-alpha-fix.patch": "Subject: alpha: fix one\n",
                "0002-beta-fix.patch": "Subject: [PATCH 6.1.y] beta: fix two\n",
            },
            "",
            0,
            [],
        ),
        (
            "folded subjects are distinct",
            {
                "0092-ext4-fc-start-flush.patch": "Subject: [PATCH] ext4: check return value of blkdev_issue_flush() when\n starting a fast commit\n\nbody\n",
                "0094-ext4-init-inode-tables-flush.patch": "Subject: [PATCH] ext4: check return value of blkdev_issue_flush() when\n initializing inode tables\n\nbody\n",
            },
            "",
            0,
            [],
        ),
        (
            "duplicate subject",
            {
                "0001-alpha-fix.patch": "Subject: alpha: fix one\n",
                "0002-alpha-fix-again.patch": "Subject: [PATCH] Alpha:  Fix   one\n",
            },
            "",
            1,
            ["duplicate subject"],
        ),
        (
            "duplicate prefix",
            {
                "0001-alpha-fix.patch": "Subject: alpha: fix one\n",
                "0001-beta-fix.patch": "Subject: beta: fix two\n",
            },
            "",
            1,
            ["duplicate prefix"],
        ),
        (
            "missing subject",
            {
                "0001-alpha-fix.patch": "diff --git a/x b/x\n",
            },
            "",
            1,
            ["missing Subject"],
        ),
        (
            "empty patch",
            {
                "0001-alpha-fix.patch": "Subject: alpha: fix one\n",
                "0002-empty.patch": "",
            },
            "",
            1,
            ["empty patch"],
        ),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, files, _unused, want_rc, needles in cases:
            d = os.path.join(tmp, "case")
            os.makedirs(d, exist_ok=True)
            for old in os.listdir(d):
                os.remove(os.path.join(d, old))
            for fn, content in files.items():
                with open(os.path.join(d, fn), "w", encoding="utf-8") as fh:
                    fh.write(content)
            from contextlib import redirect_stdout
            import io

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = check_dir(d)
            out = buf.getvalue()
            ok = rc == want_rc and all(n in out for n in needles)
            if not ok:
                failed += 1
                print("SELFTEST FAIL %s: rc=%d (want %d) out=%r" % (name, rc, want_rc, out.strip()))
            else:
                print("selftest ok  %s" % name)

        # plan: one duplicate against cve_results, one patch that is only
        # "already present" (also skip), one unrelated, one not-applicable.
        d = os.path.join(tmp, "plan_series")
        os.makedirs(d, exist_ok=True)
        series = {
            "0001-dup-applied.patch": "Subject: [PATCH] fuse: fix uaf\n",
            "0002-dup-present.patch": "Subject: tcp: clamp the samples\n",
            "0003-unrelated.patch": "Subject: cpuidle: something new\n",
            "0004-not-applicable.patch": "Subject: tcp: needs new tree\n",
        }
        for fn, content in series.items():
            with open(os.path.join(d, fn), "w", encoding="utf-8") as fh:
                fh.write(content)
        res = os.path.join(tmp, "cve_results.txt")
        with open(res, "w", encoding="utf-8") as fh:
            fh.write("CVE-2026-1\tapplied 0934-x.patch\tfuse: fix uaf\n")
            fh.write("CVE-2026-2\talready present\tTCP: Clamp the samples\n")
            fh.write("CVE-2026-3\tnot applicable\ttcp: needs new tree\n")
        from contextlib import redirect_stdout
        import io

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = plan(d, res)
        out = buf.getvalue()
        lines = [l for l in out.splitlines() if l.strip()]
        ok = (
            rc == 0
            and len(lines) == 2
            and lines[0].startswith("0001-dup-applied.patch\tCVE-2026-1")
            and lines[1].startswith("0002-dup-present.patch\tCVE-2026-2")
        )
        if not ok:
            failed += 1
            print("SELFTEST FAIL plan: rc=%d out=%r" % (rc, lines))
        else:
            print("selftest ok  plan skips applied and already-present duplicates")

        # missing results file is not an error (CVE step may not have run)
        buf = io.StringIO()
        import contextlib

        with contextlib.redirect_stderr(buf):
            rc = plan(d, os.path.join(tmp, "missing.txt"))
        if rc != 0:
            failed += 1
            print("SELFTEST FAIL plan missing file: rc=%d" % rc)
        else:
            print("selftest ok  plan tolerates missing results file")

    total = len(cases) + 2
    print("extra patch guard self-test: %d/%d passed" % (total - failed, total))
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--selftest":
        return selftest()
    if len(argv) == 3 and argv[1] == "--check-dir":
        return check_dir(argv[2])
    if len(argv) == 4 and argv[1] == "--plan":
        return plan(argv[2], argv[3])
    print(
        "usage: extra_patch_guard.py --check-dir DIR | --plan DIR CVE_RESULTS | --selftest",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
