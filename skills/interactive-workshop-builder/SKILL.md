---
name: interactive-workshop-builder
description: Build or adapt a browser-based facilitation workspace for a live commercial, planning, or decision workshop. Use when participants need to review evidence, compare perspectives, record decisions and owners, and export a readback. Supports source snapshots and optional read-only headless CRM enrichment.
---

# Interactive Workshop Builder

Build one working screen per decision, with source material next to the question and a clear route from discussion to a shareable readback.

## Build the workshop

1. **Frame the decisions.** Identify the participants, meeting objective, and expected output. Group related decisions under a short agenda. For each topic, write the question, describe the current position, and identify the evidence and any open assumptions. Use stable IDs across sessions and revisions.
2. **Separate the code from the evidence.** Build with fictional inputs first. Put real evidence in a separate, minimal data file or approved data layer. Use [the workshop contract](references/workshop-contract.md) for the data model and [the fictional fixture](references/example.json) for a starting case. If another model or outside builder is involved, give it the schema and fixture and populate the real data in the environment authorized to handle it.
3. **Choose how facts reach the screen.** Prefer a dated, source-linked snapshot when the facilitator needs repeatability, offline use, or time to verify the data. If live freshness matters and the environment permits access, use its approved read-only API or connector through a trusted backend. Return just the fields needed for the decision. Keep connector credentials out of the browser and the workspace data file. Display the source and retrieval time. Handle missing, stale, and conflicting values explicitly, and let the facilitator keep using the last verified snapshot if the source is unavailable.
4. **Build for live facilitation.** Keep an agenda and progress visible. In each view, put the decision question next to the current wording or facts, with source links and assumptions immediately accessible. Provide separate working fields for each perspective and a joint result with status, owner, and due date. Where numbers are discussed, keep inputs editable, show the assumptions and their units, and label the calculation illustrative. Use a local or offline application for one facilitator when practical. Use an authenticated shared store when participants need separate access or concurrent editing.
5. **Keep decisions recoverable and readership explicit.** Preserve in-progress edits when navigating or reloading. Show actual save status and any failures. Provide a recovery snapshot where useful. Build the shareable readback from an explicit allowlist of joint fields. If participants require confidential notes, restrict access in the underlying storage and APIs as well as in the UI. With a single shared file, treat separate working fields as a facilitation aid and store genuinely private notes elsewhere.

## Verify before handing it over

- Open the app in the workshop browser and run a full topic with the fictional fixture. Confirm source links, keyboard navigation, visible progress, and readability on the screen that will be shared.
- Enter a joint outcome and a private sentinel. Reload, verify the intended state survives, and export the readback. Confirm the decision, owner, and date are present and that the private sentinel and any internal source details are absent from the export.
- If using backup and restore, try a round trip and a wrong-workshop import. Validate the schema and workshop ID before an import may replace anything. Preserve the current state on failure.
- If using a live source, exercise an unavailable or stale source path before the meeting. Clearly identify whether the session is using a dated snapshot or verified live data.
- Hand over the UI, its data-loading path, and a preview of the shareable output. Describe the data freshness and save behavior the facilitator should expect.

## Close the session

Read the joint outcomes back to participants. Keep proposed, agreed in principle, approved, and deferred outcomes distinct. Confirm owners and dates for unresolved items. Save the recovery copy where its audience can access it. Preview the shared file before distributing it through the authorized channel.
