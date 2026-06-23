#!/usr/bin/env python3
# inventory_assets.py — static repo scan to seed the asset inventory (Phase 1).
#
# PURPOSE
#   Read-only scan of a repo / IaC / dependency manifests to surface candidate
#   assets and exposures: secret-shaped strings (REDACTED), datastore clients in
#   manifests, PII-ish field names, exposed ports in docker-compose / Terraform /
#   k8s, and the manifests themselves. Merges candidates into inventory.assets[]
#   so the operator can accept/edit them. Degrades to interview-only (empty) when
#   nothing is found — degradation is NOT failure.
#
# USAGE
#   inventory_assets.py --repo <path> [--out ./risk/risk-register.yaml] [--report]
#     --repo    path to scan (default .)
#     --out     risk-register.yaml to merge assets into (optional; report-only if omitted)
#     --report  print a human-readable findings report to stdout
#
# SECURITY: never prints secret VALUES — only file:line + a redacted match. Never
#   writes outside --out. No network, no credentials, no telemetry.
#
# Exit codes: 0 always on a clean scan (even when empty). 1 only on a real error
#   (e.g. unreadable --out / parse failure).

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _risklib as rl  # noqa: E402

# --- detection patterns (signals, not exhaustive) ---------------------------
SECRET_PATTERNS = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("generic_password", re.compile(r"(?i)(password|passwd|pwd)\s*[=:]\s*\S{4,}")),
    ("generic_secret", re.compile(r"(?i)(secret|api[_-]?key|token)\s*[=:]\s*\S{8,}")),
    ("slack_token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("bearer_token", re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{16,}")),
]

# Datastore / client signals keyed on manifest dependency names.
DB_CLIENTS = {
    "pg": "postgres", "psycopg2": "postgres", "postgres": "postgres",
    "mysql": "mysql", "mysql2": "mysql", "pymysql": "mysql",
    "mongodb": "mongodb", "mongoose": "mongodb", "pymongo": "mongodb",
    "redis": "redis", "ioredis": "redis",
    "sqlite3": "sqlite", "better-sqlite3": "sqlite",
    "boto3": "aws", "aws-sdk": "aws",
    "elasticsearch": "elasticsearch",
}

PII_FIELDS = re.compile(
    r"\b(email|e_mail|ssn|social_security|dob|date_of_birth|phone|"
    r"address|first_name|last_name|full_name|credit_card|card_number|"
    r"passport|national_id)\b",
    re.IGNORECASE,
)

PORT_RE = re.compile(r"(\d{2,5})\s*:\s*(\d{2,5})")  # docker-compose host:container

MANIFESTS = {
    "package.json": "npm",
    "requirements.txt": "pip",
    "go.mod": "gomod",
    "Cargo.toml": "cargo",
    "pom.xml": "maven",
    "Gemfile": "bundler",
    "composer.json": "composer",
}

IAC_FILES_RE = re.compile(r"(docker-compose\.ya?ml|\.tf$|\.tfvars$|"
                          r"(deployment|service|ingress)\.ya?ml)$", re.IGNORECASE)

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv",
             "venv", "__pycache__", ".terraform", "target", ".next"}

MAX_FILE_BYTES = 2 * 1024 * 1024  # skip large/binary files


def redact(match_text):
    """Return a length-preserving redacted form (no secret value leaks)."""
    if len(match_text) <= 8:
        return match_text[:2] + "***"
    return match_text[:4] + "***REDACTED***" + match_text[-2:]


def is_probably_text(path):
    try:
        with open(path, "rb") as fh:
            chunk = fh.read(4096)
        return b"\x00" not in chunk
    except OSError:
        return False


def walk_files(repo):
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            yield os.path.join(root, name), name


