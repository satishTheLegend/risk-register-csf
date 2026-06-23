# IR Plan Playbook (`references/ir-plan-playbook.md`)

> **Loaded in Phase 5** to generate `ir-plan.md`. This is the *runnable 2am content* for a
> solo / small-team operator. It is deliberately small-org scale, flavored by **NIST SP 800-61r2**
> (Computer Security Incident Handling Guide) but compressed to what one person can actually
> execute under stress at 02:00 with a laptop and a phone.
>
> **What this file is:** the authoring contract + templates + decision tables + worked examples the
> model uses to *produce* `ir-plan.md`. **What it is NOT:** legal advice. The notification clock
> below is a planning aid framed as *consult-your-jurisdiction*, not a legal opinion.
>
> **Phase-5 exit gate (`validate_register.py --phase 5`) — what the script ACTUALLY checks
> (`check_ir_plan` + `check_ir_references`):**
> 1. `ir-plan.md` contains the two **mandatory** runbook headings, matched by **exact,
>    case-sensitive** substring: `## Runbook: Data Exposure` and `## Runbook: Account Compromise`.
>    (The `## Severity Tiers` / `## Escalation & Contact Tree` / `## Notification Clock` /
>    `## Post-Incident Review` headings are **not** gate-required — generate them anyway for a usable
>    plan, but the script does not check for them.)
> 2. Each mandatory runbook references **≥1 real asset id** — a literal `inventory.assets[].id`
>    string from `risk-register.yaml` must appear verbatim in that runbook's body. There is **no**
>    id-format regex; whatever id form your inventory uses (e.g. `asset-db-primary` or `SEC-001`)
>    must appear as text. (If the inventory has zero assets, this sub-check is skipped.) Each must
>    also reference **≥1 real contact** (regex match for an `@handle`, a URL, a phone-shaped number,
>    or an email-shaped `name@domain`).
> 3. **No placeholders.** The validator greps the WHOLE file (case-insensitive) and FAILS on exactly
>    these six tokens — `PLACEHOLDER_RE = (TODO | FIXME | XXX | TBD | <placeholder> | example.com)`.
>    It does **not** flag `lorem`, `Jane Doe`, `John Doe`, `555-01xx`, `<...>`, `your-name-here`,
>    `example.org`, or `changeme` — those remain bad practice (see the §8 authoring checklist) but
>    are not gate-enforced.
> 4. Recommended runbooks (Dependency CVE, Outage) are **not** gated but SHOULD be generated.
>
> Write real values from the inventory and the Phase-1 interview. If a contact genuinely does not
> exist yet (e.g. there is no DPA), write the operator's own name and a note `(no external DPA —
> operator handles)`, never a placeholder.

---

## 1. The one-page header (top of every `ir-plan.md`)

Generate this block first. It is the single thing the operator reads at 02:00.

```markdown
# Incident Response Plan — <project / org name>
> Version: <semver, e.g. 1.2.0> · Generated: <ISO date> · Owner: <real name> · Next review: <ISO date>
> **IF YOU ARE IN AN INCIDENT RIGHT NOW:**
> 1. Breathe. Note the time (UTC). Start a timeline (a plain text file or a pinned chat message).
> 2. **PRESERVE EVIDENCE — do not delete logs, do not wipe instances, do not `git push --force`.**
> 3. Classify severity (§ Severity Tiers). Page the Incident Lead (§ Escalation Tree).
> 4. Open the matching runbook (§ Runbook: …). Work top to bottom. Log every action with a timestamp.
> 5. Do NOT notify customers/regulators until § Notification Clock says so AND the Incident Lead approves.
```

**Rule (golden #6 — degrade, never fabricate):** if a step references telemetry that does not exist
(no centralized logs, no SIEM), write the *manual* equivalent (e.g. "grep the app's stdout log on
the host" instead of "query Datadog") rather than inventing a tool the operator doesn't run.

---

## 2. § Severity Tiers

Three tiers only. More than three is theater for a solo operator. **Severity drives the response
clock and who gets paged** — it is independent of the *risk-register* severity (which is
likelihood×impact for a *potential* risk; this is the *impact-now* of an *active* incident).

| Tier | Name | Definition (impact-now) | Trigger examples | Target ack | Target containment | Who is paged |
|---|---|---|---|---|---|---|
| **SEV1** | Critical | Confirmed unauthorized access to production data, OR customer data confirmed exfiltrated/exposed, OR core service fully down for paying users, OR active attacker with persistence. | Secret leaked + confirmed used; DB dumped; ransomware; account takeover of admin/root; PII publicly indexed. | **15 min, 24×7** | **≤ 4 h** | Incident Lead + everyone on the tree, immediately, regardless of hour. |
| **SEV2** | High | Suspected/limited unauthorized access, OR partial outage, OR a credential leaked but no confirmed use, OR a critical CVE in an internet-facing dependency with a known exploit. | Leaked API key found in a public repo (no confirmed use yet); one tenant's data exposed to another; auth bypass found; KEV-listed CVE in an exposed service. | **1 h (business), 2 h (off-hours)** | **≤ 24 h** | Incident Lead; others on a best-effort basis. |
| **SEV3** | Moderate | Degraded/limited-blast-radius issue, no confirmed data exposure, recoverable without customer impact. | Single non-prod host compromised; suspicious login blocked by MFA; CVE in a non-exposed/dev dependency; brief self-healed outage. | **Next business day** | **≤ 5 business days** | Incident Lead, async. |

**Classification rules (deterministic, in order — first match wins):**

1. **Confirmed** unauthorized access to, or exfiltration of, *production* or *customer* data → **SEV1**.
2. *Suspected* unauthorized access, OR confirmed exposure of *internal-only* data, OR a leaked
   secret to a **production** asset (even with no confirmed use) → **SEV2**.
3. CVE handling: internet-facing asset **AND** the CVE is on CISA KEV / has a public PoC → at least
   **SEV2**; otherwise **SEV3**.
4. Availability: full prod outage for paying users → **SEV1**; partial/degraded → **SEV2**; brief or
   non-prod → **SEV3**.
5. **When in doubt, round UP one tier.** You can always downgrade once facts are in. You cannot un-ring
   a too-late page.

> **De-escalation is a logged event, not a default.** Lowering severity requires the Incident Lead to
> record *why* in the timeline. Never silently downgrade to avoid the work of a higher tier.

---

## 3. § Escalation & Contact Tree

Template. **Fill every row with a real name + a real reachable channel.** No placeholders (gate).
If a role does not exist, assign it to the operator and note it — do not leave it blank or fictional.

```markdown
## Escalation & Contact Tree
> Last verified reachable: <ISO date>   (re-verify every review cycle — a contact tree that was never
> tested is a wish, not a plan.)

