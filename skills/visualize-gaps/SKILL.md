---
name: visualize-gaps
description: "Single-file HTML dashboard visualizing plan coverage gaps (needs an evaluate-plan result). Use on 'visualize gaps', 'show coverage', 'coverage dashboard', 'gap report'."
allowed-tools: Read, Write, Glob
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: <path-to-coverage-report>
  companion: evaluate-plan
---

# Visualize Gaps

Generate a stakeholder-ready HTML dashboard from a plan coverage evaluation.

**Prerequisite**: Run `/evaluate-plan` first. This skill consumes the coverage report it produces.

## Input: Finding the Coverage Data

Locate the coverage data in this order:

1. **File argument** — if the user provides a path (e.g., `visualize gaps @docs/coverage.md`)
2. **Conversation context** — if `/evaluate-plan` was run in this session, use its output directly
3. **Known file** — check for `docs/EVALplancoverage.md` in the project root
4. **Ask the user** — if none found, ask where the coverage data lives

## Output

Generate a **single self-contained HTML file** — no external dependencies.

**Default output path**: `docs/plan-coverage-dashboard.html`
If a different location is requested, use that instead.

## Audience

A product lead or VP who needs to understand in under 60 seconds:
1. How confident can I be in this plan?
2. Where are the biggest risks?
3. What needs to happen to get to full coverage?

## Required Sections

### 1. Hero: Verdict, then Coverage Score

- If the report has an evaluate-plan v2 verdict block (`COVERAGE` / `CONSISTENCY` / `READINESS` / `OVERALL`), lead with **OVERALL** (`READY` / `NOT READY`) and the three gate chips. The coverage score sits beneath it, never larger: a 97% score must not read as "safe to implement" when Consistency failed. List High contradictions in the Risks column (section 2).
- Large, prominent score with visual indicator (progress ring, gauge, or arc)
- Coverage composition bar: X covered / Y partial / Z missing
- Before/after arc if data exists: "Initial Plan -> After Remediation -> Full Alignment Target"
- **Must be above the fold** — no scrolling to find the headline

### 2. Strengths & Risks (two-column layout)

| Left Column: What's Strong | Right Column: What's at Risk |
|---|---|
| Areas at 100% or near-100% coverage | Areas with significant gaps |
| Builds stakeholder confidence | Severity indicators on each item |

### 3. Top Gaps & Why They Matter

Prioritized list of the 5-10 highest-impact gaps. Each gap includes:
- Requirement reference (PRD ID or section name)
- Severity label: `CRITICAL` / `IMPORTANT` / `DETAIL`
- One sentence: what's missing
- One sentence: what breaks or degrades without it

### 4. Coverage by Severity

Visual breakdown showing coverage for each severity tier:
- Critical requirements: X% covered (full/partial/missing breakdown)
- Important requirements: X% covered
- Detail requirements: X% covered

A plan that covers 90% of details but 60% of critical items is not a 90% plan — make this visible.

### 5. Coverage by Functional Area

Grid or table showing each major feature area with its coverage percentage. Use progress bars and color to make it scannable at a glance.

### 6. Remediation Roadmap

Include when there are gaps to close. Show 2-4 workstreams (skip only if coverage >= 95%):
- Workstream name/theme, gaps addressed (requirement IDs), and estimated coverage impact

### 7. Appendix: Full Gap List (collapsible)

Complete table of all requirements with coverage status, collapsed by default, filterable or sortable by status, severity, or functional area.

## Design Specification

- **Style:** GitHub coverage dashboard meets product brief (`-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`)
- **Dark Palette:** Background `#1a1d24`, Surface `#21252b`, Text `#e1e4e8`, Covered `#28a745`, Partial `#fd7e14`, Missing `#dc3545`, Secondary muted blue/purple
- **Constraints:** Single HTML file, inline `<style>` and minimal vanilla `<script>` (collapsible sections + filters), zero CDN links or external frameworks

## Cross-Harness Notes

- **Claude Code / Codex:** Read the coverage report and write `docs/plan-coverage-dashboard.html` directly using file tools.
- **Antigravity (`agy`):** Works identically with `read_file`/`write_file`; when delegating HTML synthesis via CLI, always run `agy -p "<prompt>" </dev/null` and verify the output file opens cleanly.

## Anti-Patterns

- **Dumping raw data without hierarchy:** Build a decision-making artifact, not a spreadsheet.
- **Burying risks:** Stakeholders must see what is missing without hunting.
- **Showing score without severity context:** A high overall score can mask critical gaps.
- **Skipping the before/after narrative:** Show the improvement arc when remediation data exists.

## Gotchas

- Never inflate a plan as "READY" on the hero badge when `CONSISTENCY` or `READINESS` failed — OVERALL verdict always outranks raw percentage.
- Never link external fonts, CDNs, or scripts; the dashboard must open identically offline or via email.
- Do not fabricate requirement counts or remediation numbers if `/evaluate-plan` has not been run yet — locate or ask for the real coverage report first.