def scan(repo):
    findings = {"secrets": [], "datastores": {}, "pii": [], "ports": [],
                "manifests": [], "iac": []}
    for path, name in walk_files(repo):
        rel = os.path.relpath(path, repo)
        if name in MANIFESTS:
            findings["manifests"].append((rel, MANIFESTS[name]))
        if IAC_FILES_RE.search(name):
            findings["iac"].append(rel)
        try:
            if os.path.getsize(path) > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        if not is_probably_text(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            for label, pat in SECRET_PATTERNS:
                m = pat.search(line)
                if m:
                    findings["secrets"].append(
                        (rel, lineno, label, redact(m.group(0)))
                    )
            if PII_FIELDS.search(line):
                findings["pii"].append((rel, lineno))
            if name in MANIFESTS or name == "go.mod":
                low = line.lower()
                for dep, kind in DB_CLIENTS.items():
                    if re.search(r"[\"'/\s]%s[\"'@\s:]" % re.escape(dep), low) or \
                       re.search(r"\b%s\b" % re.escape(dep), low):
                        findings["datastores"].setdefault(kind, set()).add(rel)
            if IAC_FILES_RE.search(name):
                for pm in PORT_RE.finditer(line):
                    findings["ports"].append((rel, lineno, pm.group(1), pm.group(2)))
    return findings


def candidate_assets(findings, repo_name):
    """Translate findings into inventory.assets[] candidate dicts."""
    assets = []
    seen = set()

    def add(aid, atype, classification, exposure, notes):
        if aid in seen:
            return
        seen.add(aid)
        assets.append({
            "id": aid, "type": atype, "data_classification": classification,
            "exposure": exposure, "notes": notes, "source": "inventory-scan",
        })

    if findings["secrets"]:
        locs = "; ".join("%s:%d (%s)" % (f, ln, lbl)
                         for f, ln, lbl, _ in findings["secrets"][:5])
        add("secret-material", "secret", "confidential", "internal",
            "secret-shaped strings detected (redacted): %s" % locs)
    for kind, files in sorted(findings["datastores"].items()):
        add("datastore-%s" % kind, "datastore", "confidential", "internal",
            "client referenced in %s" % ", ".join(sorted(files)))
    if findings["pii"]:
        files = sorted({f for f, _ in findings["pii"]})
        add("data-pii", "datastore", "PII", "internal",
            "PII-shaped field names in %s" % ", ".join(files[:5]))
    if findings["ports"]:
        for f, ln, host, container in findings["ports"][:10]:
            add("port-%s" % host, "endpoint", "internal", "internet-facing",
                "exposed port %s->%s in %s:%d" % (host, container, f, ln))
    for rel, tool in findings["manifests"]:
        add("deps-%s" % tool, "third-party-processor", "internal", "internal",
            "dependency manifest %s (%s)" % (rel, tool))
    return assets


def merge_into_register(out_path, new_assets):
    register = rl.load_yaml(out_path)
    if not isinstance(register, dict):
        raise ValueError("register root must be a mapping")
    register.setdefault("inventory", {}).setdefault("assets", [])
    existing_ids = {a.get("id") for a in register["inventory"]["assets"]}
    added = 0
    for a in new_assets:
        if a["id"] not in existing_ids:
            register["inventory"]["assets"].append(a)
            existing_ids.add(a["id"])
            added += 1
    rl.dump_yaml(register, out_path)
    return added


def print_report(findings, candidates):
    print("=== inventory scan findings ===")
    print("secrets (redacted):   %d" % len(findings["secrets"]))
    for f, ln, lbl, red in findings["secrets"]:
        print("  %s:%d  %s  %s" % (f, ln, lbl, red))
    print("datastores:           %d kinds" % len(findings["datastores"]))
    for kind, files in sorted(findings["datastores"].items()):
        print("  %s  <- %s" % (kind, ", ".join(sorted(files))))
    print("pii field hits:       %d" % len(findings["pii"]))
    print("exposed ports:        %d" % len(findings["ports"]))
    for f, ln, host, container in findings["ports"]:
        print("  %s:%d  %s->%s" % (f, ln, host, container))
    print("dependency manifests: %d" % len(findings["manifests"]))
    print("iac files:            %d" % len(findings["iac"]))
    print("--- candidate assets: %d ---" % len(candidates))
    for a in candidates:
        print("  [%s] %s  class=%s exposure=%s"
              % (a["type"], a["id"], a["data_classification"], a["exposure"]))
    if not candidates:
        print("  (none — degrade to the structured interview; this is not a failure)")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Static asset-inventory scanner.")
    parser.add_argument("--repo", default=".", help="path to scan (default .)")
    parser.add_argument("--out", help="risk-register.yaml to merge assets into")
    parser.add_argument("--report", action="store_true",
                        help="print findings report")
    args = parser.parse_args(argv)

    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        sys.stderr.write("error: repo path not found: %s\n" % repo)
        return 1

    findings = scan(repo)
    # normalize datastore sets -> for reporting determinism
    candidates = candidate_assets(findings, os.path.basename(repo.rstrip("/")))

    if args.report or not args.out:
        print_report(findings, candidates)

    if args.out:
        out_path = os.path.abspath(args.out)
        if not os.path.isfile(out_path):
            sys.stderr.write(
                "error: --out %s does not exist (run scaffold_artifacts.py first)\n"
                % out_path
            )
            return 1
        try:
            added = merge_into_register(out_path, candidates)
        except (ValueError, OSError) as exc:
            sys.stderr.write("error: could not merge into register: %s\n" % exc)
            return 1
        work = os.path.dirname(out_path)
        rl.ledger_append(
            work, phase="phase1", gate="inventory", result="pass",
            details="merged %d candidate assets (%d findings)"
            % (added, len(findings["secrets"])),
            artifact_path=out_path,
        )
        print("merged %d new candidate asset(s) into %s" % (added, out_path))

    return 0


if __name__ == "__main__":
    sys.exit(main())
