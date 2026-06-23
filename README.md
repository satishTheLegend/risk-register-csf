<a name="top"></a>

<div align="center">

<img src="assets/banner.svg" alt="Risk Register & NIST CSF Self-Assessment with Lightweight IR Plan — a Claude Code Skill" width="100%" />

<br/>
<br/>

[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-8A63D2?style=for-the-badge&logo=anthropic&logoColor=white)](https://github.com/satishTheLegend/risk-register-csf)
[![License: MIT](https://img.shields.io/badge/License-MIT-3FB950?style=for-the-badge)](https://github.com/satishTheLegend/risk-register-csf/blob/main/LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-FF6B6B?style=for-the-badge)](https://github.com/satishTheLegend/risk-register-csf/pulls)
[![NIST CSF 2.0](https://img.shields.io/badge/NIST-CSF%202.0-0EA5E9?style=for-the-badge)](https://github.com/satishTheLegend/risk-register-csf)

[![Stars](https://img.shields.io/github/stars/satishTheLegend/risk-register-csf?style=flat-square)](https://github.com/satishTheLegend/risk-register-csf/stargazers)
[![Forks](https://img.shields.io/github/forks/satishTheLegend/risk-register-csf?style=flat-square)](https://github.com/satishTheLegend/risk-register-csf/network/members)
[![Issues](https://img.shields.io/github/issues/satishTheLegend/risk-register-csf?style=flat-square)](https://github.com/satishTheLegend/risk-register-csf/issues)
[![Last Commit](https://img.shields.io/github/last-commit/satishTheLegend/risk-register-csf?style=flat-square)](https://github.com/satishTheLegend/risk-register-csf/commits)

<br/>

[⭐ Star this repo](https://github.com/satishTheLegend/risk-register-csf/stargazers) &nbsp;·&nbsp; [🍴 Fork](https://github.com/satishTheLegend/risk-register-csf/fork) &nbsp;·&nbsp; [🐛 Report a bug](https://github.com/satishTheLegend/risk-register-csf/issues/new)

<br/>

**[Purpose](#-purpose) · [What it does](#-what-it-does) · [Metadata](#-metadata) · [Installation](#-installation) · [How it works](#-how-it-works) · [Usage](#-usage-examples) · [Structure](#️-skill-structure) · [Contributing](#-contributing)**

</div>

---

## 🎯 Purpose

A solo or small-team operator carries real security and compliance risk — a customer asks *"are you SOC2-ish?"*, a leaked secret exposes user data, a critical dependency has no recovery plan — but usually has no structured way to know what they're exposed to or where the gaps are. They either ignore it entirely and get blindsided, or they overreact and try to bootstrap a full ISO program that collapses under its own ceremony in two weeks.

**`risk-register-csf` is the missing middle artifact.** It compresses the corporate GRC function — the security committee, risk officer, and IR owner — down to its high-ROI core: a one-page picture of *"here are my top risks ranked by likelihood × impact, here's what I'm doing about each, here's where I score on a recognized framework, and here's exactly what I do at 2am when something breaks."*

It deliberately **excludes** the part the research refutes as overkill for a solo operator: SOC2/ISO evidence-collection machinery, auditor liaison, and continuous control-attestation tooling. It compresses the artifact and the gate — not the committee meeting.

## ✨ What it does

End-to-end, this skill builds and maintains your security risk program as three durable, machine-checkable artifacts plus a one-page summary:

- **🗂️ Scopes & inventories** — scans the repo, IaC, and dependency manifests for data-handling signals (secret patterns, DB clients, PII-ish fields, exposed ports) and runs a short structured interview to seed an asset inventory. Degrades to interview-only if nothing is found.
- **📊 NIST CSF 2.0 self-assessment** — scores all six Functions (Govern / Identify / Protect / Detect / Respond / Recover) by high-weight subcategory at a maturity tier (Partial → Risk-Informed → Repeatable → Adaptive) with an evidence-or-gap note. With no telemetry it marks `basis: self-reported` and caps the tier — never fabricates.
- **⚖️ Living risk register** — turns gaps into discrete risks, each with a **deterministic** likelihood × impact severity, an owner, a treatment decision (`mitigate / accept / transfer / avoid`), a target state, a review date, and a status.
- **🚨 Lightweight IR plan** — a runnable 2am playbook: severity tiers, an escalation/contact tree, the legal/notification clock, and per-scenario runbooks (mandatory: data exposure & account compromise) that reference *real* assets and contacts, not placeholders.
- **🔁 Re-assessment loop** — on re-run it diffs prior artifacts to surface drift (new/closed risks, score deltas, status changes) and **forces explicit re-acceptance** of any open risk past its review date. The framework is iterative and never "done".

The differentiator is **decision discipline made durable**: a recognized framework so scoring is anchored not vibes, machine-validatable artifacts that *fail* on an orphan or overdue risk, a deterministic scorer so risks aren't re-litigated each session, and a diff loop that surfaces drift. It self-polices instead of rotting into an ignored spreadsheet.

## 📋 Metadata

| Field | Value |
|---|---|
| **Skill name** | `risk-register-csf` |
| **Command** | `/risk-register-csf` |
| **Type** | Claude Code Skill (governance / GRC) |
| **Format** | `SKILL.md` + references + Python scripts |
| **Framework** | NIST CSF 2.0 |
| **License** | MIT |

## 📦 Installation

Clone the repo into your Claude Code skills directory.

**User-level (available in every project):**

```bash
git clone https://github.com/satishTheLegend/risk-register-csf.git \
  ~/.claude/skills/risk-register-csf
```

**Project-level (scoped to one repo):**

```bash
git clone https://github.com/satishTheLegend/risk-register-csf.git \
  .claude/skills/risk-register-csf
```

**As a git submodule (to track upstream updates):**

```bash
git submodule add https://github.com/satishTheLegend/risk-register-csf.git \
  .claude/skills/risk-register-csf
```

Once installed, Claude Code auto-discovers the skill — no further configuration needed. Restart your session if it was running during install.

## 🚀 How it works

The skill **auto-activates** when Claude detects you're touching your own security, risk, or compliance posture — you don't have to invoke it explicitly. It pattern-matches on triggers such as:

- *"risk register"*, *"threat"*, *"exposure"*, or *"what could go wrong with this system"*
- *"are we SOC2-ish?"*, *"secure enough?"*, or audit / customer security-review prep
- a **data breach**, **leaked secret**, **account compromise**, incident, or 2am-outage plan
- naming **NIST CSF**, **CSF 2.0**, **ISO 27001**, or a maturity / control self-assessment
- any periodic (quarterly / annual) security review
- a prior `risk-register.yaml` / `csf-scorecard.yaml` / `ir-plan.md` exists and may be stale

You can also invoke it directly with `/risk-register-csf`.

Under the hood it runs a **dependency-ordered, phase-gated lifecycle** where gates are decided by a script's exit code — never by the model. Each crossing is recorded in an append-only `.risk-ledger.jsonl`, and a phase may not begin until the prior phase's `pass` line exists:

1. **Scope & asset inventory** → `scaffold_artifacts.py` + `inventory_assets.py` + interview
2. **CSF 2.0 self-assessment** → score every Function's high-weight subcategories (no silent skips)
3. **Risk identification & scoring** → `score_risks.py` for deterministic likelihood × impact severity
4. **Mitigation & treatment** → explicit decision per risk; **no open risk overdue for review** (the anti-rot gate)
5. **IR plan generation** → mandatory data-exposure & account-compromise runbooks with real references
6. **Persistence & exec summary** → all artifacts validate against schema
7. **Re-assessment loop** *(revisitable)* → `diff_assessment.py` surfaces drift and forces re-acceptance

It **delegates deep per-threat work** (STRIDE, attack trees, data-flow diagrams) to `threat-model-studio`, AI/ML governance to `ai-rmf-governor`, and **refuses** SOC2/ISO evidence-collection and control-attestation work as out of scope.

## 💡 Usage examples

### Stand up a risk program from scratch

> "I'm shipping a small SaaS and a customer just asked if we're 'SOC2-ish'. I have no idea where we stand. Can you figure out what we're exposed to?"

Scans the repo, IaC, and manifests to seed an asset inventory, runs the structured interview, scores all six NIST CSF 2.0 Functions, derives a ranked risk register with deterministic severities and treatment decisions, and generates a 2am IR plan — leaving you with `risk-register.yaml`, `csf-scorecard.yaml`, `ir-plan.md`, and a one-page `exec-summary.md`. (And it declines to fabricate SOC2 evidence — that's deliberately out of scope.)

### React to a leaked secret

> "We just found an AWS key committed to git history last week. What now, and what does this mean for our risk picture?"

Walks the **account-compromise** and **data-exposure** runbooks from the IR plan, then folds the exposure back into the register as a scored risk with an owner, a treatment decision, and a review date — so the incident updates your standing posture instead of evaporating once the fire is out.

### Quarterly re-assessment

> "It's been a quarter since our last security review — has anything drifted?"

Snapshots the current artifacts, runs `diff_assessment.py` against the prior set to report new/closed risks, severity deltas, and status changes, then **forces re-acceptance** of every open risk past its review date (bump the date with a fresh sign-off or change the treatment) before the validation gate will pass with zero overdue reviews.

## 🗂️ Skill structure

```text
risk-register-csf/
├── SKILL.md                          # Skill definition, lifecycle & golden rules
├── README.md                         # You are here
├── assets/
│   └── banner.svg                    # Repo banner
├── references/
│   ├── csf-2.0-functions.md          # CSF 2.0 Functions, subcategories, maturity tiers, interview
│   ├── risk-scoring.md               # Likelihood/impact rubrics, severity matrix, treatment tree
│   ├── ir-plan-playbook.md           # Severity tiers, escalation tree, runbook templates
│   ├── overkill-boundary.md          # The cargo-cult firewall: what is deliberately out of scope
│   └── artifact-schemas.md           # YAML/MD schemas for every artifact and the ledger
├── scripts/
│   ├── _risklib.py                   # Shared helpers
│   ├── scaffold_artifacts.py         # Emit empty schema-correct artifacts + ledger
│   ├── inventory_assets.py           # Static-scan repo/IaC/manifests to seed assets (redacts secrets)
│   ├── score_risks.py                # Deterministic likelihood × impact → severity + ranked top-N
│   ├── validate_register.py          # THE gate engine: exit 0 pass / exit 1 fail; writes ledger line
│   └── diff_assessment.py            # Drift report for the re-assessment loop
└── evals/
    └── evals.json                    # Behavioral evals for the skill
```

## 🤝 Contributing

Contributions are welcome! If you have an idea, a bug, or an improvement:

1. 🍴 [Fork the repo](https://github.com/satishTheLegend/risk-register-csf/fork)
2. 🌱 Create a feature branch (`git checkout -b feature/your-idea`)
3. ✅ Commit your changes with a clear message
4. 🚀 Open a [pull request](https://github.com/satishTheLegend/risk-register-csf/pulls)

Found a problem or have a request? [Open an issue](https://github.com/satishTheLegend/risk-register-csf/issues/new).

## ⭐ Show your support

If this skill saved you from improvising your first incident at 2am, consider giving it a star — it helps others find it.

[![Star on GitHub](https://img.shields.io/badge/⭐%20Star%20this%20repo-on%20GitHub-8A63D2?style=for-the-badge)](https://github.com/satishTheLegend/risk-register-csf/stargazers)

## 📄 License

Released under the **MIT License**. See [`LICENSE`](https://github.com/satishTheLegend/risk-register-csf/blob/main/LICENSE) for details.

---

<div align="center">

Made with 💜 for the Claude Code community

[⬆ Back to top](#top)

</div>
