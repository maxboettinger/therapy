"""Central presentation layer: one Console, one Theme, and the renderers every CLI
command shares so the whole tool looks and reads consistently.

Design rules followed here (and why):
- A single themed ``console`` (stdout) and ``err_console`` (stderr). Constructing them
  with no ``file=`` means rich reads ``sys.stdout``/``sys.stderr`` lazily on every write,
  so output is correctly captured under Click's ``CliRunner`` and degrades to plain,
  un-animated text when piped (non-TTY).
- Dynamic data (emails, names, subjects) is wrapped in ``rich.text.Text`` rather than
  interpolated into markup, so a stray ``[`` in real-world data can never be mis-parsed as
  a style tag or crash rendering.
- Tables for tabular data, Panels for a single detailed record, Progress/Status for
  long-running work. Colour carries meaning (green = good, red = failure, yellow = pending)
  and is defined once in the Theme so it stays coherent across commands.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from therapy.store import UpsertStats

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

# --- Theme -----------------------------------------------------------------
# Semantic styles: commands reference these names, never raw colours, so the
# palette can change in one place.
THEME = Theme(
    {
        "success": "bold green",
        "error": "bold red3",
        "warning": "yellow",
        "info": "cyan",
        "muted": "dim",
        "accent": "magenta",
        "heading": "bold cyan",
        "label": "bold",
        "value": "default",
        # contact-log / send outcomes
        "status.sent": "green",
        "status.failed": "bold red3",
        "status.pending": "yellow",
        "status.skip": "dim",
        # table chrome
        "table.title": "bold cyan",
        "table.caption": "dim",
    }
)

console = Console(theme=THEME, highlight=False)
err_console = Console(theme=THEME, stderr=True, highlight=False)

# Outcome -> style, shared by the responses table and the detail panel.
OUTCOME_STYLES: dict[str, str] = {
    "accepted": "bold green",
    "appointment_offered": "green",
    "waitlist": "yellow",
    "info_requested": "yellow",
    "phone_only": "cyan",
    "declined": "red3",
    "auto_reply": "dim",
    "unclear": "dim",
}


# --- small helpers ----------------------------------------------------------
def _txt(value: Any, style: str | None = None) -> Text:
    """Wrap untrusted data as literal Text (never parsed as markup)."""
    return Text("" if value is None else str(value), style=style or "")


def _get(row: Any, key: str) -> Any:
    """Read a key from a sqlite3.Row/Mapping, tolerating absent columns."""
    try:
        keys = row.keys()
    except AttributeError:
        return row.get(key) if isinstance(row, Mapping) else None
    return row[key] if key in keys else None


def _short_dt(value: Any) -> str:
    """Trim an ISO timestamp to minute precision for compact tables."""
    s = "" if value is None else str(value)
    return s[:16].replace("T", " ")


def _outcome_text(outcome: str | None) -> Text:
    if not outcome:
        return Text("unanalyzed", style="muted")
    return Text(outcome, style=OUTCOME_STYLES.get(outcome, "info"))


# --- generic message helpers ------------------------------------------------
def success(message: str) -> None:
    console.print(Text("✓ ", style="success") + _txt(message))


def info(message: str) -> None:
    console.print(_txt(message, "info"))


def print_error(message: str, hint: str | None = None, *, title: str = "Error") -> None:
    """Render a failure as a bordered panel on stderr (keeps the phrase verbatim)."""
    body: Any = _txt(message, "error")
    if hint:
        body = Group(body, Text(""), _txt(hint, "muted"))
    err_console.print(Panel(body, title=title, border_style="error", box=box.ROUNDED, expand=False))


# --- status -----------------------------------------------------------------
# Eighth-block glyphs give the funnel/outcome bars sub-character precision so two
# close counts still render as visibly different bar lengths.
_BAR_BLOCKS = " ▏▎▍▌▋▊▉█"


def _bar(fraction: float, width: int, style: str) -> Text:
    """A fixed-width proportional bar (space-padded so grid columns stay aligned)."""
    fraction = 0.0 if width <= 0 else max(0.0, min(1.0, fraction))
    units = fraction * width
    whole = int(units)
    bar = "█" * whole
    if whole < width:
        eighths = round((units - whole) * 8)
        if eighths:
            bar += _BAR_BLOCKS[eighths]
    return Text(bar.ljust(width), style=style)


def _pct(part: int, whole: int) -> Text:
    """Step conversion rate (part of the previous funnel stage), blank at the top."""
    if whole <= 0:
        return Text("", style="muted")
    return Text(f"{round(100 * part / whole)}%", style="muted")


def _heading(label: str) -> Text:
    return Text(label, style="heading")


def render_status(counts: Mapping[str, int], outcomes: Mapping[str, int] | None = None) -> None:
    """The outreach pipeline as a funnel (counts, proportional bars, step conversion)
    plus the breakdown of analyzed replies — a single at-a-glance dashboard.

    Best-practice choices: a funnel makes drop-off between stages legible; bars are
    scaled to the widest stage so the narrowing is visible; each stage is annotated with
    its conversion from the previous stage; the outcome breakdown surfaces the actionable
    result (who can take a patient) rather than just process counts.
    """
    providers = counts.get("providers", 0)
    emailable = counts.get("emailable", 0)
    sent = counts.get("sent", 0)
    responded = counts.get("responded", 0)
    analyzed = counts.get("analyzed", 0)

    # (label, value, conversion-denominator, count-style)
    stages = [
        ("Providers", providers, 0, "value"),
        ("Emailable", emailable, providers, "value"),
        ("Sent", sent, emailable, "status.sent"),
        ("Responses", responded, sent, "info"),
        ("Analyzed", analyzed, responded, "accent"),
    ]
    scale = providers or 1  # bars are proportional to the widest (top) stage

    funnel = Table.grid(padding=(0, 2))
    funnel.add_column(style="label", no_wrap=True)             # stage
    funnel.add_column(justify="right", no_wrap=True)           # count
    funnel.add_column(no_wrap=True)                            # bar
    funnel.add_column(justify="right", no_wrap=True, min_width=4)  # conversion
    for label, value, denom, count_style in stages:
        funnel.add_row(
            label,
            Text(f"{value:,}", style=count_style if value else "muted"),
            _bar(value / scale, 22, "info"),
            _pct(value, denom),
        )

    # In-flight / outstanding work — what still needs doing, red only when it's a failure.
    def chip(value: int, noun: str, active: str) -> Text:
        return Text(f"{value} {noun}", style=active if value else "muted")

    remaining = (
        chip(counts.get("pending", 0), "to send", "warning")
        + Text("  ·  ", "muted")
        + chip(counts.get("failed", 0), "failed", "error")
        + Text("  ·  ", "muted")
        + chip(counts.get("unchecked", 0), "unchecked", "warning")
        + Text("  ·  ", "muted")
        + chip(counts.get("unanalyzed", 0), "to analyze", "warning")
    )

    parts: list[Any] = [_heading("Pipeline"), funnel, Text(""), Text("Remaining  ", "muted") + remaining]

    # Response outcomes — the payoff. Only shown once at least one reply is analyzed.
    outcomes = dict(outcomes or {})
    parts += [Text(""), _heading("Response outcomes")]
    if outcomes:
        top = max(outcomes.values())
        ranked = sorted(
            outcomes.items(),
            key=lambda kv: (list(OUTCOME_STYLES).index(kv[0]) if kv[0] in OUTCOME_STYLES else 99, -kv[1]),
        )
        grid = Table.grid(padding=(0, 2))
        grid.add_column(no_wrap=True)                  # outcome
        grid.add_column(justify="right", no_wrap=True)  # count
        grid.add_column(no_wrap=True)                  # bar
        for outcome, n in ranked:
            style = OUTCOME_STYLES.get(outcome, "info")
            grid.add_row(
                Text(outcome.replace("_", " "), style=style),
                Text(f"{n:,}", style=style),
                _bar(n / top, 18, style),
            )
        parts.append(grid)
    else:
        parts.append(Text("No replies analyzed yet.", "muted"))

    console.print(
        Panel(Group(*parts), title="pipeline status", title_align="left",
              border_style="table.title", box=box.ROUNDED, expand=False, padding=(1, 2))
    )


def render_import_summary(stats: UpsertStats, *, db_path: str) -> None:
    """Panel summarising a catalogue import: new/updated/unchanged + emailable delta."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="label", justify="right", no_wrap=True)
    grid.add_column()

    by_source = "  ".join(f"{s} {n}" for s, n in sorted(stats.by_source.items()))
    grid.add_row("In file(s)", Text(f"{stats.total}", "value") + Text(f"  ({by_source})", "muted"))
    grid.add_row("New", Text(f"{stats.new}", "success" if stats.new else "muted"))
    grid.add_row("Updated", Text(f"{stats.updated}", "info" if stats.updated else "muted"))
    grid.add_row("Unchanged", Text(f"{stats.unchanged}", "muted"))

    delta = stats.emailable_after - stats.emailable_before
    if delta == 0:
        delta_txt = Text("")
    elif delta > 0:
        delta_txt = Text(f"  (+{delta})", "success")
    else:
        delta_txt = Text(f"  ({delta})", "muted")
    grid.add_row(
        "Emailable",
        Text(f"{stats.emailable_before} → {stats.emailable_after}", "value") + delta_txt,
    )
    grid.add_row("Database", Text(db_path, "muted"))

    console.print(Panel(grid, title="catalogue updated", title_align="left",
                        border_style="success", box=box.ROUNDED, expand=False, padding=(1, 2)))


