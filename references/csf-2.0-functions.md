# CSF 2.0 Functions, Maturity Tiers, Subcategory Catalog & Phase-1 Interview

> Loaded in **Phase 1** (asset taxonomy + interview) and **Phase 2** (CSF scoring). SKILL.md
> carries none of this; it routes here. Everything below is the framework knowledge the model
> needs to fill `csf-scorecard.yaml` and the `inventory.assets[]` block of `risk-register.yaml`
> exactly as `validate_register.py` expects.
>
> Authority: NIST Cybersecurity Framework (CSF) 2.0, published 2024-02-26. This file paraphrases
> the framework structure for a solo operator; it is not a substitute for the official Core. The
> subcategory IDs below are the real CSF 2.0 IDs — do not invent new ones.

---

## 1. The six Functions (CSF 2.0 Core)

CSF 2.0 organizes the Core into **six Functions**. They are concurrent and continuous, not a
sequence — but for scoring we walk them in the canonical order. **GV (Govern) is new in CSF 2.0**
and wraps all the others: it is the context in which the other five are prioritized and resourced.

| Code | Function | One-line intent (what "good" looks like for a solo operator) |
|------|----------|---------------------------------------------------------------|
| **GV** | **Govern** | You have *decided* what risk you'll tolerate, who owns it, and how you'll review it. Strategy, roles, policy, supply-chain oversight. |
| **ID** | **Identify** | You *know what you have* and what could go wrong: assets, data, the system's risk picture. You cannot protect what you haven't inventoried. |
| **PR** | **Protect** | Safeguards are *in place*: identity/MFA, least privilege, encryption, patching, backups, awareness. |
| **DE** | **Detect** | You would *notice* an anomaly or compromise — logging, monitoring, alerting. The function a solo operator scores lowest, honestly. |
| **RS** | **Respond** | When something fires, you can *act*: triage, contain, communicate, do forensics. (This is what the IR plan operationalizes.) |
| **RC** | **Recover** | You can *restore* normal operation: backups tested, recovery runbooks, comms during recovery. |

**Scoring order rule:** GV → ID → PR → DE → RS → RC. Score GV first because its targets
(risk tolerance, who is accountable) set the `target_tier` for everything downstream. A risk
tolerance you never wrote down means every other target is a guess.

**Mapping back to the lifecycle:**
- Phase 1 (asset inventory) is mostly **ID.AM** — you literally cannot score the rest without it.
- Phase 2 scores all six.
- Phase 3 converts **Phase-2 gaps** (tier below target) into discrete risks.
- The IR plan (Phase 5) is the operational substance of **RS** and **RC**.

---

## 2. Maturity tiers (the scoring scale)

CSF 2.0's own four Tiers describe *rigor of cyber-risk-governance practice*. We reuse them as the
per-subcategory maturity score, stored as integer `tier: 0..4`.

| Tier | Name | Observable signals (this is the decision rule) |
|------|------|--------------------------------------------------|
| **0** | Not applicable / absent | Explicitly N/A with a rationale (e.g. "no customer PII handled"), OR the practice genuinely does not exist *and you are recording that as the truth*. A `0` is a deliberate, justified mark — never a stand-in for "didn't get to it". |
| **1** | **Partial** | Ad-hoc, reactive, undocumented. Done "when I remember." No written policy. Knowledge lives only in the operator's head. Risk awareness is intuitive, not systematic. |
| **2** | **Risk-Informed** | The practice exists and is *informed by an understanding of the risk*, but is inconsistent — applied to some assets, skipped on others; maybe a note in a doc but not a followed policy; not reviewed on a cadence. |
| **3** | **Repeatable** | Written down + applied consistently across all relevant assets + reviewed on a defined cadence. A new asset gets the same treatment automatically. This is the realistic *target* for most solo-operator high-weight subcategories. |
| **4** | **Adaptive** | Tier 3 + measured with telemetry + improved from data and incidents. Controls auto-enforced (CI/policy-as-code), metrics tracked, lessons fed back. Rare and usually unnecessary for a solo operator; only target 4 where the asset is genuinely critical. |

