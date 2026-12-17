---
name: interactive-workshop-builder
description: "Build and run a local, browser-based decision workshop across one or more sessions. Use for live clause or catalog reviews, participant feedback, recaps, and jointly reviewed decision records or term sheets."
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "1.0.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# Interactive Workshop Builder

Start from the runnable fictional workshop. Keep the facilitator’s decision path usable from one laptop, with a shared readback available at the end of each session.

## Run the three-day demo

From this skill directory, run these commands:

```sh
python3 scripts/serve.py --workspace .workshop-local
python3 tests/test_workshop.py
```

Run the test on its own or in a second terminal. The app uses Python 3.10+, SQLite and a precompiled browser UI. The server opens the browser at `http://127.0.0.1:48731`. Use `--no-open` for headless runs, `--port` for a port conflict, and `--workshop /path/to/workshop.json` to use a custom input. Use a workspace directory outside any shared or public checkout for real workshop data.

The demo follows three stages. On Day 1 review existing terms and record where each perspective stands. On Day 2 read the Day 1 recap and work through the catalog. On Day 3 review open items, confirm actions and generate the joint document. The demo has three perspectives. A one-person facilitator can capture input from any number of configured perspectives.

## Build your workshop

1. Copy [the runnable fictional input](assets/three-day-demo.json), set a unique workshop ID, and choose the document title and the perspective labels. Follow [the workshop contract](references/workshop-contract.md). Keep the real sources and output in the environment authorized to handle them.
2. Define the agenda by decision. Give each topic stable IDs, the actual wording or facts, the question, and a human-readable source. Use one topic for items decided together and preserve their individual identifiers in the evidence. Keep the same workshop and topic IDs when refreshing the source. If a saved topic needs to be removed, export or reconcile that decision first.
3. Start with a dated snapshot when it meets the meeting’s needs. If an approved live connector is required, fetch through an authorized backend and return the smallest source-linked result. Show retrieval time, gaps, and conflicts. Keep the last verified snapshot available. Credentials belong outside the UI and source data.
4. Customize [the UI assets](assets/workshop/) as needed. The TypeScript source is `app.ts`. After editing it, run `sh scripts/build.sh` with Node and npm to rebuild the checked-in JavaScript using the pinned compiler. The Python runtime has no package-install step.
5. Run on the actual presentation browser. Check screen readability, keyboard navigation, source wording, and microphone behavior. The dictation control requires on-device Web Speech support and the appropriate language availability. Type or paste in the same field when dictation is unavailable.

## Facilitate and close

- Use separate position buttons and comment fields for each perspective. Use the joint fields for the wording, status, next action, owner and due date. Choose **agreed in principle** for a joint working decision and **approved** only when the stated approval process is complete.
- The app autosaves to SQLite and waits for a successful save before changing topics. **Save now** is available for a manual checkpoint. Resolve any save warning before changing tabs or closing the workshop. One facilitator should edit the session at a time.
- **Download backup** saves the full workshop state, including working comments. **Restore backup** validates the workshop ID and uses a revision check. The local database retains the prior state before a successful restore. Keep backup files private to their intended audience.
- In the next session, use **Overview and recap** to review earlier decisions, actions and open items. An unset decision remains visible as open.
- Use **Review Term Sheet** to read the document together, revise the source fields, and export Markdown after everyone has reviewed the current wording. The export includes agenda titles and joint fields. Keep agenda titles and joint fields suitable for the intended audience. Perspective comments and raw evidence remain in the working state.

## Rehearse and verify

The standard-library test runs a real local server. It exercises saving, backup, restart, valid and invalid restore, revision conflicts and Term Sheet export. It checks that open items appear and private notes stay out of the joint export.

The optional browser test drives the actual controls through the same flow and checks the Day 2 recap. With Playwright installed and Chromium available, run `node tests/browser.mjs`. To test an installed browser or use an existing Playwright installation, set `WORKSHOP_CHROME_PATH` or `WORKSHOP_PLAYWRIGHT_MODULE`.

Before a live workshop, rehearse with fictional inputs. Stop and restart the server, restore a snapshot, carry over a decision, and review the final export together. Confirm the recipient can open the artifact.

For independent feedback from laptops or phones on the same Wi-Fi, use the opt-in [HTTPS participant mode](references/participant-mode.md). It pairs attendees to perspectives, shows the active topic, and sends their submissions into the facilitator’s view. The default launch runs only on localhost. Use the participant test to rehearse simultaneous submissions.
