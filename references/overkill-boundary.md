# Overkill Boundary — the cargo-cult firewall

> **Routing:** `SKILL.md` sends you here whenever a request smells like SOC 2 / ISO 27001
> evidence-collection, control attestation, auditor liaison, continuous-compliance tooling, or
> when you are simply unsure whether an ask is in scope. This file is the **single source of
> truth for what this skill does and — more importantly — what it refuses to do.** When in
> doubt, the default is *refuse the ceremony, deliver the artifact.*

This skill compresses the high-ROI core of a corporate GRC function into three durable,
machine-checkable artifacts (`risk-register.yaml`, `csf-scorecard.yaml`, `ir-plan.md`) plus a
one-page `exec-summary.md`. Everything past that core is **deliberately out of scope** for a solo
or small-team operator. This document exists because the risk register is the single most
cargo-culted artifact in all of GRC: it is trivial to produce a beautiful spreadsheet that
nobody owns, nobody re-scores, and nobody acts on. The firewall below is what keeps this skill
from becoming that spreadsheet.

---

## § 1. Why this boundary exists

The vetting research that scoped this skill pre-validated *exactly one* GRC trio as a survivor of
the "is this overkill for a solo operator?" test:

1. a **living risk register** (likelihood × impact, owner, treatment, review date),
2. a **NIST CSF 2.0 self-assessment scorecard** (six Functions, maturity tiers, evidence-or-gap),
3. a **lightweight, NIST-SP-800-61-flavored incident-response plan** (severity tiers, escalation
   tree, per-scenario runbooks, notification clock).

Everything else in a real GRC program — the SOC 2 / ISO 27001 evidence machinery, the auditor
relationship, the continuous-control-monitoring stack, the full ISMS with a Statement of
Applicability — exists to satisfy a **third-party assurance requirement**: an external auditor,
a certification body, or an enterprise procurement team that demands a signed attestation. A solo
operator has **no auditor and no certification deadline**. For them, that machinery delivers
near-zero risk reduction at very high recurring cost, and reliably collapses under its own
ceremony within two weeks. It is theater.

The distinction is sharp and worth internalizing:

| | This skill (IN scope) | The refuted machinery (OUT of scope) |
|---|---|---|
| **Purpose** | *Reduce the operator's actual risk* and make the picture survive across sessions. | *Prove to a third party* that controls exist and operated over a window. |
| **Audience** | The operator, future-them, and the occasional customer who asks "are you secure?" | An external auditor / certification body / enterprise procurement. |
| **Cadence** | Quarterly/annual + event-driven; self-policing via gates. | Continuous evidence capture, audit windows, annual recertification. |
| **Failure mode if forced** | Underused, but harmless. | Abandoned in 2 weeks; leaves a false sense of compliance. |
| **Cost to a solo op** | Hours per quarter. | Tens of hours/month + audit fees + tooling subscriptions. |

The skill's defensible edge is **decision discipline made durable**, not document production.
Producing a SOC 2 evidence workbook would directly undermine that edge: it trades the thing that
works (a small artifact a human will actually maintain) for the thing that rots (a large artifact
a human cannot maintain alone). So we refuse it on purpose, and we say why.

---

## § 2. IN scope — what this skill keeps

These are the only deliverables this skill produces. If a request maps cleanly to one of these,
proceed through the normal phase-gated lifecycle.

- **Living risk register** (`risk-register.yaml`): discrete risks, each with `id`, `title`,
  `owner`, deterministic `likelihood × impact → severity`, `status`, `treatment`, `target_state`,
  and a `review_date`. Validated so an orphan risk or an overdue acceptance **cannot pass the
  gate**.
- **NIST CSF 2.0 self-assessment scorecard** (`csf-scorecard.yaml`): the six Functions
  (Govern / Identify / Protect / Detect / Respond / Recover), the high-weight subcategories scored
  at a maturity tier (Partial / Risk-Informed / Repeatable / Adaptive) with an evidence-or-gap
  note and a `basis: evidence | self-reported` flag. Degrades gracefully to operator knowledge.
- **Lightweight incident-response plan** (`ir-plan.md`): severity tiers (SEV1–SEV3), an
  escalation/contact tree, a notification/legal clock, and per-scenario runbooks — *mandatory*:
  Data Exposure and Account Compromise; *recommended*: Dependency CVE and Outage. References real
  asset ids and real contacts, no placeholders.
- **Lightweight asset inventory** (`inventory.assets[]` inside the register): seeded by static
  scanning of repo / IaC / dependency manifests, completed by the structured interview. This is a
  *seed*, not a CMDB — see the boundary against full asset management below.
