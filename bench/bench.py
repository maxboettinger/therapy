"""Benchmark: latency, memory, build, coverage and complexity of the therapy CLI.

Usage: uv run python bench/bench.py [--runs N] [--out PATH] [--baseline]

Standard library only. Everything runs in a fresh temporary folder with a
synthetic catalogue; nothing from data/ or .env. The therapy commands make no
network calls, but `uv run --with coverage` and `uv build` may download tools
on a cold cache.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import platform
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "bench" / "baseline.json"
PROVIDERS = 2000
HALVING_TARGET = 0.5

# python-dotenv skips reading any .env when this is set; every child inherits it.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"

# Every variable the CLI reads, so no command fails on a missing setting.
DUMMY_ENV = {
    "SMTP_HOST": "localhost", "SMTP_PORT": "25", "SMTP_USER": "bench",
    "SMTP_PASSWORD": "bench", "FROM_NAME": "Bench", "FROM_EMAIL": "bench@example.org",
    "EMAIL_SUBJECT": "Anfrage", "DELAY_MIN_SECONDS": "0", "DELAY_MAX_SECONDS": "0",
    "SCRAPE_LAT": "51.34", "SCRAPE_LON": "12.37", "SCRAPE_RADIUS_KM": "10",
    "IMAP_HOST": "localhost", "IMAP_PORT": "993", "IMAP_USER": "bench",
    "IMAP_PASSWORD": "bench", "OPENROUTER_API_KEY": "bench", "OPENROUTER_MODEL": "bench",
    "ETS_CODE": "BENCH", "ETS_PLZ": "04103", "ETS_LEISTUNGEN": "G601", "ETS_RADIUS": "5",
    "TELEGRAM_BOT_TOKEN": "bench", "TELEGRAM_CHAT_ID": "1",
    "PATIENT_FIRST_NAME": "A", "PATIENT_LAST_NAME": "B", "PATIENT_BIRTHDATE": "2000-01-01",
    "PATIENT_INSURANCE": "X", "PATIENT_INSURANCE_NUMBER": "X1", "PATIENT_PHONE": "1",
    "PATIENT_EMAIL": "p@example.org", "PATIENT_STREET": "S 1", "PATIENT_PLZ": "04103",
    "PATIENT_CITY": "Leipzig", "AUTOBOOK_ENABLED": "false", "PI_COMMAND": "true",
    "PI_TIMEOUT_SECONDS": "1",
}


def provider(i: int) -> dict:
    """One 116117-shaped record, derived from the index alone."""
    if i % 2 == 0:
        email = f"praxis{i}@example.org"
    elif i % 10 == 9:
        email = f"praxis{i - 1}@example.org"  # shares the neighbour's inbox
    else:
        email = ""
    day = f"2026-01-{5 + i % 5:02d}"  # Monday to Friday
    return {
        "id": i, "anrede": "Frau" if i % 3 else "Herr", "titel": "Dr." if i % 4 == 0 else "",
        "vorname": f"Vor{i}", "name": f"Name{i}", "namezusatz": "", "geschlecht": "w",
        "email": email, "tel": f"0341 {100000 + i}", "fax": "", "handy": "", "web": "",
        "strasse": "Hauptstr.", "hausnummer": str(i % 90 + 1), "plz": f"04{100 + i % 50}",
        "ort": "Leipzig", "lat": 51.3 + i / 100000, "lon": 12.3 + i / 100000,
        "distance": 500 + i, "geoeffnet": "",
        "fg": [{"value": "Psychologische Psychotherapie"}],
        "psy": [{"value": "Verhaltenstherapie"}],
        "tsz": [{"d": day, "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": f"{9 + i % 3:02d}:00 - 12:00 Uhr"}]},
            {"typ": "01", "sprechzeiten": [{"z": "14:00 - 17:00 Uhr"}]},
        ]}],
    }


def summarize(values: list[float]) -> dict:
    return {"median": round(statistics.median(values), 2),
            "min": round(min(values), 2), "max": round(max(values), 2)}


def fail(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def run(cmd: list[str], **kwargs) -> float:
    """Run a child, return wall seconds; abort the whole benchmark on failure."""
    start = time.perf_counter()
    done = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    elapsed = time.perf_counter() - start
    if done.returncode != 0:
        fail(f"command failed ({done.returncode}): {' '.join(cmd)}\n{done.stderr}")
    return elapsed


def latency(work: Path, runs: int) -> dict[str, list[float]]:
    search = work / "search.json"
    search.write_text(json.dumps({"arztPraxisDatas": [provider(i) for i in range(PROVIDERS)],
                                  "suggestions": [], "moreResults": False}))
    therapy = str(Path(sys.executable).parent / "therapy")
    samples: dict[str, list[float]] = {}
    for n in range(runs):
        env = {**os.environ, **DUMMY_ENV, "SEARCH_JSON": str(search),
               "OUTREACH_DB": str(work / f"outreach{n}.db"),
               "EMAIL_TEMPLATE": str(ROOT / "templates" / "outreach_email.txt")}
        steps = {
            "startup_help_ms": ["--help"],
            "ingest_ms": ["ingest", str(search)],
            "status_ms": ["status", "--json"],
            "providers_ms": ["providers", "--json"],
            "call_list_ms": ["call-list", "--json"],
            "callable_ms": ["callable", "--day", "mon", "--at", "11:30", "--json"],
            "send_dry_run_ms": ["send", "--dry-run"],
        }
        for name, args in steps.items():
            seconds = run([therapy, *args], env=env, cwd=work)
            if n == 0 and name in ("providers_ms", "call_list_ms", "callable_ms"):
                guard = subprocess.run([therapy, *args], env=env, cwd=work,
                                       capture_output=True, text=True)
                if guard.returncode != 0:
                    fail(f"{name}: guard run exited {guard.returncode}\n{guard.stderr}")
                data = json.loads(guard.stdout)
                if not (data["providers"] if isinstance(data, dict) else data):
                    fail(f"{name}: {' '.join(args)} returned zero rows; nothing measured")
            samples.setdefault(name, []).append(seconds * 1000)
    return samples


def peak_rss_mb() -> float:
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024


def clean_env() -> dict[str, str]:
    """Environment without PYTEST_ADDOPTS, which could select the live tests."""
    return {k: v for k, v in os.environ.items() if k != "PYTEST_ADDOPTS"}


def suite_and_build(work: Path, runs: int) -> tuple[list[float], list[float], list[float]]:
    reps = min(3, runs)
    suite = [run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                  "-m", "not live"], cwd=ROOT, env=clean_env()) for _ in range(reps)]
    build, wheel = [], []
    for n in range(reps):
        out = work / f"dist{n}"
        src = work / f"src{n}"  # fresh copy, so the checkout's build/ is never used
        src.mkdir()
        for name in ("pyproject.toml", "README.md", "LICENSE"):
            shutil.copy2(ROOT / name, src / name)
        shutil.copytree(ROOT / "therapy", src / "therapy",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        build.append(run(["uv", "build", "--wheel", "--out-dir", str(out)], cwd=src))
        wheel.append(sum(f.stat().st_size for f in out.glob("*.whl")) / 1024)
    return suite, build, wheel


def coverage_pct(work: Path) -> float:
    data, report = work / "cov.data", work / "cov.json"
    run(["uv", "run", "--with", "coverage", "python", "-m", "coverage", "run", "--branch",
         "--source=therapy", f"--data-file={data}", "-m", "pytest", "-q",
         "-p", "no:cacheprovider", "-m", "not live"], cwd=ROOT, env=clean_env())
    run(["uv", "run", "--with", "coverage", "python", "-m", "coverage", "json",
         f"--data-file={data}", "-o", str(report)], cwd=ROOT)
    return round(json.loads(report.read_text())["totals"]["percent_covered"], 2)


BRANCH_NODES = (ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler, ast.With,
                ast.BoolOp, ast.IfExp, ast.comprehension, ast.match_case)


def complexity() -> dict[str, int]:
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.split()
    src = [f for f in tracked if f.startswith("therapy/") and f.endswith(".py")]
    tests = [f for f in tracked if f.startswith("tests/") and f.endswith(".py")]
    other = [f for f in tracked if f.endswith((".py", ".sh")) and f not in src and f not in tests]

    def lines(files: list[str]) -> int:
        return sum(len((ROOT / f).read_text().splitlines()) for f in files)

    branches = sum(isinstance(node, BRANCH_NODES) for f in src
                   for node in ast.walk(ast.parse((ROOT / f).read_text())))
    deps = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["dependencies"]
    locked = (ROOT / "uv.lock").read_text().count("[[package]]")
    return {"src_lines": lines(src), "src_files": len(src), "test_lines": lines(tests),
            "test_files": len(tests), "other_lines": lines(other), "src_branches": branches,
            "deps_direct": len(deps), "deps_locked": locked, "tracked_files": len(tracked)}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def compare(current: dict) -> None:
    base = json.loads(BASELINE.read_text())
    print(f"{'metric':<18}{'baseline':>11}{'current':>11}{'change %':>10}{'noise %':>9}  verdict")
    for name, cur in current["metrics"].items():
        old = base["metrics"].get(name)
        if not old:
            continue
        change = (cur["median"] - old["median"]) / old["median"] * 100
        noise = (old["max"] - old["min"]) / old["median"] * 100
        if abs(change) <= noise:
            verdict = "noise"
        else:
            better_up = name == "coverage_pct"
            verdict = "gain" if (change > 0) == better_up else "loss"
        print(f"{name:<18}{old['median']:>11}{cur['median']:>11}{change:>10.1f}{noise:>9.1f}  {verdict}")
    print(f"\n{'complexity':<18}{'baseline':>11}{'current':>11}{'change %':>10}{'of target %':>12}")
    for name, now in current["complexity"].items():
        was = base["complexity"].get(name, 0)
        change = (now - was) / was * 100 if was else 0.0
        share = (was - now) / (was * HALVING_TARGET) * 100 if was else 0.0
        print(f"{name:<18}{was:>11}{now:>11}{change:>10.1f}{share:>12.1f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--out", type=Path, default=ROOT / "bench" / "latest.json")
    parser.add_argument("--baseline", action="store_true", help="write bench/baseline.json")
    args = parser.parse_args()
    out = BASELINE if args.baseline else args.out.resolve()

    with tempfile.TemporaryDirectory(prefix="therapy-bench-") as tmp:
        work = Path(tmp)
        metrics = {name: summarize(v) for name, v in latency(work, args.runs).items()}
        metrics["peak_rss_mb"] = summarize([peak_rss_mb()])
        suite, build, wheel = suite_and_build(work, args.runs)
        metrics["test_suite_s"] = summarize(suite)
        metrics["build_s"] = summarize(build)
        metrics["wheel_kb"] = summarize(wheel)
        metrics["coverage_pct"] = summarize([coverage_pct(work)])

    result = {"schema": 1, "commit": git("rev-parse", "--short", "HEAD"),
              "dirty": bool(git("status", "--porcelain")), "python": platform.python_version(),
              "platform": sys.platform, "runs": args.runs, "metrics": metrics,
              "complexity": complexity()}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(f"wrote {out}")
    if BASELINE.exists() and BASELINE != out:
        compare(result)


if __name__ == "__main__":
    main()
