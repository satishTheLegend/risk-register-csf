#!/usr/bin/env python3
# diff_assessment.py — Phase-7 drift report between a prior and current register.
#
# PURPOSE
#   Compare a prior artifact snapshot to the current one and emit drift: new risks,
#   closed risks, severity deltas, status changes, and OVERDUE reviews. Deterministic
#   given the two inputs. Exit code signals whether re-assessment is required.
#
# USAGE
#   diff_assessment.py --prior ./risk/prior/ --current ./risk/ [--format text|md]
#                      [--snapshot]
#     --prior     directory holding the previous-cycle artifacts
#     --current   directory holding the current artifacts (default ./risk)
#     --format    text (default) or md (for folding into exec-summary)
#     --snapshot  AFTER reporting, copy current artifacts into --prior for next cycle
#                 (explicit opt-in; never the default)
#
# Notes: stdlib only (+ optional PyYAML via _risklib). No network, no secrets.
#   Read-only unless --snapshot is passed.
#
# Exit codes: 0 no overdue reviews | 2 overdue review(s) present (re-assessment
#   required to clear) | 1 input error.

import argparse
import datetime
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _risklib as rl  # noqa: E402

REGISTER = "risk-register.yaml"


def load_risks(directory):
    path = os.path.join(directory, REGISTER)
    if not os.path.isfile(path):
        return None
    data = rl.load_yaml(path)
    if not isinstance(data, dict):
        return {}
    risks = data.get("risks") or []
    return {str(r.get("id")): r for r in risks if r.get("id")}


def diff(prior, current, today):
    prior_ids = set(prior)
    current_ids = set(current)

    new_ids = sorted(current_ids - prior_ids)
    closed_ids = sorted(prior_ids - current_ids)
    common = sorted(prior_ids & current_ids)

    sev_changes = []
    status_changes = []
    for rid in common:
        p, c = prior[rid], current[rid]
        if p.get("severity") != c.get("severity"):
            sev_changes.append((rid, p.get("severity"), c.get("severity")))
        if p.get("status") != c.get("status"):
            status_changes.append((rid, p.get("status"), c.get("status")))

    overdue = []
    for rid, r in sorted(current.items()):
        if r.get("status") in ("open", "mitigating"):
            rd = rl.parse_date(r.get("review_date"))
            if rd is not None and rd < today:
                overdue.append((rid, r.get("review_date"), r.get("severity")))

    return {
        "new": [(rid, current[rid].get("severity"),
                 current[rid].get("title")) for rid in new_ids],
        "closed": [(rid, prior[rid].get("title")) for rid in closed_ids],
        "severity_changes": sev_changes,
        "status_changes": status_changes,
        "overdue": overdue,
    }


def render_text(d):
    lines = ["=== drift report ==="]
    lines.append("new risks (%d):" % len(d["new"]))
    for rid, sev, title in d["new"]:
        lines.append("  + %s [%s] %s" % (rid, sev, title))
    lines.append("closed risks (%d):" % len(d["closed"]))
    for rid, title in d["closed"]:
        lines.append("  - %s %s" % (rid, title))
    lines.append("severity changes (%d):" % len(d["severity_changes"]))
    for rid, old, new in d["severity_changes"]:
        lines.append("  ~ %s  %s -> %s" % (rid, old, new))
    lines.append("status changes (%d):" % len(d["status_changes"]))
    for rid, old, new in d["status_changes"]:
        lines.append("  ~ %s  %s -> %s" % (rid, old, new))
    lines.append("OVERDUE reviews (%d):" % len(d["overdue"]))
    for rid, rd, sev in d["overdue"]:
        lines.append("  ! %s review_date %s [%s] — re-accept or re-treat" %
                     (rid, rd, sev))
    return "\n".join(lines)


def render_md(d):
    lines = ["## Drift report", ""]
    lines.append("### New risks (%d)" % len(d["new"]))
    for rid, sev, title in d["new"]:
        lines.append("- **%s** [%s] %s" % (rid, sev, title))
    lines.append("")
    lines.append("### Closed risks (%d)" % len(d["closed"]))
    for rid, title in d["closed"]:
        lines.append("- ~~%s~~ %s" % (rid, title))
    lines.append("")
    lines.append("### Severity changes (%d)" % len(d["severity_changes"]))
    for rid, old, new in d["severity_changes"]:
        lines.append("- %s: %s -> %s" % (rid, old, new))
    lines.append("")
    lines.append("### Status changes (%d)" % len(d["status_changes"]))
    for rid, old, new in d["status_changes"]:
        lines.append("- %s: %s -> %s" % (rid, old, new))
    lines.append("")
    lines.append("### Overdue reviews (%d)" % len(d["overdue"]))
    for rid, rd, sev in d["overdue"]:
        lines.append("- **%s** review_date %s [%s] — re-accept or re-treat"
                     % (rid, rd, sev))
    return "\n".join(lines)


def snapshot(current_dir, prior_dir):
    os.makedirs(prior_dir, exist_ok=True)
    for name in ("risk-register.yaml", "csf-scorecard.yaml", "ir-plan.md",
                 "exec-summary.md"):
        src = os.path.join(current_dir, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(prior_dir, name))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Phase-7 drift report.")
    parser.add_argument("--prior", required=True, help="prior snapshot dir")
    parser.add_argument("--current", default="./risk", help="current artifacts dir")
    parser.add_argument("--format", choices=["text", "md"], default="text")
    parser.add_argument("--snapshot", action="store_true",
                        help="copy current -> prior after reporting")
    args = parser.parse_args(argv)

    prior_dir = os.path.abspath(args.prior)
    current_dir = os.path.abspath(args.current)

    current = load_risks(current_dir)
    if current is None:
        sys.stderr.write("error: no %s in current dir %s\n" % (REGISTER, current_dir))
        return 1
    prior = load_risks(prior_dir)
    if prior is None:
        sys.stderr.write(
            "note: no prior snapshot in %s — treating all current risks as new\n"
            % prior_dir
        )
        prior = {}

    today = datetime.date.today()
    d = diff(prior, current, today)

    print(render_md(d) if args.format == "md" else render_text(d))

    overdue = len(d["overdue"])
    rl.ledger_append(
        current_dir, phase="phase7", gate="diff",
        result="fail" if overdue else "pass",
        details="new=%d closed=%d sev_changes=%d overdue=%d"
        % (len(d["new"]), len(d["closed"]), len(d["severity_changes"]), overdue),
        artifact_path=os.path.join(current_dir, REGISTER),
    )

    if args.snapshot:
        snapshot(current_dir, prior_dir)
        print("\nsnapshotted current -> %s" % prior_dir)

    return 2 if overdue else 0


if __name__ == "__main__":
    sys.exit(main())