- **One-page exec summary** (`exec-summary.md`): top-8 ranked risks, a CSF tier-per-Function line,
  open/accepted/overdue counts, and the next review date.
- **Re-assessment loop**: on re-invocation, diff prior vs. current artifacts, surface drift, and
  **force explicit re-acceptance** of any open risk past its `review_date`. The framework is
  iterative; it is never "done."

---

## § 3. OUT of scope — refuse / redirect (decision table)

This is the firewall. Each row: the ask, why it's overkill *for a solo operator*, and what to do
instead. **Match the request against the "Trigger phrases" column; on a hit, do the "Instead"
action and use the refusal script in § 4.**

| # | Out-of-scope ask | Trigger phrases | Why it's overkill for a solo operator | Instead |
|---|---|---|---|---|
| 1 | **SOC 2 evidence collection** | "SOC 2 evidence", "evidence workbook", "collect evidence for our Type II", "screenshots for the auditor", "evidence request list / PBC list" | SOC 2 evidence proves controls *operated over a window* to an **auditor**. With no auditor and no Type II window, capturing evidence reduces no risk and consumes hours/week forever. | Refuse the evidence artifact. Offer the **CSF scorecard** as the honest, evidence-light posture answer, and note that *if* an auditor ever materializes, the scorecard is a head start on the readiness conversation — but it is not, and will not be presented as, audit evidence. |
| 2 | **Control attestation / continuous control monitoring (CCM)** | "attest our controls", "continuous compliance", "control attestation", "auto-collect control status", "compliance automation platform", "wire up Vanta/Drata/Secureframe" | Attestation is a signed claim to a third party that controls are effective; CCM is the tooling to keep that claim live. Both presuppose an assurance relationship the operator does not have, and lock them into a recurring SaaS + maintenance burden. | Refuse. Point out that the CSF scorecard already records control maturity with a `basis: evidence \| self-reported` honesty flag — that is the *self*-assessment equivalent without the attestation liability or the platform cost. |
| 3 | **Auditor / assessor liaison** | "draft a response to the auditor", "fill out this RFP security questionnaire as if certified", "talk to our CPA firm", "prepare for the audit kickoff" | There is no auditor. Acting as a liaison to a non-existent party, or answering a questionnaire *as if* certified, manufactures a false claim. | Refuse to impersonate a certified posture. Offer to populate a security questionnaire **honestly from the CSF scorecard + register**, clearly labeling self-assessed maturity and known gaps. Honesty is the deliverable, not a green checkmark. |
| 4 | **Full ISMS / Statement of Applicability (SoA) ceremony** | "ISO 27001 ISMS", "Statement of Applicability", "all 93 Annex A controls", "ISMS scope document + management review minutes", "internal audit programme" | A full ISMS with SoA over all Annex A controls, management reviews, and an internal audit programme is a multi-person, multi-month governance apparatus. For a solo op it is pure ceremony that will be abandoned. | Refuse the SoA/ISMS ceremony. The **CSF scorecard** is the proportionate framework anchor. If the operator genuinely needs ISO-shaped output later, the CSF→ISO crosswalk exists, but building the ISMS now is premature. |
| 5 | **Per-PR / per-commit security gating** | "block this PR on a risk check", "run the risk register in CI on every push", "fail the build if a new risk is added" | This skill is a **quarterly/annual + event-driven** ritual, not a per-PR linter. Wiring it into every PR creates noise and false precision; the review-date gate already forces timely re-entry. | Decline the per-PR wiring. The right per-PR tools are SAST/dependency scanners/secret scanners and (for design changes) a threat-modeling pass — not the whole register. Run *this* skill on a cadence and on real events (new datastore, incident, new data class). |
| 6 | **Deep per-threat analysis (STRIDE / attack trees / DFDs)** | "STRIDE this endpoint", "build an attack tree", "draw the data-flow diagram with trust boundaries", "enumerate every threat per component" | Decomposing a single component into per-element threats is a different, deeper craft. Re-deriving it here would duplicate a sibling skill and bloat the register with un-actionable detail. | **Delegate to `threat-model-studio`.** Run it on the target component, then *import its identified threats back into Phase 3 as seed risks* (one register row each, scored by `score_risks.py`). Compose, don't duplicate. |
| 7 | **Iterative governance of an AI/ML system (NIST AI RMF)** | "govern our LLM feature", "AI RMF", "model eval gate", "prompt-injection / hallucination / bias controls", "Map/Measure/Manage our model" | AI-specific harms (prompt injection, jailbreaks, hallucination, training-data leakage, over-reliance) need their own Map/Measure/Manage loop and offline eval rigor that this generic skill does not carry. | **Delegate to `ai-rmf-governor`.** It owns the AI-specific failure modes and eval gate. This skill may still hold the *organizational* risks around that system (e.g., "vendor model outage," "PII sent to a third-party API") as register rows, but the model-governance loop lives there. |
| 8 | **Penetration test / red-team execution** | "pentest my app", "run a red team", "actually exploit this", "scan me with Nessus/Burp and report findings" | This skill *plans and prioritizes* risk; it does not execute offensive testing. A pentest is a scoped, consented engagement with its own tooling and rules of engagement. | Decline execution. Capture "no recent pentest / no validation of control effectiveness" as a **register risk** (commonly maps to `DE.CM` / control validation gaps) with a treatment of "commission a scoped pentest" if warranted by severity. |
| 9 | **Legal / regulatory determination** | "are we GDPR compliant?", "do we have to notify under CCPA?", "is this a reportable breach?", "draft the regulator notification letter" | Breach-notification thresholds and obligations are jurisdiction-specific legal determinations. Stating them as fact would be unlicensed legal advice and could cause real harm if wrong. | Do **not** give a legal verdict. The IR plan's notification clock provides *generic, consult-your-jurisdiction* buckets (e.g., GDPR-72h-style, US-state-style) framed explicitly as decision-support, not legal advice, with a "preserve evidence / engage counsel" first step. |
| 10 | **Vendor security questionnaire as marketing** | "make us look SOC 2 ready", "answer 'yes' to all the controls", "we need this deal — just say we're compliant" | Inflating posture to win a deal manufactures a misrepresentation the operator will be liable for. The skill's entire value is honesty under a recognized framework. | Refuse to inflate. Offer an **honest, gap-flagged** questionnaire answer from the scorecard. A truthful "we self-assess at Tier 2 on X, here's our remediation timeline" is more durable in procurement than a lie that surfaces in due diligence. |

