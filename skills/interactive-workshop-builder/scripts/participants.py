import hashlib
import ipaddress
import json
import secrets
import sqlite3
import ssl
import time
from http.cookies import CookieError, SimpleCookie
from http.server import ThreadingHTTPServer
from threading import Thread

INVITE_SECONDS = 600
SESSION_SECONDS = 12 * 60 * 60
POSITIONS = {"", "support", "concern", "needs evidence"}
COOKIE = "workshop_participant"


class ParticipantError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def token_hash(token):
    if not isinstance(token, str) or not 20 <= len(token) <= 100:
        raise ParticipantError("Invalid pairing link.", 403)
    return hashlib.sha256(token.encode()).hexdigest()


def read_json(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if not 0 < length <= 65536:
        raise ParticipantError("Invalid request size.")
    value = json.loads(handler.rfile.read(length))
    if not isinstance(value, dict):
        raise ParticipantError("Expected an object.")
    return value


class Participants:
    def __init__(self, db_path, workshop, people, topics):
        self.db_path = db_path
        self.workshop = workshop["id"]
        self.title = workshop["title"]
        self.people = people
        self.topics = topics
        self.url = ""
        with sqlite3.connect(self.db_path) as db:
            db.executescript("""
                create table if not exists participant_active (workshop text primary key, topic text);
                create table if not exists participant_invites (
                    hash text primary key, workshop text, perspective text, expires integer
                );
                create table if not exists participant_sessions (
                    hash text primary key, workshop text, perspective text, expires integer
                );
                create table if not exists participant_feedback (
                    workshop text, topic text, perspective text, revision integer, position text, note text,
                    primary key (workshop, topic, perspective)
                );
            """)

    def active(self, db):
        row = db.execute("select topic from participant_active where workshop=?", (self.workshop,)).fetchone()
        return row[0] if row and row[0] in self.topics else None

    def set_active(self, topic):
        if topic is not None and topic not in self.topics:
            raise ParticipantError("Unknown topic.")
        with sqlite3.connect(self.db_path) as db:
            db.execute("insert or replace into participant_active values (?, ?)", (self.workshop, topic))

    def invite(self, perspective):
        if perspective not in self.people:
            raise ParticipantError("Unknown perspective.")
        token = secrets.token_urlsafe(32)
        expires = int(time.time()) + INVITE_SECONDS
        with sqlite3.connect(self.db_path) as db:
            db.execute("delete from participant_invites where expires<?", (int(time.time()),))
            db.execute("insert into participant_invites values (?, ?, ?, ?)",
                       (token_hash(token), self.workshop, perspective, expires))
        return {"url": self.url + "/#invite=" + token, "expires": expires}

    def pair(self, token):
        digest = token_hash(token)
        session = secrets.token_urlsafe(32)
        now = int(time.time())
        with sqlite3.connect(self.db_path) as db:
            db.execute("begin immediate")
            row = db.execute("select perspective from participant_invites where hash=? and workshop=? and expires>=?",
                             (digest, self.workshop, now)).fetchone()
            if not row or row[0] not in self.people:
                raise ParticipantError("Pairing link expired or was already used.", 403)
            db.execute("delete from participant_invites where hash=?", (digest,))
            db.execute("delete from participant_sessions where expires<?", (now,))
            db.execute("insert into participant_sessions values (?, ?, ?, ?)",
                       (token_hash(session), self.workshop, row[0], now + SESSION_SECONDS))
        return session

    def perspective(self, handler, db):
        cookie = SimpleCookie()
        try:
            cookie.load(handler.headers.get("Cookie", ""))
        except CookieError:
            pass
        if COOKIE not in cookie:
            raise ParticipantError("Ask the facilitator for a pairing link.", 401)
        digest = token_hash(cookie[COOKIE].value)
        row = db.execute("select perspective from participant_sessions where hash=? and workshop=? and expires>=?",
                         (digest, self.workshop, int(time.time()))).fetchone()
        if not row or row[0] not in self.people:
            raise ParticipantError("Pairing expired. Ask for a new invitation.", 401)
        return row[0]

    def feedback(self, db, topic, perspective):
        row = db.execute("select revision, position, note from participant_feedback where workshop=? and topic=? and perspective=?",
                         (self.workshop, topic, perspective)).fetchone()
        revision, position, note = row or (0, "", "")
        return {"revision": revision, "position": position, "note": note}

    def view(self, handler):
        with sqlite3.connect(self.db_path) as db:
            perspective = self.perspective(handler, db)
            topic_id = self.active(db)
            topic = self.topics[topic_id] if topic_id else None
            return {"title": self.title, "perspective": self.people[perspective]["label"],
                    "topic": {key: topic[key] for key in ("id", "title", "question", "participantEvidence") if key in topic}
                    if topic else None, "feedback": self.feedback(db, topic_id, perspective) if topic_id else None}

    def submit(self, handler, payload):
        if payload.keys() != {"topicId", "revision", "position", "note"}:
            raise ParticipantError("Expected topic, revision, position and note.")
        topic = payload["topicId"]
        position, note = payload["position"], payload["note"]
        if not isinstance(position, str) or position not in POSITIONS or not isinstance(note, str) or len(note) > 10000:
            raise ParticipantError("Invalid feedback.")
        with sqlite3.connect(self.db_path) as db:
            db.execute("begin immediate")
            perspective = self.perspective(handler, db)
            if not topic or topic != self.active(db):
                raise ParticipantError("The facilitator moved to another topic. Your draft is still on this device.", 409)
            current = self.feedback(db, topic, perspective)
            if type(payload["revision"]) is not int or payload["revision"] != current["revision"]:
                raise ParticipantError("This perspective changed on another device. Review the saved feedback before trying again.", 409)
            revision = current["revision"] + 1
            db.execute("insert or replace into participant_feedback values (?, ?, ?, ?, ?, ?)",
                       (self.workshop, topic, perspective, revision, position, note))
        return {"revision": revision, "position": position, "note": note}

    def inbox(self, topic):
        if topic not in self.topics:
            return {}
        with sqlite3.connect(self.db_path) as db:
            return {perspective: self.feedback(db, topic, perspective) for perspective in self.people}

    def snapshot(self, db):
        rows = db.execute("select topic, perspective, position, note from participant_feedback where workshop=?",
                          (self.workshop,))
        return [{"topicId": topic, "perspective": perspective, "position": position, "note": note}
                for topic, perspective, position, note in rows if position or note]

    def restore(self, db, entries):
        if not isinstance(entries, list):
            raise ParticipantError("Invalid participant submissions in backup.")
        restored = {}
        for entry in entries:
            topic, perspective = entry["topicId"], entry["perspective"]
            position, note = entry["position"], entry["note"]
            if (topic not in self.topics or perspective not in self.people
                    or (topic, perspective) in restored or position not in POSITIONS
                    or not isinstance(note, str) or len(note) > 10000):
                raise ParticipantError("Invalid participant submissions in backup.")
            restored[(topic, perspective)] = position, note
        revisions = {(topic, role): revision for topic, role, revision in db.execute(
            "select topic, perspective, revision from participant_feedback where workshop=?", (self.workshop,))}
        for topic, role in revisions.keys() | restored.keys():
            position, note = restored.get((topic, role), ("", ""))
            db.execute("insert or replace into participant_feedback values (?, ?, ?, ?, ?, ?)",
                       (self.workshop, topic, role, revisions.get((topic, role), 0) + 1, position, note))

    def revoke(self):
        with sqlite3.connect(self.db_path) as db:
            for table in ("participant_sessions", "participant_invites"):
                db.execute(f"delete from {table} where workshop=?", (self.workshop,))


def open_participant_server(bind, port, cert, key, handler, participants):
    address = ipaddress.IPv4Address(bind)
    if address.is_unspecified or address.is_multicast or not (address.is_private or address.is_loopback):
        raise ValueError("Choose one private IPv4 interface address for participant mode.")
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(certfile=cert, keyfile=key)

    class ParticipantServer(ThreadingHTTPServer):
        def process_request_thread(self, request, client_address):
            request.settimeout(12)
            try:
                secure_request = tls.wrap_socket(request, server_side=True)
            except OSError:
                self.shutdown_request(request)
                return
            super().process_request_thread(secure_request, client_address)

    server = ParticipantServer((str(address), port), handler)
    participants.url = f"https://{address}:{server.server_port}"
    Thread(target=server.serve_forever, daemon=True).start()
    return server
