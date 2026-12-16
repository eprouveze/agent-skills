#!/usr/bin/env python3
import argparse
import json
import sqlite3
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from participants import COOKIE, SESSION_SECONDS, ParticipantError, Participants, open_participant_server, read_json

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "workshop"
HOST = "127.0.0.1"
STATUSES = ("open", "proposed", "agreed in principle", "approved", "deferred")
JOINT_FIELDS = ("status", "decision", "nextAction", "owner", "due")


def indexed(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Expected a non-empty list")
    result = {}
    for item in items:
        key = item["id"]
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("Record IDs must be unique non-empty strings")
        result[key] = item
    return result


def load_workshop(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["schemaVersion"] != 1 or not isinstance(data["id"], str) or not data["id"]:
        raise ValueError("Expected a version 1 workshop with a stable ID")
    people = indexed(data["perspectives"])
    sessions = indexed(data["sessions"])
    topics = indexed([topic for day in sessions.values() for topic in day["topics"]])
    for record, keys in [(data, ("title", "documentTitle")), *(
        (person, ("label",)) for person in people.values()), *(
        (day, ("title", "objective")) for day in sessions.values()), *(
        (topic, ("title", "question", "evidence", "source")) for topic in topics.values())]:
        if any(not isinstance(record[key], str) or not record[key].strip() for key in keys):
            raise ValueError("Required workshop text is missing")
    if any(not isinstance(topic.get("participantEvidence", ""), str) for topic in topics.values()):
        raise ValueError("Participant evidence must be text")
    if any(not day["topics"] for day in sessions.values()):
        raise ValueError("Every session needs at least one topic")
    return data, people, topics


def clean_edits(edits, people, topics):
    if not isinstance(edits, dict) or edits.keys() - topics.keys():
        raise ValueError("Unknown topic in the saved state")
    for change in edits.values():
        if not isinstance(change, dict) or change.keys() - {"feedback", "joint"}:
            raise ValueError("Invalid topic record")
        feedback = change.get("feedback", {})
        joint = change.get("joint", {})
        if not isinstance(feedback, dict) or feedback.keys() - people.keys():
            raise ValueError("Unknown perspective in the saved state")
        if not isinstance(joint, dict) or joint.keys() - set(JOINT_FIELDS):
            raise ValueError("Invalid joint outcome")
        if joint.get("status", "open") not in STATUSES:
            raise ValueError("Unknown joint status")
        for entry in [*feedback.values(), joint]:
            if not isinstance(entry, dict) or any(
                not isinstance(value, str) or len(value) > 10000 for value in entry.values()
            ):
                raise ValueError("Invalid feedback or outcome text")
        for entry in feedback.values():
            if entry.keys() - {"position", "note"} or entry.get("position", "") not in (
                "", "support", "concern", "needs evidence"
            ):
                raise ValueError("Invalid perspective feedback")
        if joint.get("status") in ("agreed in principle", "approved") and not joint.get("decision", "").strip():
            raise ValueError("Record the joint decision before marking it agreed or approved")
    return edits


def build_term_sheet(workshop, edits):
    lines = [f'# {workshop["documentTitle"]}', "", workshop["title"], "",
             "Workshop readback. Formal approval follows the designated approval process.", ""]
    for day in workshop["sessions"]:
        lines.extend([f'## {day["title"]}', ""])
        for topic in day["topics"]:
            joint = edits.get(topic["id"], {}).get("joint", {})
            lines.extend([f'### {topic["title"]}', "",
                          f'Status: {joint.get("status", "open").capitalize()}',
                          "", joint.get("decision") or "No joint wording recorded.", "",
                          f'- Next action: {joint.get("nextAction") or "To confirm"}',
                          f'- Owner: {joint.get("owner") or "To confirm"}',
                          f'- Due: {joint.get("due") or "To confirm"}', ""])
    return "\n".join(lines)


def handler_for(workshop, people, topics, db_path, participants=None, participant_only=False):
    class WorkshopHandler(BaseHTTPRequestHandler):
        def trusted_host(self):
            return self.headers.get("Host") == self.origin().split("://", 1)[1]

        def origin(self):
            if participant_only:
                return participants.url
            return f"http://{HOST}:{self.server.server_port}"

        def send_bytes(self, data, mime, status=200, attachment=None, cookie=None):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            if cookie:
                self.send_header("Set-Cookie", cookie)
            if attachment:
                self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
            self.end_headers()
            self.wfile.write(data)

        def send_json(self, obj, status=200, attachment=None, cookie=None):
            self.send_bytes(json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8",
                            status, attachment, cookie)

        def state(self, db):
            version, raw, saved = db.execute(
                "select revision, edits, saved_at from workshop where id=?", (workshop["id"],)
            ).fetchone()
            return {"revision": version, "edits": json.loads(raw), "savedAt": saved}

        def do_GET(self):
            if not self.trusted_host():
                self.send_error(403)
                return
            parts = urlsplit(self.path)
            path = parts.path
            if participant_only:
                files = {"/": ("participant.html", "text/html"), "/participant.js": ("participant.js", "text/javascript"),
                         "/style.css": ("style.css", "text/css")}
                if path in files:
                    name, mime = files[path]
                    self.send_bytes((ASSETS / name).read_bytes(), mime + "; charset=utf-8")
                elif path == "/api/participant-view":
                    self.participant_request(lambda: self.send_json(participants.view(self)))
                else:
                    self.send_error(404)
                return
            if path == "/api/participant-mode":
                topic = parse_qs(parts.query).get("topic", [""])[0]
                self.send_json({"enabled": participants is not None,
                                "feedback": participants.inbox(topic) if participants else {}})
                return
            files = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                     "/qrcode-generator.js": ("vendor/qrcode-generator.js", "text/javascript"),
                     "/style.css": ("style.css", "text/css")}
            if path in files:
                name, mime = files[path]
                self.send_bytes((ASSETS / name).read_bytes(), mime + "; charset=utf-8")
                return
            if path not in ("/api/workshop", "/api/backup", "/api/term-sheet"):
                self.send_error(404)
                return
            with sqlite3.connect(db_path) as db:
                db.execute("begin")
                state = self.state(db)
                shared_feedback = participants.snapshot(db) if participants and path == "/api/backup" else None
            if path == "/api/workshop":
                self.send_json({"workshop": workshop, **state})
            elif path == "/api/backup":
                backup = {"workshopId": workshop["id"], "schemaVersion": 1, **state}
                if shared_feedback is not None:
                    backup["participantFeedback"] = shared_feedback
                self.send_json(backup, attachment="workshop-backup.json")
            else:
                content = build_term_sheet(workshop, state["edits"]).encode()
                self.send_bytes(content, "text/markdown; charset=utf-8", attachment="term-sheet.md")

        def participant_request(self, operation):
            try:
                operation()
            except ParticipantError as error:
                self.send_json({"error": str(error)}, error.status)
            except (TypeError, ValueError, KeyError):
                self.send_json({"error": "Invalid participant request."}, 400)
            except sqlite3.Error:
                self.send_json({"error": "Participant storage is temporarily unavailable."}, 503)

        def participant_post(self, path):
            if path == "/api/pair":
                session = participants.pair(read_json(self).get("token"))
                self.send_json({"paired": True}, cookie=f"{COOKIE}={session}; Path=/; Max-Age={SESSION_SECONDS}; Secure; HttpOnly; SameSite=Strict")
            elif path == "/api/participant-feedback":
                self.send_json(participants.submit(self, read_json(self)))
            else:
                self.send_error(404)

        def facilitator_post(self, path):
            if path == "/api/active-topic":
                participants.set_active(read_json(self)["topicId"])
                self.send_json({"ok": True})
            elif path == "/api/participant-invite":
                self.send_json(participants.invite(read_json(self)["perspective"]))
            else:
                participants.revoke()
                self.send_json({"ok": True})

        def do_POST(self):
            path = urlsplit(self.path).path
            if (not self.trusted_host()
                    or self.headers.get("Origin") != self.origin()
                    or self.headers.get_content_type() != "application/json"):
                self.send_error(403)
                return
            if participant_only:
                self.participant_request(lambda: self.participant_post(path))
                return
            if participants and path in ("/api/active-topic", "/api/participant-invite", "/api/participant-revoke"):
                self.participant_request(lambda: self.facilitator_post(path))
                return
            if path not in ("/api/save", "/api/restore"):
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 2_000_000:
                    raise ValueError("Invalid request size")
                payload = json.loads(self.rfile.read(size))
                if path == "/api/restore":
                    backup = payload["backup"]
                    if backup.get("workshopId") != workshop["id"] or backup.get("schemaVersion") != 1:
                        raise ValueError("Backup belongs to a different workshop or schema")
                    changes = backup["edits"]
                else:
                    changes = {payload["topicId"]: payload["change"]}
                clean_edits(changes, people, topics)
                with sqlite3.connect(db_path) as db:
                    db.execute("begin immediate")
                    current = self.state(db)
                    if payload["revision"] != current["revision"]:
                        self.send_json({"error": "Workshop changed in another tab. Keep this tab open and reconcile before retrying."}, 409)
                        return
                    edits = changes if path == "/api/restore" else current["edits"] | changes
                    if path == "/api/restore":
                        recovery = {"edits": current["edits"]}
                        if participants and "participantFeedback" in backup:
                            recovery["participantFeedback"] = participants.snapshot(db)
                            participants.restore(db, backup["participantFeedback"])
                        elif "participantFeedback" in backup:
                            raise ValueError("Enable participant mode to restore a backup with participant submissions.")
                        db.execute("insert into recovery values (?, ?, ?)", (
                            workshop["id"], current["savedAt"], json.dumps(recovery, ensure_ascii=False)))
                    saved = datetime.now(timezone.utc).isoformat()
                    revision = current["revision"] + 1
                    db.execute("update workshop set revision=?, edits=?, saved_at=? where id=?",
                               (revision, json.dumps(edits, ensure_ascii=False), saved, workshop["id"]))
                self.send_json({"revision": revision, "savedAt": saved, "edits": edits})
            except (KeyError, TypeError, ValueError, AttributeError) as error:
                self.send_json({"error": str(error)}, 400)
            except sqlite3.Error:
                self.send_json({"error": "The workspace could not be saved. Keep this tab open and retry."}, 500)
    return WorkshopHandler


def main():
    parser = argparse.ArgumentParser(description="Run a single-facilitator workshop on localhost")
    parser.add_argument("--workshop", type=Path, default=ROOT / "assets" / "three-day-demo.json")
    parser.add_argument("--workspace", type=Path, default=Path(".workshop-local"))
    parser.add_argument("--port", type=int, default=48731)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--participant-bind", help="Opt in to HTTPS participant mode on a specific private IPv4 address")
    parser.add_argument("--participant-port", type=int, default=48732)
    parser.add_argument("--tls-cert", type=Path)
    parser.add_argument("--tls-key", type=Path)
    args = parser.parse_args()
    try:
        data, people, topics = load_workshop(args.workshop)
        args.workspace.mkdir(mode=0o700, parents=True, exist_ok=True)
        db_path = args.workspace / "workshop.sqlite3"
        db_path.touch(mode=0o600, exist_ok=True)
        with sqlite3.connect(db_path) as db:
            db.execute("create table if not exists workshop (id text primary key, revision integer, edits text, saved_at text)")
            db.execute("create table if not exists recovery (id text, saved_at text, edits text)")
            db.execute("insert or ignore into workshop values (?, 0, '{}', null)", (data["id"],))
            saved = db.execute("select edits from workshop where id=?", (data["id"],)).fetchone()
            clean_edits(json.loads(saved[0]), people, topics)
        if args.participant_bind and (not args.tls_cert or not args.tls_key):
            raise ValueError("Participant mode requires --tls-cert and --tls-key.")
        participants = Participants(db_path, data, people, topics) if args.participant_bind else None
        with ThreadingHTTPServer((HOST, args.port), handler_for(data, people, topics, db_path, participants)) as server:
            participant_server = None
            if participants:
                participants.set_active(None)
                participant_server = open_participant_server(
                    args.participant_bind, args.participant_port, args.tls_cert, args.tls_key,
                    handler_for(data, people, topics, db_path, participants, participant_only=True), participants
                )
            url = f"http://{HOST}:{server.server_port}"
            print(url, flush=True)
            if participants:
                print("Participant mode: " + participants.url, flush=True)
            if not args.no_open:
                webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                if participant_server:
                    participant_server.shutdown()
                    participant_server.server_close()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error) as error:
        parser.exit(1, f"Could not start the workshop: {error}\n")


if __name__ == "__main__":
    main()