> **General rule:** if the request's *true purpose* is to satisfy a **third party's assurance
> demand** (auditor, certifier, procurement) rather than to reduce the operator's own risk, it is
> out of scope. Reduce risk → in scope. Prove to an outsider → out of scope (refuse/redirect).

---

## § 4. Refusal scripts

Use these templates verbatim or lightly adapted. They are short, name the in-scope alternative,
and never leave the user empty-handed. **Always offer the substitute in the same breath as the
refusal** — refusal without a redirect reads as unhelpful and invites the user to override.

### 4a. SOC 2 / ISO evidence or attestation (rows 1, 2, 3, 4, 10)

> I'm going to stop short of building the SOC 2 evidence workbook / control-attestation set, and
> here's the honest reason: that machinery exists to prove controls to an **external auditor**,
> and maintaining it is a continuous, multi-person job that reliably gets abandoned by a solo
> operator — leaving a *false* sense of compliance, which is worse than none. What actually
> reduces your risk here is the **NIST CSF 2.0 self-assessment scorecard** I can build now: it
> records where you stand on each control at a maturity tier, flags each as evidence-backed or
> self-reported, and names the gaps. That's the truthful posture answer you can hand a customer,
> and the genuine head-start if a real audit ever appears. Want me to generate that instead?

### 4b. Per-PR gating (row 5)

> I'd recommend *not* wiring the risk register into every PR. This is a quarterly/event-driven
> ritual, and the register's own review-date gate already forces you back in on time — per-PR
> runs just create noise and false precision. The right per-commit guards are your dependency/
> secret/SAST scanners. I'll run the full register on a cadence and whenever something material
> changes (new datastore, new data class, an incident). Shall I set the review cadence now?

### 4c. Deep threat work or AI governance (rows 6, 7)

> This is deeper than the register should go — and there's a sharper tool for it. For per-threat
> decomposition (STRIDE / attack trees / data-flow diagrams) use **threat-model-studio**; for
> governing an LLM/ML feature (prompt injection, hallucination, eval gates) use
> **ai-rmf-governor**. Run that, then bring the findings back here and I'll fold each one into the
> register as a scored risk row so it lands in your top-N and gets a treatment + review date.

### 4d. Legal determination (row 9)

> I can't give you a compliance verdict or tell you definitively whether this is a reportable
> breach — that's a jurisdiction-specific legal call, and getting it wrong is harmful. What I
> *can* do is walk you through the IR plan's notification clock, which lays out the generic
> "who-might-need-to-know and by-when" buckets as decision-support, plus the first move that's
> right in every jurisdiction: preserve evidence, don't delete logs, and engage counsel for the
> determination. Want the notification-clock section?