### Internal roles (who does what during an incident)
| Role | Who (real) | Primary channel | Backup channel | Responsibilities |
|---|---|---|---|---|
| **Incident Lead** (decides severity, owns the timeline, the only one who approves notifications) | <name> | <phone/Signal> | <email> | Runs the incident, makes the call, single source of truth. |
| **Technical Responder** (hands on keyboard: rotate, revoke, restore) | <name> | <…> | <…> | Executes runbook steps. Often the same person as Lead in a solo shop — say so explicitly. |
| **Comms / Notifications** (drafts customer + regulator messages) | <name> | <…> | <…> | Owns the Notification Clock; drafts, Lead approves. |
| **Legal / DPA contact** (privacy/breach counsel or the operator if none) | <name> | <…> | <…> | Advises on breach-notification obligations. |

> Solo operator: it is honest to list the same name in 3 rows. The *value* is that the
> responsibilities are written down so you don't forget Comms while firefighting.

### Escalation order (page in this sequence; wait 10 min, then next)
1. Incident Lead → 2. Backup Lead → 3. (SEV1 only) wake everyone on the tree.

### External contacts (account #s and support URLs — fill from real accounts)
| Vendor / party | Why you'd call them | Contact (real) | Account / ref # |
|---|---|---|---|
| Cloud / hosting provider | Isolate an instance, pull a snapshot, abuse report | <support URL / phone> | <account id> |
| Domain registrar / DNS | Lock domain, fix hijacked DNS, MX takeover | <…> | <…> |
| Email provider | Suspected mailbox compromise, mass-send abuse | <…> | <…> |
| Auth / IdP (e.g. the identity vendor in use) | Force-logout all sessions, rotate signing keys | <…> | <…> |
| Payment processor | Suspected card/fraud exposure, freeze payouts | <…> | <…> |
| Critical SaaS / data processors | Sub-processor breach coordination | <…> | <…> |
| Cyber-insurance carrier (if any) | Notify within policy window to preserve coverage | <…> | <policy #> |
| Regulator / DPA (jurisdiction-specific) | Mandatory breach notification | <…> | — |
| Law enforcement (if criminal / extortion) | Report; do NOT pay ransom without counsel | <local cyber unit> | — |
```

**Authoring note:** populate the external table from `inventory.assets[]` of type
`third-party-processor` and `domain`/`cert`, plus the Phase-1 interview ("who hosts you, who's your
registrar, who processes payments"). Every `third-party-processor` asset that handles
`confidential`/`PII`/`regulated` data SHOULD have a row here.

---

## 4. § Notification Clock

A planning decision table. **Framed as "consult your jurisdiction" — this is not legal advice.** The
purpose is to make the operator *pause and check* before either over-disclosing or blowing a deadline.

> **First rule of notification: do NOT notify on rumor.** Notify on *facts confirmed by the Incident
> Lead*. Premature "we may have been breached" emails create liability and panic. But equally — do not
> sandbag a confirmed breach to dodge a clock; the clock usually starts at *awareness*, not at
> *full understanding*.

```markdown
## Notification Clock
> NOT LEGAL ADVICE. Confirm exact obligations with counsel / your DPA for every jurisdiction your
> users are in. Clocks below are planning defaults to force a timely decision.
```

| Trigger (confirmed) | Who must likely be told | Typical window | First action |
|---|---|---|---|
| Personal data of EU/EEA/UK residents exposed | Supervisory authority (DPA); affected individuals if high risk | **≤ 72 h** from awareness to the DPA (GDPR Art. 33/34; UK GDPR mirrors this) | Start the clock at the moment of *awareness*; document the timestamp. |
| Personal data of US residents exposed | State AG and/or affected individuals — **varies by state**; some have hard day-counts | "without unreasonable delay"; several states cap at **30–60 days** | Identify which states' residents are affected (data residency from Phase 1). |
| Cardholder data (PAN) exposed | Payment processor / acquirer; card brands per PCI DSS | **Immediately** per processor contract | Call the payment-processor incident line on the contact tree FIRST. |
| Health data (if you touch any) | Sector-specific regulator + individuals | Sector-specific (e.g. US: ≤ 60 days) | Treat as regulated; involve counsel. |
| Data of a **business customer** under a DPA/contract | That customer's named security/privacy contact | Per the signed DPA (often **24–72 h**) | Pull the contract; honor the contractual window, which is often tighter than statute. |
| Cyber-insurance applies | Insurance carrier | Per policy (often **ASAP / 24–72 h** to preserve coverage) | Notify early; late notice can void the claim. |
| Credential/secret leaked, **no confirmed access** | Usually no external notice **yet** | — | Rotate first (runbook), monitor for use, document; re-evaluate if use is confirmed. |

**Evidence-preservation rule (applies to *every* SEV1/SEV2, runs in parallel with everything):**
- Do **not** delete or rotate-and-discard the *old* secret value until it's recorded (you need it to
  search logs for use).
- Do **not** terminate/rebuild a compromised host before snapshotting it (memory/disk = evidence).
- Do **not** force-push or rewrite git history to "hide" a leaked secret — it's already cloned; instead
  rotate the secret and treat the repo as compromised.
- Set log retention to *hold*; copy relevant logs to a separate location with timestamps.

---

## 5. § Per-scenario runbooks

Every runbook follows the **NIST 800-61 lifecycle, compressed to six numbered phases**, always in
this order:

> **Detect → Contain → Eradicate → Recover → Notify → Post-mortem**

Authoring rules:
- Each numbered step is an **imperative command or check** a solo operator can actually run.
- Each runbook **references concrete `inventory.assets[]` ids** (e.g. `DS-002`, `SEC-001`) — the
  validator requires ≥1 real id in each mandatory runbook.
- Where a step depends on telemetry that may not exist, give the **manual fallback**.
- **Contain before Eradicate.** Stop the bleeding (revoke/isolate) before you clean up — eradicating
  first can destroy evidence and tip off the attacker.

### 5.1 Runbook template (use for any scenario)

```markdown
## Runbook: <Scenario name>
**Severity (default):** SEV<n> — adjust per § Severity Tiers.
**Likely assets involved:** <asset ids from inventory, e.g. SVC-001, DS-002, SEC-003>
**Owner during incident:** <role from the tree>