# --- contact log ------------------------------------------------------------
def render_contact_log(rows: Iterable[Mapping[str, Any]]) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True, caption_style="table.caption")
    table.add_column("When", style="muted", no_wrap=True)
    table.add_column("Status", no_wrap=True)
    table.add_column("Email", no_wrap=True, overflow="ellipsis", max_width=34)
    table.add_column("Name", no_wrap=True, overflow="ellipsis", max_width=24)
    # Only failed rows carry an error; let it absorb the slack and wrap so it stays readable.
    table.add_column("Error", style="error", overflow="fold", ratio=1)

    n = 0
    for r in rows:
        n += 1
        status = (r["status"] or "").strip()
        style = {"sent": "status.sent", "failed": "status.failed"}.get(status, "value")
        table.add_row(
            _short_dt(r["contacted_at"]),
            Text(status, style=style),
            _txt(r["email"]),
            _txt(r["name"]),
            _txt(r["error_msg"] or ""),
        )
    table.caption = f"{n} contact log entr{'y' if n == 1 else 'ies'}"
    console.print(table)


# --- providers --------------------------------------------------------------
def render_providers(providers: Iterable[Any]) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True, caption_style="table.caption")
    table.add_column("ID", style="muted", justify="right", no_wrap=True)
    table.add_column("Name", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Email", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Location", style="muted", no_wrap=True, overflow="ellipsis", ratio=1)

    n = 0
    for p in providers:
        n += 1
        name = ", ".join(part for part in (p.full_last_name, p.vorname) if part)
        location = " ".join(part for part in (str(p.plz or "").strip(), p.ort or "") if part).strip()
        email = _txt(p.email) if p.email else Text("(no email)", style="muted")
        table.add_row(str(p.praxis_id), _txt(name), email, _txt(location))
    table.caption = f"{n} provider{'' if n == 1 else 's'}"
    console.print(table)


