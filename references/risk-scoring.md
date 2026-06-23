# Risk Scoring & Treatment Doctrine

> **Load for:** Phase 3 (Risk identification & scoring) and Phase 4 (Mitigation & treatment
> decision). This file is the **single source of truth** for how likelihood and impact map to a
> numeric severity, how risks are ranked, how a treatment is chosen, and when a review is due.
>
> **Contract with `scripts/score_risks.py`:** the script implements *exactly* the rubrics, the
> 5×5 matrix, the band cutoffs, and the tie-break order defined here. If you change a cutoff in
> this file, change it in the script and bump `schema_version`. The model **never hand-sets a
> severity** — it sets `likelihood` (1–5) and `impact` (1–5), and the script computes `severity`.
> `validate_register.py --phase 3` fails if any stored `severity` disagrees with the recomputed
> value.

---

## 0. Mental model (read first)

A risk is a *named, scored, owned* statement of "something bad that could happen to a specific
asset, and what it would cost." It is not a vulnerability, not a control gap, and not a feeling.

```
RISK = (threat acting on an ASSET via a WEAKNESS) → CONSEQUENCE
SCORE = likelihood(1..5) × impact(1..5)  →  severity band
```

Three non-negotiables before a risk is valid:

1. It names at least one **asset id** from `inventory.assets[]` (via `related_csf[]` or the title).
2. It has an **owner** (a person/handle, never "the team" or "TBD").
3. Its `likelihood` and `impact` are each an **integer 1–5**, each justified by the anchored
   descriptors below — not a guess.

A Phase-2 CSF gap (a subcategory scored below its `target_tier`) is the most common *source* of a
risk, but not every gap becomes a risk: a gap only becomes a risk when there is a plausible threat
× consequence. Document the ones that don't ("considered, not a risk because …") so they are not
re-litigated next quarter.

---

## 1. Likelihood rubric (1–5)

Likelihood is the probability the consequence **materializes within the review period** (the
default period is one year unless the register `meta.period` says otherwise). Pick the level whose
**test** is true; when between two levels, pick the higher (conservative).

| L | Label | Plain meaning | Concrete test (any one true → this level) |
|---|---|---|---|
| 1 | Rare | No known path; would require multiple independent failures or a novel exploit. | No public exploit AND requires privileged insider AND defense-in-depth intact. |
| 2 | Unlikely | A path exists but is hard; attacker needs effort, luck, or chained conditions. | Known class of attack but no automated tooling targets *your* surface; mitigations mostly hold. |
| 3 | Possible | A credible path exists and is occasionally exercised in the wild against similar targets. | Commodity tooling exists; one control stands between exposure and impact; has happened to peers. |
| 4 | Likely | Expected to occur in the period absent action; low skill/cost to attempt. | Internet-facing + a known weakness + automated scanners hit this daily (e.g., exposed admin port). |
| 5 | Almost certain | Already occurring, trivially exploitable, or a matter of time within weeks. | Active exploitation observed, OR a secret is already public, OR the exposure is on by default and unprotected. |

**Calibration rules**

- **Internet-facing surfaces start at L≥3.** Scanners find them within hours; do not score an
  exposed, unauthenticated endpoint below 3 without a written reason.
- **A leaked credential/secret that is still valid is L5**, regardless of whether you have seen it
  used. Validity = exposure here.
- **"We've never been hit" is not evidence of low likelihood.** Absence of detection in an
  un-monitored system (DE.CM-01 at Tier 1) means you would not *know*; do not lower likelihood for
  blindness. If anything, blindness raises impact (slower detection → larger blast radius).
- **Compensating controls lower likelihood, not impact.** MFA on an account moves account-takeover
  from L4 to L2–3; it does not change what an attacker gets once in.

---

## 2. Impact rubric (1–5)

Impact is the **worst plausible** consequence if the risk materializes, scored across five
dimensions. **The risk's impact is the *maximum* across all dimensions** (a single catastrophic
dimension makes the risk catastrophic — you do not average). Record which dimension drove the
score in the risk's `notes`.

