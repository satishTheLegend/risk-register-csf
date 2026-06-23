#!/usr/bin/env python3
# validate_register.py — THE gate engine for risk-register-csf.
#
# PURPOSE
#   Validate the artifact set against the schemas in references/artifact-schemas.md
#   and enforce each phase gate. Gates are SCRIPT-decided: this script's exit code
#   (not the model) declares a gate crossed. On every run it appends a pass/fail
#   line to the append-only ledger. No silent passes — this is the anti-rot /
#   anti-cargo-cult enforcement point.
#
# USAGE
#   validate_register.py --dir ./risk (--phase {1..7} | --all) [--strict]
#     --dir     working dir holding the artifacts (default ./risk)
#     --phase N check only phase N's gate
#     --all     full schema + cross-artifact validation (Phase 6/7)
#     --strict  treat warnings as errors
#
# FAILS (exit 1) IF, among others:
#   - a risk lacks owner / severity; an open risk lacks treatment or review_date
#   - an open risk's review_date is in the past
#   - an `accept` lacks rationale / accepted_by
#   - a high-weight CSF subcategory is unscored (tier null)
#   - severity does not match score_risks.py
#   - ir-plan.md is missing a mandatory runbook or contains placeholders
#
# Notes: stdlib only (+ optional PyYAML via _risklib). No network, no secrets.
#   Read-only on artifacts; only appends to the ledger.
#
# Exit codes: 0 pass | 1 any violation | 2 usage error.

import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _risklib as rl  # noqa: E402
import score_risks  # noqa: E402

REQUIRED_RISK_FIELDS = ["id", "title", "owner", "likelihood", "impact",
                        "severity", "status"]
VALID_STATUS = {"open", "mitigating", "accepted", "closed"}
VALID_TREATMENT = {"mitigate", "accept", "transfer", "avoid"}
OPEN_STATUSES = {"open", "mitigating"}

# Placeholders that must NOT survive into the IR plan (Phase-5 gate).
PLACEHOLDER_RE = re.compile(
    r"(TODO|<placeholder>|example\.com|FIXME|XXX|\bTBD\b)", re.IGNORECASE
)
MANDATORY_RUNBOOKS = ["## Runbook: Data Exposure", "## Runbook: Account Compromise"]


class Result:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def ok(self, strict):
        return not self.errors and not (strict and self.warnings)


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------
def load(work, name):
    path = os.path.join(work, name)
    if not os.path.isfile(path):
        return None, path
    try:
        return rl.load_yaml(path), path
    except Exception as exc:  # noqa: BLE001
        raise ValueError("could not parse %s: %s" % (name, exc))


def read_text(work, name):
    path = os.path.join(work, name)
    if not os.path.isfile(path):
        return None, path
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read(), path


# ---------------------------------------------------------------------------
# Phase checks
# ---------------------------------------------------------------------------
def check_inventory(register, res):
    inv = (register or {}).get("inventory") or {}
    assets = inv.get("assets") or []
    if not assets:
        res.err("inventory.assets[] is empty (Phase 1 requires >= 1 asset)")
        return
    for i, a in enumerate(assets):
        aid = a.get("id", "<index %d>" % i)
        for field in ("type", "data_classification", "exposure"):
            if not a.get(field):
                res.err("asset %s missing required field '%s'" % (aid, field))


def check_scorecard(scorecard, res):
    functions = (scorecard or {}).get("functions") or []
    if not functions:
        res.err("csf-scorecard has no functions")
        return
    for fn in functions:
        fid = fn.get("id", "?")
        for sub in fn.get("subcategories") or []:
            sid = sub.get("id", "?")
            high = bool(sub.get("high_weight"))
            tier = sub.get("tier")
            if high and tier is None:
                res.err(
                    "high-weight subcategory %s (function %s) is unscored "
                    "(tier null)" % (sid, fid)
                )
            if tier is not None:
                if not isinstance(tier, int) or not (0 <= tier <= 4):
                    res.err("subcategory %s tier must be integer 0..4" % sid)
                if tier == 0 and not sub.get("note"):
                    res.err("subcategory %s at tier 0 requires a rationale note" % sid)
                basis = sub.get("basis")
                if basis not in ("evidence", "self-reported", None):
                    res.warn("subcategory %s basis should be evidence|self-reported"
                             % sid)