**`basis` field (mandatory companion to every tier):**

| `basis` value | Meaning | When to use |
|---------------|---------|-------------|
| `evidence` | The tier is backed by something inspectable — a config, a CI check, a screenshot, a log sample, a static-scan finding. | You (or `inventory_assets.py`) can point at the artifact. |
| `self-reported` | The tier reflects the operator's honest statement with no inspectable artifact. | No telemetry/config to confirm. Common and acceptable — but see the tier cap in §6. |

**Hard rule:** never write a tier without a `basis` and a one-line `note`. A bare number is not a
score; it's a guess wearing a number's clothes.

---

## 3. Subcategory catalog (the solo-operator subset, with high-weight flags)

CSF 2.0 has 100+ subcategories. A solo operator should **not** score all of them — that is the
ceremony the skill exists to refuse. Below is a curated subset that explains what each subcategory
*means*; the **HW** column is illustrative guidance only.

> **AUTHORITATIVE high-weight set = whatever `scaffold_artifacts.py` pre-populates.** The Phase-2
> gate fires on every row in `csf-scorecard.yaml` that carries `high_weight: true` with a `tier:
> null`. The scaffold writes exactly these **24** rows, all `high_weight: true` — so *this* is the
> gate's required set (a different set in the prose below does not change what the gate checks):
>
> - **GV:** GV.RM-01, GV.RR-01, GV.SC-01, GV.PO-01
> - **ID:** ID.AM-01, ID.AM-05, ID.RA-01, ID.RA-05
> - **PR:** PR.AA-01, PR.AA-05, PR.DS-01, PR.DS-02, PR.PS-02, PR.IR-01
> - **DE:** DE.CM-01, DE.CM-09, DE.AE-02
> - **RS:** RS.MA-01, RS.MA-02, RS.CO-02, RS.AN-03
> - **RC:** RC.RP-01, RC.RP-03, RC.CO-03
>
> If you author a scorecard by hand instead of scaffolding, mark these 24 `high_weight: true`. The
> catalog tables below include some extra/alternate ids (e.g. GV.RM-06, PR.AA-02, ID.AM-07) as
> framework context — they are fine to add, but only rows you mark `high_weight: true` are gated.

> Columns: **ID** (real CSF 2.0 id) · **Question** (plain-English) · **HW** (illustrative
> high-weight Y/N — see the authoritative scaffold list above) · **Evidence that raises the tier** ·
> **Common solo-operator gap**.

### GV — Govern

