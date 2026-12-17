---
name: ai-native-check
description: "Run the 4-stage / 12-question AI-native check before starting work (capability, stewardship, human agency, impact). Use on 'ai-native-check', '12 questions', or 'ai-native framework'."
allowed-tools: Read, Write
user-invocable: true
effort: low
metadata:
  author: Emmanuel Prouveze
  version: "1.0.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# /ai-native-check — 12 Questions for Everyday Work

> *"The ultimate objective is not to maximize your use of AI. It is to maximize the value of your work."*

Use this lightweight pre-task discipline before starting a non-trivial deliverable, strategy doc, customer workflow, or coding task. Works across Claude Code, Codex CLI, and Antigravity.

---

## Stage 1: Expand Capability
1. **Automation:** Can I eliminate unnecessary manual work without losing quality (or while improving it)?
2. **Augmentation:** Can I think better by using AI as a structured sparring partner to challenge my assumptions and test alternatives?
3. **Ambition:** Can I attempt something I could not do before due to limits in time, skill, or bandwidth?

## Stage 2: Exercise Stewardship
4. **Trust:** Is this data safe to use? Have I checked tool approval, privacy, confidentiality, and IP before pasting context?
5. **Efficiency:** Can I get the same or better result with fewer tokens, fewer iterations, a lighter model, or no AI at all?
6. **Verification:** How will I independently verify facts, calculations, assumptions, and code at a level matching the risk?

## Stage 3: Preserve Human Agency
7. **Ownership:** Can I stand behind, explain, and defend the final output rather than blindly forwarding AI text?
8. **Human Value:** What should I deliberately keep manual (interactions, empathy, relationships, judgment, accountability)?

## Stage 4: Multiply Impact
9. **Reuse:** Can I turn this into a reusable prompt, skill, template, or workflow so nobody starts from zero next time?
10. **Measurement:** What concrete metric improved (hours saved, cycle time, quality, cost, or risk avoided)?
11. **Advocacy:** Can this practical habit help colleagues, customers, or partners through firsthand evidence rather than hype?
12. **Sharing:** Did I pass on what I learned — both what worked and what broke?

---

## How to Run This Skill
When invoked on `<task>`:
1. Ask the user to briefly confirm any **Trust** boundary (sensitive data / approved tools) if unclear.
2. Give a crisp **4-stage action brief** (max 12 bullets): what to automate, what blind spots to spar on, what 2–3 claims/checks require independent verification, what human element stays strictly manual, and what reusable asset can come out of it.
3. Close with the loop reminder: **Try -> Verify -> Measure -> Share -> Refine.**
