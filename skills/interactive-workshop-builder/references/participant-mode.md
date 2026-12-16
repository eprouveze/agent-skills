# Participant mode over Wi-Fi

Participant mode adds a second, HTTPS-only listener for independently submitting feedback. The facilitator still uses the localhost screen. Leave participant mode off when one person is capturing the room’s feedback.

## Run a synthetic rehearsal

Use a private network where the facilitator’s laptop and participants’ devices can reach each other. Obtain a TLS certificate and private key for the laptop’s LAN IPv4 address whose issuing authority the intended devices trust. Keep those files outside the skill directory. Set `WORKSHOP_LAN_IP`, `WORKSHOP_TLS_CERT` and `WORKSHOP_TLS_KEY` to those values.

From this skill directory:

```sh
python3 scripts/serve.py \
  --workspace /path/to/private-workspace \
  --participant-bind "$WORKSHOP_LAN_IP" \
  --participant-port 48732 \
  --tls-cert "$WORKSHOP_TLS_CERT" \
  --tls-key "$WORKSHOP_TLS_KEY"
```

1. On the facilitator laptop, open the localhost URL printed by the server. Open **Participant access** and create a pairing link for each attendee’s perspective. Show the local QR code for the attendee to scan with their phone’s camera, or send the link directly. Both use the same invitation, which works once and expires after ten minutes. The app renders the QR code locally.
2. On each device, open its pairing link. Safari on an iPhone and Chrome on a laptop use the same participant page. The first time, verify the network, certificate trust, and that the browser can reach the participant address. Some venue Wi-Fi networks prevent direct device-to-device access.
3. On the facilitator laptop, open a topic. Participants see that topic’s title, question, and any dedicated `participantEvidence`. Ask them to submit together. The facilitator sees each saved submission under its perspective within the next polling cycle.
4. Review submissions and record the joint outcome in the facilitator UI. **Download backup** includes the saved participant submissions. **Review Term Sheet** and its export use the facilitator’s joint fields. At the end, use **End participant access** to revoke live sessions and unused links, and stop the server.

A participant can see their own submissions. The participant listener exposes the pairing, current topic and submission routes. The localhost listener handles navigation, invite creation, revocation, full backup, restore and Term Sheet export. Session cookies expire after 12 hours or when the facilitator revokes access. Backups contain feedback and exclude invite links and session credentials.

A participant draft stays in the tab through a reload where browser session storage is available. If the connection drops, review the draft and submit again once connected. The app detects competing edits to the same topic and perspective. Give different perspectives to independent contributors when separate attribution matters. If the facilitator has moved on, they can return to the topic to reopen it for submissions.

## Run the automated concurrency test

With Playwright, Chromium and OpenSSL available, run `node tests/participants.mjs`. This starts two isolated HTTPS browser clients, including a mobile viewport, and releases both submissions together. It checks the facilitator receives both, each participant sees only their own feedback, and facilitator-only routes stay off the participant listener. The test creates and removes its own temporary certificate and database. Chromium is configured to accept only that test key. No certificate or pairing credential is committed.

Set `WORKSHOP_TEST_PARTICIPANT_BIND` to the laptop’s private LAN IPv4 address to run the same test against its network interface. It defaults to loopback. A physical second device is still needed to verify the real Wi-Fi path, mobile browser behavior, and certificate trust on the meeting network.
