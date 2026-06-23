#!/usr/bin/env python3
# scaffold_artifacts.py — emit empty, schema-correct risk artifacts for Phase 1.
#
# PURPOSE
#   Create the working-dir artifact set so Phase 1 has valid files to fill:
#     risk-register.yaml, csf-scorecard.yaml, ir-plan.md, exec-summary.md,
#     an empty .risk-ledger.jsonl, and a prior/ snapshot dir.
#   The CSF scorecard is pre-populated with the full high-weight subcategory
#   skeleton (tier: null) drawn from references/csf-2.0-functions.md, so the
#   Phase-2 gate has the exact rows it requires.
#
# USAGE
#   scaffold_artifacts.py --dir ./risk [--force]
#     --dir    output working directory (default ./risk)
#     --force  allow writing into a non-empty directory (NOT the default;
#              without it the script refuses to clobber existing work)
#
# Notes: stdlib only (+ optional PyYAML via _risklib). No network, no secrets.
#   NON-destructive default: refuses to overwrite a non-empty dir unless --force.
#
# Exit codes: 0 created | 1 refused (non-empty dir without --force) / error.

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _risklib as rl  # noqa: E402

# High-weight CSF 2.0 subcategory skeleton (the solo-operator subset the Phase-2
# gate requires). target_tier is the default bar; tier is null until scored.
# Mirrors references/csf-2.0-functions.md §Subcategory catalog.
CSF_FUNCTIONS = [
    ("GV", "Govern", [
        ("GV.RM-01", "Risk management objectives are established and agreed", 3),
        ("GV.RR-01", "Cybersecurity roles & responsibilities are defined", 2),
        ("GV.SC-01", "Supply-chain / third-party risk is managed", 2),
        ("GV.PO-01", "A security policy is established and communicated", 2),
    ]),
    ("ID", "Identify", [
        ("ID.AM-01", "Hardware/software/service assets are inventoried", 3),
        ("ID.AM-05", "Assets are prioritized by criticality", 2),
        ("ID.RA-01", "Vulnerabilities in assets are identified", 3),
        ("ID.RA-05", "Threats, vulnerabilities, likelihoods, impacts inform risk", 2),
    ]),
    ("PR", "Protect", [
        ("PR.AA-01", "Identities & credentials are managed (MFA, least privilege)", 3),
        ("PR.AA-05", "Access permissions follow least privilege", 3),
        ("PR.DS-01", "Data-at-rest is protected (encryption)", 3),
        ("PR.DS-02", "Data-in-transit is protected (TLS)", 3),
        ("PR.PS-02", "Software is patched / dependencies updated", 2),
        ("PR.IR-01", "Networks & environments are protected", 2),
    ]),
    ("DE", "Detect", [
        ("DE.CM-01", "Networks & systems are monitored for adverse events", 2),
        ("DE.CM-09", "Computing hardware/software/runtime is monitored", 2),
        ("DE.AE-02", "Detected events are analyzed to understand activity", 2),
    ]),
    ("RS", "Respond", [
        ("RS.MA-01", "An incident-response plan is executed when needed", 3),
        ("RS.MA-02", "Incidents are triaged and categorized", 2),
        ("RS.CO-02", "Internal/external stakeholders are notified per plan", 2),
        ("RS.AN-03", "Forensics / root-cause analysis is performed", 2),
    ]),
    ("RC", "Recover", [
        ("RC.RP-01", "Backups exist and recovery is executed", 3),
        ("RC.RP-03", "Backup integrity is verified before restoration", 2),
        ("RC.CO-03", "Recovery activities are communicated to stakeholders", 2),
    ]),
]


def build_register():
    return {
        "schema_version": rl.SCHEMA_VERSION,
        "meta": {
            "version": 1,
            "generated_at": rl.utc_now_iso(),
            "working_dir": None,
        },
        "inventory": {"assets": []},
        "risks": [],
    }


def build_scorecard():
    functions = []
    for fid, fname, subs in CSF_FUNCTIONS:
        functions.append({
            "id": fid,
            "name": fname,
            "subcategories": [
                {
                    "id": sid,
                    "question": question,
                    "high_weight": True,
                    "target_tier": target,
                    "tier": None,
                    "basis": None,
                    "note": None,
                }
                for sid, question, target in subs
            ],
        })
    return {
        "schema_version": rl.SCHEMA_VERSION,
        "meta": {"generated_at": rl.utc_now_iso()},
        "functions": functions,
    }