| ID | Question | HW | Evidence that raises tier | Common solo-operator gap |
|----|----------|----|---------------------------|--------------------------|
| **GV.RM-01** | Are risk-management objectives agreed and a risk *tolerance* set? | **Y** | A written line: "I accept Low/Medium risk, I will fix High/Critical." | Never written; tolerance is implicit, so every "accept" is unanchored. |
| **GV.RM-06** | Is there a standard way to score and prioritize risk? | **Y** | This skill's `risk-scoring.md` matrix in use. | Risks ranked by gut, re-litigated every session. |
| **GV.RR-02** | Are roles/responsibilities for risk decisions assigned? | **Y** | Register `owner` + IR `incident lead` fields filled (even if it's "me"). | "Everyone/no one" owns it. |
| **GV.PO-01** | Is there a security policy, even a one-pager? | N | A `SECURITY.md` / policy note. | No policy; decisions are improvised. |
| **GV.SC-01** | Is supply-chain/third-party risk managed? | **Y** | List of processors (auth, hosting, email, payments) with what data each touches. | Vendors used; their data exposure never assessed. |
| **GV.SC-07** | Are third parties' risks assessed before/while using them? | N | A note per vendor on its blast radius. | Implicit trust in every SaaS. |

### ID — Identify

| ID | Question | HW | Evidence that raises tier | Common solo-operator gap |
|----|----------|----|---------------------------|--------------------------|
| **ID.AM-01** | Is hardware/host/service inventory maintained? | **Y** | `inventory.assets[]` populated (Phase 1). | No list of what's actually running. |
| **ID.AM-02** | Is software/dependency inventory maintained? | **Y** | Lockfiles + an SBOM-ish list; `inventory_assets.py` manifest scan. | "Whatever npm installed." |
| **ID.AM-05** | Are assets prioritized by criticality/classification? | **Y** | Each asset has `data_classification` + `exposure`. | All assets treated equally. |
| **ID.AM-07** | Is data inventoried and classified (where it lives)? | **Y** | Datastore assets tagged PII/regulated/confidential. | Don't know exactly where PII sits. |
| **ID.RA-01** | Are vulnerabilities in assets identified? | **Y** | `npm/pip audit`, Dependabot, CVE scan output. | No dependency auditing. |
| **ID.RA-05** | Are threats/likelihoods/impacts used to prioritize risk? | **Y** | The risk register itself (Phase 3). | Risk is a feeling, not a record. |

### PR — Protect

| ID | Question | HW | Evidence that raises tier | Common solo-operator gap |
|----|----------|----|---------------------------|--------------------------|
| **PR.AA-01** | Are identities and credentials managed? | **Y** | Password manager; no shared/static creds in code. | Reused passwords; secrets in `.env` committed. |
| **PR.AA-02** | Are identities authenticated (MFA)? | **Y** | MFA on every admin/cloud/registrar/email account. | MFA on "the important ones," not all. |
| **PR.AA-05** | Is access least-privilege / right-sized? | **Y** | Scoped tokens, per-service roles, no god-mode keys. | One root key used everywhere. |
| **PR.DS-01** | Is data-at-rest protected (encryption)? | **Y** | Disk/DB/bucket encryption on; secrets in a vault/secret manager. | DB and backups unencrypted. |
| **PR.DS-02** | Is data-in-transit protected (TLS)? | **Y** | HTTPS enforced; no plaintext internal hops. | Internal services on plain HTTP. |
| **PR.PS-01** | Is there a baseline secure config / hardening? | N | Hardened defaults, ports closed, no default creds. | Defaults left as-is. |
| **PR.PS-02** | Is software patched / kept current? | **Y** | Renovate/Dependabot merged regularly; OS auto-update. | Months-old dependencies. |
| **PR.IR-01** | Are networks/segments protected (firewall, no open ports)? | **Y** | Security groups deny-by-default; DB not internet-facing. | DB port `5432`/`27017` exposed to `0.0.0.0`. |

### DE — Detect

| ID | Question | HW | Evidence that raises tier | Common solo-operator gap |
|----|----------|----|---------------------------|--------------------------|
| **DE.CM-01** | Are networks/services monitored for anomalies? | **Y** | Uptime/error monitoring (e.g. health checks, Sentry). | No monitoring; you learn from users. |
| **DE.CM-03** | Is personnel/access activity monitored? | N | Login alerts, audit log on admin actions. | No record of who logged in when. |
| **DE.CM-09** | Are computing assets/software monitored for issues? | **Y** | Log aggregation; alert on auth failures / 5xx spikes. | Logs exist but nobody looks. |
| **DE.AE-02** | Are detected events analyzed to understand activity? | N | A place alerts land + a habit of triaging them. | Alerts go to an unread inbox. |

### RS — Respond

| ID | Question | HW | Evidence that raises tier | Common solo-operator gap |
|----|----------|----|---------------------------|--------------------------|
| **RS.MA-01** | Is an incident-response *process* executed when needed? | **Y** | The Phase-5 `ir-plan.md` exists and is runnable. | "I'll figure it out at 2am." |
| **RS.MA-02** | Are incidents triaged/categorized (severity)? | **Y** | SEV1/2/3 tiers defined in the IR plan. | No severity model; everything is panic. |
| **RS.AN-03** | Is forensics/root-cause analysis performed? | N | Post-incident review template; preserve-logs rule. | Logs wiped during cleanup. |
| **RS.CO-02** | Are stakeholders/authorities notified per obligations? | **Y** | Notification clock + contact tree in IR plan. | No idea who/when to notify on a breach. |

### RC — Recover

| ID | Question | HW | Evidence that raises tier | Common solo-operator gap |
|----|----------|----|---------------------------|--------------------------|
| **RC.RP-01** | Is a recovery plan executed (backups restore)? | **Y** | Backups exist **and a restore has been tested**. | Backups configured, never restored — Schrödinger's backup. |
| **RC.RP-03** | Is backup integrity verified before use? | N | Periodic restore drill / checksum. | Assume the backup is good. |
| **RC.CO-03** | Is recovery progress communicated to stakeholders? | N | A status-page / customer-comms step in the IR plan. | Silence during an outage. |

**Counts:** the authoritative Phase-2 gate set is the **24** rows `scaffold_artifacts.py`
pre-populates (listed in the box at the top of §3); the catalog above adds a few extra ids for
context. If the operator genuinely handles no personal/regulated data, data-centric rows such as
`PR.DS-01` and `RS.CO-02` may be scored `tier: 0` with a documented N/A rationale (the gate requires
a `note` on any `tier: 0` row) — but the *decision to N/A them is itself recorded*.

---

## 4. Asset taxonomy & data classification

Phase 1 must classify every asset along three axes. `inventory_assets.py` seeds candidates from
static scanning; the interview (§5) fills gaps. The validator requires each asset to carry
`type`, `data_classification`, and `exposure`.

### 4.1 Asset `type` enum

| `type` | What it is | Detection signal (`inventory_assets.py`) |
|--------|-----------|-------------------------------------------|
| `service` | A running app/API/worker. | Entrypoints, `Dockerfile`, `procfile`, server frameworks in manifests. |
| `datastore` | DB, cache, object store, queue holding state. | DB clients in manifests (`pg`, `mysql2`, `mongodb`, `redis`, `boto3` s3). |
| `secret` | A credential/key/token. | Secret regex hits (`AKIA…`, `-----BEGIN … PRIVATE KEY-----`, `password=`, high-entropy strings). |
| `third-party-processor` | External SaaS that touches your data. | SDK/API clients (`stripe`, `sendgrid`, `auth0`, `twilio`, analytics). `inventory_assets.py` emits this exact kebab form. |
| `endpoint` | A device/host with access (laptop, CI runner); also the form `inventory_assets.py` uses for an exposed port asset. | Interview, or an exposed `host:container` port in IaC. |
| `domain-cert` | A domain, DNS zone, TLS cert. | `*.tf` DNS records, registrar references; otherwise interview. |

### 4.2 Data classification enum (with the one-line test)

| `data_classification` | One-line test | Default handling expectation |
|-----------------------|---------------|------------------------------|
| `public` | "If this leaked on Hacker News, I'd shrug." | No special control. |
| `internal` | "Not secret, but not for the world — config, internal docs." | Access-controlled. |
| `confidential` | "Business-sensitive: source IP, contracts, financials." | Encrypted at rest + least privilege. |
| `pii` | "Identifies a *person*: email, name, IP+behavior, phone, address." | Encryption + access log + breach-notification obligations apply. |
| `regulated` | "Falls under a specific regime: payment-card (PCI), health (HIPAA), children (COPPA), EU (GDPR special category)." | Strictest controls + legal duty; usually a reason to *avoid* holding it. |

**Rule of escalation:** an asset takes the **highest** classification of any data it touches. A
`service` that reads a `pii` datastore is itself in scope for `pii`-grade protection.

### 4.3 Exposure enum

| `exposure` | Meaning | Risk weight |
|------------|---------|-------------|
| `internet-facing` | Reachable from the public internet. | Highest — drives likelihood up in Phase 3. |
| `internal` | Reachable only inside a private network/VPC. | Medium. |
| `local` | Local-only (dev machine, never deployed). | Lowest, but secrets here still leak via git. |

(Use kebab-case `internet-facing` — the form `inventory_assets.py` emits and `artifact-schemas.md`
documents. The validator does not enum-check the value, but keep it consistent.)

**The classic finding:** a `datastore` with `data_classification: pii` and
`exposure: internet-facing` is almost always a top-3 risk. `inventory_assets.py` surfaces the pieces
(a PII-shaped datastore and an exposed port) as separate candidate assets for you to relate.

---

## 5. The structured interview (Phase 1)

Static scanning sees code and config; it cannot see your laptop, your registrar, your backups, or
who has the keys. Ask these **questions in order**; each maps to the subcategory it feeds and the
asset/field it fills. Capture answers directly into the inventory and as `note`/`basis` on the
mapped subcategory. **Do not score Phase 2 until these are answered** — an unanswered question
becomes a `self-reported` gap, not a silent skip.

| # | Question | Feeds subcategory | Fills |
|---|----------|-------------------|-------|
| 1 | What data do you store, and what's the *most sensitive* item? | ID.AM-07 | `datastore` assets + `data_classification` |
| 2 | Where does that data physically live (which provider/region)? | ID.AM-07, GV.SC-01 | asset `notes` (residency) |
| 3 | Which services/datastores are reachable from the public internet? | PR.IR-01, ID.AM-05 | `exposure` |
| 4 | Who has admin/production access, and is MFA on for *all* of them? | PR.AA-02, GV.RR-02 | PR.AA-02 tier + `endpoint` assets |
| 5 | What third-party services touch your data (auth, email, payments, analytics, hosting)? | GV.SC-01, GV.SC-07 | `third-party-processor` assets |
| 6 | Are secrets in a manager/vault, or in env files / committed? | PR.AA-01, PR.DS-01 | PR.AA-01 tier + `secret` assets |
| 7 | Do you have backups — and have you ever *restored* one to confirm it works? | RC.RP-01, RC.RP-03 | RC.RP-01 tier (restore-tested gates tier ≥ 3) |
| 8 | If something broke at 2am, who gets paged and who decides? | RS.MA-01, GV.RR-02 | IR contact tree + incident lead |
| 9 | Would you *notice* a breach? What logging/alerting exists? | DE.CM-01, DE.CM-09 | DE tiers |
| 10 | Have you written down what risk level you're willing to live with? | GV.RM-01 | GV.RM-01 tier + risk tolerance |
| 11 | (If PII/regulated) Do you know your breach-notification obligations? | RS.CO-02 | RS.CO-02 tier + IR notification clock |
| 12 | Anything you already *know* is broken/risky that scanning won't see? | ID.RA-05 | seed risks for Phase 3 |

**Interview discipline:** if the operator says "I don't know," that is a valid, recorded answer —
it caps the corresponding subcategory at Tier 1 with `basis: self-reported`. Never upgrade a tier
to make the scorecard look better.

---

## 6. Graceful-degradation rules (scoring with no telemetry)

The skill must deliver value with zero live cloud/SIEM access. When evidence is thin, degrade —
never fabricate.

1. **No artifact → `basis: self-reported`.** If you cannot point at a config/log/scan, the basis is
   self-reported. State it plainly in the `note`.
2. **Tier cap with zero evidence: 2.** A control with *no* inspectable evidence is capped at
   **Tier 2** regardless of how confident the operator sounds. Tier 3 ("repeatable, reviewed") and
   Tier 4 ("measured") *require* evidence by definition — a self-report cannot reach them. The
   validator does not enforce this cap (it can't see evidence), so it is a **golden rule the model
   enforces**.
3. **Never invent a passing control.** "Probably encrypted" is Tier 1 `self-reported`, not Tier 3.
   If the operator isn't sure data-at-rest is encrypted, it isn't.
4. **Static-scan findings are evidence.** An `inventory_assets.py` finding (exposed port, committed
   secret) is `basis: evidence` and usually *lowers* the relevant tier — and seeds a Phase-3 risk.
5. **"Don't know" ≠ "fine."** Unknown detection capability is Tier 1, not Tier 0 and not skipped.
   The point of the scorecard is to make unknowns visible.
6. **N/A is a decision, not an escape.** `tier: 0` is only valid with a written N/A rationale in the
   `note`. "Didn't get to it" is never Tier 0 — it's the reason the Phase-2 gate fails.

---

## 7. Worked example — filled scorecard fragment

Two Functions, six subcategories, in the exact `csf-scorecard.yaml` shape `validate_register.py`
checks (see `references/artifact-schemas.md` for the full schema). Note the mix of `evidence` and
`self-reported`, the tier cap in action, and gaps that will become Phase-3 risks.

```yaml
schema_version: 1
functions:
  - id: PR
    name: Protect
    subcategories:
      - id: PR.AA-02            # MFA
        tier: 2
        target_tier: 3
        high_weight: true
        basis: self-reported
        note: >-
          MFA enabled on GitHub, AWS root, and email. NOT on the domain registrar
          or the Stripe dashboard. Inconsistent => Tier 2, capped at 2 (no inspectable
          evidence of org-wide enforcement). Gap -> Phase-3 risk R-004.
      - id: PR.DS-01            # data at rest
        tier: 1
        target_tier: 3
        high_weight: true
        basis: evidence
        note: >-
          inventory_assets.py found DATABASE_URL with sslmode disabled and the RDS
          instance has StorageEncrypted=false in main.tf. Unencrypted at rest =>
          Tier 1, evidence-backed. Gap -> Phase-3 risk R-001 (likely High).
      - id: PR.IR-01            # network protection
        tier: 1
        target_tier: 3
        high_weight: true
        basis: evidence
        note: >-
          docker-compose.yml maps postgres 5432:5432 on 0.0.0.0; security group in
          main.tf allows 0.0.0.0/0 on 5432. Internet-facing datastore => Tier 1.
          Gap -> Phase-3 risk R-002 (likely Critical: pii + internet_facing).
      - id: PR.PS-02            # patching
        tier: 2
        target_tier: 3
        high_weight: true
        basis: evidence
        note: >-
          Dependabot enabled (config present) but 14 open PRs unmerged for >60 days.
          Tooling exists, not consistently applied => Tier 2. Gap -> Phase-3 risk R-005.

  - id: RC
    name: Recover
    subcategories:
      - id: RC.RP-01            # recovery / backups
        tier: 1
        target_tier: 3
        high_weight: true
        basis: self-reported
        note: >-
          Automated nightly RDS snapshots configured (evidence) BUT operator confirms
          a restore has never been tested (interview Q7). Untested backup => Tier 1,
          capped: cannot claim "repeatable recovery" without a restore drill.
          Gap -> Phase-3 risk R-003.
      - id: RC.RP-03            # backup integrity
        tier: 0
        target_tier: 1
        high_weight: false
        basis: self-reported
        note: >-
          N/A for now: single-operator, no integrity-verification process exists and
          none is planned this quarter. Recorded as a conscious deferral, not a skip.
```

**How this fragment drives the next phases:**
- Four high-weight subcategories sit **below `target_tier`** (PR.AA-02, PR.DS-01, PR.IR-01,
  PR.PS-02, RC.RP-01) → each becomes a **candidate risk in Phase 3** (R-001…R-005), scored by
  `score_risks.py`.
- `PR.IR-01` (internet-facing `pii` datastore) is flagged by the inventory scan and will almost
  certainly land **Critical** — it is the kind of finding the whole skill exists to surface before
  an incident does.
- `RC.RP-03` is a *legitimate* Tier 0 with rationale; the Phase-2 gate passes because it is
  non-high-weight and the N/A is documented. Had it been `null`, the gate would fail.

---

## 8. Quick checklist for Phase 2 exit

Before running `validate_register.py --phase 2`, confirm:

- [ ] Every **high_weight: true** subcategory has a non-null integer `tier` (0–4).
- [ ] Every scored subcategory has a `basis` (`evidence` or `self-reported`) and a one-line `note`.
- [ ] No `tier: 3` or `4` rests on `basis: self-reported` (Tier-2 cap honored).
- [ ] Every `tier: 0` carries a written N/A rationale in its `note`.
- [ ] Each Function (GV, ID, PR, DE, RS, RC) has all its high-weight subcategories present.
- [ ] Subcategories below `target_tier` are noted as future Phase-3 risk seeds.
- [ ] Interview questions 1–12 are all answered or explicitly marked "don't know" (→ Tier 1).

If any box is unchecked, the gate fails — fix it, do not advance.