### 1. Detect / confirm  (is this real? scope it)
- [ ] …
### 2. Contain  (stop the bleeding — do this even if not fully confirmed)
- [ ] …
### 3. Eradicate  (remove the attacker's access and foothold)
- [ ] …
### 4. Recover  (restore service safely; verify integrity)
- [ ] …
### 5. Notify  (per § Notification Clock — Lead approves first)
- [ ] …
### 6. Post-mortem  (within 5 business days — feeds Phase 3 risks)
- [ ] …
```

---

### 5.2 MANDATORY — `## Runbook: Data Exposure`

Covers: a datastore, bucket, backup, log, or API leaking data it shouldn't (misconfig, broken
authz, public bucket, exfiltration).

```markdown
## Runbook: Data Exposure
**Severity (default):** SEV1 if customer/PII data confirmed exposed; SEV2 if internal-only or unconfirmed.
**Likely assets:** DS-001 (primary database), DS-002 (object storage / backups), SVC-001 (public API)
**Owner during incident:** Incident Lead (<real name>)

### 1. Detect / confirm
- [ ] Note the time (UTC) and how you found out (alert, researcher email, public post, customer report).
- [ ] Confirm the exposure is real: reproduce the access path read-only (open the public URL, run the
      unauthenticated request). Screenshot/save proof; do NOT delete the evidence.
- [ ] Scope it: WHICH data, HOW MUCH, WHOSE (which `data_classification` from inventory? PII? regulated?).
      Determine data residency (which users' jurisdictions) — drives § Notification Clock.
### 2. Contain  (do this immediately, even before full scoping)
- [ ] Cut access: make the bucket/endpoint private; add an authz check; or take SVC-001 offline if you
      cannot fix authz fast. A 503 beats a leak.
- [ ] If a credential enabled the leak, rotate it (→ cross-reference Account Compromise runbook).
- [ ] Block the source IP(s) if exfiltration is active.
### 3. Eradicate
- [ ] Find and fix the root misconfig (the public ACL, the missing `WHERE tenant_id = ?`, the broken
      auth middleware). Search the codebase/IaC for the same pattern elsewhere.
- [ ] Invalidate any data already cached by CDNs/search engines; request de-indexing if publicly indexed.
### 4. Recover
- [ ] Re-enable the service with the fix in place; verify the exposure path now returns 403/empty.
- [ ] Verify data integrity — was anything *modified* or only *read*? Restore from DS-002 backup if modified.
### 5. Notify  (Lead approves; see § Notification Clock)
- [ ] Determine obligations from the affected jurisdictions and any customer DPAs. Start the 72h clock
      at the awareness timestamp from step 1.
- [ ] Draft factual notice (what, when, what data, what you've done, what users should do). No speculation.
- [ ] Notify cyber-insurance carrier if applicable.
### 6. Post-mortem  (≤ 5 business days)
- [ ] Timeline, root cause, blast radius, what worked / what didn't.
- [ ] File follow-up RISKS into the register (Phase 3): e.g. "no automated authz test on SVC-001",
      "backups DS-002 were public" — each becomes a scored risk with an owner.
```

