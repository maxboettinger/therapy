# Email Outreach System — Design Spec

**Date:** 2026-06-25
**Project:** therapy — therapist finder automation
**Status:** Approved

---

## Goal

Send personalized plain-text emails to all therapist providers in `data/providers.csv` who have an email address (currently 69 of 120). Log every contact attempt to prevent double-sending, even across crashes and re-runs. Keep the system simple, safe, and easy to extend.

---

## Scope

- One-shot personal outreach (not a marketing campaign)
- User writes the email body; system handles name substitution and sending
- Manual reply handling — no opt-out mechanism needed
- 69 recipients with email addresses; all specialties filtered upstream (Verhaltenstherapie)

---

## Project Structure

```
therapy/
├── outreach/                   # Core package
│   ├── __init__.py
│   ├── config.py               # Settings dataclass loaded from .env
│   ├── db.py                   # SQLite contact log — init, check, record
│   ├── mailer.py               # SMTP connection and send logic
│   ├── template.py             # Template loading and name substitution
│   └── runner.py               # Main orchestration loop
├── templates/
│   └── outreach_email.txt      # Email body with {anrede} placeholder
├── data/
│   └── contact_log.db          # SQLite DB (auto-created on first run)
├── send_outreach.py            # CLI entry point
└── .env.example                # Copy to .env and fill in credentials
```

---

## Data Flow

```
send_outreach.py
    │
    ├─ Parse CLI args (--dry-run, --test-email, --limit)
    ├─ Load config from .env
    ├─ Init SQLite DB (create table if not exists)
    ├─ Load providers.csv → filter rows where email != ""
    │
    └─ For each provider (in praxis_id order):
          ├─ CHECK db: praxis_id already "sent"? → SKIP (print, continue)
          ├─ Render template: extract salutation + title + last name
          │     "Frau Dr. Annett Neugebauer-Kokott" → "Sehr geehrte Frau Dr. Neugebauer-Kokott,"
          │     "Herr Janek Heller" → "Sehr geehrter Herr Heller,"
          ├─ Build email with correct headers (From, Reply-To, Message-ID, Date)
          ├─ Send via SMTP STARTTLS port 587
          ├─ SUCCESS → write {praxis_id, name, email, timestamp, status="sent"} to DB
          ├─ FAILURE → write {status="failed", error_msg} to DB → continue
          └─ Sleep random(DELAY_MIN, DELAY_MAX) seconds
```

**Idempotency key:** `praxis_id` (not email). A provider can never be contacted twice regardless of re-runs or crashes.

---

## Name Parsing & Salutation

Names in the dataset follow the pattern: `[Frau|Herr] [Dr.] Firstname Lastname`

Parsing logic:
- Extract `Frau` → `geehrte` (feminine form), `Herr` → `geehrter` (masculine form)
- Extract optional `Dr.` title
- Extract last name (last token of the name string)
- Compose: `Sehr geehrte{r} {Frau|Herr} {Dr.?} {Lastname},`

The `{anrede}` placeholder in the template is replaced with this composed salutation.

---

## Email Headers (Deliverability)

| Header | Value |
|--------|-------|
| `From` | `Display Name <user@domain.de>` |
| `Reply-To` | Same as From |
| `To` | Provider email |
| `Subject` | From config / .env |
| `Message-ID` | `<uuid4@domain.de>` (unique per email) |
| `Date` | Current UTC timestamp |
| `Content-Type` | `text/plain; charset=utf-8` |
| `MIME-Version` | `1.0` |

- SMTP: STARTTLS on port 587 (not legacy SSL 465)
- One persistent SMTP connection for the full batch
- No tracking pixels, no unsubscribe links, no URL shorteners — personal outreach tone

---

## Throttling

- `DELAY_MIN_SECONDS` and `DELAY_MAX_SECONDS` set in `.env` (default: 30–60s)
- `random.uniform(min, max)` between each send — randomized looks human
- Delay is skipped in `--dry-run` mode

---

## CLI Flags

| Flag | Behavior |
|------|----------|
| *(none)* | Full run — sends to all unsent providers |
| `--dry-run` | Simulate full pipeline, no SMTP, no DB writes |
| `--test-email you@email.de` | Send first provider's rendered email to this address only |
| `--limit N` | Send to first N unsent providers only |

---

## Error Handling

| Error | Behavior |
|-------|----------|
| `SMTPRecipientsRefused` | Mark `failed` in DB, log, continue |
| `SMTPServerDisconnected` / timeout | Attempt one reconnect, then mark `failed`, continue |
| Any other exception | Mark `failed` with error message, continue |
| `KeyboardInterrupt` | Mark current as `failed`, exit cleanly with summary |

On exit (normal or interrupted), print a summary:
```
Run complete: 45 sent, 3 failed, 21 skipped (already sent)
```

---

## Console Output Format

```
[001/069] Sending → kontakt@praxis-sim.de (Herr Dr. Fischer) ... OK (2.1s)
[002/069] Sending → mail@cdassler.de (Frau Busse) ... OK (1.8s)
[003/069] SKIP   → already sent on 2026-06-25 14:03:11
[004/069] FAILED → bad@email.invalid — SMTPRecipientsRefused
```

---

## Configuration (.env)

```env
# SMTP credentials
SMTP_HOST=mail.yourdomain.de
SMTP_PORT=587
SMTP_USER=you@yourdomain.de
SMTP_PASSWORD=your_password

# Sender display info
FROM_NAME=Max Mustermann
FROM_EMAIL=you@yourdomain.de
EMAIL_SUBJECT=Anfrage wegen Therapieplatz

# Throttling (seconds)
DELAY_MIN_SECONDS=30
DELAY_MAX_SECONDS=60

# Paths (relative to project root)
PROVIDERS_CSV=data/providers.csv
CONTACT_LOG_DB=data/contact_log.db
EMAIL_TEMPLATE=templates/outreach_email.txt
```

---

## SQLite Schema

```sql
CREATE TABLE IF NOT EXISTS contact_log (
    praxis_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    status      TEXT NOT NULL,   -- "sent" | "failed"
    error_msg   TEXT,            -- NULL if sent successfully
    contacted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

---

## Testing Checklist

1. `python send_outreach.py --dry-run` — verify all 69 names render correctly, no errors
2. `python send_outreach.py --test-email your@email.de` — verify real delivery, check headers/spam score
3. `python send_outreach.py --limit 3` — send 3 real emails, verify DB state and console output
4. Re-run with `--limit 3` — verify all 3 are skipped (idempotency)
5. Full run: `python send_outreach.py`

---

## Out of Scope

- HTML emails
- Unsubscribe / opt-out tracking
- Reply parsing or threading
- Scheduling / cron automation
- Multiple email accounts or domains
