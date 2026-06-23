# Artifact Schemas — the machine-checkable contracts

This file is the **single source of truth** for the on-disk shape of every artifact this skill
produces. Three consumers agree on exactly these contracts:

1. **`scaffold_artifacts.py`** — emits empty files that already satisfy these schemas.
2. **You (the model)** — fill the files without inventing fields or renaming keys.
3. **`validate_register.py`** — the gate engine; it implements *exactly* the validation rules below
   and decides pass/fail by exit code. If a rule here and the validator ever disagree, the validator
   is authoritative and this file is the bug.

**Format conventions used throughout:**

- All YAML keys are `snake_case`. String enums are lowercase **except `severity`**, which
  `score_risks.py` emits Capitalized (`Low`/`Medium`/`High`/`Critical`) — `validate_register.py`
  compares it by exact string, so the casing is load-bearing.
- Timestamps are ISO-8601 UTC with a trailing `Z`: `2026-06-23T14:05:00Z`. Dates (no time) are
  `YYYY-MM-DD`. The validator parses both; a date is treated as `T00:00:00Z`.
- `null` means "not yet filled". For most required fields `null` is a **FAIL**; the exceptions are
  called out per field (e.g. an accepted risk's `rationale` is required, but a closed risk's is not).
- Field tables use **R** = required (FAIL if missing/null when the rule applies), **O** = optional,
  **C** = conditionally required (rule stated).
- `schema_version` for this generation is **`1`**. See §8 for the forward-compat rule.

---

## 1. Directory layout

The working dir (default `./risk/`, overridable via `--dir`) holds:

```
risk/
├── risk-register.yaml        # asset inventory + every risk (the register)
├── csf-scorecard.yaml        # NIST CSF 2.0 self-assessment
├── ir-plan.md                # runnable incident-response playbook
├── exec-summary.md           # one-page rollup (top-8, CSF tiers, counts, next review)
├── .risk-ledger.jsonl        # append-only gate-event ledger (scripts write; never hand-edit)
└── prior/                    # snapshot of the LAST accepted cycle, for diff_assessment.py
    ├── risk-register.yaml
    ├── csf-scorecard.yaml
    ├── ir-plan.md
    └── exec-summary.md
```

Rules:

- `prior/` is created by the re-run flow (snapshot current → `prior/` *before* mutating current).
  `diff_assessment.py --prior ./risk/prior/ --current ./risk/` reads both. On a first run `prior/`
  is absent and Phase 7 does not apply.
- `.risk-ledger.jsonl` is **never** copied into `prior/` — the ledger is one continuous append-only
  history across all cycles, not per-snapshot.
- The validator refuses to run if `risk-register.yaml` or `csf-scorecard.yaml` is absent or not
  valid YAML (it cannot validate what it cannot parse); it reports `MISSING`/`UNPARSEABLE` and
  exits 1.

---

## 2. `risk-register.yaml`

The register has three top-level keys: `meta`, `inventory`, `risks`.

### 2.1 Skeleton

```yaml
schema_version: 1
meta:
  artifact: risk-register
  generated_at: "2026-06-23T14:05:00Z"
  updated_at: "2026-06-23T14:05:00Z"
  working_dir: "./risk"
  cycle: 1                         # increments each completed re-assessment (Phase 7)
inventory:
  assets:
    - id: asset-db-primary
      type: datastore
      data_classification: pii
      exposure: internal
      owner: alex@firm.dev
      notes: "Postgres 16, holds users table (email, hashed pw, billing_id)."
      related_csf: [ID.AM-01, PR.DS-01]
risks:
  - id: risk-0001
    title: "Primary DB reachable from public internet via misconfigured SG"
    related_csf: [PR.AA-01, DE.CM-01]
    asset_refs: [asset-db-primary]
    owner: alex@firm.dev
    likelihood: 3
    impact: 5
    severity: Critical           # DERIVED — must equal score_risks.py output (Capitalized)
    score: 15                     # DERIVED — likelihood * impact (3*5=15 -> Critical)
    status: open
    treatment: mitigate
    target_state: "DB in private subnet; SG allows app tier only; verified by Phase-2 re-score."
    rationale: null               # required only when treatment == accept
    accepted_by: null             # required only when treatment == accept
    review_date: "2026-09-21"     # required when status != closed
    created_at: "2026-06-23T14:05:00Z"
    updated_at: "2026-06-23T14:05:00Z"
    source: interview             # interview | inventory-scan | threat-model-studio | csf-gap
```

### 2.2 `meta` fields