def check_risks_scored(register, res):
    """Phase 3: required fields present + severity matches the deterministic scorer."""
    risks = (register or {}).get("risks") or []
    if not risks:
        res.warn("no risks recorded yet")
    for i, r in enumerate(risks):
        rid = r.get("id", "<index %d>" % i)
        for field in REQUIRED_RISK_FIELDS:
            if r.get(field) in (None, ""):
                res.err("risk %s missing required field '%s'" % (rid, field))
        if r.get("status") and r["status"] not in VALID_STATUS:
            res.err("risk %s has invalid status '%s'" % (rid, r["status"]))
        # severity must equal the deterministic computation
        try:
            _, expected = score_risks.compute_severity(r)
        except ValueError as exc:
            res.err(str(exc))
            continue
        if r.get("severity") and r["severity"] != expected:
            res.err(
                "risk %s severity '%s' != deterministic '%s' "
                "(re-run score_risks.py --write)"
                % (rid, r["severity"], expected)
            )


def check_treatments(register, res, today):
    """Phase 4: treatment + re-acceptance discipline; no overdue live reviews.

    Applies to every non-closed risk (open, mitigating, accepted) — a closed
    risk needs no live treatment. Every such risk must carry a valid treatment
    and a future review_date; an `accepted` status must use treatment `accept`
    with a rationale + sign-off."""
    risks = (register or {}).get("risks") or []
    for i, r in enumerate(risks):
        rid = r.get("id", "<index %d>" % i)
        status = r.get("status")
        if status == "closed":
            continue
        treatment = r.get("treatment")
        if not treatment:
            res.err("risk %s (status %s) has no treatment" % (rid, status))
        elif treatment not in VALID_TREATMENT:
            res.err("risk %s invalid treatment '%s'" % (rid, treatment))
        if status == "accepted" and treatment and treatment != "accept":
            res.err("risk %s status 'accepted' but treatment is '%s' "
                    "(should be 'accept')" % (rid, treatment))
        if not r.get("review_date"):
            res.err("risk %s has no review_date" % rid)
        else:
            rd = rl.parse_date(r.get("review_date"))
            if rd is None:
                res.err("risk %s review_date is not a valid date" % rid)
            elif rd < today:
                res.err(
                    "risk %s review_date %s is in the past (re-accept or "
                    "re-treat)" % (rid, r.get("review_date"))
                )
        if treatment == "accept":
            if not r.get("rationale"):
                res.err("accepted risk %s requires a rationale" % rid)
            if not r.get("accepted_by"):
                res.err("accepted risk %s requires accepted_by (sign-off)" % rid)


def check_ir_plan(text, res):
    """Phase 5: mandatory runbooks present, each with a real asset id + contact,
    and zero placeholders."""
    if text is None:
        res.err("ir-plan.md not found")
        return
    for heading in MANDATORY_RUNBOOKS:
        if heading not in text:
            res.err("ir-plan.md missing mandatory section '%s'" % heading)
    placeholders = sorted(set(m.group(0) for m in PLACEHOLDER_RE.finditer(text)))
    if placeholders:
        res.err("ir-plan.md still contains placeholders: %s"
                % ", ".join(placeholders))


def check_ir_references(text, register, res):
    """Each mandatory runbook references >=1 real asset id and >=1 contact."""
    if text is None:
        return
    assets = ((register or {}).get("inventory") or {}).get("assets") or []
    asset_ids = [str(a.get("id")) for a in assets if a.get("id")]
    sections = _split_sections(text)
    contact_re = re.compile(r"(@[\w.-]+|https?://|\+?\d[\d ()\-]{6,}|[\w.+-]+@[\w.-]+)")
    for heading in MANDATORY_RUNBOOKS:
        body = sections.get(heading, "")
        if not body:
            continue
        if asset_ids and not any(aid in body for aid in asset_ids):
            res.err("runbook '%s' references no real asset id from the inventory"
                    % heading)
        if not contact_re.search(body):
            res.err("runbook '%s' references no real contact" % heading)