---

## § 5. Edge cases & judgment calls

The boundary is sharp in the table above, but real requests are fuzzy. These are the recurring
gray-zone calls and the ruling for each.

### 5a. "A customer asked if we're SOC 2 / are we secure enough?"
**Ruling: in scope — produce the CSF scorecard + register as the honest, evidence-light answer.**
This is the skill's headline use case, *not* a refusal. The output is explicitly **not** a SOC 2
attestation and must say so. Generate the scorecard, the top-N risk register, and a short cover
note framed as: *"We do not hold a SOC 2 report. Here is our self-assessed posture against NIST
CSF 2.0, our top risks and how we're treating them, and our gaps with timelines."* That honesty
is more durable in procurement than a borrowed checkmark. Never let the scorecard be relabeled or
presented as third-party-audited.

### 5b. "We're actually going to pursue SOC 2 / ISO next quarter."
**Ruling: partially in scope.** The skill is a legitimate *pre-readiness* step: the CSF scorecard
maps to many SOC 2 Trust Services Criteria and ISO Annex A controls and surfaces the obvious gaps
cheaply. Build the scorecard + register and *say* "this is readiness groundwork." But **do not**
build the evidence workbook, the SoA, or the attestation tooling — when the audit engagement is
real, a dedicated compliance platform or consultant owns that, and it's out of scope here.

### 5c. "Just add the SOC 2 controls list to the register."
**Ruling: redirect, don't merge.** The register tracks *risks*, not control checklists. Importing
all of SOC 2's controls as register rows floods the top-N with un-prioritized items and corrupts
the likelihood × impact discipline. Instead, score posture in the **CSF scorecard** (which is the
control-maturity artifact) and let only the *gaps that represent real risk* graduate into the
register as scored rows.

### 5d. "Generate the policies (acceptable use, access control, data retention…)."
**Ruling: out of scope for full policy authoring; in scope to flag the gap.** Writing a full
policy suite is ISMS ceremony. But "no documented access-control policy" is a legitimate **CSF
gap** (e.g., under `GV`/`PR.AA`) and can become a register risk with a treatment of "draft a
one-page access policy." Capture the gap; don't ship the 12-document policy binder.

### 5e. "Import the threat model / pentest report you don't have."
**Ruling: in scope to import, out of scope to produce.** If the operator *has* a threat-model
output (from `threat-model-studio`) or a pentest report, fold its findings into Phase 3 as seed
risks — that's compose-don't-duplicate working as designed. If they *don't*, do not generate one
here; delegate (row 6) or capture "no recent threat model / pentest" as a risk.

### 5f. "Wire validate_register.py into CI."
**Ruling: in scope, with a caveat.** Running the validator in CI (or a scheduled job) to catch
overdue reviews and schema drift is *good* — it's the self-policing mechanism working. That is
different from per-PR *risk gating* (row 5, refused). The distinction: validating the *existing*
register on a schedule = in scope; blocking *feature PRs* on risk-register changes = out of scope.

### 5g. Operator insists after a refusal.
**Ruling: explain once more, then defer to the human — but never silently fabricate.** State the
boundary and the reason a second time. If they still insist on, say, an evidence workbook, you may
help them understand the *shape* of SOC 2 evidence and point them to a compliance platform or
consultant who owns that domain — but you do **not** generate fabricated attestation artifacts, do
**not** answer a questionnaire as if certified (row 10), and do **not** produce anything that
misrepresents posture. The honest scorecard remains the offer.

---

## § 6. Quick self-check before producing any artifact

Run this five-question gate in your head before generating output. Any "yes" in the right column
means **stop and route to § 3 / § 4.**

| Question | In scope (proceed) | Out of scope (refuse/redirect) |
|---|---|---|
| Whose demand does this satisfy? | The operator's own risk reduction. | An external auditor / certifier / procurement team. |
| What is the artifact? | Risk register, CSF scorecard, IR plan, exec summary, asset-inventory seed. | Evidence workbook, SoA, attestation, policy binder, CCM tooling. |
| What's the cadence implied? | Quarterly / annual / event-driven. | Continuous evidence capture or per-PR gating. |
| Is it making a claim to a third party? | No — it's an internal, honesty-flagged self-assessment. | Yes — it asserts certified/effective controls to an outsider. |
| Is there a sharper sibling skill? | No — register/scorecard/IR is the right tool. | Yes — `threat-model-studio` (per-threat) or `ai-rmf-governor` (AI/ML). |

> **One-line invariant:** *Reduce the operator's risk → build it. Prove something to an outsider
> → refuse the ceremony and offer the honest scorecard instead.*
