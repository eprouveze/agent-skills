---
name: writer
description: "End-to-end flagship writing orchestrator: grounded research dossier -> 1-by-1 interview with persistent log -> audience/optics firewall -> skeleton + reader takeaway + multimedia plan -> draft + /deslop + /second-opinion review -> pre-publish QA. Use on '/writer', 'write an article', 'draft a flagship post'."
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Agent
user-invocable: true
metadata:
  version: "1.0.0"
  author: eprouveze
---

# /writer — Flagship Writing Orchestrator

A structured 6-stage pipeline for high-stakes essays, annual recaps, and technical posts. Separates research, interviewing, and audience guardrails from drafting so long-form pieces stay grounded in real evidence and never lose context across turns.

```
research ──▶ 1-by-1 interview (logged) ──▶ optics firewall ──▶ skeleton + takeaway ──▶ draft + /deslop ──▶ review + QA
```

## Workspace Layout

Create one folder per project (`docs/writing/<slug>/`):
- `brief.md` — goal, rough notes, target audience
- `research/` — primary data, telemetry, benchmarks, and charts
- `interview-log.md` — persistent 1-by-1 Q&A + synthesis (updated after every turn)
- `skeletons-and-media-plan.md` — audience firewall, outline, reader takeaway, and companion media
- `drafts/` — article and social companion drafts

---

## The 6 Stages

### Stage 1: Grounded Research Dossier
- Gather hard numbers, logs, or primary sources *before* interviewing the author.
- Write structured notes into `research/`. Never extrapolate unverified counts or quotes.

### Stage 2: 1-by-1 Interview + Persistent Log
- Ask **one sharp question at a time** (never dump 7 questions at once).
- Immediately after every reply, append **both** the author's answer and the editor's synthesis to `interview-log.md` so nothing is lost to context compaction.

### Stage 3: Audience & Optics Firewall
Before outlining, write an explicit 3-column table in `skeletons-and-media-plan.md`:
- What belongs in **Venue A** (e.g., personal / LinkedIn)
- What belongs in **Venue B** (e.g., technical blog / separate publication)
- What belongs in **Neither** (confidential customer numbers, private targets, sensitive credentials)

### Stage 4: Skeleton + Reader Takeaway + Multimedia Plan
- Approve section-by-section outlines (`1,000–2,500` words) before drafting.
- Include a concrete **reader takeaway** (copy-paste prompt, checklist, or open-source repo).
- Plan companion visuals up front (diagrams, SVG charts, carousels, or short explainer clips).

### Stage 5: Draft + `/deslop`
- Draft into `drafts/` with concrete specifics, zero filler openers, and clean punctuation.
- Run `/deslop` on every draft to strip AI-tell phrasing, repetitive cadence, and padded conclusions.

### Stage 6: Adversarial Review + Pre-Publish QA
- Run `/second-opinion` (or `/fusion` for high-stakes pieces) to challenge weak claims, missing evidence, or tone drift.
- Verify every number against Stage 1 `research/` notes, verify all links, and get the author's explicit sign-off before publishing.