def _split_sections(text):
    sections = {}
    current = None
    buf = []
    for line in text.split("\n"):
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(buf)
            current = line.strip()
            buf = []
        else:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf)
    return sections


def check_exec_summary(text, res):
    if text is None:
        res.err("exec-summary.md not found")
        return
    for needle in ("Top Risks", "Tier per Function", "Next review"):
        if needle not in text:
            res.warn("exec-summary.md missing expected section mentioning '%s'"
                     % needle)


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="Risk-register gate engine.")
    parser.add_argument("--dir", default="./risk", help="working dir (default ./risk)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--phase", type=int, choices=range(1, 8))
    group.add_argument("--all", action="store_true")
    parser.add_argument("--strict", action="store_true",
                        help="treat warnings as errors")
    args = parser.parse_args(argv)

    work = os.path.abspath(args.dir)
    if not os.path.isdir(work):
        sys.stderr.write("error: working dir not found: %s\n" % work)
        return 2

    today = datetime.date.today()
    res = Result()

    try:
        register, reg_path = load(work, "risk-register.yaml")
        scorecard, _ = load(work, "csf-scorecard.yaml")
        ir_text, _ = read_text(work, "ir-plan.md")
        exec_text, _ = read_text(work, "exec-summary.md")
    except ValueError as exc:
        sys.stderr.write("error: %s\n" % exc)
        # record the parse failure as a fail line for the relevant phase
        phase_label = "all" if args.all else "phase%d" % args.phase
        rl.ledger_append(work, phase=phase_label, gate="validate", result="fail",
                         details=str(exc))
        return 1

    phase = "all" if args.all else args.phase

    if args.all:
        check_inventory(register, res)
        check_scorecard(scorecard, res)
        check_risks_scored(register, res)
        check_treatments(register, res, today)
        check_ir_plan(ir_text, res)
        check_ir_references(ir_text, register, res)
        check_exec_summary(exec_text, res)
    elif phase == 1:
        check_inventory(register, res)
    elif phase == 2:
        check_scorecard(scorecard, res)
    elif phase == 3:
        check_risks_scored(register, res)
    elif phase == 4:
        check_risks_scored(register, res)
        check_treatments(register, res, today)
    elif phase == 5:
        check_ir_plan(ir_text, res)
        check_ir_references(ir_text, register, res)
    elif phase == 6:
        check_inventory(register, res)
        check_scorecard(scorecard, res)
        check_risks_scored(register, res)
        check_treatments(register, res, today)
        check_ir_plan(ir_text, res)
        check_ir_references(ir_text, register, res)
        check_exec_summary(exec_text, res)
    elif phase == 7:
        # Re-assessment: same as full validation, plus the zero-overdue invariant
        # is already covered by check_treatments (overdue review = error).
        check_inventory(register, res)
        check_scorecard(scorecard, res)
        check_risks_scored(register, res)
        check_treatments(register, res, today)
        check_ir_plan(ir_text, res)
        check_ir_references(ir_text, register, res)
        check_exec_summary(exec_text, res)

    passed = res.ok(args.strict)

    # Report
    if res.errors:
        print("FAIL — %d error(s):" % len(res.errors))
        for e in res.errors:
            print("  - %s" % e)
    if res.warnings:
        print("%d warning(s):" % len(res.warnings))
        for w in res.warnings:
            print("  ! %s" % w)
    if passed:
        print("PASS — %s" % (("phase %d" % args.phase) if not args.all else "all"))

    phase_label = "all" if args.all else "phase%d" % args.phase
    gate_label = "validate-all" if args.all else "phase%d" % args.phase
    rl.ledger_append(
        work, phase=phase_label, gate=gate_label,
        result="pass" if passed else "fail",
        details="%d errors, %d warnings" % (len(res.errors), len(res.warnings)),
        artifact_path=reg_path,
    )

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