| I | Band | Confidentiality (data) | Availability | Financial (direct) | Legal / Regulatory | Reputation |
|---|------|------------------------|--------------|--------------------|--------------------|------------|
| 1 | Negligible | Public/non-sensitive data only. | <1h, off-hours, no users notice. | < $100 / negligible. | None. | None / internal only. |
| 2 | Minor | Internal-only data, no PII. | Brief degraded UX; self-heals. | One-off small cost. | Minor contractual note. | A few users grumble. |
| 3 | Moderate | Limited PII or some customer data for a subset. | Hours of downtime for some users. | Recoverable cost; some refunds/SLA credits. | Breach-notification *may* apply; review needed. | Visible to customers; recoverable. |
| 4 | Major | Bulk PII / credentials / confidential business data exposed. | Multi-day outage; core function unusable. | Material cost; could threaten runway for a solo operator. | Mandatory regulator/DPA notification (e.g., GDPR Art. 33). | Public incident; lasting trust damage. |
| 5 | Severe | Regulated data (health/financial/large-scale PII) or full credential store exposed. | Permanent data loss / unrecoverable; business-ending. | Existential / insolvency-level. | Fines, legal action, license loss. | Existential brand damage. |

**Calibration rules**

- **Impact uses the MAX dimension, never the average.** A risk that is financially trivial but
  exposes regulated PII is I5.
- **Score the *worst plausible*, not the worst conceivable.** "An asteroid hits the datacenter" is
  not plausible. "All current sessions are hijacked" is, if sessions are long-lived and unrotated.
- **Recoverability is part of availability.** Downtime you can restore from a tested backup in an
  hour is I2; the *same* outage with no working backup is I4–5 (permanent loss).
- **Data classification drives the confidentiality dimension** — read it straight from
  `inventory.assets[].data_classification` (public → I1, internal → I2, confidential → I3,
  PII → I3–4, regulated → I4–5). Do not score confidentiality higher than the most sensitive data
  the affected asset actually holds.

---

## 3. Severity matrix (the single source of truth)

`severity_score = likelihood × impact` (range 1–25). The band is read from the score:

| Band | Score range | Meaning | Default action posture |
|------|-------------|---------|------------------------|
| **Low** | 1 – 4 | Tolerable; track only. | Accept or backlog; review annually. |
| **Medium** | 5 – 9 | Address on a normal cadence. | Plan a mitigation; review semi-annually. |
| **High** | 10 – 14 | Needs a dated plan now. | Mitigate within the quarter; review quarterly. |
| **Critical** | 15 – 25 | Stop-the-line. | Mitigate or formally accept with sign-off this week; review monthly. |

### 3.1 The 5×5 grid (likelihood across the top, impact down the side)

`cell value = L × I`; the letter is the band. **This grid is what `score_risks.py` encodes.**

```
              L1      L2      L3      L4      L5
        ┌───────┬───────┬───────┬───────┬───────┐
   I5   │  5  M │ 10  H │ 15  C │ 20  C │ 25  C │
        ├───────┼───────┼───────┼───────┼───────┤
   I4   │  4  L │  8  M │ 12  H │ 16  C │ 20  C │
        ├───────┼───────┼───────┼───────┼───────┤
   I3   │  3  L │  6  M │  9  M │ 12  H │ 15  C │
        ├───────┼───────┼───────┼───────┼───────┤
   I2   │  2  L │  4  L │  6  M │  8  M │ 10  H │
        ├───────┼───────┼───────┼───────┼───────┤
   I1   │  1  L │  2  L │  3  L │  4  L │  5  M │
        └───────┴───────┴───────┴───────┴───────┘
            L = Low   M = Medium   H = High   C = Critical
```

### 3.2 Exact band cutoffs (copy into code reviews)

```
band(score):
    1  <= score <= 4   -> "Low"
    5  <= score <= 9   -> "Medium"
    10 <= score <= 14  -> "High"
    15 <= score <= 25  -> "Critical"
```

Boundary clarifications (these are the off-by-one traps):

- Score **4** is **Low** (e.g., L1×I4, L2×I2, L4×I1).
- Score **5** is **Medium** (e.g., L1×I5, L5×I1) — a single severe dimension at minimum likelihood
  is still Medium, never Low, by design: rare-but-severe deserves a deliberate decision.
