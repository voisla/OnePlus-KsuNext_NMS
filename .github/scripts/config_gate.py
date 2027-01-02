#!/usr/bin/env python3
"""Compare a built kernel .config with the config known to boot on the device.

The KMI check proves the stock vendor modules still load; it cannot see a
config option that changes how the kernel behaves on the phone (debug
detectors switched off, console loglevel, logging, /proc/config.gz, ...).
A build may only leave the known-good config where .github/known-good/<model>.allow
says so, and the difference is printed in the job summary either way.

usage: config_gate.py BASELINE BUILT ALLOW REPORT
Prints one summary line on stdout, lists every difference in REPORT.
Exit 0 when the build matches the baseline (or every difference is allowed),
3 for a difference that is not in the allow file, 2 when an input cannot be
read or holds no config at all.
"""
from __future__ import annotations

import fnmatch
import sys


def parse_config(path: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("# CONFIG_") and line.endswith(" is not set"):
                cfg[line[2:].split()[0]] = "n"
            elif line.startswith("CONFIG_") and "=" in line:
                key, _, value = line.partition("=")
                cfg[key.strip()] = value.strip()
    if not cfg:
        raise ValueError(path)
    return cfg


def parse_allow(path: str) -> list[tuple[str, str | None]]:
    rules: list[tuple[str, str | None]] = []
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return rules
    with fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, sep, value = line.partition("=")
            rules.append((key.strip(), value.strip() if sep else None))
    return rules


def selftest() -> int:
    """Exercise the gate on small synthetic configs; returns 0 when all pass."""
    import os
    import tempfile

    base_text = (
        "# baseline\n"
        "CONFIG_A=y\n"
        "CONFIG_B=42\n"
        "# CONFIG_KFENCE is not set\n"
        "CONFIG_CC_VERSION_TEXT=\"clang version 19\"\n"
    )
    cases = [
        # (name, built_text, allow_text, expected_rc, must_contain)
        ("identical", base_text, "", 0, "identical"),
        ("value flip", base_text.replace("CONFIG_A=y", "CONFIG_A=n"), "", 3, "CONFIG_A"),
        ("not-set line parsed", base_text + "CONFIG_KFENCE=y\n", "", 3, "CONFIG_KFENCE"),
        ("new option", base_text + "CONFIG_NEW=m\n", "", 3, "CONFIG_NEW"),
        ("removed option", base_text.replace("CONFIG_B=42\n", ""), "", 3, "CONFIG_B"),
        ("allowed key", base_text + "CONFIG_NEW=m\n", "CONFIG_NEW\n", 0, "allowed"),
        ("allowed exact value ok", base_text.replace("CONFIG_A=y", "CONFIG_A=m"), "CONFIG_A=m\n", 0, "allowed"),
        ("allowed exact value mismatch", base_text.replace("CONFIG_A=y", "CONFIG_A=o"), "CONFIG_A=m\n", 3, "CONFIG_A"),
        ("glob pattern", base_text.replace("clang version 19", "clang version 21"), "CONFIG_CC_*\n", 0, "allowed"),
        ("glob value ok", base_text.replace("CONFIG_B=42", "CONFIG_B=42-tag"), "CONFIG_B=42-*\n", 0, "allowed"),
        ("glob value mismatch", base_text.replace("CONFIG_B=42", "CONFIG_B=7-tag"), "CONFIG_B=42-*\n", 3, "CONFIG_B"),
        ("empty built", "", "", 2, "cannot read"),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        bp = os.path.join(tmp, "base.config")
        with open(bp, "w", encoding="utf-8") as fh:
            fh.write(base_text)
        for name, built_text, allow_text, want_rc, needle in cases:
            up = os.path.join(tmp, "built.config")
            ap = os.path.join(tmp, "allow.txt")
            rp = os.path.join(tmp, "report.txt")
            with open(up, "w", encoding="utf-8") as fh:
                fh.write(built_text)
            with open(ap, "w", encoding="utf-8") as fh:
                fh.write(allow_text)
            import io
            from contextlib import redirect_stdout

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["config_gate.py", bp, up, ap, rp])
            out = buf.getvalue()
            ok = rc == want_rc and needle in out
            if not ok:
                failed += 1
                print("SELFTEST FAIL %s: rc=%d (want %d) out=%r" % (name, rc, want_rc, out.strip()))
            else:
                print("selftest ok  %s" % name)
    print("config gate self-test: %d/%d passed" % (len(cases) - failed, len(cases)))
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--selftest":
        return selftest()
    if len(argv) != 5:
        print("usage: config_gate.py BASELINE BUILT ALLOW REPORT | config_gate.py --selftest", file=sys.stderr)
        return 2
    baseline, built, allow, report = argv[1:]
    try:
        base = parse_config(baseline)
        cur = parse_config(built)
    except (OSError, ValueError) as exc:
        print("config gate: cannot read config: %s" % (exc,))
        return 2
    rules = parse_allow(allow)

    lines: list[str] = []
    allowed_keys: list[str] = []
    blocked_keys: list[str] = []
    for key in sorted(set(base) | set(cur)):
        old = base.get(key, "(absent)")
        new = cur.get(key, "(absent)")
        if old == new:
            continue
        ok = any(
            fnmatch.fnmatchcase(key, pat) and (want is None or fnmatch.fnmatchcase(new, want))
            for pat, want in rules
        )
        if ok:
            allowed_keys.append(key)
            lines.append("ALLOWED  %s: %s -> %s" % (key, old, new))
        else:
            blocked_keys.append(key)
            lines.append("UNLISTED %s: %s -> %s" % (key, old, new))

    if report:
        with open(report, "w", encoding="utf-8") as fh:
            fh.write("baseline: %s\n" % baseline)
            fh.write("built:    %s\n" % built)
            fh.write("options:  %d baseline, %d built\n\n" % (len(base), len(cur)))
            for line in lines:
                fh.write(line + "\n")
            if not lines:
                fh.write("no differences\n")

    if blocked_keys:
        print(
            "%d unlisted config change(s) vs the known-good baseline: %s%s"
            % (
                len(blocked_keys),
                ", ".join(blocked_keys[:12]),
                " ..." if len(blocked_keys) > 12 else "",
            )
        )
        return 3
    if allowed_keys:
        print(
            "matches the known-good baseline apart from %d allowed option(s): %s"
            % (len(allowed_keys), ", ".join(allowed_keys[:12]))
        )
        return 0
    print(
        "identical to the known-good baseline (%d options, 0 differences)" % len(cur)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
