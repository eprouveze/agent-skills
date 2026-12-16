# Extension design: participant input over Wi-Fi

The starter supports any number of named perspectives on a single facilitator’s screen. A perspective labels feedback. A shared-device workshop has one operator and one local store.

For independent input from participant devices, add a separately configured network mode. Keep the current launcher loopback-only. Do the first network rehearsal with fictional data.

## Access and views

- Pair each attendee using a short-lived invitation scoped to one workshop and one perspective. Show a QR code only after the facilitator enables the session. Exchange the invitation for a secure session and expire the invitation after use.
- Host the participant view on an approved HTTPS endpoint reachable from the meeting network. Verify access from a second device. Venue Wi-Fi can isolate clients, and microphone availability depends on browser capabilities and the transport.
- Give participants the active topic and the evidence intended for their audience. They can edit their own position and comment. The facilitator can move the agenda, review submitted perspectives and record the joint outcome.
- Enforce those permissions on each server route and response. Build a separate participant response containing only the current topic, approved evidence, that participant’s inputs and any published outcome. Raw feedback from other perspectives and full backup access stay with the facilitator unless explicitly shared.
- Keep typing available. Opt-in dictation should use an approved engine. Test microphone permissions and the intended language on the actual participant devices.

## Save and reconciliation

Store individual submissions by workshop, topic and perspective. Use revision checks for that individual record so unrelated edits can proceed in parallel. Use a separate revision for the facilitator’s joint decision. Acknowledge the stored revision to the submitting device and keep a retryable unsent edit if Wi-Fi drops. A simple polling loop can synchronize the active topic and published statuses. Add push updates if polling is insufficient.

Before deploying the extension, rehearse with two devices submitting at once. Check the wrong role cannot read or mutate another participant’s feedback, an expired invitation is rejected, reconnecting does not clobber edits, and the joint export contains the same reviewed outcomes the facilitator sees.