- Score **10** is **High** (L2×I5, L5×I2).
- Score **15** is **Critical** (L3×I5, L5×I3).

### 3.3 Severity floors (authoring rules — applied by YOU, not the script)

> **Important:** `score_risks.py` computes `severity` as **purely** `band(likelihood × impact)`.
> It does **not** implement any floor logic — there is no code that bumps `likelihood` to 5 or
> floors `impact` at 4. The two "floors" below are *authoring rules the model applies when it sets
> `likelihood` and `impact`*, before the scorer runs. Once you set the inputs correctly, the script
> produces the right band deterministically.

Two cases the raw matrix would understate — handle them by setting the **inputs** appropriately:

1. **Confirmed-exposure → set `likelihood: 5`.** If the risk represents an *already-realized*
   exposure (a secret confirmed public, an unauthenticated admin endpoint confirmed reachable),
   set `likelihood: 5` yourself. Combined with a high impact this lands Critical via the normal
   product. You cannot honestly score a live, open door's likelihood below 5.
2. **Regulated-data confidentiality → set `impact: ≥4`.** For any risk whose worst dimension is
   exposure of **regulated** data (`data_classification: regulated`), set `impact` to at least 4.
   The product then yields at least High at `likelihood ≥ 3`.

Record which rule you applied (and why) in the risk's `notes`. Because these are reflected in the
stored `likelihood`/`impact`, the scorer's output stays fully deterministic and reproducible.

---

## 4. Ranking rule (reproducible ordering)

`score_risks.py --top N` emits a stable ranked list. Ordering is by this exact key (on the stored
`severity`/`impact`/`likelihood`/`id` — there are no separate "override" values, see §3.3):

1. `severity_score` **descending** (25 first).
2. then `impact` **descending** (break ties toward the higher-consequence risk).
3. then `likelihood` **descending**.
4. then `risk id` **ascending**, lexicographic (final deterministic tie-break).

Because the final key is the immutable `id`, the order is **byte-identical run to run and after
shuffling input rows** — this is asserted by the `deterministic_reproducible_scoring` eval
(`evals/evals.json`, id 2). No clock, no randomness, no input order affects the ranking.

Worked tie-break: two risks both score 12. `R-007` is L4×I3, `R-013` is L3×I4. By rule (2),
`R-013` (impact 4) ranks above `R-007` (impact 3) despite identical scores.

---

## 5. Treatment decision (Phase 4)

Every non-`closed` risk MUST carry exactly one `treatment ∈ {mitigate, accept, transfer, avoid}` and
a future `review_date`. The choice is **not free-form** — use the decision table, then record the
rationale. `validate_register.py --phase 4` enforces a subset of the per-treatment fields (see
§5.2 for exactly which); the rest are authoring discipline.

### 5.1 Treatment decision table

Read top to bottom; first matching row wins.

