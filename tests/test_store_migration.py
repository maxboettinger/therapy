import json
import sqlite3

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
