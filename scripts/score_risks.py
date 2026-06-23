#!/usr/bin/env python3
# score_risks.py — deterministic likelihood x impact -> severity engine + ranker.
#
# PURPOSE
#   Single source of truth for risk severity (mirrors references/risk-scoring.md
#   §Severity matrix). Same inputs -> identical severity + identical ranked order
#   every run (stable tie-break). Backs Phase 3 of risk-register-csf.
#
# USAGE
#   score_risks.py --in ./risk/risk-register.yaml [--write] [--top N] [--json]
#     --in     path to risk-register.yaml (reads risks[].likelihood / .impact)
#     --write  write the computed `severity` back into the register (in place)
#     --top N  print the ranked top-N risks (default 8)
#     --json   emit the ranked list as JSON instead of a text table
#
# CONTRACT (shared with validate_register.py)
#   score = likelihood * impact, both integers 1..5
#   band:  1-4 Low | 5-9 Medium | 10-14 High | 15-25 Critical
#   rank:  severity-rank desc, impact desc, likelihood desc, id asc  (stable)
#
# Notes: stdlib only (uses PyYAML if importable, else a minimal YAML fallback).
#   No network, no secrets, no randomness, no clock dependence in the ranking.
#   Read-only unless --write is passed (no destructive default).
#
# Exit codes: 0 success | 1 input/validation error.

import argparse
import os
import sys

# --- shared library import (sibling _risklib.py) -----------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _risklib as rl  # noqa: E402


SEVERITY_ORDER = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}


def band(score):
    """Map a numeric L*I score to a severity band. Single source of truth."""
    if score <= 4:
        return "Low"
    if score <= 9:
        return "Medium"
    if score <= 14:
        return "High"
    return "Critical"


def compute_severity(risk):
    """Return (score, band) for a risk dict, or raise ValueError on bad input."""
    likelihood = risk.get("likelihood")
    impact = risk.get("impact")
    if not isinstance(likelihood, int) or not isinstance(impact, int):
        raise ValueError(
            "risk %r: likelihood and impact must be integers 1..5"
            % risk.get("id", "<no-id>")
        )
    if not (1 <= likelihood <= 5) or not (1 <= impact <= 5):
        raise ValueError(
            "risk %r: likelihood/impact out of range 1..5" % risk.get("id", "<no-id>")
        )
    score = likelihood * impact
    return score, band(score)


def rank_key(risk):
    """Deterministic, reproducible sort key. Severity desc, impact desc,
    likelihood desc, id asc. Tuple negation gives descending for the numerics."""
    sev = SEVERITY_ORDER.get(risk.get("severity", "Low"), 0)
    return (
        -sev,
        -int(risk.get("impact") or 0),
        -int(risk.get("likelihood") or 0),
        str(risk.get("id", "")),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Deterministic risk scorer + ranker.")
    parser.add_argument("--in", dest="infile", required=True,
                        help="path to risk-register.yaml")
    parser.add_argument("--write", action="store_true",
                        help="write computed severity back into the register")
    parser.add_argument("--top", type=int, default=8,
                        help="print ranked top-N (default 8)")
    parser.add_argument("--json", action="store_true",
                        help="emit ranked list as JSON")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.infile):
        sys.stderr.write("error: register not found: %s\n" % args.infile)
        return 1

    try:
        register = rl.load_yaml(args.infile)
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write("error: could not parse YAML %s: %s\n" % (args.infile, exc))
        return 1

    if not isinstance(register, dict):
        sys.stderr.write("error: register root must be a mapping\n")
        return 1

    risks = register.get("risks") or []
    if not isinstance(risks, list):
        sys.stderr.write("error: register.risks must be a list\n")
        return 1

    # Compute severity deterministically.
    try:
        for risk in risks:
            score, sev = compute_severity(risk)
            risk["score"] = score
            risk["severity"] = sev
    except ValueError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 1

    ranked = sorted(risks, key=rank_key)
    top = ranked[: args.top] if args.top > 0 else ranked

    if args.write:
        register["risks"] = risks
        rl.dump_yaml(register, args.infile)
        rl.ledger_append(
            os.path.dirname(os.path.abspath(args.infile)),
            phase="phase3", gate="score", result="pass",
            details="scored %d risks" % len(risks),
            artifact_path=args.infile,
        )

    if args.json:
        import json
        rows = [
            {
                "id": r.get("id"),
                "title": r.get("title"),
                "likelihood": r.get("likelihood"),
                "impact": r.get("impact"),
                "score": r.get("score"),
                "severity": r.get("severity"),
            }
            for r in top
        ]
        print(json.dumps(rows, indent=2, sort_keys=True))
    else:
        # Byte-stable text ranking block (no clock, no locale-sensitive output).
        print("RANK  ID            SEV       L  I  SCORE  TITLE")
        for i, r in enumerate(top, 1):
            print(
                "%-4d  %-12s  %-8s  %d  %d  %-5d  %s"
                % (
                    i,
                    str(r.get("id", ""))[:12],
                    r.get("severity", ""),
                    int(r.get("likelihood") or 0),
                    int(r.get("impact") or 0),
                    int(r.get("score") or 0),
                    str(r.get("title", "")),
                )
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