`meta` is **informational** — `validate_register.py` does not read or enforce any `meta` field
(no gate fails on a missing/odd `meta`). `scaffold_artifacts.py` emits exactly
`meta: {version: 1, generated_at, working_dir}`. The keys below are the recommended fuller set you
may carry; treat them as convention, not validator-checked contract.

| key | R/O | type | rule |
|---|---|---|---|
| `version` | O | int | emitted by `scaffold_artifacts.py` (the artifact's own revision counter) |
| `generated_at` | O | timestamp | set by `scaffold_artifacts.py` |
| `working_dir` | O | string | absolute path, written by `scaffold_artifacts.py` |
| `artifact` / `updated_at` / `cycle` | O | — | optional extra bookkeeping you may add; not validated |

### 2.3 `inventory.assets[]` fields

`inventory.assets` must be a **non-empty** list to pass the Phase-1 gate.

The Phase-1 gate (`check_inventory`) enforces only that **each asset has a non-empty `type`,
`data_classification`, and `exposure`**. It does **not** validate the asset `id` format or check that
`type`/`data_classification`/`exposure` are drawn from the enums below — those are authoring
conventions, not gate rules. (`inventory_assets.py` seeds ids like `datastore-postgres`,
`secret-material`, `port-5432`, `deps-pip` — note: no `asset-` prefix — so do not assume an
`asset-` regex is enforced.)

| key | R/O | type / enum | rule |
|---|---|---|---|
| `id` | R | string, unique within the file | convention: short kebab id (e.g. `asset-db-primary` or the scanner's `datastore-postgres`); format **not** regex-enforced |
| `type` | R | enum below (non-empty; value **not** enum-checked) | one value |
| `data_classification` | R | enum below (non-empty; value **not** enum-checked) | the most sensitive class the asset touches |
| `exposure` | R | `internet-facing` \| `internal` \| `local` (non-empty; value **not** enum-checked) | reachability |
| `owner` | O | string | email/handle; defaults inherited by risks if unset |
| `notes` | O | string | free text; what it is, what data it holds |
| `related_csf` | O | list of CSF ids | links the asset to subcategories it bears on |

**`type` enum (kebab-case):** `service`, `datastore`, `secret`, `third-party-processor`, `endpoint`,
`domain-cert`, `pipeline`, `device`. (`pipeline` = CI/CD or build system; `device` = a laptop/host.)
`inventory_assets.py` emits `secret`, `datastore`, `endpoint`, and `third-party-processor`. Use the
same kebab-case form in `csf-2.0-functions.md` §4.1.

**`data_classification` enum (most-sensitive-wins):** `public`, `internal`, `confidential`, `pii`,
`regulated`. (The value is not enum-checked by the validator. Note `inventory_assets.py` writes the
PII-candidate asset with `data_classification: PII` in uppercase; normalize it to lowercase `pii`
when you accept the asset if you want consistent casing.) A one-line test for each:

| class | test |
|---|---|
| `public` | already published; no harm if leaked |
| `internal` | non-public business data; mild harm if leaked (config, internal docs) |
| `confidential` | trade secret / source / customer-confidential; material harm if leaked |
| `pii` | identifies a natural person (email, name, IP+activity, device id) |
| `regulated` | PII under a specific regime (health, payment-card, biometric, minors) |

### 2.4 `risks[]` fields

| key | R/O | type / enum | validation rule |
|---|---|---|---|
| `id` | R | string `^risk-\d{4}$` | unique within the file; never renumbered |
| `title` | R | string, non-empty | one line, specific (not "security") |
| `related_csf` | O | list of CSF ids | each id must exist in `csf-scorecard.yaml` (cross-check) |
| `asset_refs` | O | list of asset ids | each must exist in `inventory.assets[]` |
| `owner` | R | string, non-empty | a person/handle; FAIL if null/empty — **no orphan risk** |
| `likelihood` | R | int 1–5 | per `risk-scoring.md` rubric |
| `impact` | R | int 1–5 | per `risk-scoring.md` rubric (max across dimensions) |
| `score` | O | int | DERIVED = `likelihood * impact`; written by `score_risks.py --write`. Not in the validator's required-field set, but you should let the scorer fill it |
| `severity` | R | `Low`\|`Medium`\|`High`\|`Critical` (Capitalized) | DERIVED; the validator recomputes via `score_risks.py` and FAILs on any exact-string mismatch (§2.5) |
| `status` | R | `open`\|`mitigating`\|`accepted`\|`closed` | lifecycle state |
| `treatment` | C | `mitigate`\|`accept`\|`transfer`\|`avoid` | R unless `status == closed`; FAIL if null on an open risk |
| `target_state` | C | string | R when `treatment == mitigate`; the end-state that closes the risk |
| `rationale` | C | string | **R when `treatment == accept`**; why accepting is justified |
| `accepted_by` | C | string | **R when `treatment == accept`**; the sign-off handle |
| `review_date` | C | date | **R when `status != closed`**; FAIL if in the past on an open/accepted/mitigating risk |
| `created_at` | O | timestamp | recommended bookkeeping; **not** in the validator's required set |
| `updated_at` | O | timestamp | recommended bookkeeping; **not** in the validator's required set |
| `source` | O | enum | `interview`\|`inventory-scan`\|`threat-model-studio`\|`csf-gap`\|`operator` |

> **Validator-required risk fields (exact set in `validate_register.py`):** `id`, `title`, `owner`,
> `likelihood`, `impact`, `severity`, `status`. Everything else above is conditionally required by a
> rule (treatment/accept/review_date) or optional. `score`, `created_at`, `updated_at` are **not**
> checked for presence (a risk with a correct `severity` but no `score` still passes Phase 3).

**Status × treatment legality.** The validator enforces exactly two combo rules: (a) every
non-`closed` risk must have a `treatment` in `{mitigate, accept, transfer, avoid}`; (b) a risk with
`status: accepted` must use `treatment: accept`. The "recommended" column below is authoring
guidance the validator does **not** enforce (e.g. it does not require `target_state`, and it does not
forbid `treatment: accept` on an `open` risk).

| status | enforced rule | recommended treatment(s) | notes |
|---|---|---|---|
| `open` | treatment R (any of the four); `review_date` R | mitigate / accept / transfer / avoid | — |
| `mitigating` | treatment R (any of the four); `review_date` R | mitigate | actively working the fix; set a `target_state` by convention |
| `accepted` | treatment **must be** `accept`; `rationale` + `accepted_by` + `review_date` all R | accept | — |
| `closed` | no treatment/review_date required | any or null | resolved; not counted as open |

### 2.5 Derived-field rules (the contract with `score_risks.py`)

`score_risks.py` is the **only** writer of `score` and `severity`. You never hand-set them; the
validator recomputes and FAILs on mismatch. The mapping (identical to `risk-scoring.md` §Severity
matrix) is:

```
score = likelihood * impact          # integer 1..25

score 1..4    -> severity: Low
score 5..9    -> severity: Medium
score 10..14  -> severity: High
score 15..25  -> severity: Critical
```

(`score_risks.py band()` returns these Capitalized strings; there are **no** severity-floor
overrides in the script — `severity` is purely `band(likelihood * impact)`.)

Determinism guarantee: same `likelihood`/`impact` → same `score`/`severity` every run; ranking
tie-break (used by `--top N` and `exec-summary.md`) is **severity desc, then impact desc, then
likelihood desc, then `id` asc** — no clock, no randomness.

### 2.6 Phase gates the validator applies to this file

| gate | `validate_register.py` flag | passes only if |
|---|---|---|
| Phase 1 | `--phase 1` | `inventory.assets[]` non-empty; each asset has `type`, `data_classification`, `exposure` |
| Phase 3 | `--phase 3` | every risk has `id,title,owner,likelihood,impact,severity,status`; `severity` matches the deterministic band; `status` is one of `open/mitigating/accepted/closed` |
| Phase 4 | `--phase 4` | every non-closed risk has a legal `treatment`; every `accept` has `rationale`+`accepted_by`+`review_date`; **no open/accepted/mitigating risk has a past `review_date`** |
| `--all` | `--all` | runs every per-file check (inventory + scorecard + risks-scored + treatments + IR-plan + IR-references + exec-summary). It does **not** cross-resolve `related_csf`/`asset_refs` ids and does **not** gate on `schema_version` — see §7 |

---

## 3. `csf-scorecard.yaml`

A NIST CSF 2.0 self-assessment: six Functions, each with its scored subcategories.

### 3.1 Skeleton

```yaml
schema_version: 1
meta:
  artifact: csf-scorecard
  framework: "NIST CSF 2.0"
  generated_at: "2026-06-23T14:05:00Z"
  updated_at: "2026-06-23T14:05:00Z"
  cycle: 1
functions:
  - id: GV
    name: Govern
    subcategories:
      - id: GV.RM-01
        question: "Is there a written, reviewed risk-management strategy?"
        tier: 2
        target_tier: 3
        high_weight: true
        basis: self-reported
        note: "Strategy lives in this register; not yet on a fixed review cadence."
  - id: ID
    name: Identify
    subcategories:
      - id: ID.AM-01
        question: "Is there a current inventory of hardware/software/data assets?"
        tier: 3
        target_tier: 3
        high_weight: true
        basis: evidence
        note: "inventory.assets[] in risk-register.yaml, regenerated this cycle."
```

### 3.2 Field tables

`meta`:

| key | R/O | type | rule |
|---|---|---|---|
| `artifact` | R | const `csf-scorecard` | |
| `framework` | R | const `NIST CSF 2.0` | |
| `generated_at` / `updated_at` / `cycle` | R | as §2.2 | |

`functions[]`:

| key | R/O | type | rule |
|---|---|---|---|
| `id` | R | enum `GV`\|`ID`\|`PR`\|`DE`\|`RS`\|`RC` | by convention all six are present; the validator does **not** assert all six exist (it only fails if `functions` is empty) |
| `name` | O | the Function name | Govern/Identify/Protect/Detect/Respond/Recover (not validator-checked) |
| `subcategories` | R | list | by convention includes every `high_weight` subcategory; the gate only fires on the high-weight rows that *are* present |

`functions[].subcategories[]`:

| key | R/O | type / enum | rule |
|---|---|---|---|
| `id` | R | CSF id, e.g. `PR.AA-01` | format **not** regex-enforced by the validator |
| `question` | O | string | the plain-English question being scored (not validator-checked) |
| `tier` | C | int 0–4 **or** `null` | see tier rule below; a non-int or out-of-`0..4` value FAILs |
| `target_tier` | O | int 1–4 | the tier you intend to reach; **not** validator-checked |
| `high_weight` | R | bool | a `high_weight: true` row with `tier: null` is a hard FAIL |
| `basis` | C | `evidence`\|`self-reported` | if present and not one of these two, the validator emits a **warning** (a FAIL only under `--strict`) |
| `note` | C | string | **required only** on a `tier: 0` row (FAIL if a tier-0 row has no `note`); not required on other rows |

**Tier semantics (from `csf-2.0-functions.md`):** `0` = not-applicable/intentionally-out-of-scope
(allowed, but the validator requires a `note` stating why), `1` Partial, `2` Risk-Informed,
`3` Repeatable, `4` Adaptive.
**Graceful-degradation cap:** a subcategory with `basis: self-reported` should not exceed `tier: 2`
(no telemetry → cannot claim Repeatable/Adaptive). **The validator does NOT enforce this cap** (it
cannot see evidence) — it is a *golden rule the model enforces* (see `csf-2.0-functions.md` §6).

### 3.3 Phase-2 gate (the no-silent-skip rule)

`validate_register.py --phase 2` passes only if (what `check_scorecard` actually enforces):

- `functions` is a non-empty list (an empty/absent scorecard FAILs).
- **Every** subcategory with `high_weight: true` has a **non-null** `tier`. A `null` tier on a
  high-weight row is a hard FAIL and the validator names the offending id.
- Every non-null `tier` is an integer in `0..4` (otherwise FAIL).
- An explicit `tier: 0` is allowed (it is a *score*, not a skip) **only if** a `note` is present
  (FAIL otherwise).
- A non-high-weight row may stay `null` without failing — those are optional depth.

Not gate-enforced (authoring discipline only): the presence of all six Functions, `target_tier`,
a `note` on non-zero high-weight rows, and the `self-reported` ≤ tier-2 cap. A `basis` outside
`{evidence, self-reported}` is a **warning**, escalated to a FAIL only with `--strict`.

---

## 4. `ir-plan.md` — structure contract

`ir-plan.md` is Markdown, but the validator parses it structurally. The Phase-5 gate
(`validate_register.py --phase 5`) checks **the two mandatory runbook headings**, the
**per-runbook real-asset-id + real-contact** rule, and the **no-placeholder** rule. (`check_ir_plan`
+ `check_ir_references`.)

### 4.1 Required headings — what the validator actually checks

Only these two headings are **mandatory** (matched by **exact, case-sensitive** substring; the
`## ` prefix and exact text/casing matter):

```text
## Runbook: Data Exposure
## Runbook: Account Compromise
```

- These are the only headings the gate requires. `# Incident Response Plan`, `## Severity Tiers`,
  `## Escalation & Contact Tree`, `## Notification Clock`, `## Post-Incident Review`, and the
  recommended `## Runbook: Dependency CVE` / `## Runbook: Outage` are **strongly recommended for a
  usable plan but are NOT gate-enforced**.
- Casing is **not** flexible: `## runbook: data exposure` FAILs (the check is literal `in text`).

### 4.2 Per-runbook references + the no-placeholder rule (what the validator runs)

For **each** mandatory runbook section the validator requires:

- **At least one real asset id** — it checks that some `inventory.assets[].id` string from the
  register appears verbatim in that runbook's body (a literal substring match — so whatever id form
  you used in the inventory, e.g. `asset-db-primary` or `SEC-001`, must appear in the runbook text).
  If the inventory has no assets, this check is skipped.
- **At least one real contact** — a regex match for an `@handle`, a URL (`http(s)://…`), a phone-ish
  number, or an email-shaped `name@domain` in the runbook body.

The validator FAILs if **any** of these placeholder tokens appear **anywhere** in `ir-plan.md`
(case-insensitive). This is the *exact* set in `PLACEHOLDER_RE`:

```text
TODO   FIXME   XXX   TBD   <placeholder>   example.com
```

A contact like `alex@firm.dev` passes; `you@example.com` fails (the literal `example.com` token).
Note the validator does **not** flag `lorem`, `Jane Doe`, `555-0100`, `<...>`, `changeme`,
`example.org`, etc. — those are still bad practice and `ir-plan-playbook.md` §8 lists them as an
authoring checklist, but only the six tokens above are gate-enforced.

### 4.3 Minimal runbook shape (informational; not regex-enforced beyond the above)

Each runbook should walk the NIST SP 800-61 phase order and name concrete steps:

```
## Runbook: Account Compromise
Trigger: SEV1 if a privileged credential is confirmed leaked or used.
Detect:   - alert source / how you'd notice (e.g. unrecognized login on asset-auth-okta)
Contain:  - revoke active sessions on asset-auth-okta; disable the account
Eradicate:- rotate the credential and any secret it could reach (asset-secret-vault)
Recover:  - restore access via break-glass admin; verify no persistence
Notify:   - escalate per contact tree; start the §Notification clock if PII touched
Review:   - file a Post-Incident Review; feed new risks back into the register (Phase 3)
```

---

## 5. `exec-summary.md` — structure contract

One page. Under `--all` (and Phase 6/7) the validator checks the exec-summary, but **only as
warnings** — a missing section is a `! warning`, not a FAIL (it becomes a FAIL only with `--strict`).
`check_exec_summary` looks for three literal substrings: **`Top Risks`**, **`Tier per Function`**,
and **`Next review`**. Use heading text that contains those exact phrases.

### 5.1 Recommended sections (use phrasing the warning-check recognizes)

```text
# Risk & Security Posture — Executive Summary
## Top Risks                       # a Markdown table, up to 8 rows, ranked by score_risks.py order
## CSF 2.0 Tier per Function       # one line per Function with its representative tier
## Counts                          # open / accepted / overdue / closed
## Next review date                # the earliest review_date across all non-closed risks
```

(The scaffold template uses exactly these headings. `## CSF Maturity` or `## Next Review` would
still pass the gate — because the check is warn-only — but would trip the warning, so prefer the
phrasings above.)

### 5.2 Field expectations

- **Top Risks** table columns: `Rank | Risk ID | Title | Severity | Status | Owner | Review`.
  Rows must match the register and be in `score_risks.py` ranked order; ≤ 8 rows.
- **CSF Maturity** line per Function, e.g. `GV: 2  ID: 3  PR: 2  DE: 1  RS: 2  RC: 2` (the
  representative tier = the **minimum** high-weight tier in that Function, so the summary shows the
  weakest link, not an average).
- **Counts** reflect `status` (`overdue` = count of non-closed risks whose `review_date` < today).
  On a valid Phase-6/Phase-7 register `overdue` must be `0`.
- **Next Review** = `min(review_date)` over non-closed risks; this is the tickler that drives the
  next re-assessment.

---

## 6. `.risk-ledger.jsonl` — the gate-event ledger

Append-only JSON Lines. **Scripts write it; you never hand-edit it.** It is the system-of-record for
which gates have been crossed; a phase may not begin until the prior phase's `pass` line exists.

### 6.1 One object per line

Each line has exactly these six keys (emitted sorted by key by `rl.ledger_append`):

```json
{"artifact_sha256":"9f2c…","details":"0 errors, 0 warnings","gate":"validate-all","phase":"all","result":"pass","ts":"2026-06-23T14:05:00Z"}
```

| key | R/O | type | rule |
|---|---|---|---|
| `artifact_sha256` | R | string \| null | sha256 hex of the **single** artifact the event was about (the register), or `null` when no artifact path was passed. **Not** a per-file map. |
| `details` | R | string | human summary (e.g. `"3 errors, 1 warnings"`, `"scaffolded artifact set"`) |
| `gate` | R | string | one of `scaffold`, `inventory`, `score`, `phase1`..`phase7`, `validate-all`, `diff` |
| `phase` | R | string | one of `phase0`..`phase7`, `all` |
| `result` | R | `pass`\|`fail` | gate outcome. Only these two values exist — `ledger_append` raises if given anything else (there is **no** `info` result). |
| `ts` | R | timestamp | ISO-8601 UTC, `Z` suffix, second resolution |

### 6.2 Rules the validator and the gate chain rely on

- **Append-only.** Lines are only ever appended (`ledger_append` opens the file in mode `"a"`). A
  rewritten or reordered ledger is corruption; no script "repairs" it.
- **Phase ordering is a *model discipline*, not a script check.** The lifecycle rule "a phase may
  not begin until the prior phase's `pass` line exists" is enforced by **you**, not by the scripts:
  `validate_register.py --phase N` does **not** read the ledger to verify `phase(N-1)` passed (the
  `has_pass` helper exists in `_risklib` but no script calls it). Each gate validates only the
  artifacts for that phase and appends its own line.
- **Hashing.** `artifact_sha256` is the SHA-256 of the raw register file bytes at gate time (not a
  normalized parse). It is recorded for an audit trail; the scripts do **not** automatically
  re-hash and compare across runs to detect a later hand-edit — that comparison, if wanted, is
  manual.
- **`fail` lines are kept.** A failed gate appends a `result: fail` line (so the history shows what
  blocked) and exits 1; it does not delete prior lines.

---

## 7. What `--all` actually does (and what it does not)

`validate_register.py --all` runs **every per-file check in sequence**: `check_inventory`,
`check_scorecard`, `check_risks_scored`, `check_treatments`, `check_ir_plan`,
`check_ir_references`, `check_exec_summary`. The *only* cross-artifact behavior is:

1. **Severity reconciliation.** For every risk, `severity` must equal `band(likelihood*impact)` —
   i.e. match what `score_risks.py --write` would produce (per-file, in `check_risks_scored`).
2. **No overdue review.** Zero non-`closed` risks may have a past `review_date` (in
   `check_treatments`; also the Phase-7 exit condition).
3. **IR plan references a real asset id.** Each mandatory runbook must cite a literal
   `inventory.assets[].id` from the register (in `check_ir_references`).

**NOT enforced by the current scripts** (these are authoring invariants you should still uphold, but
the gate will NOT fail on them — do not rely on the validator to catch them):

- `risks[].related_csf` / `inventory.assets[].related_csf` ids resolving to a scorecard subcategory.
- `risks[].asset_refs` ids resolving to an inventory asset.
- `score == likelihood*impact` as a separate field check (the validator recomputes `severity`
  directly from `likelihood*impact` and ignores a stored `score`).
- Exec-summary table rows/counts matching the register (the exec check is presence-of-phrases only,
  and warn-only).
- `schema_version` being ≤ a known version (see §8 — there is **no** schema_version gate).

---

## 8. Schema versioning & migration

- Every YAML artifact carries a top-level `schema_version` (currently `1`); `_risklib.SCHEMA_VERSION`
  is the value the scripts stamp into scaffolded files.
- **Forward-compat note (aspirational, not yet enforced):** the *intent* is that a future validator
  rejects `schema_version > KNOWN`. The **current** `validate_register.py` does **not** read or check
  `schema_version` at all — a file with `schema_version: 99` validates exactly like `1`. Treat the
  version as a bookkeeping stamp for now, not a gate. When a field is added in a future version it
  must be **optional** at the prior version or shipped with a migration note here.
- A migration that changes a field's meaning (not just adds one) would bump `schema_version` and add
  a row to the table below.

| from → to | change | migration |
|---|---|---|
| (initial) | `schema_version: 1` baseline | n/a |

---

## 9. Worked example — a minimal valid artifact set

Below is a complete, internally consistent set that passes `validate_register.py --all` (two
assets, two risks, the six Functions abbreviated to representative high-weight rows). **`--all` also
validates `ir-plan.md` and `exec-summary.md`, so they must exist too** — the two YAML files alone
FAIL with `ir-plan.md not found` / `exec-summary.md not found`. The minimal companions that make
this set pass are shown after the two YAML files.

`risk-register.yaml`:

```yaml
schema_version: 1
meta:
  artifact: risk-register
  generated_at: "2026-06-23T14:05:00Z"
  updated_at: "2026-06-23T14:40:00Z"
  working_dir: "./risk"
  cycle: 1
inventory:
  assets:
    - id: asset-db-primary
      type: datastore
      data_classification: pii
      exposure: internal
      owner: alex@firm.dev
      notes: "Postgres 16; users table (email, hashed pw, billing_id)."
      related_csf: [ID.AM-01, PR.DS-01]
    - id: asset-secret-env
      type: secret
      data_classification: confidential
      exposure: local
      owner: alex@firm.dev
      notes: ".env with API keys; loaded at boot."
      related_csf: [PR.AA-01]
risks:
  - id: risk-0001
    title: "API key committed to git history in an old commit"
    related_csf: [PR.AA-01]
    asset_refs: [asset-secret-env]
    owner: alex@firm.dev
    likelihood: 4
    impact: 5
    score: 20
    severity: Critical
    status: mitigating
    treatment: mitigate
    target_state: "Key rotated; history scrubbed; pre-commit secret scan in CI."
    rationale: null
    accepted_by: null
    review_date: "2026-07-23"
    created_at: "2026-06-23T14:05:00Z"
    updated_at: "2026-06-23T14:40:00Z"
    source: inventory-scan
  - id: risk-0002
    title: "No off-host backup of the primary DB"
    related_csf: [RC.RP-01]
    asset_refs: [asset-db-primary]
    owner: alex@firm.dev
    likelihood: 2
    impact: 5
    score: 10
    severity: High
    status: accepted
    treatment: accept
    target_state: null
    rationale: "Solo project, low data-change rate; nightly snapshot scheduled next cycle."
    accepted_by: alex@firm.dev
    review_date: "2026-09-21"
    created_at: "2026-06-23T14:05:00Z"
    updated_at: "2026-06-23T14:40:00Z"
    source: csf-gap
```

`csf-scorecard.yaml` (high-weight rows only, all six Functions present):

```yaml
schema_version: 1
meta:
  artifact: csf-scorecard
  framework: "NIST CSF 2.0"
  generated_at: "2026-06-23T14:05:00Z"
  updated_at: "2026-06-23T14:40:00Z"
  cycle: 1
functions:
  - id: GV
    name: Govern
    subcategories:
      - {id: GV.RM-01, question: "Written, reviewed risk strategy?", tier: 2, target_tier: 3, high_weight: true, basis: self-reported, note: "This register is the strategy; cadence not yet fixed."}
  - id: ID
    name: Identify
    subcategories:
      - {id: ID.AM-01, question: "Current asset inventory?", tier: 3, target_tier: 3, high_weight: true, basis: evidence, note: "inventory.assets[] regenerated this cycle."}
  - id: PR
    name: Protect
    subcategories:
      - {id: PR.AA-01, question: "Identities authenticated; MFA on admin?", tier: 2, target_tier: 3, high_weight: true, basis: self-reported, note: "MFA on; secret-in-git found (risk-0001)."}
      - {id: PR.DS-01, question: "Data at rest encrypted?", tier: 3, target_tier: 3, high_weight: true, basis: evidence, note: "Managed Postgres encryption verified."}
  - id: DE
    name: Detect
    subcategories:
      - {id: DE.CM-01, question: "Networks/systems monitored for events?", tier: 1, target_tier: 2, high_weight: true, basis: self-reported, note: "No central log review; relies on provider alerts."}
  - id: RS
    name: Respond
    subcategories:
      - {id: RS.MA-01, question: "Incident-response plan exists and is executable?", tier: 2, target_tier: 3, high_weight: true, basis: evidence, note: "ir-plan.md generated this cycle with two runbooks."}
  - id: RC
    name: Recover
    subcategories:
      - {id: RC.RP-01, question: "Backups exist and restores are tested?", tier: 1, target_tier: 3, high_weight: true, basis: self-reported, note: "No off-host backup yet (risk-0002)."}
```

`ir-plan.md` (minimal — only the two mandatory runbooks are gate-required; each cites a real asset
id and a real contact):

```markdown
# Incident Response Plan

## Runbook: Data Exposure
Detect on asset-db-primary. Incident lead: alex@firm.dev. Contain, eradicate, recover, notify, review.

## Runbook: Account Compromise
Detect on asset-secret-env. Incident lead: alex@firm.dev. Revoke, rotate, recover, notify, review.
```

`exec-summary.md` (presence-of-phrases is warn-only, but include the three recognized phrases):

```markdown
# Risk & Security Posture — Executive Summary

## Top Risks
| Rank | Risk ID | Title | Severity | Status | Owner | Review |
|---|---|---|---|---|---|---|
| 1 | risk-0001 | API key committed | Critical | mitigating | alex@firm.dev | 2026-07-23 |

## CSF 2.0 Tier per Function
GV: 2  ID: 3  PR: 2  DE: 1  RS: 2  RC: 1

## Counts
- Open: 0  Accepted: 1  Overdue: 0  Closed: 0

## Next review date
2026-07-23
```

Why this set passes `--all` (verified by running `validate_register.py --dir ./risk --all` → `PASS`,
exit 0): every high-weight row has a non-null integer tier; every `severity` matches the §2.5
derivation (`4*5=20→Critical`, `2*5=10→High`, Capitalized); the accepted risk has
`rationale`+`accepted_by`+a future `review_date`; both mandatory IR runbooks are present and each
cites a real asset id (`asset-secret-env` / `asset-db-primary`) plus a real contact; no overdue
reviews. (The `related_csf`/`asset_refs` here all happen to resolve, which is good hygiene — but as
§7 notes, the validator does not actually cross-check them.)

---

## 10. Validator failure catalog (quick reference)

The validator prints **human-readable error strings** (not stable codes). Below is the actual
message text each check emits (verbatim templates from `validate_register.py`), the rule, and the
fix. There is no machine-readable failure-code field — match on the message text.

| message (as printed) | meaning / rule | fix |
|---|---|---|
| `inventory.assets[] is empty (Phase 1 requires >= 1 asset)` | Phase-1 inventory empty | scan/interview at least one asset |
| `asset <id> missing required field '<type\|data_classification\|exposure>'` | asset lacks one of the three required fields | fill the named field |
| `risk <id> missing required field '<field>'` | a required risk field is null/empty (`id,title,owner,likelihood,impact,severity,status`) | fill the named field |
| `risk <id> has invalid status '<s>'` | `status` not in `open/mitigating/accepted/closed` | use a valid status |
| `risk <id> severity '<x>' != deterministic '<y>' (re-run score_risks.py --write)` | stored `severity` ≠ `band(L*I)` (e.g. lowercase `critical` vs `Critical`) | run `score_risks.py --write` |
| `risk <id>: likelihood and impact must be integers 1..5` / `… out of range 1..5` | bad `likelihood`/`impact` | use integers 1–5 |
| `risk <id> (status <s>) has no treatment` | non-closed risk with null `treatment` | choose mitigate/accept/transfer/avoid |
| `risk <id> invalid treatment '<t>'` | `treatment` not in the four | correct it |
| `risk <id> status 'accepted' but treatment is '<t>' (should be 'accept')` | accepted-status without accept-treatment | set `treatment: accept` |
| `risk <id> has no review_date` / `… review_date is not a valid date` | missing/unparseable `review_date` on a non-closed risk | add a valid future date |
| `risk <id> review_date <d> is in the past (re-accept or re-treat)` | non-closed risk overdue | bump date + fresh `accepted_by`, or change treatment |
| `accepted risk <id> requires a rationale` / `… requires accepted_by (sign-off)` | `treatment: accept` missing sign-off | add `rationale` + `accepted_by` |
| `high-weight subcategory <id> (function <fid>) is unscored (tier null)` | high-weight row at `tier: null` | score it (or `tier: 0` + note) |
| `subcategory <id> tier must be integer 0..4` | non-int / out-of-range tier | use 0–4 |
| `subcategory <id> at tier 0 requires a rationale note` | `tier: 0` with no `note` | add an N/A `note` |
| `csf-scorecard has no functions` | `functions` empty/absent | add the scored functions |
| `ir-plan.md not found` / `exec-summary.md not found` | a `--all`/`--phase 5`/Phase-6 artifact is missing | create the file |
| `ir-plan.md missing mandatory section '## Runbook: <name>'` | a mandatory runbook heading absent (exact, case-sensitive) | add Data Exposure / Account Compromise |
| `ir-plan.md still contains placeholders: <tokens>` | one of `TODO/FIXME/XXX/TBD/<placeholder>/example.com` present | replace with real values |
| `runbook '<heading>' references no real asset id from the inventory` | mandatory runbook cites no inventory asset id | reference a real `inventory.assets[].id` |
| `runbook '<heading>' references no real contact` | no contact-shaped token in the runbook | add an email/handle/URL/phone |

Warnings (printed as `! <msg>`, FAIL only under `--strict`): `subcategory <id> basis should be
evidence|self-reported`; `no risks recorded yet`; `exec-summary.md missing expected section
mentioning '<Top Risks|Tier per Function|Next review>'`.

Exit codes: `0` = all checked gates pass (and, under `--strict`, no warnings); `1` = at least one
FAIL or a YAML parse error; `2` = usage error (neither `--phase` nor `--all` given, or `--dir`
points at a non-existent directory). Separately, `diff_assessment.py` returns `2` to signal
"overdue reviews present" so a re-assessment can be *required* to clear them.