---

### 5.3 MANDATORY — `## Runbook: Account Compromise`

Covers: a leaked/guessed/phished credential, API key, session token, or SSH key giving an attacker
access to an account, service, or infra.

```markdown
## Runbook: Account Compromise
**Severity (default):** SEV1 if admin/root/prod credential or confirmed use; SEV2 if scoped/unconfirmed.
**Likely assets:** SEC-001 (cloud root/admin creds), SEC-002 (API signing key), SVC-001 (app account/IdP)
**Owner during incident:** Incident Lead (<real name>)

### 1. Detect / confirm
- [ ] Note the time (UTC) and the indicator (GitGuardian/secret-scanner alert, anomalous login,
      unexpected resource spin-up, billing spike, vendor abuse notice).
- [ ] Identify the exact credential/account and its blast radius: what can it touch? (map to asset ids).
- [ ] **Before rotating, capture the old value's identifier** (key id / fingerprint) so you can search
      logs for its use. Pull access logs for that credential.
### 2. Contain
- [ ] **Revoke / rotate the credential now** (SEC-001/SEC-002). For a leaked API key: delete it at the
      provider, issue a new one, update the secret store + redeploy.
- [ ] **Force-logout all sessions / revoke all tokens** for the affected account (IdP "sign out
      everywhere"; rotate session-signing secret on SVC-001 to invalidate JWTs).
- [ ] Reset the password and **enforce MFA** on the account if not already on (cross-ref CSF `PR.AA-01`).
- [ ] If infra was reachable: rotate SSH keys, remove unknown authorized_keys, rotate any secrets the
      attacker could have read.
### 3. Eradicate
- [ ] Hunt for persistence the attacker may have left: new IAM users/roles, new API keys, new OAuth
      grants, new inbound firewall rules, cron jobs, webhooks, forwarding rules on mailboxes.
- [ ] Review the audit log for every action taken with the compromised credential during the exposure
      window; reverse unauthorized changes.
### 4. Recover
- [ ] Confirm the new credentials work and the service is healthy.
- [ ] Re-baseline: diff current IAM/config against known-good (IaC in git is your baseline).
### 5. Notify  (Lead approves; see § Notification Clock)
- [ ] If the compromise led to data access → switch to the Data Exposure notification path.
- [ ] If only the credential leaked with **no confirmed use**, typically no external notice yet — log
      the decision and monitor; revisit if use is later confirmed.
### 6. Post-mortem  (≤ 5 business days)
- [ ] How did the credential leak? (committed to git? phished? reused password?)
- [ ] File follow-up RISKS: "secrets in env files not in a manager", "no MFA on SEC-001",
      "no pre-commit secret scanning" → each a scored register entry.
```