# --- callable providers -----------------------------------------------------
def render_callable(rows: Iterable[Mapping[str, Any]], *, when: str) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True,
                  caption_style="table.caption")
    table.add_column("Name", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Phone", style="success", no_wrap=True)
    table.add_column("Window", no_wrap=True)
    table.add_column("Location", style="muted", no_wrap=True, overflow="ellipsis", ratio=1)
    table.add_column("Src", style="muted", no_wrap=True)
    n = 0
    for r in rows:
        n += 1
        name = ", ".join(part for part in (_get(r, "name"), _get(r, "vorname")) if part)
        loc = " ".join(p for p in (str(_get(r, "plz") or "").strip(), _get(r, "ort") or "") if p)
        window = f"{_get(r, 'start')}–{_get(r, 'end')}"
        table.add_row(_txt(name), _txt(_get(r, "tel") or "—"), _txt(window), _txt(loc),
                      _txt(_get(r, "source")))
    table.caption = f"{n} reachable by phone {when}"
    console.print(table)


# --- eTerminservice (appointment slots) ----------------------------------------
def render_termine(result, *, dry_run: bool) -> None:
    """Render an eTerminservice check: a status/summary panel + open-slots table."""
    title = "termine (dry-run)" if dry_run else "termine"
    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="label", justify="right")
    summary.add_column()
    summary.add_row("Offen", _txt(str(len(result.open_slots))))
    summary.add_row("Neu", _txt(str(len(result.new_slots)), "success" if result.new_slots else None))
    summary.add_row("Verschwunden", _txt(str(result.gone_count)))
    summary.add_row("Status", _txt(result.status))
    console.print(Panel(summary, title=title, border_style="info", box=box.ROUNDED, expand=False))

    if not result.open_slots:
        info("Keine Termine verfügbar.")
        return
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True)
    table.add_column("Praxis")
    table.add_column("Termin")
    table.add_column("Typ")
    for s in result.open_slots:
        table.add_row(_txt(s.praxis_name), _txt(s.slot_datetime or "—"), _txt(s.termin_typ or "—"))
    console.print(table)


