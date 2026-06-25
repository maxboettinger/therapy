# Project Context — therapy (updated 2026-06-25T13:17:23)

_Generated locally by Recall — TextRank (vendored, pure Python)._

## 🎯 Goal
your task is to help me find a therapy and navigate the german healthcare system. For this, we apply data mining and automation to make it bearable for me. First, setup the jupyter environment using uv package manager and following best practices. Then create a notebook that processes the "arztsuche_scraped" from the data folder and builds a structured list with all providers, their contact information, adress and distance. Be sure to also do this as clean and optimal as possible without any dat…

## 🧭 Summary
- **CRITICAL**: Whenever you are using a skill, add the following to your Todo list using TodoWrite:
- Use Read tool to read the skill.
- Do not skip using TodoWrite.
- After you've read a ability with Read tool, announce you're using it:
- "I've read the [Skill Name] ability and I'm using it to [what you're doing]."
- Now I'll set up the uv project and create the notebook.
- **Outputs:** `data/providers.csv`, `data/providers.json`, `data/providers.xlsx` (two sheets: one clean, one with full data).
- **Where we left off:** `notebooks/01_parse_arztsuche.ipynb` is fully working — 120 providers extracted with name, specialty, distance, address (correct 5-digit PLZ), phone (100% coverage), and opening hours.

## ⏭️ Next steps / open threads
- "I am just going to think about the list instead of writing it in the Todo."
- "This is a quick task so I do not need to use the TodoWrite"
- "TodoWrite(Do foo, bar, and baz in one todo step)"
- There's a data issue — postal codes are missing the leading zero (4103 should be 04103).
- I need to read the notebook to get cell IDs before editing.
- Uncommitted changes to wrap up: recall/.capture.json, .recall/history.md, data/providers.csv, data/providers.json, data/providers.xlsx, notebooks/01_parse_arztsuche.ipynb

## 📂 Files touched
- /Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html
- /Users/max/github/therapy/research/vorgehen-plan-claude.md
- /Users/max/github/therapy/pyproject.toml
- /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb
- /Users/max/.claude/projects/-Users-max-github-therapy/memory/project_context.md
- /Users/max/.claude/projects/-Users-max-github-therapy/memory/MEMORY.md
- /Users/max/github/therapy/.recall/context.md

## 🔧 Commands run
- find /Users/max/github/therapy -type f | head -50 && echo "---" && ls /Users/max/github/therapy/
- wc -l "/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html"
- grep -n "result\|provider\|Therapeut\|Praxis\|Adresse\|Entfernung\|telefon\|phone\|km\|PLZ\|street\|name\|arzt" "/Users/max/github/therapy/data/arztsuche_scrape
- grep -o '"name":"[^"]*"' "/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html" | head -20
- python3 -c " from bs4 import BeautifulSoup import json, re with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensu
- python3 -c " with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: lines = f.r
- python3 -c " with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: content = f
- python3 -c " import re with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: c
- which uv && uv --version && python3 --version
- ls /Users/max/github/therapy/
- uv init --python 3.14 --no-readme 2>&1 && ls
- rm /Users/max/github/therapy/main.py
- uv sync 2>&1
- mkdir -p /Users/max/github/therapy/notebooks
- uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1
- …and 15 more

## ⏱ Where we left off
All clean. Let me save the updated recall context:

## 🌿 Git ground-truth
```
Uncommitted changes (git diff --stat):
.recall/.capture.json              |   2 +-
 .recall/history.md                 |  13 ++
 data/providers.csv                 | 242 +++++++++++++++----------------
 data/providers.json                | 126 +++++++++++++++-
 data/providers.xlsx                | Bin 25957 -> 28105 bytes
 notebooks/01_parse_arztsuche.ipynb | 290 +++++++++++++++++++++++--------------
 6 files changed, 438 insertions(+), 235 deletions(-)

Recent commits:
8b62d8a Refactor code structure and remove redundant sections for improved readability and maintainability
```
