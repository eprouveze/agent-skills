# Workshop data contract

Use the smallest model that matches the meeting. The sibling fixture illustrates the generic model. The [runnable three-day fixture](../assets/three-day-demo.json) defines the starter’s concrete JSON shape.

| Record | Fields that matter |
| --- | --- |
| Workshop | Schema version, stable workshop ID, title, objective, date, participants or perspectives and agenda |
| Topic | Stable topic ID, agenda group, decision question, current position, references, optional scenarios and assumptions |
| Reference | Stable source ID, descriptive title, locator, as-of date, access classification and optional retrieved time |
| Session edits | Workshop ID, schema version, topic ID, per-perspective working notes, joint decision, status, next action, owner, due date and update time |
| Joint readback | Workshop title and date and an explicit projection of topic, joint outcome, status, next action, owner and due date; shareable citations only |

## Data and decisions

Keep the imported source baseline distinct from mutable session edits. An update to a reference or a later snapshot should preserve existing edits. If a topic is removed upstream, retain its recorded decision until the facilitator resolves it. Show conflicting facts side by side with dates and citations and capture which fact was used.

Use a controlled status set appropriate to the meeting, for example open, proposed, agreed in principle, approved and deferred. A decision starts open unless explicitly carried forward. A captured preference stays a preference. Record approval only against the workshop's designated authority and process.

A snapshot is a preselected data file with its own as-of time. A live lookup is optional and should run through an authorized service, with its result recorded as of retrieval. For catalog or pricing data, preserve the item identifier, currency, unit and effective date when relevant. A missing figure stays missing. Never infer a missing currency or unit from adjacent rows. If the live read fails, retain the last verified value together with its date and an explicit stale label.

## Edits and exports

For a single facilitator, scope saved edits to the workshop ID and schema version. The starter keeps an immutable input file and stores mutable edits in SQLite. Save on edits, show success after the write, and flush before exporting. A recovery JSON file should contain only the state needed to restore a session and be labeled for its intended audience. Validate references, recognized statuses and required fields; reject incompatible imports before mutation. Warn before replacing an in-progress session and retain a recoverable copy.

Participant mode exposes the active topic title, question and optional participantEvidence. Give those fields audience-appropriate content. It stores submissions independently by workshop, topic and perspective, with per-submission revision checks. Only the facilitator records the joint outcome. Render imported text as data. Build the client-facing export with a field allowlist so notes, raw connector responses, and internal source identifiers are excluded by construction. Preserve references only where the audience can access them.
