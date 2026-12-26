# SPDX-License-Identifier: AGPL-3.0-or-later
"""Transactional bounded mailboxes; caller owns the journal transaction."""
from .frontend import Diagnostic
from .runtime import canonical, digest


class Mailboxes:
    def __init__(self, store):
        self.store = store
        self.db = store.db

    def _box(self, name, capacity):
        self.db.execute("INSERT OR IGNORE INTO g_mailboxes VALUES (?,?,0,0)", (name, capacity))
        row = self.db.execute("SELECT * FROM g_mailboxes WHERE name=?", (name,)).fetchone()
        if row["capacity"] != capacity:
            raise Diagnostic("E_MAILBOX_CONFIG", "Mailbox capacity changed; explicit migration required")
        return row

    def version(self, name, capacity):
        return self._box(name, capacity)["version"]

    def send(self, name, capacity, message_id, artifact, expected):
        if not isinstance(message_id, str) or not 1 <= len(message_id) <= 256:
            raise Diagnostic("E_MESSAGE_ID", "Message identity must be 1..256 characters")
        self.store.load(artifact)  # Includes full ancestor closure.
        box = self._box(name, capacity)
        fingerprint = digest(canonical({"artifact": artifact}))
        old = self.db.execute("SELECT * FROM g_messages WHERE mailbox=? AND message_id=?", (name, message_id)).fetchone()
        if old:
            if old["fingerprint"] != fingerprint or old["artifact"] != artifact:
                raise Diagnostic("E_MESSAGE_CONFLICT", "Message identity already names different evidence")
            return old["sequence"]
        self._version(box, expected)
        pending = self.db.execute("SELECT count(*) FROM g_messages WHERE mailbox=? AND consumed=0", (name,)).fetchone()[0]
        if pending >= capacity:
            raise Diagnostic("E_BACKPRESSURE", "Mailbox is full")
        sequence = box["next_sequence"]
        self.db.execute("INSERT INTO g_messages VALUES (?,?,?,?,?,0)", (name, message_id, sequence, artifact, fingerprint))
        self.db.execute("UPDATE g_mailboxes SET next_sequence=next_sequence+1,version=version+1 WHERE name=?", (name,))
        return sequence

    def receive(self, name, capacity, expected):
        box = self._box(name, capacity)
        self._version(box, expected)
        row = self.db.execute("SELECT * FROM g_messages WHERE mailbox=? AND consumed=0 ORDER BY sequence LIMIT 1", (name,)).fetchone()
        if row is None:
            return None
        if row["fingerprint"] != digest(canonical({"artifact": row["artifact"]})):
            raise Diagnostic("E_INTEGRITY", "Mailbox evidence fingerprint mismatch")
        self.store.load(row["artifact"])
        self.db.execute("UPDATE g_messages SET consumed=1 WHERE mailbox=? AND message_id=?", (name, row["message_id"]))
        self.db.execute("UPDATE g_mailboxes SET version=version+1 WHERE name=?", (name,))
        return row["artifact"]

    @staticmethod
    def _version(box, expected):
        if type(expected) is not int or expected < 0 or box["version"] != expected:
            raise Diagnostic("E_VERSION_CONFLICT", "Mailbox version differs from expected version")