IR_PLAN_TEMPLATE = """# Incident-Response Plan

> Replace every bracketed placeholder and `TODO` with a real value before the
> Phase-5 gate. Runbooks must reference real asset ids from the inventory and
> real contacts (no `example.com`, `<placeholder>`, or `TODO`).

## Severity Tiers

| Tier | Definition | Target response |
|------|------------|-----------------|
| SEV1 | TODO confirmed breach / data loss / full outage | TODO |
| SEV2 | TODO degraded service / suspected compromise | TODO |
| SEV3 | TODO low-impact, contained | TODO |

## Escalation Tree

- Incident lead: TODO (name + contact)
- Communications: TODO
- Legal / notification: TODO
- Hosting / registrar / key vendor contacts: TODO

## Notification Clock

| Breach type | Who must be told | Within |
|-------------|------------------|--------|
| TODO | TODO | TODO |

First step always: preserve evidence — do NOT delete logs.

## Runbook: Data Exposure

1. Detect — TODO (reference asset id)
2. Contain — TODO
3. Eradicate — TODO
4. Recover — TODO
5. Notify — TODO
6. Post-mortem — TODO

## Runbook: Account Compromise

1. Detect — TODO (reference asset id)
2. Contain — revoke sessions / rotate credentials — TODO
3. Eradicate — TODO
4. Recover — TODO
5. Notify — TODO
6. Post-mortem — TODO
"""

EXEC_SUMMARY_TEMPLATE = """# Risk Program — Executive Summary

_Generated by risk-register-csf. Regenerated each cycle._

## Top Risks

| Rank | ID | Severity | Title | Owner | Treatment | Review date |
|------|----|----------|-------|-------|-----------|-------------|
| _none yet_ | | | | | | |

## CSF 2.0 Tier per Function

GV: - | ID: - | PR: - | DE: - | RS: - | RC: -

## Counts

- Open: 0
- Accepted: 0
- Overdue reviews: 0

## Next review date

TODO
"""


def dir_is_empty(path):
    if not os.path.isdir(path):
        return True
    entries = [e for e in os.listdir(path) if e != rl.LEDGER_NAME]
    return len(entries) == 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Scaffold empty, schema-correct risk artifacts."
    )
    parser.add_argument("--dir", default="./risk", help="output dir (default ./risk)")
    parser.add_argument("--force", action="store_true",
                        help="write into a non-empty directory")
    args = parser.parse_args(argv)

    work = os.path.abspath(args.dir)

    if os.path.isdir(work) and not dir_is_empty(work) and not args.force:
        sys.stderr.write(
            "refusing to scaffold into non-empty dir %s (use --force to override)\n"
            % work
        )
        return 1

    os.makedirs(work, exist_ok=True)
    os.makedirs(os.path.join(work, "prior"), exist_ok=True)

    register = build_register()
    register["meta"]["working_dir"] = work

    reg_path = os.path.join(work, "risk-register.yaml")
    score_path = os.path.join(work, "csf-scorecard.yaml")
    ir_path = os.path.join(work, "ir-plan.md")
    exec_path = os.path.join(work, "exec-summary.md")

    rl.dump_yaml(register, reg_path)
    rl.dump_yaml(build_scorecard(), score_path)
    with open(ir_path, "w", encoding="utf-8") as fh:
        fh.write(IR_PLAN_TEMPLATE)
    with open(exec_path, "w", encoding="utf-8") as fh:
        fh.write(EXEC_SUMMARY_TEMPLATE)

    # Ensure an (empty-able) ledger exists, then record the scaffold event.
    ledger = rl.ledger_path(work)
    if not os.path.exists(ledger):
        open(ledger, "a", encoding="utf-8").close()

    rl.ledger_append(work, phase="phase0", gate="scaffold", result="pass",
                     details="scaffolded artifact set", artifact_path=reg_path)

    print("scaffolded artifacts in %s:" % work)
    for p in (reg_path, score_path, ir_path, exec_path, ledger):
        print("  %s" % os.path.basename(p))
    print("  prior/  (snapshot dir for Phase 7)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