---

### 5.4 RECOMMENDED — `## Runbook: Dependency CVE / Supply Chain`

```markdown
## Runbook: Dependency CVE / Supply Chain
**Severity (default):** SEV2 if internet-facing AND on CISA KEV / public PoC; else SEV3.
**Likely assets:** SVC-001 (public service), and the dependency manifests inventoried in Phase 1.

### 1. Detect / confirm
- [ ] Identify the package, version, CVE id, CVSS, and — critically — whether it's on **CISA KEV**
      (known exploited) and whether you actually *use the vulnerable code path*.
- [ ] Determine exposure: is the vulnerable component reachable from the internet (SVC-001) or dev-only?
### 2. Contain
- [ ] If actively exploited and exploitable here: apply a WAF rule / disable the feature / take the
      endpoint offline until patched.
### 3. Eradicate
- [ ] Upgrade to the fixed version; if no fix exists, apply the vendor mitigation or pin away from it.
- [ ] Rebuild and redeploy; verify the version in the running artifact (not just the lockfile).
### 4. Recover
- [ ] Smoke-test; re-enable any feature disabled in Contain.
### 5. Notify
- [ ] Usually internal-only unless the CVE was exploited against your data (→ Data Exposure path).
### 6. Post-mortem
- [ ] File a register risk if dependency scanning isn't automated (CSF `ID.RA`, `PR.PS`).
```

---

### 5.5 RECOMMENDED — `## Runbook: Outage / Availability`

```markdown
## Runbook: Outage / Availability
**Severity (default):** SEV1 if full prod outage for paying users; SEV2 partial; SEV3 brief/non-prod.
**Likely assets:** SVC-001 (app), DS-001 (database), and any single-points-of-failure from inventory.

### 1. Detect / confirm
- [ ] Confirm it's down for users (not just you): external check / status page / user reports. Note time.
### 2. Contain
- [ ] Roll back the last deploy if the outage started right after one (fastest fix 80% of the time).
- [ ] Fail over / restart the affected component (SVC-001, DS-001).
### 3. Eradicate
- [ ] Find root cause: resource exhaustion (disk/CPU/conns), bad deploy, expired cert (check cert assets!),
      upstream provider outage, DDoS.
### 4. Recover
- [ ] Restore service; if data was lost, restore DS-001 from the most recent good backup and note RPO.
- [ ] Verify with an end-to-end user-path check.
### 5. Notify
- [ ] Update the status page / affected customers per any SLA in the DPA.
### 6. Post-mortem
- [ ] File risks: "no auto cert renewal", "no DB backup test", "single AZ" → scored register entries.
```

---

## 6. § Post-Incident Review (PIR) template

Generate this section once; it's filled *after* an incident and is the bridge back into **Phase 3**
(every PIR action item that is a latent weakness becomes a scored risk).

```markdown
## Post-Incident Review — <incident id / date>
- **Severity:** SEV<n>     **Detected:** <ts>     **Contained:** <ts>     **Resolved:** <ts>
- **Time to detect (TTD):** <Δ>     **Time to contain (TTC):** <Δ>     **Time to recover (TTR):** <Δ>
- **Summary (3 sentences):** what happened, what data/service, impact.
- **Timeline:** chronological, UTC, one line per action (paste from the live timeline).
- **Root cause (5-whys, stop at the systemic cause, not "human error"):** …
- **What worked:** …
- **What didn't / where we got lucky:** …
- **Follow-up actions → register risks (Phase 3):**
  | Action | Becomes risk id | Owner | Treatment | Review date |
  |---|---|---|---|---|
  | e.g. enable MFA on SEC-001 | RISK-014 | <name> | mitigate | <date> |
- **Notification record:** who was told, when, by what channel (audit trail).
```