| If … | … then treatment | Why |
|------|------------------|-----|
| Severity is **Critical/High** AND a fix is within your control AND cost-to-fix is low/moderate | **mitigate** | Highest ROI; do it now. Most solo-operator risks land here. |
| Severity is **Critical/High** but you genuinely **cannot** reduce it (third-party platform limitation, inherent to the business model) | **transfer** *(if insurable/contractual)* else **accept** with explicit sign-off | You can shift financial/legal exposure or consciously own residual risk; you cannot pretend it is gone. |
| The risky capability is **not worth keeping** (a feature/integration/data you don't need) | **avoid** | Removing the asset removes the risk entirely — often cheaper than mitigating. Prefer this when the asset has low value. |
| Severity is **Low/Medium** AND fix cost clearly exceeds expected loss AND the residual is consciously tolerable | **accept** | Don't gold-plate low risks. Acceptance is a *decision*, recorded and dated — not neglect. |
| You are unsure / it needs deeper threat decomposition | *(do not pick yet)* → hand off to **threat-model-studio**, fold findings back as refined L/I | Scoping uncertainty is not a treatment. Resolve it, then decide. |

### 5.2 Required fields per treatment

The **Validator rule** column states what `validate_register.py` actually checks; the
**Author also sets** column is recommended content the gate does NOT verify. (The validator's only
treatment-specific check is on `accept`; for the others it just requires a valid `treatment` and a
future `review_date`.)

| treatment | Validator rule (enforced) | Author also sets (not gate-checked) |
|-----------|---------------------------|-------------------------------------|
| `mitigate` | `treatment` valid; `review_date` present and **not** in the past | `target_state` (the post-fix desired state) |
| `accept` | `rationale` **and** `accepted_by` present; `review_date` present and not past. **An overdue accepted risk is a HARD FAIL.** | a named human in `accepted_by`; severity-appropriate justification |
| `transfer` | `treatment` valid; `review_date` present and not past | `rationale` naming the transfer mechanism (insurance/contract/SLA) |
| `avoid` | `treatment` valid; `review_date` present and not past (until you set `status: closed`) | `target_state` (what gets removed/disabled); set `status: closed` once gone |

### 5.3 When `accept` is legitimate (and when it is theater)

Acceptance is legitimate ONLY when **all** are true:

- Severity is **Low or Medium** (a Critical/High `accept` requires an explicit, separately-signed
  rationale and is a yellow flag the exec summary must surface), AND
- A real cost/benefit was weighed (fix cost > expected loss), AND
- A named human `accepted_by` owns the decision, AND
- A future `review_date` exists so the acceptance expires and is re-decided.

Acceptance is **theater** (and the gate exists to stop it) when it is used to silence a risk you
simply don't want to fix, has no `accepted_by`, or has a `review_date` that quietly slid into the
past. The re-acceptance ritual below is the cure.

---

## 6. Review cadence & re-acceptance ritual

### 6.1 Default `review_date` offsets by severity

When a treatment is set, `review_date` defaults to `updated_at + offset`:

| Severity | Default review offset | Rationale |
|----------|----------------------|-----------|
| Critical | **30 days** | Fast-moving; verify the mitigation held and re-score. |
| High | **90 days** (1 quarter) | Aligns to a quarterly review ritual. |
| Medium | **180 days** | Semi-annual touch. |
| Low | **365 days** | Annual sweep; cheap to carry. |

You may shorten an offset (never silently lengthen it beyond the table without a noted reason).

### 6.2 The re-acceptance ritual (Phase 7 anti-rot mechanism)

On re-invocation, `diff_assessment.py` flags every risk with `status` `open` or `mitigating` whose
`review_date < today` as **OVERDUE** and exits `2` so the cycle *cannot* be declared clean while
overdue items exist. (Note `validate_register.py`'s overdue check is broader — it fails on **any**
non-`closed` risk, including `accepted`, with a past `review_date`.) To clear an overdue risk you
MUST do one of:

1. **Re-affirm:** re-score `likelihood`/`impact` against current reality, set a *fresh*
   `accepted_by`, and bump `review_date` to a new future date. (A stale acceptance silently rolling
   forward is exactly the failure mode the gate forbids — the new sign-off is mandatory.)
2. **Change treatment:** if reality changed, switch `mitigate`/`transfer`/`avoid` accordingly.
3. **Close:** if the risk no longer applies (asset removed, threat gone), set `status: closed` with
   a closing note.

`validate_register.py --all` then requires **zero overdue non-closed risks** for Phase 7 to pass.
This is the single mechanism that turns the register from a rotting spreadsheet into a self-policing
artifact.

---

## 7. Worked examples (inputs → severity → treatment → review)

These are the canonical references; they double as the expected values in scoring evals. Each shows
the full reasoning chain a senior reviewer would accept.

### 7.1 Leaked production database credential (Critical)

```yaml
- id: R-001
  title: "Production Postgres password committed in git history (asset DS-postgres-main)"
  related_csf: ["PR.DS-01", "PR.AA-01", "ID.AM-01"]
  owner: "operator (delbert)"
  likelihood: 5        # secret is public in history → already-exposed; set L=5 per §3.3 rule 1
  impact: 5            # asset holds PII (regulated-adjacent customer data) → max dimension = confidentiality
  severity: "Critical" # 5 × 5 = 25
  status: open
  treatment: mitigate
  target_state: "Credential rotated, git history purged/rewritten, secret moved to a manager, push-protection enabled."
  review_date: "2026-07-23"   # Critical → +30 days from 2026-06-23
  notes: "Impact driven by confidentiality dimension (customer PII). Confirmed-exposure rule (§3.3): set L=5."
```

Reasoning: confirmed-public secret → confirmed-exposure floor sets L5; the credential opens a DB
holding PII → I5 on the confidentiality dimension; `5×5=25` → Critical; in your control + cheap →
`mitigate`; Critical → 30-day review.

### 7.2 Backups exist but are never encrypted or restore-tested (High)

```yaml
- id: R-014
  title: "Nightly DB backups stored unencrypted in object storage, restore never tested"
  related_csf: ["RC.RP-01", "PR.DS-01"]
  owner: "operator (delbert)"
  likelihood: 3        # plausible: object-store misconfig or stolen credential exposes the dump; restore-fail is common
  impact: 4            # confidentiality (bulk PII in the dump) AND availability (untested restore → potential permanent loss)
  severity: "High"     # 3 × 4 = 12
  status: open
  treatment: mitigate
  target_state: "Backups encrypted at rest with a managed key; quarterly automated restore test green; bucket private."
  review_date: "2026-09-21"   # High → +90 days
  notes: "Max dimension = confidentiality (I4); availability also I4 due to untested restore (recoverability unknown)."
```

Reasoning: not yet exposed, but a credible misconfig path → L3; the dump is bulk PII and the
untested restore means a real outage could be unrecoverable → I4; `3×4=12` → High; mitigation is in
your control → `mitigate`; High → 90-day review.

### 7.3 Low-likelihood volumetric DoS against a hobby endpoint (Medium)

```yaml
- id: R-022
  title: "Public marketing site has no rate-limiting / CDN shielding (asset SVC-www)"
  related_csf: ["DE.CM-01", "PR.PS-01"]
  owner: "operator (delbert)"
  likelihood: 2        # unlikely: low-value target, behind a managed host with some absorption
  impact: 3            # moderate: hours of marketing-site downtime; no data exposure, recoverable
  severity: "Medium"   # 2 × 3 = 6
  status: open
  treatment: accept
  rationale: "Fix cost (WAF + tuning) exceeds expected loss; site is non-revenue, no data, easily restored."
  accepted_by: "operator (delbert)"
  review_date: "2026-12-20"   # Medium → +180 days
  notes: "Max dimension = availability (I3). Conscious, dated acceptance; revisit if site becomes revenue-bearing."
```

Reasoning: low-value, partially-shielded target → L2; only consequence is recoverable marketing
downtime, no data → I3; `2×3=6` → Medium; fix cost > expected loss and consciously tolerable →
legitimate `accept` (Low/Medium, named owner, future review); Medium → 180-day review.

---

## 8. Quick reference card

```
SCORE     = likelihood × impact                                  # 1..25, pure product (no floors in code)
SEVERITY  = band(SCORE)                                          # Capitalized: Low/Medium/High/Critical
BAND      = Low[1-4] | Medium[5-9] | High[10-14] | Critical[15-25]
IMPACT    = MAX across {confidentiality, availability, financial, legal, reputation}
INPUT RULES (you set L/I; §3.3) = confirmed-exposure → set L=5 ; regulated-data → set I≥4
RANK KEY  = (-severity, -impact, -likelihood, +id)               # stable, reproducible
TREATMENT = mitigate | accept | transfer | avoid                 # exactly one, required for non-closed
REVIEW    = Critical 30d | High 90d | Medium 180d | Low 365d      # authoring guidance, not gate-checked
ACCEPT    = needs rationale + accepted_by + future review_date   # overdue = HARD FAIL
GATE      = severity never hand-set; validator recomputes band(L*I) & must match (exact Capitalized string)
```

**Do / Don't**

- DO set only `likelihood` and `impact`; let `score_risks.py` compute `severity`.
- DO record which impact dimension drove the score in `notes`.
- DON'T average impact dimensions — use the max.
- DON'T lower likelihood because "nothing has happened" on an unmonitored system.
- DON'T let an accepted risk's `review_date` slip into the past — re-affirm or change treatment.
- DON'T use `accept` to silence a Critical/High without an explicit, surfaced sign-off.
