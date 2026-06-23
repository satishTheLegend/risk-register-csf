#!/usr/bin/env python3
# _risklib.py — shared helpers for the risk-register-csf scripts.
#
# PURPOSE
#   Common, dependency-light primitives used by scaffold/score/validate/inventory/
#   diff: YAML load+dump (PyYAML if present, minimal stdlib fallback otherwise),
#   sha256 hashing, and the append-only ledger writer. Keeping these in one place
#   guarantees every script agrees on the ledger line shape and the file format.
#
# USAGE
#   Imported as a module by the sibling scripts; not run directly.
#     import _risklib as rl
#     data = rl.load_yaml(path); rl.dump_yaml(data, path)
#     rl.ledger_append(dir, phase=..., gate=..., result=..., details=..., artifact_path=...)
#
# Notes: stdlib only beyond optional PyYAML. No network, no secrets. The ledger is
#   append-only (mode "a"); callers must never rewrite it.

import datetime
import hashlib
import json
import os

LEDGER_NAME = ".risk-ledger.jsonl"
SCHEMA_VERSION = 1

# ---------------------------------------------------------------------------
# YAML: prefer PyYAML; otherwise use a deliberately small fallback that covers
# exactly the shapes these artifacts use (nested maps, lists of maps, scalars).
# ---------------------------------------------------------------------------
try:
    import yaml  # type: ignore

    HAVE_YAML = True
except Exception:  # noqa: BLE001
    yaml = None
    HAVE_YAML = False


def load_yaml(path):
    """Parse a YAML file into Python objects."""
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    if HAVE_YAML:
        return yaml.safe_load(text)
    return _fallback_parse(text)


def dump_yaml(data, path):
    """Serialize Python objects to a YAML file (block style, stable key order)."""
    if HAVE_YAML:
        with open(path, "w", encoding="utf-8") as fh:
            yaml.safe_dump(data, fh, default_flow_style=False, sort_keys=False,
                           allow_unicode=True)
        return
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_fallback_dump(data))


# --- minimal fallback parser/dumper ----------------------------------------
def _coerce(scalar):
    s = scalar.strip()
    if s == "" or s in ("~", "null", "Null", "NULL"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if (s.startswith('"') and s.endswith('"')) or (
        s.startswith("'") and s.endswith("'")
    ):
        return s[1:-1]
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _fallback_parse(text):
    """Very small YAML subset parser (indent-based maps/lists of scalars+maps)."""
    lines = [ln.rstrip("\n") for ln in text.split("\n")]

    def indent_of(ln):
        return len(ln) - len(ln.lstrip(" "))

    pos = [0]

    def parse_block(min_indent):
        items_list = None
        items_map = None
        while pos[0] < len(lines):
            raw = lines[pos[0]]
            if raw.strip() == "" or raw.lstrip().startswith("#"):
                pos[0] += 1
                continue
            ind = indent_of(raw)
            if ind < min_indent:
                break
            body = raw.strip()
            if body.startswith("- "):
                if items_map is not None:
                    break
                items_list = items_list if items_list is not None else []
                rest = body[2:]
                if ":" in rest and not rest.strip().startswith("#"):
                    # inline first key of a list-item map
                    pos[0] += 1
                    submap = {}
                    k, _, v = rest.partition(":")
                    submap[k.strip()] = _coerce(v) if v.strip() else None
                    # continuation keys are indented past the dash
                    cont = parse_block(ind + 2)
                    if isinstance(cont, dict):
                        submap.update(cont)
                    items_list.append(submap)
                else:
                    pos[0] += 1
                    items_list.append(_coerce(rest))
            else:
                if items_list is not None:
                    break
                items_map = items_map if items_map is not None else {}
                key, _, val = body.partition(":")
                key = key.strip()
                val = val.strip()
                pos[0] += 1
                if val == "":
                    child = parse_block(ind + 1)
                    items_map[key] = child if child is not None else None
                else:
                    items_map[key] = _coerce(val)
        if items_list is not None:
            return items_list
        return items_map

    result = parse_block(0)
    return result if result is not None else {}


def _fallback_dump(data, indent=0):
    pad = "  " * indent
    out = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, (dict, list)) and v:
                out.append("%s%s:" % (pad, k))
                out.append(_fallback_dump(v, indent + 1))
            else:
                out.append("%s%s: %s" % (pad, k, _scalar(v)))
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                first = True
                for k, v in item.items():
                    prefix = "%s- " % pad if first else "%s  " % pad
                    first = False
                    if isinstance(v, (dict, list)) and v:
                        out.append("%s%s:" % (prefix, k))
                        out.append(_fallback_dump(v, indent + 2))
                    else:
                        out.append("%s%s: %s" % (prefix, k, _scalar(v)))
            else:
                out.append("%s- %s" % (pad, _scalar(item)))
    else:
        out.append("%s%s" % (pad, _scalar(data)))
    return "\n".join([ln for ln in out if ln != ""])


def _scalar(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    if s == "" or any(c in s for c in ":#") or s.strip() != s:
        return '"%s"' % s.replace('"', '\\"')
    return s


# ---------------------------------------------------------------------------
# Hashing + ledger
# ---------------------------------------------------------------------------
def sha256_file(path):
    """Return the hex sha256 of a file, or None if it does not exist."""
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now_iso():
    """ISO-8601 UTC timestamp (seconds resolution, Z suffix)."""
    return datetime.datetime.now(datetime.timezone.utc).replace(
        microsecond=0
    ).isoformat().replace("+00:00", "Z")


def ledger_path(work_dir):
    return os.path.join(work_dir, LEDGER_NAME)


def ledger_append(work_dir, phase, gate, result, details="", artifact_path=None):
    """Append one event line to the append-only ledger. Scripts only."""
    if result not in ("pass", "fail"):
        raise ValueError("ledger result must be 'pass' or 'fail'")
    artifact_sha = sha256_file(artifact_path) if artifact_path else None
    line = {
        "ts": utc_now_iso(),
        "phase": phase,
        "gate": gate,
        "result": result,
        "details": details,
        "artifact_sha256": artifact_sha,
    }
    path = ledger_path(work_dir)
    os.makedirs(work_dir, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, sort_keys=True) + "\n")
    return line


def ledger_read(work_dir):
    """Return the list of ledger event dicts (empty if none)."""
    path = ledger_path(work_dir)
    if not os.path.isfile(path):
        return []
    events = []
    with open(path, "r", encoding="utf-8") as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw:
                continue
            try:
                events.append(json.loads(raw))
            except ValueError:
                continue
    return events


def has_pass(work_dir, phase):
    """True if a 'pass' ledger line exists for the given phase id."""
    return any(
        e.get("phase") == phase and e.get("result") == "pass"
        for e in ledger_read(work_dir)
    )


def parse_date(value):
    """Parse an ISO date (YYYY-MM-DD or full ISO) to a date object, or None."""
    if not value:
        return None
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # last resort: leading 10 chars
    try:
        return datetime.datetime.strptime(s[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