def render_autobook(result, *, dry_run: bool) -> None:
    """Render an autobook run: what was attempted and the booking outcome."""
    title = "autobook (dry-run)" if dry_run else "autobook"
    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="label", justify="right")
    summary.add_column()
    if result.already_booked:
        summary.add_row("Status", _txt("bereits gebucht — übersprungen", "success"))
    elif result.attempted_slot is None:
        summary.add_row("Status", _txt("kein neuer Termin"))
    else:
        s = result.attempted_slot
        summary.add_row("Termin", _txt(f"{s.praxis_name} — {s.slot_datetime or '?'}"))
        if dry_run:
            summary.add_row("Aktion", _txt("dry-run: keine Buchung"))
        else:
            pi = result.pi_result
            summary.add_row("pi", _txt(pi.status if pi else "—",
                                       "success" if result.booked else "failure"))
            summary.add_row("Gebucht", _txt("ja" if result.booked else "nein",
                                            "success" if result.booked else "failure"))
            summary.add_row("Benachrichtigt", _txt("ja" if result.notified else "nein"))
    console.print(Panel(summary, title=title, border_style="info", box=box.ROUNDED, expand=False))


# --- responses (list + detail) ---------------------------------------------
def render_responses(rows: list[Mapping[str, Any]], *, detail: bool = False) -> None:
    if detail:
        console.print(Group(*(_response_panel(r) for r in rows)))
        return

    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True, caption_style="table.caption")
    # Sized-to-content columns (no ratio) on the left; Subject/Summary absorb the slack via
    # ratio and stay single-line (no_wrap + ellipsis) so each reply is one scannable row.
    table.add_column("When", style="muted", no_wrap=True)
    table.add_column("Outcome", no_wrap=True)
    table.add_column("From", no_wrap=True, overflow="ellipsis", max_width=36)
    table.add_column("Subject", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Summary", no_wrap=True, overflow="ellipsis", ratio=3)

    for r in rows:
        table.add_row(
            _short_dt(_get(r, "received_at")),
            _outcome_text(_get(r, "outcome")),
            _txt(_get(r, "from_addr")),
            _txt(_get(r, "subject") or ""),
            Text(str(_get(r, "summary") or ""), style="muted"),
        )
    table.caption = f"{len(rows)} repl{'y' if len(rows) == 1 else 'ies'} · use --detail for the full breakdown"
    console.print(table)


def _facts(row: Mapping[str, Any]) -> Table:
    """Key/value grid of only the fields the LLM actually populated (no nulls).

    SQLite stores booleans as 0/1 ints, so boolean columns are flagged explicitly and
    rendered as a coloured yes/no rather than a bare digit.
    """
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="label", justify="right", no_wrap=True)
    grid.add_column()
    # (label, column, is_bool)
    fields = [
        ("Accepting new", "accepting_new_patients", True),
        ("Appointment", "appointment_offered", True),
        ("Contact via", "contact_method", False),
        ("Phone", "phone_number", False),
        ("Call times", "phone_call_times", False),
        ("Waitlist", "waitlist", True),
        ("Waitlist est.", "waitlist_estimate", False),
        ("Decline reason", "decline_reason", False),
        ("Requires action", "requires_action", True),
        ("Next step", "next_step", False),
        ("Confidence", "confidence", False),
    ]
    for label, column, is_bool in fields:
        value = _get(row, column)
        if value is None or value == "":
            continue
        if is_bool:
            grid.add_row(label, Text("yes", "success") if value else Text("no", "muted"))
        else:
            grid.add_row(label, _txt(value))
    return grid


def _response_panel(row: Mapping[str, Any]) -> Panel:
    outcome = _get(row, "outcome")
    border = OUTCOME_STYLES.get(outcome or "", "info")
    header = Table.grid(expand=True)
    header.add_column()
    header.add_column(justify="right")
    header.add_row(_txt(_get(row, "from_addr"), "label"), _outcome_text(outcome))
    subject = _get(row, "subject")

    parts: list[Any] = [header]
    if subject:
        parts.append(_txt(subject, "muted"))
    summary = _get(row, "summary")
    if summary:
        parts += [Text(""), _txt(summary)]
    facts = _facts(row)
    if facts.row_count:
        parts += [Text(""), facts]
    excerpt = _get(row, "relevant_excerpt")
    if excerpt:
        parts += [Text(""), Panel(_txt(excerpt), title="excerpt", border_style="muted", box=box.MINIMAL)]

    title = Text(_short_dt(_get(row, "received_at")), style="muted")
    folder = _get(row, "folder")
    subtitle = Text(folder, style="muted") if folder else None
    return Panel(Group(*parts), title=title, subtitle=subtitle, border_style=border, box=box.ROUNDED)