> **Blameless rule:** the PIR names *systemic* causes (missing control, no test, no backup), never an
> individual to blame. The output is *risks to fix*, not a scapegoat. "Human error" is never a root
> cause — ask *why the system allowed* the error.

---

## 7. Worked example — a filled Account-Compromise runbook

> Concrete example a senior operator would trust. References real asset ids
> (`SEC-001`, `SVC-001`, `DS-001`) and a real contact (`Priya Nair`). This is the *quality bar* for
> generated runbooks — note: not a single placeholder.

```markdown
## Runbook: Account Compromise  — EXAMPLE (filled)
**Severity:** SEV1 (the leaked key was the production AWS access key → admin blast radius).
**Likely assets:** SEC-001 (AWS IAM access key, prod), SVC-001 (Rails API on ECS), DS-001 (RDS Postgres)
**Owner during incident:** Incident Lead — Priya Nair (Signal: on contact tree)

### 1. Detect / confirm  — 02:14 UTC
- [x] GitGuardian alerted: `AKIA…` (key id ASIA-REDACTED) pushed to public repo `acme/api` commit `9f2c1a`.
- [x] Blast radius: SEC-001 is the prod deploy key → can read DS-001 snapshots and S3. Treated as SEV1.
- [x] Captured key id before rotating. Pulled CloudTrail for that access-key-id, window: push time → now.
### 2. Contain — 02:21 UTC
- [x] Deactivated + deleted access key SEC-001 in IAM. Issued new key, stored in AWS Secrets Manager,
      redeployed SVC-001 (ECS rolling deploy) — confirmed healthy at 02:39.
- [x] Rotated SVC-001 JWT signing secret → all user sessions invalidated. Enforced MFA on the IAM user.
### 3. Eradicate — 02:45 UTC
- [x] CloudTrail review: key used ONCE at 02:31 (a `GetCallerIdentity` — likely a scanner), NO data API
      calls, no new IAM users/roles, no new keys, no S3 GETs on DS-001 buckets. No persistence found.
### 4. Recover — 02:55 UTC
- [x] New creds verified. Service healthy. IAM diffed against Terraform baseline — clean.
### 5. Notify — 03:10 UTC
- [x] No confirmed data access → no customer/DPA notice required (decision logged by Priya Nair).
      Cyber-insurance carrier notified per policy (precautionary). Will revisit if CloudTrail shows use.
### 6. Post-mortem — filed 02 days later
- [x] Root cause: `.env` with the key was committed because it wasn't in `.gitignore` and there was no
      pre-commit secret scan. Filed RISK-021 (mitigate: add `gitleaks` pre-commit + CI) owner Priya Nair,
      review 2026-09-21. Filed RISK-022 (long-lived static IAM keys → move to short-lived OIDC roles).
```

---

## 8. Authoring checklist (run before declaring Phase 5 done)

- [ ] Header block present with real owner + next-review date.
- [ ] `## Severity Tiers` table present (SEV1/2/3) with clocks.
- [ ] `## Escalation & Contact Tree` — every internal role assigned to a **real** person; external
      table populated from `third-party-processor`/`domain` assets; **no `555-01xx`, no `example.com`**.
- [ ] `## Notification Clock` present, framed "not legal advice", with the evidence-preservation rule.
- [ ] `## Runbook: Data Exposure` — present, references ≥1 real asset id + ≥1 real contact, 6 phases.
- [ ] `## Runbook: Account Compromise` — present, references ≥1 real asset id + ≥1 real contact, 6 phases.
- [ ] Recommended runbooks (Dependency CVE, Outage) generated where relevant.
- [ ] Post-incident review template present and wired back to Phase 3 (risk ids).
- [ ] **Zero** of: `TODO`, `FIXME`, `TBD`, `<placeholder>`, `XXX`, `lorem`, `Jane/John Doe`,
      `example.com`, `555-0100..555-0199`. (The Phase-5 *gate* only fails on six of these —
      `TODO/FIXME/XXX/TBD/<placeholder>/example.com` — but treat the whole list as your bar.)
- [ ] Run `validate_register.py --dir ./risk --phase 5` → exit 0 + ledger `phase5 pass` line.
```
