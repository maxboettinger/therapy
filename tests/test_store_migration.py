import json
import sqlite3

import pytest

from therapy import store
from therapy.identity import provider_uid


def _make_old_db(path):
    """Build a DB in the pre-uid schema (praxis_id PK) with one provider + contact_log row."""
    conn = sqlite3.connect(path)
    conn.execute(
        """CREATE TABLE providers (
            praxis_id INTEGER PRIMARY KEY, anrede TEXT, titel TEXT, vorname TEXT,
            name TEXT, namezusatz TEXT, geschlecht TEXT, email TEXT, tel TEXT, fax TEXT,
            handy TEXT, web TEXT, strasse TEXT, hausnummer TEXT, plz TEXT, ort TEXT,
            lat REAL, lon REAL, distance_m INTEGER, geoeffnet TEXT, fachgebiete TEXT,
            psy TEXT, sprechzeiten TEXT, raw_json TEXT NOT NULL,
            first_seen_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_seen_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_synced_at DATETIME DEFAULT CURRENT_TIMESTAMP)"""
    )
    raw = {"id": "5", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
           "email": "a@x.de", "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1",
           "ort": "Leipzig"}
    conn.execute(
        "INSERT INTO providers (praxis_id, anrede, titel, vorname, name, email, plz, "
        "strasse, hausnummer, ort, fachgebiete, psy, sprechzeiten, raw_json) "
        "VALUES (5,'Frau','Dr.','A','Behrens','a@x.de','04103','Hauptstr','1','Leipzig',"
        "'[]','[]','[]',?)",
        (json.dumps(raw),),
    )
    conn.execute(
        """CREATE TABLE contact_log (
            email TEXT PRIMARY KEY, praxis_id INTEGER, name TEXT NOT NULL,
            status TEXT NOT NULL, error_msg TEXT, sent_message_id TEXT,
            response_status TEXT NOT NULL DEFAULT 'unchecked',
            contacted_at DATETIME DEFAULT CURRENT_TIMESTAMP)"""
    )
    conn.execute(
        "INSERT INTO contact_log (email, praxis_id, name, status) "
        "VALUES ('a@x.de', 5, 'Behrens', 'sent')"
    )
    conn.commit()
    conn.close()


def test_migration_rekeys_providers_and_preserves_contact_log(tmp_path):
    db = str(tmp_path / "old.db")
    _make_old_db(db)

    conn = store.init_db(db)  # triggers migration
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(providers)")}
        assert "provider_uid" in cols
        # the table PK is now provider_uid
        row = conn.execute("SELECT * FROM providers").fetchone()
        expected_uid = provider_uid({"name": "Behrens", "vorname": "A", "titel": "Dr.",
                                     "plz": "04103", "strasse": "Hauptstr",
                                     "hausnummer": "1", "ort": "Leipzig"})
        assert row["provider_uid"] == expected_uid
        assert row["praxis_id"] == 5
        assert row["source"] == "116117"
        # contact history intact + linked
        cl_cols = {r[1] for r in conn.execute("PRAGMA table_info(contact_log)")}
        assert "provider_uid" in cl_cols
        cl = conn.execute("SELECT * FROM contact_log WHERE email='a@x.de'").fetchone()
        assert cl["status"] == "sent"
        assert cl["provider_uid"] == expected_uid
        # idempotent: a second init is a no-op
        conn.close()
    finally:
        pass
    conn2 = store.init_db(db)
    assert conn2.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn2.close()


def test_migration_rollback_on_failure_preserves_original_table(tmp_path, monkeypatch):
    """A crash mid-migration must leave the original providers table fully intact."""
    db = str(tmp_path / "rollback.db")
    _make_old_db(db)

    # Force _provider_uid (as imported into store) to fail during the copy loop.
    def _raise(*args, **kwargs):
        raise RuntimeError("simulated uid compute failure")

    monkeypatch.setattr(store, "_provider_uid", _raise)

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        with pytest.raises(RuntimeError, match="simulated uid compute failure"):
            store._migrate_providers_to_uid(conn)
    finally:
        conn.close()

    # Re-open and verify the database is in the original pre-migration state.
    conn2 = sqlite3.connect(db)
    conn2.row_factory = sqlite3.Row
    try:
        tables = {
            r[0] for r in conn2.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        assert "providers" in tables, "providers table must survive a failed migration"
        assert "providers_legacy" not in tables, (
            "providers_legacy must not exist after ROLLBACK (RENAME was undone)"
        )
        # Original data row must be intact.
        count = conn2.execute("SELECT COUNT(*) FROM providers").fetchone()[0]
        assert count == 1, f"Expected 1 original row, got {count}"
        row = conn2.execute("SELECT * FROM providers").fetchone()
        assert row["praxis_id"] == 5
        # Original schema: no provider_uid column.
        cols = {r[1] for r in conn2.execute("PRAGMA table_info(providers)")}
        assert "provider_uid" not in cols, (
            "provider_uid column must not exist after ROLLBACK"
        )
        assert "praxis_id" in cols
    finally:
        conn2.close()