# --- phone outcome styles ---------------------------------------------------
PHONE_OUTCOME_STYLES: dict[str, str] = {
    "reached_appointment": "bold green",
    "reached_waitlist": "green",
    "reached_callback": "yellow",
    "no_answer": "yellow",
    "voicemail_left": "yellow",
    "reached_full": "red3",
    "reached_declined": "red3",
}


def render_phone_status(
    with_phone: int, uncontacted: int, outcome_counts: Mapping[str, int]
) -> None:
    """Phone-channel funnel: reachable inventory + breakdown by latest call outcome."""
    parts: list[Any] = [_heading("Phone")]
    called = with_phone - uncontacted
    summary = (
        Text(f"{with_phone} with phone", "value")
        + Text("  ·  ", "muted")
        + Text(f"{called} called", "info" if called else "muted")
        + Text("  ·  ", "muted")
        + Text(f"{uncontacted} uncontacted", "warning" if uncontacted else "muted")
    )
    parts.append(summary)
    counts = dict(outcome_counts or {})
    if counts:
        top = max(counts.values())
        ranked = sorted(
            counts.items(),
            key=lambda kv: (list(PHONE_OUTCOME_STYLES).index(kv[0])
                            if kv[0] in PHONE_OUTCOME_STYLES else 99, -kv[1]),
        )
        grid = Table.grid(padding=(0, 2))
        grid.add_column(no_wrap=True)
        grid.add_column(justify="right", no_wrap=True)
        grid.add_column(no_wrap=True)
        for outcome, n in ranked:
            style = PHONE_OUTCOME_STYLES.get(outcome, "info")
            grid.add_row(Text(outcome.replace("_", " "), style=style),
                         Text(f"{n:,}", style=style), _bar(n / top, 18, style))
        parts += [Text(""), grid]
    console.print(
        Panel(Group(*parts), title="phone status", title_align="left",
              border_style="table.title", box=box.ROUNDED, expand=False, padding=(1, 2))
    )


def render_call_list(rows: Iterable[Mapping[str, Any]]) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True,
                  caption_style="table.caption")
    table.add_column("Name", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Phone", style="success", no_wrap=True)
    table.add_column("Location", style="muted", no_wrap=True, overflow="ellipsis", ratio=1)
    table.add_column("Last call", no_wrap=True)
    n = 0
    for r in rows:
        n += 1
        name = ", ".join(p for p in (_get(r, "name"), _get(r, "vorname")) if p)
        loc = " ".join(p for p in (str(_get(r, "plz") or "").strip(), _get(r, "ort") or "") if p)
        outcome = _get(r, "last_outcome")
        if outcome:
            last = Text(outcome.replace("_", " "), style=PHONE_OUTCOME_STYLES.get(outcome, "info"))
            last.append(f"  {_short_dt(_get(r, 'last_at'))}", style="muted")
        else:
            last = Text("— not called", style="muted")
        table.add_row(_txt(name), _txt(_get(r, "tel") or "—"), _txt(loc), last)
    table.caption = f"{n} provider{'' if n == 1 else 's'} with a phone"
    console.print(table)


def render_calls(rows: Iterable[Mapping[str, Any]]) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True,
                  caption_style="table.caption")
    table.add_column("When", style="muted", no_wrap=True)
    table.add_column("Outcome", no_wrap=True)
    table.add_column("Provider", no_wrap=True, overflow="ellipsis", ratio=1)
    table.add_column("Note", no_wrap=True, overflow="ellipsis", ratio=2)
    n = 0
    for r in rows:
        n += 1
        name = ", ".join(p for p in (_get(r, "name"), _get(r, "vorname")) if p)
        outcome = _get(r, "outcome") or ""
        table.add_row(
            _short_dt(_get(r, "attempted_at")),
            Text(outcome.replace("_", " "), style=PHONE_OUTCOME_STYLES.get(outcome, "info")),
            _txt(name or _get(r, "provider_uid")),
            Text(str(_get(r, "note") or ""), style="muted"),
        )
    table.caption = f"{n} call{'' if n == 1 else 's'} logged"
    console.print(table)


# --- progress / status factories -------------------------------------------
def make_progress(*, transient: bool = False) -> Progress:
    """Determinate work bar (known total): spinner · desc · bar · n/m · % · ETA."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[label]{task.description}"),
        BarColumn(bar_width=None),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=transient,
        expand=True,
    )


def make_send_progress() -> Progress:
    """Send bar: like make_progress but elapsed (not ETA) since sends are throttled."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[label]{task.description}"),
        BarColumn(bar_width=None),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
        expand=True,
    )
