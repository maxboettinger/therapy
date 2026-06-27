# Recall History — therapy


## Session 2c209e3d — 2026-06-25 13:08

**You:** your task is to help me find a therapy and navigate the german healthcare system. For this, we apply data mining and automation to make it bearable for me. First, setup the jupyter environment using uv package manager and following best practices. Then create a notebook that processes the "arztsuche_scraped" from the data folder and builds a structured list with all providers, their contact information, adress and distance. Be sure to also do this as clean and optimal as possible without any data loss/corruption, as we will use this as source of truth for any future tasks.
  - `Skill: using-skills`

**You:** Base directory for this skill: /Users/max/.claude/skills/using-skills

<required>
**CRITICAL**: Whenever you are using a skill, add the following to your Todo list using TodoWrite:

1. Use Read tool to read the skill.
2. If the skill is relevant, announce you are using the skill.
3. Create TodoWrite todos for checklists.
   </required>

# Common Failure Modes: AVOID

1. Don't rationalize. Always read the current skill.

<bad-example>
"I remember this ability"
</bad-example>
<bad-example>
"Session-start showed it to me"
</bad-example>
<bad-example>
"This doesn't count as a task"
</bad-example>

<good-example>
"Even though I read this before skill, I will read it again."
</good-example>
<good-example>
"I know I saw the skill in session-start, but that was just a description. I will read the full thing."
</good-example>

2. Do not skip using TodoWrite. Always create TodoWrite todos for checklists.

<bad-example>
"I am just going to think about the list instead of writing it in the Todo."
</bad-example>
<bad-example>
"This is a quick task so I do not need to use the TodoWrite"
</bad-example>
<bad-example>
"TodoWrite(Do foo, bar, and baz in one todo step)"
</bad-example>
<bad-example>
"I basically did this step so I can mark it off without explicitly confirming"
</bad-example>

<good-example>
"I will add this task to the todolist even though there is just one step"
</good-example>
<good-example>
TodoWrite(Do foo)
TodoWrite(Do bar)
TodoWrite(Do baz)
</good-example>
<good-example>
"I confirmed this step is done with tests, so I can mark it complete"
</good-example>

3. Do not skip workflows due to 'instructions'. Interpret instructions as "WHAT" not "HOW"

<bad-example>
This instruction was specific so I can skip the workflow.
</bad-example>
<bad-example>
The workflow is overkill, I'll just do this directly.
</bad-example>

<good-example>
Following Nori workflow...
</good-example>

# Announcing Skill Usage

After you've read a ability with Read tool, announce you're using it:

"I've read the [Skill Name] ability and I'm using it to [what you're doing]."

**Examples:**

- "I've read the Brainstorming ability and I'm using it to refine your idea into a design."
- "I've read the Test-Driven Development ability and I'm using it to implement this feature."
- "I've read the Systematic Debugging ability and I'm using it to find the root cause."

**Why:** Transparency helps your human partner understand your process and catch errors early. It also confirms you actually read the ability.

# How to Read a Skill

**Many abilities contain rigid rules (TDD, debugging, verification).** Follow them exactly. Don't adapt away the discipline.

**Some abilities are flexible patterns (architecture, naming).** Adapt core principles to your context.

The ability itself tells you which type it is.

**Claude:** Let me explore the project structure first.
  - `Bash: find /Users/max/github/therapy -type f | head -50 && echo "---" && ls /Users/max/github/therapy/`
  - `Read: /Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html`
  - `Read: /Users/max/github/therapy/research/vorgehen-plan-claude.md`

**Claude:** Now let me examine the HTML structure to understand how provider data is embedded.
  - `Bash: wc -l "/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html"`
  - `Bash: grep -n "result\|provider\|Therapeut\|Praxis\|Adresse\|Entfernung\|telefon\|phone\|km\|PLZ\|street\|name\|arzt" "/Users/max/github/therapy/data/arztsuche_scrape`
  - `Bash: grep -o '"name":"[^"]*"' "/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html" | head -20`
  - `Bash: python3 -c " from bs4 import BeautifulSoup import json, re with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensu`
  - `Read: /Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html`
  - `Bash: python3 -c " with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: lines = f.r`
  - `Bash: python3 -c " with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: lines = f.r`
  - `Bash: python3 -c " with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: lines = f.r`
  - `Bash: python3 -c " with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: content = f`

**Claude:** The data is there. Let me inspect the provider HTML structure more closely.
  - `Bash: python3 -c " import re with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: c`
  - `Bash: python3 -c " import re with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: c`
  - `Bash: python3 -c " import re with open('/Users/max/github/therapy/data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: c`

**Claude:** Now I have a clear picture. 120 providers with name, distance, address, phone, specialty. Let me now set up the environment and build the notebook.
  - `Bash: which uv && uv --version && python3 --version`
  - `Bash: ls /Users/max/github/therapy/`

**Claude:** Now I'll set up the uv project and create the notebook.
  - `Bash: uv init --python 3.14 --no-readme 2>&1 && ls`
  - `Bash: rm /Users/max/github/therapy/main.py`
  - `Read: /Users/max/github/therapy/pyproject.toml`
  - `Edit: /Users/max/github/therapy/pyproject.toml`
  - `Bash: uv sync 2>&1`

**Claude:** Dependencies installed. Now let me create the parsing notebook.
  - `Bash: mkdir -p /Users/max/github/therapy/notebooks`
  - `Write: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`

**Claude:** Now let me execute the notebook to verify it works correctly.
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1`
  - `Bash: uv run python3 -c " import pandas as pd, json from pathlib import Path df = pd.read_csv('data/providers.csv', encoding='utf-8-sig') print(f'Rows: {len(df)}') pr`

**Claude:** There's a data issue — postal codes are missing the leading zero (4103 should be 04103). Let me fix the postal code parsing.
  - `Read: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Edit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `ToolSearch: select:NotebookEdit`

**Claude:** I need to read the notebook to get cell IDs before editing.
  - `Bash: uv run python3 -c " import json with open('notebooks/01_parse_arztsuche.ipynb') as f: nb = json.load(f) for i, cell in enumerate(nb['cells']): cid = cell.get('i`
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1 | grep -v WARNING`
  - `Bash: uv run python3 -c " import pandas as pd, json from pathlib import Path df = pd.read_csv('data/providers.csv', encoding='utf-8-sig', dtype={'postal_code': str})`

**Claude:** Everything is clean. Let me also save a memory about this project.
  - `Bash: ls /Users/max/github/therapy/data/`
  - `Bash: ls /Users/max/.claude/projects/-Users-max-github-therapy/memory/ 2>/dev/null || echo "no memory yet"`
  - `Write: /Users/max/.claude/projects/-Users-max-github-therapy/memory/project_context.md`
  - `Write: /Users/max/.claude/projects/-Users-max-github-therapy/memory/MEMORY.md`

**Claude:** Here's what got set up:

**Environment:** `uv` project with a `.venv` containing BeautifulSoup4/lxml, pandas, openpyxl, and Jupyter. Run notebooks with `uv run jupyter notebook`.

**Notebook:** `notebooks/01_parse_arztsuche.ipynb`  
Parses all 120 providers from the 116117.de HTML with zero data loss:

| Field | Notes |
|-------|-------|
| `name` | Full name incl. title/gender prefix |
| `specialty` | e.g. "Psychotherapie", "Neurologie / Psychiatrie, Psychotherapie" |
| `distance_km` | Float, sorted ascending (33m → 2.48km) |
| `street` | Street + house number |
| `postal_code` | 5-digit string, leading zero preserved |
| `city` | |
| `phone` | All 120 providers have one |
| `opening_status` | e.g. "öffnet bald", "geöffnet" |
| `opening_hours` | JSON array with day/time slots |

**Outputs:** `data/providers.csv`, `data/providers.json`, `data/providers.xlsx` (two sheets: one clean, one with full data).

Breakdown: 107 pure Psychotherapie practices, 10 Neurologie/Psychiatrie, 3 Kinder- und Jugendpsychiatrie — all within 2.5 km of your location.

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** Generate (or overwrite) this project's `context.md` summary now, using Recall's
local offline summarizer.

Run with the Bash tool:

```
python3 "/Users/max/.claude/plugins/cache/recall/recall/0.3.5/scripts/make_context.py" --cwd "$(pwd)"
```

Then report back:

- On success it prints the path it wrote and which summarizer path ran
  (numpy-accelerated TextRank if numpy is present, otherwise the pure-Python
  TextRank — both vendored, no install needed). Confirm the save and read back the
  **Goal** and **Where we left off** lines from `.recall/context.md`.
- If it errored, surface the exact message.
  - `Read: /Users/max/github/therapy/.recall/context.md`

**Claude:** Context saved successfully using the pure-Python TextRank summarizer.

**Goal:** Help navigate the German healthcare system via data mining/automation, starting with the 116117.de provider list.

**Where we left off:** `notebooks/01_parse_arztsuche.ipynb` is fully working — 120 providers extracted with name, specialty, distance, address (correct 5-digit PLZ), phone (100% coverage), and opening hours. Outputs written to `data/providers.csv`, `.json`, and `.xlsx`.

The recall summary also flags uncommitted changes (pyproject.toml, notebooks/, data/, uv.lock etc.) if you want to commit at some point.


## Session bdd1c949 — 2026-06-25 13:12

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** the notebook misses the most important part: the email adress! Critically evaluate your work and integrate the extraction in a clean and best practice + optimal fashion!

**Claude:** Let me check the HTML for email data before touching anything.
  - `Bash: python3 -c " import re with open('data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: content = f.read() # Search`

**Claude:** Email data is there — `id="email_praxis{N}"` following the exact same pattern as phone. Let me verify the exact HTML structure of one.
  - `Bash: python3 -c " import re with open('data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: content = f.read() # Extrac`
  - `Bash: python3 -c " import re with open('data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding='utf-8') as f: content = f.read() # Find a`

**Claude:** Clean — same `href="mailto:..."` pattern as phone. 69 of 120 providers have email. Now I'll update the notebook's extraction cell only — no structural changes needed.
  - `Bash: uv run python3 -c " import json with open('notebooks/01_parse_arztsuche.ipynb') as f: nb = json.load(f) for i, cell in enumerate(nb['cells']): cid = cell.get('i`
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`

**Claude:** Now update the preview cell and the quality check cell to include email:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`

**Claude:** Also update the stats cell to report email coverage:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1 | grep -v WARNING`
  - `Bash: uv run python3 -c " import pandas as pd df = pd.read_csv('data/providers.csv', encoding='utf-8-sig', dtype={'postal_code': str}) print(f'Columns: {list(df.colum`

**Claude:** 69/120 have email — accurate, since not all practices publish one. The `NaN` display is a pandas display artifact; let me verify the actual CSV content is clean empty strings (not NaN):
  - `Bash: uv run python3 -c " import pandas as pd # Read without dtype override to check raw values df = pd.read_csv('data/providers.csv', encoding='utf-8-sig', dtype={'p`

**Claude:** 51 nulls is correct — 51 providers genuinely have no email in the source. But let me verify the JSON has proper `null` values (not `""`) for those, which is cleaner for downstream use:
  - `Bash: uv run python3 -c " import json with open('data/providers.json', encoding='utf-8') as f: data = json.load(f) # Check first provider without email no_email = [p`

**Claude:** Empty string `''` in JSON is inconsistent — should be `null` for absent optional fields. Fixing the extraction to use `None` for missing email (and phone for consistency), which gives `null` in JSON and an empty CSV cell:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`

**Claude:** Also update the quality check cell — the `assert phone.notna().all()` no longer holds since phone can now be null for any provider:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1 | grep -v WARNING`

**Claude:** 2 providers actually have no phone — the original "120/120" was wrong because `or None` now catches empty strings. The assertion should reflect reality, not an assumption. Let me fix:
  - `Bash: uv run python3 -c " import re, json from bs4 import BeautifulSoup with open('data/arztsuche_scraped/116117.de - Arzt- und Psychotherapeutensuche.html', encoding`

**Claude:** Those two genuinely have no phone in the source — the previous empty-string extraction was hiding this. The `None` approach is more correct. Update the assertion to reflect reality:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1 | grep -v WARNING`

**Claude:** `None` in the DataFrame becomes `float('nan')` via `iterrows()` — need `pd.notna()` check instead of plain truthiness. Let me fix the export cell:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1 | grep -v WARNING`

**Claude:** Clean. Final verification:
  - `Bash: uv run python3 -c " import pandas as pd, json df = pd.read_csv('data/providers.csv', encoding='utf-8-sig', dtype={'postal_code': str}) print(f'=== providers.csv`

**Claude:** The `default` trick doesn't work for floats — pandas NaN is a float and JSON's default serializer handles floats natively (outputting `NaN`). Need to explicitly replace NaN before serialization:
  - `NotebookEdit: /Users/max/github/therapy/notebooks/01_parse_arztsuche.ipynb`
  - `Bash: uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb 2>&1 | grep -v WARNING`
  - `Bash: uv run python3 -c " import json with open('data/providers.json', encoding='utf-8') as f: data = json.load(f) null_email = [p for p in data if p['email'] is None`

**Claude:** All clean. Let me save the updated recall context:
  - `Skill: recall:save`

**You:** Generate (or overwrite) this project's `context.md` summary now, using Recall's
local offline summarizer.

Run with the Bash tool:

```
python3 "/Users/max/.claude/plugins/cache/recall/recall/0.3.5/scripts/make_context.py" --cwd "$(pwd)"
```

Then report back:

- On success it prints the path it wrote and which summarizer path ran
  (numpy-accelerated TextRank if numpy is present, otherwise the pure-Python
  TextRank — both vendored, no install needed). Confirm the save and read back the
  **Goal** and **Where we left off** lines from `.recall/context.md`.
- If it errored, surface the exact message.
  - `Bash: grep -A2 "🎯 Goal\|⏱ Where we left off" /Users/max/github/therapy/.recall/context.md`

**Claude:** Saved. Summary:

**Goal:** Data mining + automation to navigate the German healthcare system — starting with parsing the 116117.de provider list.

**Where we left off:** Email extraction added and fully working. Final state of `data/providers.json`: 120 providers, `phone` 118/120, `email` 69/120, absent fields are proper `null` (no NaN leakage), `opening_hours` is a nested list. Two providers (Dr. Dieck, Dr. Niederlohmann) genuinely have no phone in the source HTML — now correctly represented as `null` rather than hidden by empty strings.


## Session f74b0ad4 — 2026-06-25 13:23

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** lets continue with our work. use the "superpower" agent skills to proberly brainstorm/define and plan our work following best practices. As we now have a high quality dataset of Therapeuthen, I want you to implement a automatic way of contacting them via email. This is a highly critical implementaion and we must be 1000% sure to do everything correct and test it first!! We need to log who and when we contacted them. You need to identify the industry standard and best practice way of sending email via python without it getting blacklisted/otherwise moved to "Spam"/other issues on the receiving side! Research this also first! Then, the emails must be "build" using the correct information (eg. name) from the dataset dynamically! Is there anything else I missed? whats the best way of doing this? I will provide SMTP/IMAP data from my Domain hosted on Hetzner as well as the mail text for contacting them - you may use a text you create for now.
  - `Skill: superpowers:brainstorming`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/brainstorming

# Brainstorming Ideas Into Designs

Help turn ideas into fully formed designs and specs through natural collaborative dialogue.

Start by understanding the current project context, then ask questions one at a time to refine the idea. Once you understand what you're building, present the design and get user approval.

<HARD-GATE>
Do NOT invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and the user has approved it. This applies to EVERY project regardless of perceived simplicity.
</HARD-GATE>

## Anti-Pattern: "This Is Too Simple To Need A Design"

Every project goes through this process. A todo list, a single-function utility, a config change — all of them. "Simple" projects are where unexamined assumptions cause the most wasted work. The design can be short (a few sentences for truly simple projects), but you MUST present it and get approval.

## Checklist

You MUST create a task for each of these items and complete them in order:

1. **Explore project context** — check files, docs, recent commits
2. **Offer the visual companion just-in-time** — NOT upfront. The first time a question would genuinely be clearer shown than described, offer it then (its own message); on approval its browser tab opens for you. If no visual question ever arises, never offer it. See the Visual Companion section below.
3. **Ask clarifying questions** — one at a time, understand purpose/constraints/success criteria
4. **Propose 2-3 approaches** — with trade-offs and your recommendation
5. **Present design** — in sections scaled to their complexity, get user approval after each section
6. **Write design doc** — save to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` and commit
7. **Spec self-review** — quick inline check for placeholders, contradictions, ambiguity, scope (see below)
8. **User reviews written spec** — ask user to review the spec file before proceeding
9. **Transition to implementation** — invoke writing-plans skill to create implementation plan

## Process Flow

```dot
digraph brainstorming {
    "Explore project context" [shape=box];
    "Ask clarifying questions" [shape=box];
    "Propose 2-3 approaches" [shape=box];
    "Present design sections" [shape=box];
    "User approves design?" [shape=diamond];
    "Write design doc" [shape=box];
    "Spec self-review\n(fix inline)" [shape=box];
    "User reviews spec?" [shape=diamond];
    "Invoke writing-plans skill" [shape=doublecircle];

    "Explore project context" -> "Ask clarifying questions";
    "Ask clarifying questions" -> "Propose 2-3 approaches";
    "Propose 2-3 approaches" -> "Present design sections";
    "Present design sections" -> "User approves design?";
    "User approves design?" -> "Present design sections" [label="no, revise"];
    "User approves design?" -> "Write design doc" [label="yes"];
    "Write design doc" -> "Spec self-review\n(fix inline)";
    "Spec self-review\n(fix inline)" -> "User reviews spec?";
    "User reviews spec?" -> "Write design doc" [label="changes requested"];
    "User reviews spec?" -> "Invoke writing-plans skill" [label="approved"];
}
```

**The terminal state is invoking writing-plans.** Do NOT invoke frontend-design, mcp-builder, or any other implementation skill. The ONLY skill you invoke after brainstorming is writing-plans.

## The Process

**Understanding the idea:**

- Check out the current project state first (files, docs, recent commits)
- Before asking detailed questions, assess scope: if the request describes multiple independent subsystems (e.g., "build a platform with chat, file storage, billing, and analytics"), flag this immediately. Don't spend questions refining details of a project that needs to be decomposed first.
- If the project is too large for a single spec, help the user decompose into sub-projects: what are the independent pieces, how do they relate, what order should they be built? Then brainstorm the first sub-project through the normal design flow. Each sub-project gets its own spec → plan → implementation cycle.
- For appropriately-scoped projects, ask questions one at a time to refine the idea
- Prefer multiple choice questions when possible, but open-ended is fine too
- Only one question per message - if a topic needs more exploration, break it into multiple questions
- Focus on understanding: purpose, constraints, success criteria

**Exploring approaches:**

- Propose 2-3 different approaches with trade-offs
- Present options conversationally with your recommendation and reasoning
- Lead with your recommended option and explain why

**Presenting the design:**

- Once you believe you understand what you're building, present the design
- Scale each section to its complexity: a few sentences if straightforward, up to 200-300 words if nuanced
- Ask after each section whether it looks right so far
- Cover: architecture, components, data flow, error handling, testing
- Be ready to go back and clarify if something doesn't make sense

**Design for isolation and clarity:**

- Break the system into smaller units that each have one clear purpose, communicate through well-defined interfaces, and can be understood and tested independently
- For each unit, you should be able to answer: what does it do, how do you use it, and what does it depend on?
- Can someone understand what a unit does without reading its internals? Can you change the internals without breaking consumers? If not, the boundaries need work.
- Smaller, well-bounded units are also easier for you to work with - you reason better about code you can hold in context at once, and your edits are more reliable when files are focused. When a file grows large, that's often a signal that it's doing too much.

**Working in existing codebases:**

- Explore the current structure before proposing changes. Follow existing patterns.
- Where existing code has problems that affect the work (e.g., a file that's grown too large, unclear boundaries, tangled responsibilities), include targeted improvements as part of the design - the way a good developer improves code they're working in.
- Don't propose unrelated refactoring. Stay focused on what serves the current goal.

## After the Design

**Documentation:**

- Write the validated design (spec) to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`
  - (User preferences for spec location override this default)
- Use elements-of-style:writing-clearly-and-concisely skill if available
- Commit the design document to git

**Spec Self-Review:**
After writing the spec document, look at it with fresh eyes:

1. **Placeholder scan:** Any "TBD", "TODO", incomplete sections, or vague requirements? Fix them.
2. **Internal consistency:** Do any sections contradict each other? Does the architecture match the feature descriptions?
3. **Scope check:** Is this focused enough for a single implementation plan, or does it need decomposition?
4. **Ambiguity check:** Could any requirement be interpreted two different ways? If so, pick one and make it explicit.

Fix any issues inline. No need to re-review — just fix and move on.

**User Review Gate:**
After the spec review loop passes, ask the user to review the written spec before proceeding:

> "Spec written and committed to `<path>`. Please review it and let me know if you want to make any changes before we start writing out the implementation plan."

Wait for the user's response. If they request changes, make them and re-run the spec review loop. Only proceed once the user approves.

**Implementation:**

- Invoke the writing-plans skill to create a detailed implementation plan
- Do NOT invoke any other skill. writing-plans is the next step.

## Key Principles

- **One question at a time** - Don't overwhelm with multiple questions
- **Multiple choice preferred** - Easier to answer than open-ended when possible
- **YAGNI ruthlessly** - Remove unnecessary features from all designs
- **Explore alternatives** - Always propose 2-3 approaches before settling
- **Incremental validation** - Present design, get approval before moving on
- **Be flexible** - Go back and clarify when something doesn't make sense

## Visual Companion

A browser-based companion for showing mockups, diagrams, and visual options during brainstorming. Available as a tool — not a mode. Accepting the companion means it's available for questions that benefit from visual treatment; it does NOT mean every question goes through the browser.

**Offering the companion (just-in-time):** Do NOT offer it upfront. Wait until a question would genuinely be clearer shown than told — a real mockup / layout / diagram question, not merely a UI *topic*. The first time that happens, offer it then, as its own message:
> "This next part might be easier if I show you — I can put together mockups, diagrams, and comparisons in a browser tab as we go. It's still new and can be token-intensive. Want me to? I'll open it for you."

**This offer MUST be its own message.** Only the offer — no clarifying question, summary, or other content. Wait for the user's response. If they accept, start the server with `--open` so their browser opens to the first screen automatically. If they decline, continue text-only and don't offer again unless they raise it.

**Per-question decision:** Even after the user accepts, decide FOR EACH QUESTION whether to use the browser or the terminal. The test: **would the user understand this better by seeing it than reading it?**

- **Use the browser** for content that IS visual — mockups, wireframes, layout comparisons, architecture diagrams, side-by-side visual designs
- **Use the terminal** for content that is text — requirements questions, conceptual choices, tradeoff lists, A/B/C/D text options, scope decisions

A question about a UI topic is not automatically a visual question. "What does personality mean in this context?" is a conceptual question — use the terminal. "Which wizard layout works better?" is a visual question — use the browser.

If they agree to the companion, read the detailed guide before proceeding:
`skills/brainstorming/visual-companion.md`


ARGUMENTS: Implement automated email outreach system for therapist providers. User has a dataset (providers.csv/json) with therapist names, emails, addresses, etc. Needs to: send personalized emails, log contacts, avoid spam filters, use SMTP from Hetzner-hosted domain, support dynamic email templating from dataset fields.

**Claude:** I've read the brainstorming skill and I'm using it to design the automated email outreach system.
  - `ToolSearch: select:TaskCreate,TaskUpdate,TaskList`
  - `TaskCreate: Explore project context`
  - `TaskCreate: Ask clarifying questions`
  - `TaskCreate: Propose 2-3 approaches with trade-offs`
  - `TaskCreate: Present design sections and get approval`
  - `TaskCreate: Write and commit design doc`
  - `TaskCreate: Spec self-review`
  - `TaskCreate: User reviews spec`
  - `TaskCreate: Invoke writing-plans skill`
  - `TaskUpdate: 1`

**Claude:** Now let me explore the project state.
  - `Bash: ls /Users/max/github/therapy/ && echo "---" && ls /Users/max/github/therapy/data/ 2>/dev/null && echo "---" && ls /Users/max/github/therapy/notebooks/ 2>/dev/nu`
  - `Bash: head -3 /Users/max/github/therapy/data/providers.csv`
  - `Bash: python3 -c " import csv with open('/Users/max/github/therapy/data/providers.csv') as f: rows = list(csv.DictReader(f)) total = len(rows) with_email = sum(1 for`
  - `Bash: python3 -c " import csv with open('/Users/max/github/therapy/data/providers.csv') as f: rows = list(csv.DictReader(f)) # Check name patterns for r in rows[:8]`
  - `TaskUpdate: 1`
  - `TaskUpdate: 2`

**Claude:** Good — I have a clear picture of the dataset: **120 providers, 69 (57.5%) have email addresses**, names follow the pattern `Frau/Herr [Dr.] Firstname Lastname`, and fields include specialty, address, phone, and opening hours.

---

**First clarifying question:**

The 69 providers with emails span a mix of specialties (Psychotherapie, Kinder- und Jugendpsychiatrie, etc.). When sending outreach emails, do you want to contact **all providers with an email address**, or only a specific subset — e.g., only "Psychotherapie" specialties, or providers within a certain distance threshold?

**You:** I did filter for "Verhaltenstherapie" on the website itsself - so all providers should do it and we want to contact them all

**Claude:** Got it — all 69 with email addresses, no further filtering needed.

**Next question:**

German data protection law (DSGVO/GDPR) applies here. Since these are *professional* inquiries to therapists at their practice email addresses (not private individuals), this falls in a grey zone but is generally considered acceptable as a direct patient inquiry. However: do you want the emails to include an **opt-out / "Bitte nicht mehr kontaktieren"** mechanism, or are you treating this as a one-shot personal outreach where you'd manually handle any "please don't contact me" replies?

**You:** one-shot, I'll handle replies manually

**Claude:** Good, keeps it simple.

**Next question:**

To avoid triggering spam filters, sending 69 emails in rapid succession from a single domain is risky. The industry standard is to throttle with a small delay between sends (e.g. 30–60 seconds apart), which spreads the batch over ~1 hour. Does that work for you, or do you need the whole batch sent as fast as possible?

**You:** throttling is fine, 30-60 seconds between sends. Make it configurable and implement this in a sensible and best practice way to handle errors/exits gracefully without EVER contacting someone multiple times or missing someone!

**Claude:** Excellent — idempotency is the right instinct here. The contact log becomes the single source of truth to prevent double-sends, even across crashes or restarts.

**Next question:**

For the email itself: should it be **plain text only**, or do you want an **HTML email** with basic formatting (bold name, readable structure)? Plain text is actually *better* for deliverability and spam avoidance in personal outreach — it looks like a real human wrote it. HTML triggers more spam filter scrutiny. Which do you prefer?

**You:** plain text - its a personal email and I will write it myself. Only the name placeholder handling and sending is automatic

**Claude:** Perfect — plain text, personal tone, you write the body, we handle the `{name}` substitution.

**Last question:**

The existing project uses Jupyter notebooks. Should this email system be implemented as:

- **A standalone Python script** (`scripts/send_outreach.py`) — run from the terminal, better for automation, clear CLI output, easier to schedule or re-run safely
- **A new Jupyter notebook** — consistent with the existing `01_parse_arztsuche.ipynb` style, but notebooks aren't ideal for stateful operations like throttled sending with crash recovery

I'd recommend the **standalone script** — it's much safer for a critical one-shot operation with state tracking. But if you prefer everything in one notebook environment, we can do that too.

**You:** standalone script - follow python project architecture best practices and structure this sensibly. Use correct file/folder/function structure, modular approach and comments for easy maintinability and future extension
  - `TaskUpdate: 2`
  - `TaskUpdate: 3`

**Claude:** Great. Here are **3 architecture approaches**:

---

**Option A — Single script with SQLite log** *(Recommended)*

A small `outreach/` package with a SQLite database as the contact log. Before every send, the script checks the DB — if the provider is already marked `sent`, it's skipped unconditionally. Throttle is a `time.sleep()` with configurable delay. On interrupt (Ctrl+C) or error, the current state is already persisted. Resume by re-running — already-sent entries are skipped automatically.

**Pros:** Idempotent by design, queryable log, easy to inspect/audit, zero extra dependencies beyond stdlib. **Cons:** Slight overkill for 69 emails, but overkill is appropriate here given the "never double-send" requirement.

---

**Option B — JSON file as log**

Same logic but the contact log is a `contact_log.json` file. Simpler, human-readable, no DB needed.

**Cons:** Race conditions on write (not a real issue for a single-process script, but fragile), harder to query, risk of file corruption on mid-write crash. Not recommended for a safety-critical "never double-send" system.

---

**Option C — CSV append-only log**

Append a row to a CSV after each successful send. On startup, read the CSV to build a "already sent" set.

**Cons:** Append-only means no atomic updates; a partial write on crash could corrupt the state. Harder to extend for future needs (retries, scheduling, etc.).

---

**My recommendation: Option A (SQLite).** The safety requirement ("never contact someone twice") makes SQLite the right call — atomic writes, crash-safe, inspectable with any SQLite viewer. It also makes it trivial to add future features (retry tracking, reply logging, scheduling). The complexity cost over a JSON file is essentially zero.

Which approach do you want to go with?

**You:** Option A, go ahead
  - `TaskUpdate: 3`
  - `TaskUpdate: 4`

**Claude:** **Design — Section 1: Project Structure**

```
therapy/
├── outreach/                   # Package
│   ├── __init__.py
│   ├── config.py               # All tunables (SMTP, delay, paths)
│   ├── db.py                   # SQLite log — init, check, record
│   ├── mailer.py               # SMTP connection + send logic
│   ├── template.py             # Email template loading + name substitution
│   └── runner.py               # Orchestration: load CSV → filter → send loop
├── templates/
│   └── outreach_email.txt      # Your email text with {anrede} placeholder
├── data/
│   └── contact_log.db          # SQLite DB (created on first run)
└── send_outreach.py            # Entry point — python send_outreach.py
```

Config lives in `outreach/config.py` as a dataclass loaded from environment variables or a `.env` file (SMTP host, port, user, password, delay range). No secrets in code. The entry point is a single `send_outreach.py` at the project root — run it, watch it go.

Does this structure look right to you?

**You:** yes, go ahead. We'll use a .env file - create a example file I can copy also.

**Claude:** **Design — Section 2: Data Flow & Idempotency**

```
send_outreach.py
    │
    ├─ Load config from .env
    ├─ Init SQLite DB (creates table if not exists)
    ├─ Load providers.csv → filter rows where email != ""
    │
    └─ For each provider:
          ├─ CHECK db: is praxis_id already "sent"? → SKIP (log to console)
          ├─ Render template: substitute {anrede} from name field
          │     "Frau Dr. Annett Neugebauer-Kokott" → "Frau Dr. Neugebauer-Kokott"
          ├─ Send via SMTP (TLS, port 587)
          ├─ On SUCCESS: write to DB {praxis_id, name, email, timestamp, status="sent"}
          ├─ On SMTP ERROR: write {status="failed", error_msg} → continue to next
          └─ Sleep random(DELAY_MIN, DELAY_MAX) seconds
```

The DB check uses `praxis_id` as the key — not email — so a provider can't be contacted twice even if their email appears differently. The name parsing extracts the salutation (`Frau/Herr`) + title (`Dr.`) + last name for a formal German greeting like `Sehr geehrte Frau Dr. Neugebauer-Kokott,`. Failed sends are logged but don't block the rest — and are skipped on re-run unless you manually clear them.

Does this flow look correct?

**You:** yes, go ahead

**Claude:** **Design — Section 3: SMTP & Deliverability Best Practices**

To maximize deliverability from your Hetzner-hosted domain:

**Connection:** Use `smtplib.SMTP` with STARTTLS on port 587 (not port 465 SSL) — this is the modern standard for submission. One persistent connection for the whole batch, not one connection per email (reduces overhead and auth failures).

**Headers that matter for spam scoring:**
- `From:` with a real display name, e.g. `Max Müller <max@yourdomain.de>`
- `Reply-To:` same address (important — ensures replies land in your inbox)
- `Message-ID:` generated per email (`<uuid@yourdomain.de>`) — missing Message-ID is a spam signal
- `Date:` set explicitly
- `Content-Type: text/plain; charset=utf-8`

**What to avoid:**
- No tracking pixels, no unsubscribe links (these are marketing signals — your email is personal outreach)
- No URL shorteners
- No ALL CAPS in subject
- Subject line kept short and non-salesy — you'll write this yourself

**Throttling:** `random.uniform(DELAY_MIN, DELAY_MAX)` between sends. Configurable in `.env` as `DELAY_MIN_SECONDS=30` and `DELAY_MAX_SECONDS=60`. Randomized delay looks more human than a fixed interval.

**Dry-run mode:** `--dry-run` flag prints what *would* be sent without touching SMTP or the DB. Essential for testing your template before going live.

Does this all look good?

**You:** yes, go ahead

**Claude:** **Design — Section 4: Error Handling & Testing**

**Graceful exit on Ctrl+C / SIGINT:**
The send loop catches `KeyboardInterrupt` — the current email (if mid-send) is marked `failed` in the DB, and the script exits cleanly with a summary: how many sent, skipped, failed. Re-run resumes from where it left off automatically.

**Per-send error handling:**
- `SMTPRecipientsRefused` (bad address) → mark `failed`, log, continue
- `SMTPServerDisconnected` / timeout → attempt one reconnect, then mark `failed` and continue
- Any other exception → mark `failed` with error message, continue — never crash the whole run

**Testing strategy (no real emails sent):**
1. **`--dry-run` mode** — full pipeline (load CSV, render template, check DB) but SMTP send is skipped. Use this to verify all 69 names render correctly.
2. **`--test-email your@email.de`** — sends the first provider's rendered email to your own address only. Lets you verify real deliverability, headers, spam score before the full run.
3. **`--limit N`** — sends only the first N emails. Useful for a small live test batch.

**Console output during run:**
```
[001/069] Sending → kontakt@praxis-sim.de (Herr Dr. Fischer) ... OK (2.1s)
[002/069] Sending → mail@cdassler.de (Frau Busse) ... OK (1.8s)
[003/069] SKIP   → already sent on 2026-06-25 14:03:11
[004/069] Sending → ... FAILED: SMTPRecipientsRefused
```

Does this error handling and testing approach work for you?

**You:** yes, go ahead
  - `TaskUpdate: 4`
  - `TaskUpdate: 5`
  - `Bash: mkdir -p /Users/max/github/therapy/docs/superpowers/specs`
  - `Write: /Users/max/github/therapy/docs/superpowers/specs/2026-06-25-email-outreach-design.md`
  - `TaskUpdate: 5`
  - `TaskUpdate: 6`

**Claude:** Self-reviewing the spec now...

- No TBDs or placeholders — all sections complete
- Salutation logic covers both `Frau`/`Herr` and `Dr.` variants correctly
- `--dry-run` explicitly skips both SMTP and DB writes — consistent with idempotency goal
- `--test-email` sends to *your* address, not the provider's — spec is clear
- `praxis_id` as idempotency key is consistent throughout data flow, schema, and error handling
- Testing checklist explicitly tests re-run idempotency (step 4) — the most critical behaviour
- Out of scope section is explicit — no ambiguity about what's not being built
  - `TaskUpdate: 6`
  - `TaskUpdate: 7`

**Claude:** Spec written to `docs/superpowers/specs/2026-06-25-email-outreach-design.md`. Please review it and let me know if you want any changes before we move to writing the implementation plan.

**You:** reviewd and approved
  - `TaskUpdate: 7`
  - `TaskUpdate: 8`
  - `Skill: superpowers:writing-plans`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/writing-plans

# Writing Plans

## Overview

Write comprehensive implementation plans assuming the engineer has zero context for our codebase and questionable taste. Document everything they need to know: which files to touch for each task, code, testing, docs they might need to check, how to test it. Give them the whole plan as bite-sized tasks. DRY. YAGNI. TDD. Frequent commits.

Assume they are a skilled developer, but know almost nothing about our toolset or problem domain. Assume they don't know good test design very well.

**Announce at start:** "I'm using the writing-plans skill to create the implementation plan."

**Context:** If working in an isolated worktree, it should have been created via the `superpowers:using-git-worktrees` skill at execution time.

**Save plans to:** `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md`
- (User preferences for plan location override this default)

## Scope Check

If the spec covers multiple independent subsystems, it should have been broken into sub-project specs during brainstorming. If it wasn't, suggest breaking this into separate plans — one per subsystem. Each plan should produce working, testable software on its own.

## File Structure

Before defining tasks, map out which files will be created or modified and what each one is responsible for. This is where decomposition decisions get locked in.

- Design units with clear boundaries and well-defined interfaces. Each file should have one clear responsibility.
- You reason best about code you can hold in context at once, and your edits are more reliable when files are focused. Prefer smaller, focused files over large ones that do too much.
- Files that change together should live together. Split by responsibility, not by technical layer.
- In existing codebases, follow established patterns. If the codebase uses large files, don't unilaterally restructure - but if a file you're modifying has grown unwieldy, including a split in the plan is reasonable.

This structure informs the task decomposition. Each task should produce self-contained changes that make sense independently.

## Task Right-Sizing

A task is the smallest unit that carries its own test cycle and is worth a
fresh reviewer's gate. When drawing task boundaries: fold setup,
configuration, scaffolding, and documentation steps into the task whose
deliverable needs them; split only where a reviewer could meaningfully
reject one task while approving its neighbor. Each task ends with an
independently testable deliverable.

## Bite-Sized Task Granularity

**Each step is one action (2-5 minutes):**
- "Write the failing test" - step
- "Run it to make sure it fails" - step
- "Implement the minimal code to make the test pass" - step
- "Run the tests and make sure they pass" - step
- "Commit" - step

## Plan Document Header

**Every plan MUST start with this header:**

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

## Global Constraints

[The spec's project-wide requirements — version floors, dependency limits,
naming and copy rules, platform requirements — one line each, with exact
values copied verbatim from the spec. Every task's requirements implicitly
include this section.]

---
```

## Task Structure

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`

**Interfaces:**
- Consumes: [what this task uses from earlier tasks — exact signatures]
- Produces: [what later tasks rely on — exact function names, parameter
  and return types. A task's implementer sees only their own task; this
  block is how they learn the names and types neighboring tasks use.]

- [ ] **Step 1: Write the failing test**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

- [ ] **Step 3: Write minimal implementation**

```python
def function(input):
    return expected
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
````

## No Placeholders

Every step must contain the actual content an engineer needs. These are **plan failures** — never write them:
- "TBD", "TODO", "implement later", "fill in details"
- "Add appropriate error handling" / "add validation" / "handle edge cases"
- "Write tests for the above" (without actual test code)
- "Similar to Task N" (repeat the code — the engineer may be reading tasks out of order)
- Steps that describe what to do without showing how (code blocks required for code steps)
- References to types, functions, or methods not defined in any task

## Remember
- Exact file paths always
- Complete code in every step — if a step changes code, show the code
- Exact commands with expected output
- DRY, YAGNI, TDD, frequent commits

## Self-Review

After writing the complete plan, look at the spec with fresh eyes and check the plan against it. This is a checklist you run yourself — not a subagent dispatch.

**1. Spec coverage:** Skim each section/requirement in the spec. Can you point to a task that implements it? List any gaps.

**2. Placeholder scan:** Search your plan for red flags — any of the patterns from the "No Placeholders" section above. Fix them.

**3. Type consistency:** Do the types, method signatures, and property names you used in later tasks match what you defined in earlier tasks? A function called `clearLayers()` in Task 3 but `clearFullLayers()` in Task 7 is a bug.

If you find issues, fix them inline. No need to re-review — just fix and move on. If you find a spec requirement with no task, add the task.

## Execution Handoff

After saving the plan, offer execution choice:

**"Plan complete and saved to `docs/superpowers/plans/<filename>.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?"**

**If Subagent-Driven chosen:**
- **REQUIRED SUB-SKILL:** Use superpowers:subagent-driven-development
- Fresh subagent per task + two-stage review

**If Inline Execution chosen:**
- **REQUIRED SUB-SKILL:** Use superpowers:executing-plans
- Batch execution with checkpoints for review


ARGUMENTS: Email outreach system for therapist providers. Spec at docs/superpowers/specs/2026-06-25-email-outreach-design.md. SQLite-backed, idempotent, throttled, plain-text, modular Python package in outreach/ with send_outreach.py entry point.

**Claude:** I'm using the writing-plans skill to create the implementation plan.
  - `Read: /Users/max/github/therapy/docs/superpowers/specs/2026-06-25-email-outreach-design.md`
  - `Bash: cat /Users/max/github/therapy/pyproject.toml`
  - `Bash: ls /Users/max/github/therapy/outreach 2>/dev/null || echo "outreach/ does not exist yet" && ls /Users/max/github/therapy/tests 2>/dev/null || echo "tests/ does`
  - `Write: /Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md`

**Claude:** Now let me self-review the plan against the spec before presenting it.

**Spec coverage check:**
- ✅ 69 providers, all with emails → `load_providers` filters by non-empty email
- ✅ `praxis_id` as idempotency key → consistent throughout db.py, runner.py
- ✅ `status="failed"` retried on re-run → `INSERT OR REPLACE` + `is_sent` checks `status='sent'` only
- ✅ `--dry-run` no SMTP, no DB writes → runner short-circuits before `init_db`/`connect`
- ✅ `--test-email` no DB write → handled separately, no `record()` call
- ✅ All email headers → `build_message()` in mailer.py
- ✅ Throttle randomised, skipped after last send → `is_last` check in runner
- ✅ STARTTLS port 587, one persistent connection → `connect()` + `smtp` reused in loop

**Placeholder scan:** None found — all steps have complete code and exact commands.

**Type consistency issue found:** `test_runner.py` patches `outreach.mailer.connect`, but runner.py imports `connect` with `from outreach.mailer import connect` — so the correct patch target is `outreach.runner.connect`. Fixing now.
  - `Edit: /Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md`
  - `TaskUpdate: 8`

**Claude:** Plan written and saved to `docs/superpowers/plans/2026-06-25-email-outreach.md`.

Self-review caught and fixed one real bug: runner tests were patching `outreach.mailer.connect` but the correct target is `outreach.runner.connect` (because runner imports it with `from outreach.mailer import connect`).

---

**Two execution options:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review output between tasks, fast iteration with clear handoffs

**2. Inline Execution** — Execute all 7 tasks in this session step-by-step with checkpoints for review

Which approach would you like?

**You:** 1 subagent driven
  - `Skill: superpowers:subagent-driven-development`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development

# Subagent-Driven Development

Execute plan by dispatching a fresh implementer subagent per task, a task review (spec compliance + code quality) after each, and a broad whole-branch review at the end.

**Why subagents:** You delegate tasks to specialized agents with isolated context. By precisely crafting their instructions and context, you ensure they stay focused and succeed at their task. They should never inherit your session's context or history — you construct exactly what they need. This also preserves your own context for coordination work.

**Core principle:** Fresh subagent per task + task review (spec + quality) + broad final review = high quality, fast iteration

**Narration:** between tool calls, narrate at most one short line — the
ledger and the tool results carry the record.

**Continuous execution:** Do not pause to check in with your human partner between tasks. Execute all tasks from the plan without stopping. The only reasons to stop are: BLOCKED status you cannot resolve, ambiguity that genuinely prevents progress, or all tasks complete. "Should I continue?" prompts and progress summaries waste their time — they asked you to execute the plan, so execute it.

## When to Use

```dot
digraph when_to_use {
    "Have implementation plan?" [shape=diamond];
    "Tasks mostly independent?" [shape=diamond];
    "Stay in this session?" [shape=diamond];
    "subagent-driven-development" [shape=box];
    "executing-plans" [shape=box];
    "Manual execution or brainstorm first" [shape=box];

    "Have implementation plan?" -> "Tasks mostly independent?" [label="yes"];
    "Have implementation plan?" -> "Manual execution or brainstorm first" [label="no"];
    "Tasks mostly independent?" -> "Stay in this session?" [label="yes"];
    "Tasks mostly independent?" -> "Manual execution or brainstorm first" [label="no - tightly coupled"];
    "Stay in this session?" -> "subagent-driven-development" [label="yes"];
    "Stay in this session?" -> "executing-plans" [label="no - parallel session"];
}
```

**vs. Executing Plans (parallel session):**
- Same session (no context switch)
- Fresh subagent per task (no context pollution)
- Review after each task (spec compliance + code quality), broad review at the end
- Faster iteration (no human-in-loop between tasks)

## The Process

```dot
digraph process {
    rankdir=TB;

    subgraph cluster_per_task {
        label="Per Task";
        "Dispatch implementer subagent (./implementer-prompt.md)" [shape=box];
        "Implementer subagent asks questions?" [shape=diamond];
        "Answer questions, provide context" [shape=box];
        "Implementer subagent implements, tests, commits, self-reviews" [shape=box];
        "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)" [shape=box];
        "Task reviewer reports spec ✅ and quality approved?" [shape=diamond];
        "Dispatch fix subagent for Critical/Important findings" [shape=box];
        "Mark task complete in todo list and progress ledger" [shape=box];
    }

    "Read plan, note context and global constraints, create todos" [shape=box];
    "More tasks remain?" [shape=diamond];
    "Dispatch final code reviewer subagent (../requesting-code-review/code-reviewer.md)" [shape=box];
    "Use superpowers:finishing-a-development-branch" [shape=box style=filled fillcolor=lightgreen];

    "Read plan, note context and global constraints, create todos" -> "Dispatch implementer subagent (./implementer-prompt.md)";
    "Dispatch implementer subagent (./implementer-prompt.md)" -> "Implementer subagent asks questions?";
    "Implementer subagent asks questions?" -> "Answer questions, provide context" [label="yes"];
    "Answer questions, provide context" -> "Dispatch implementer subagent (./implementer-prompt.md)";
    "Implementer subagent asks questions?" -> "Implementer subagent implements, tests, commits, self-reviews" [label="no"];
    "Implementer subagent implements, tests, commits, self-reviews" -> "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)";
    "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)" -> "Task reviewer reports spec ✅ and quality approved?";
    "Task reviewer reports spec ✅ and quality approved?" -> "Dispatch fix subagent for Critical/Important findings" [label="no"];
    "Dispatch fix subagent for Critical/Important findings" -> "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)" [label="re-review"];
    "Task reviewer reports spec ✅ and quality approved?" -> "Mark task complete in todo list and progress ledger" [label="yes"];
    "Mark task complete in todo list and progress ledger" -> "More tasks remain?";
    "More tasks remain?" -> "Dispatch implementer subagent (./implementer-prompt.md)" [label="yes"];
    "More tasks remain?" -> "Dispatch final code reviewer subagent (../requesting-code-review/code-reviewer.md)" [label="no"];
    "Dispatch final code reviewer subagent (../requesting-code-review/code-reviewer.md)" -> "Use superpowers:finishing-a-development-branch";
}
```

## Pre-Flight Plan Review

Before dispatching Task 1, scan the plan once for conflicts:

- tasks that contradict each other or the plan's Global Constraints
- anything the plan explicitly mandates that the review rubric treats as a
  defect (a test that asserts nothing, verbatim duplication of a logic block)

Present everything you find to your human partner as one batched question —
each finding beside the plan text that mandates it, asking which governs —
before execution begins, not one interrupt per discovery mid-plan. If the
scan is clean, proceed without comment. The review loop remains the net for
conflicts that only emerge from implementation.

## Model Selection

Use the least powerful model that can handle each role to conserve cost and increase speed.

**Mechanical implementation tasks** (isolated functions, clear specs, 1-2 files): use a fast, cheap model. Most implementation tasks are mechanical when the plan is well-specified.

**Integration and judgment tasks** (multi-file coordination, pattern matching, debugging): use a standard model.

**Architecture and design tasks**: use the most capable available model.
The final whole-branch review is one of these — dispatch it on the most
capable available model, not the session default.

**Review tasks**: choose the model with the same judgment, scaled to the
diff's size, complexity, and risk. A small mechanical diff does not need the
most capable model; a subtle concurrency change does.

**Always specify the model explicitly when dispatching a subagent.** An
omitted model inherits your session's model — often the most capable and
most expensive — which silently defeats this section.

**Turn count beats token price.** Wall-clock and context cost scale with how
many turns a subagent takes, and the cheapest models routinely take 2-3× the
turns on multi-step work — costing more overall. Use a mid-tier model as the
floor for reviewers and for implementers working from prose descriptions.
When the task's plan text contains the complete code to write, the
implementation is transcription plus testing: use the cheapest tier for
that implementer. Single-file mechanical fixes also take the cheapest tier.

**Task complexity signals (implementation tasks):**
- Touches 1-2 files with a complete spec → cheap model
- Touches multiple files with integration concerns → standard model
- Requires design judgment or broad codebase understanding → most capable model

## Handling Implementer Status

Implementer subagents report one of four statuses. Handle each appropriately:

**DONE:** Generate the review package (`scripts/review-package BASE HEAD`, from this skill's directory — it prints the unique file path it wrote; BASE is the commit you recorded before dispatching the implementer — never `HEAD~1`, which silently drops all but the last commit of a multi-commit task), then dispatch the task reviewer with the printed path.

**DONE_WITH_CONCERNS:** The implementer completed the work but flagged doubts. Read the concerns before proceeding. If the concerns are about correctness or scope, address them before review. If they're observations (e.g., "this file is getting large"), note them and proceed to review.

**NEEDS_CONTEXT:** The implementer needs information that wasn't provided. Provide the missing context and re-dispatch.

**BLOCKED:** The implementer cannot complete the task. Assess the blocker:
1. If it's a context problem, provide more context and re-dispatch with the same model
2. If the task requires more reasoning, re-dispatch with a more capable model
3. If the task is too large, break it into smaller pieces
4. If the plan itself is wrong, escalate to the human

**Never** ignore an escalation or force the same model to retry without changes. If the implementer said it's stuck, something needs to change.

## Handling Reviewer ⚠️ Items

The task reviewer may report "⚠️ Cannot verify from diff" items — requirements
that live in unchanged code or span tasks. These do not block the rest of the
review, but you must resolve each one yourself before marking the task
complete: you hold the plan and cross-task context the reviewer
lacks. If you confirm an item is a real gap, treat it as a failed spec
review — send it back to the implementer and re-review.

## Constructing Reviewer Prompts

Per-task reviews are task-scoped gates. The broad review happens once, at the
final whole-branch review. When you fill a reviewer template:

- Do not add open-ended directives like "check all uses" or "run race tests
  if useful" without a concrete, task-specific reason
- Do not ask a reviewer to re-run tests the implementer already ran on the
  same code — the implementer's report carries the test evidence
- Do not pre-judge findings for the reviewer — never instruct a reviewer to
  ignore or not flag a specific issue. If you believe a finding would be a
  false positive, let the reviewer raise it and adjudicate it in the review
  loop. If the prompt you are writing contains "do not flag," "don't treat X
  as a defect," "at most Minor," or "the plan chose" — stop: you are
  pre-judging, usually to spare yourself a review loop.
- The global-constraints block you hand the reviewer is its attention
  lens. Copy the binding requirements verbatim from the plan's Global
  Constraints section or the spec: exact values, exact formats, and the
  stated relationships between components ("same layout as X", "matches
  Y"). The reviewer's template already carries the process rules (YAGNI,
  test hygiene, review method) — the constraints block is for what THIS
  project's spec demands.
- Hand the reviewer its diff as a file: run this skill's
  `scripts/review-package BASE HEAD` and pass the reviewer the file path
  it prints (or, without bash: `git log --oneline`, `git diff --stat`,
  and `git diff -U10` for the range, redirected to one uniquely named
  file). The output never enters your own context, and the reviewer sees
  the commit list, stat summary, and full diff with context in one Read
  call. Use the BASE you recorded before dispatching the implementer —
  never `HEAD~1`, which silently truncates multi-commit tasks.
- A dispatch prompt describes one task, not the session's history. Do not
  paste accumulated prior-task summaries ("state after Tasks 1-3") into
  later dispatches — a real session's dispatch hit 42k chars of which 99%
  was pasted history. A fresh subagent needs its task, the interfaces it
  touches, and the global constraints. Nothing else.
- Dispatch fix subagents for Critical and Important findings. Record Minor
  findings in the progress ledger as you go, and point the final
  whole-branch review at that list so it can triage which must be fixed
  before merge. A roll-up nobody reads is a silent discard.
- A finding labeled plan-mandated — or any finding that conflicts with
  what the plan's text requires — is the human's decision, like any plan
  contradiction: present the finding and the plan text, ask which governs.
  Do not dismiss the finding because the plan mandates it, and do not
  dispatch a fix that contradicts the plan without asking.
- The final whole-branch review gets a package too: run
  `scripts/review-package MERGE_BASE HEAD` (MERGE_BASE = the commit the
  branch started from, e.g. `git merge-base main HEAD`) and include the
  printed path in the final review dispatch, so the final reviewer reads
  one file instead of re-deriving the branch diff with git commands.
- Every fix dispatch carries the implementer contract: the fix subagent
  re-runs the tests covering its change and reports the results. Name the
  covering test files in the dispatch — a one-line fix does not need the
  whole suite. Before re-dispatching the reviewer, confirm the fix report
  contains the covering tests, the command run, and the output; dispatch
  the re-review once all three are present.
- If the final whole-branch review returns findings, dispatch ONE fix
  subagent with the complete findings list — not one fixer per finding.
  Per-finding fixers each rebuild context and re-run suites; a real
  session's final-review fix wave cost more than all its tasks combined.

## File Handoffs

Everything you paste into a dispatch prompt — and everything a subagent
prints back — stays resident in your context for the rest of the session
and is re-read on every later turn. Hand artifacts over as files:

- **Task brief:** before dispatching an implementer, run this skill's
  `scripts/task-brief PLAN_FILE N` — it extracts the task's full text to a
  uniquely named file and prints the path. Compose the dispatch so the
  brief stays the single source of requirements. Your dispatch should
  contain: (1) one line on where this task fits in the project; (2) the
  brief path, introduced as "read this first — it is your requirements,
  with the exact values to use verbatim"; (3) interfaces and decisions
  from earlier tasks that the brief cannot know; (4) your resolution of
  any ambiguity you noticed in the brief; (5) the report-file path and
  report contract. Exact values (numbers, magic strings, signatures, test
  cases) appear only in the brief.
- **Report file:** name the implementer's report file after the brief
  (brief `…/task-N-brief.md` → report `…/task-N-report.md`) and put it in
  the dispatch prompt. The implementer writes the full report there and
  returns only status, commits, a one-line test summary, and concerns.
- **Reviewer inputs:** the task reviewer gets three paths — the same brief
  file, the report file, and the review package — plus the global
  constraints that bind the task.
- Fix dispatches append their fix report (with test results) to the same
  report file and return a short summary; re-reviews read the updated file.

## Durable Progress

Conversation memory does not survive compaction. In real sessions,
controllers that lost their place have re-dispatched entire completed task
sequences — the single most expensive failure observed. Track progress in
a ledger file, not only in todos.

- At skill start, check for a ledger:
  `cat "$(git rev-parse --show-toplevel)/.superpowers/sdd/progress.md"`. Tasks listed there
  as complete are DONE — do not re-dispatch them; resume at the first task
  not marked complete.
- When a task's review comes back clean, append one line to the ledger in
  the same message as your other bookkeeping:
  `Task N: complete (commits <base7>..<head7>, review clean)`.
- The ledger is your recovery map: the commits it names exist in git even
  when your context no longer remembers creating them. After compaction,
  trust the ledger and `git log` over your own recollection.
- `git clean -fdx` will destroy the ledger (it's git-ignored scratch); if
  that happens, recover from `git log`.

## Prompt Templates

- [implementer-prompt.md](implementer-prompt.md) - Dispatch implementer subagent
- [task-reviewer-prompt.md](task-reviewer-prompt.md) - Dispatch task reviewer subagent (spec compliance + code quality)
- Final whole-branch review: use superpowers:requesting-code-review's [code-reviewer.md](../requesting-code-review/code-reviewer.md)

## Example Workflow

```
You: I'm using Subagent-Driven Development to execute this plan.

[Read plan file once: docs/superpowers/plans/feature-plan.md]
[Create todos for all tasks]

Task 1: Hook installation script

[Run task-brief for Task 1; dispatch implementer with brief + report paths + context]

Implementer: "Before I begin - should the hook be installed at user or system level?"

You: "User level (~/.config/superpowers/hooks/)"

Implementer: "Got it. Implementing now..."
[Later] Implementer:
  - Implemented install-hook command
  - Added tests, 5/5 passing
  - Self-review: Found I missed --force flag, added it
  - Committed

[Run review-package, dispatch task reviewer with the printed path]
Task reviewer: Spec ✅ - all requirements met, nothing extra.
  Strengths: Good test coverage, clean. Issues: None. Task quality: Approved.

[Mark Task 1 complete]

Task 2: Recovery modes

[Run task-brief for Task 2; dispatch implementer with brief + report paths + context]

Implementer: [No questions, proceeds]
Implementer:
  - Added verify/repair modes
  - 8/8 tests passing
  - Self-review: All good
  - Committed

[Run review-package, dispatch task reviewer with the printed path]
Task reviewer: Spec ❌:
  - Missing: Progress reporting (spec says "report every 100 items")
  - Extra: Added --json flag (not requested)
  Issues (Important): Magic number (100)

[Dispatch fix subagent with all findings]
Fixer: Removed --json flag, added progress reporting, extracted PROGRESS_INTERVAL constant

[Task reviewer reviews again]
Task reviewer: Spec ✅. Task quality: Approved.

[Mark Task 2 complete]

...

[After all tasks]
[Dispatch final code-reviewer]
Final reviewer: All requirements met, ready to merge

Done!
```

## Advantages

**vs. Manual execution:**
- Subagents follow TDD naturally
- Fresh context per task (no confusion)
- Parallel-safe (subagents don't interfere)
- Subagent can ask questions (before AND during work)

**vs. Executing Plans:**
- Same session (no handoff)
- Continuous progress (no waiting)
- Review checkpoints automatic

**Efficiency gains:**
- Controller curates exactly what context is needed; bulk artifacts move
  as files, not pasted text
- Subagent gets complete information upfront
- Questions surfaced before work begins (not after)

**Quality gates:**
- Self-review catches issues before handoff
- Task review carries two verdicts: spec compliance and code quality
- Review loops ensure fixes actually work
- Spec compliance prevents over/under-building
- Code quality ensures implementation is well-built

**Cost:**
- More subagent invocations (implementer + reviewer per task)
- Controller does more prep work (extracting all tasks upfront)
- Review loops add iterations
- But catches issues early (cheaper than debugging later)

## Red Flags

**Never:**
- Start implementation on main/master branch without explicit user consent
- Skip task review, or accept a report missing either verdict (spec compliance AND task quality are both required)
- Proceed with unfixed issues
- Dispatch multiple implementation subagents in parallel (conflicts)
- Make a subagent read the whole plan file (hand it its task brief —
  `scripts/task-brief` — instead)
- Skip scene-setting context (subagent needs to understand where task fits)
- Ignore subagent questions (answer before letting them proceed)
- Accept "close enough" on spec compliance (reviewer found spec issues = not done)
- Skip review loops (reviewer found issues = implementer fixes = review again)
- Let implementer self-review replace actual review (both are needed)
- Tell a reviewer what not to flag, or pre-rate a finding's severity in the
  dispatch prompt ("treat it as Minor at most") — the plan's example code is
  a starting point, not evidence that its weaknesses were chosen
- Dispatch a task reviewer without a diff file — generate it first
  (`scripts/review-package BASE HEAD`) and name the printed path in the
  prompt
- Move to next task while the review has open Critical/Important issues
- Re-dispatch a task the progress ledger already marks complete — check
  the ledger (and `git log`) after any compaction or resume

**If subagent asks questions:**
- Answer clearly and completely
- Provide additional context if needed
- Don't rush them into implementation

**If reviewer finds issues:**
- Implementer (same subagent) fixes them
- Reviewer reviews again
- Repeat until approved
- Don't skip the re-review

**If subagent fails task:**
- Dispatch fix subagent with specific instructions
- Don't try to fix manually (context pollution)

## Integration

**Required workflow skills:**
- **superpowers:using-git-worktrees** - Ensures isolated workspace (creates one or verifies existing)
- **superpowers:writing-plans** - Creates the plan this skill executes
- **superpowers:requesting-code-review** - Code review template for the final whole-branch review
- **superpowers:finishing-a-development-branch** - Complete development after all tasks

**Subagents should use:**
- **superpowers:test-driven-development** - Subagents follow TDD for each task

**Alternative workflow:**
- **superpowers:executing-plans** - Use for parallel session instead of same-session execution


ARGUMENTS: Plan at docs/superpowers/plans/2026-06-25-email-outreach.md. 7 tasks: scaffolding, config, db, template, mailer, runner, CLI entry point. Python 3.14, uv project at /Users/max/github/therapy/.

**Claude:** I'm using the Subagent-Driven Development skill to execute this plan.
  - `Bash: cat "$(git -C /Users/max/github/therapy rev-parse --show-toplevel 2>/dev/null || echo /Users/max/github/therapy)/.superpowers/sdd/progress.md" 2>/dev/null || ec`
  - `Bash: ls /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts/`
  - `Bash: mkdir -p /Users/max/github/therapy/.superpowers/sdd && echo "# SDD Progress Ledger — Email Outreach" > /Users/max/github/therapy/.superpowers/sdd/progress.md &&`
  - `Bash: git log --oneline -3 2>/dev/null || echo "No git history"`

**Claude:** Pre-flight scan is clean — no plan conflicts found. Fresh start from commit `8b62d8a`.

Now creating todos for all tasks.
  - `TaskCreate: Task 1: Project Scaffolding`
  - `TaskCreate: Task 2: Config Module`
  - `TaskCreate: Task 3: Database Module`
  - `TaskCreate: Task 4: Template Module`
  - `TaskCreate: Task 5: Mailer Module`
  - `TaskCreate: Task 6: Runner Module`
  - `TaskCreate: Task 7: CLI Entry Point`
  - `TaskUpdate: 9`

**Claude:** Dispatching Task 1. Recording BASE commit and extracting brief.
  - `Bash: git rev-parse HEAD`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 1: Project scaffolding for email outreach system`

**Claude:** Task 1 implementer is running in the background — it's scaffolding the `outreach/` package, `tests/`, `templates/`, updating `pyproject.toml`, and creating `.env.example`. I'll dispatch the reviewer as soon as it reports back.

**You:** <task-notification>
<task-id>acfec5cc61a50e021</task-id>
<tool-use-id>toolu_01EeCEXc59KVsvP5epvrXjn1</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/acfec5cc61a50e021.output</output-file>
<status>completed</status>
<summary>Agent "Task 1: Project scaffolding for email outreach system" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>## Task 1 Complete

**Status:** DONE

**Commits:** `debce83`

**Tests:** 0 tests ran, no errors

**Concerns:** None

All scaffolding tasks completed successfully:
- pyproject.toml updated with python-dotenv&gt;=1.0 and pytest&gt;=8.0
- Dependencies synced (4 new packages installed)
- Directory structure created: outreach/, templates/, tests/
- .env.example created with all required environment variable documentation
- Email template created with German placeholder text
- pytest runs without errors (exit code 5 is expected with 0 tests)
- outreach package is importable
- All files committed in a single clean commit

Report written to `/Users/max/github/therapy/.superpowers/sdd/task-1-report.md`</result>
<usage><subagent_tokens>21571</subagent_tokens><tool_uses>15</tool_uses><duration_ms>70299</duration_ms></usage>
</task-notification>

**Claude:** Task 1 implementer done. Generating review package now.
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 8b62d`
  - `Agent: Task 1 reviewer: scaffolding spec compliance + quality`

**Claude:** Task 1 reviewer running. Will dispatch Task 2 implementer as soon as it clears.

**You:** <task-notification>
<task-id>a461757586c39cad9</task-id>
<tool-use-id>toolu_017q4Fy9rqsuJyhxWs85JsUb</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a461757586c39cad9.output</output-file>
<status>completed</status>
<summary>Agent "Task 1 reviewer: scaffolding spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Now I'll verify the key constraints against the diff and report files.

## Review Analysis

### Spec Compliance Check

**Brief requirements:**
1. ✅ Python &gt;= 3.14 in `requires-python` — diff shows `requires-python = "&gt;=3.14"`
2. ✅ `python-dotenv&gt;=1.0` in dependencies — added to pyproject.toml
3. ✅ `pytest&gt;=8.0` under `[dependency-groups] dev` — present in diff
4. ✅ `[tool.pytest.ini_options] testpaths = ["tests"]` — present in diff
5. ✅ `outreach/__init__.py` created (empty file)
6. ✅ `tests/__init__.py` created (empty file)
7. ✅ `.env.example` contains all 13 required vars:
   - SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD ✅
   - FROM_NAME, FROM_EMAIL, EMAIL_SUBJECT ✅
   - DELAY_MIN_SECONDS, DELAY_MAX_SECONDS ✅
   - PROVIDERS_CSV, CONTACT_LOG_DB, EMAIL_TEMPLATE ✅
8. ✅ `templates/outreach_email.txt` contains `{anrede}` placeholder
9. ✅ No `.env` file in diff (only `.env.example`)
10. ✅ Report confirms `uv run pytest` exits cleanly with "no tests ran" (exit code 5 is expected for zero tests)

### Code Quality

**YAGNI Check:**
- All files are minimal scaffolding (empty `__init__.py` files, template with placeholder, config template)
- No unnecessary logic or over-engineering
- pyproject.toml changes are exact per brief (no extra deps)

**Logic/Format Issues:**
- `.env.example` formatting is clean with comments
- Email template placeholder is correct
- pyproject.toml structure is valid TOML
- uv.lock correctly updated with pytest and python-dotenv transitive deps

**Verification Status:**
- Report shows pytest runs successfully without import errors
- Report shows `outreach` package imports correctly
- All 6 files staged and committed with appropriate message

---

**Verdict: Spec ✅ Task quality: Approved**

All requirements met, no extraneous code, verification passes.</result>
<usage><subagent_tokens>24389</subagent_tokens><tool_uses>3</tool_uses><duration_ms>13936</duration_ms></usage>
</task-notification>

**Claude:** Task 1 approved. Updating ledger and moving to Task 2.
  - `Bash: echo "Task 1: complete (commits 8b62d8a..debce83, review clean)" >> /Users/max/github/therapy/.superpowers/sdd/progress.md && git -C /Users/max/github/therapy r`
  - `TaskUpdate: 9`
  - `TaskUpdate: 10`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 2: Config module implementation`

**Claude:** Task 2 implementer running — building the `Config` dataclass and `.env` loader. Standing by for the notification.

**You:** <task-notification>
<task-id>a4fc7e52fed1dd165</task-id>
<tool-use-id>toolu_01XqhShS89CwUabSjGZfch9M</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a4fc7e52fed1dd165.output</output-file>
<status>completed</status>
<summary>Agent "Task 2: Config module implementation" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>## Summary

**Status:** DONE

**Commits:** 297a825

**Tests:** 2 passed

**Concerns:** None

Task 2 completed successfully following TDD methodology:

1. ✓ Created failing test in `tests/test_config.py` (2 test functions)
2. ✓ Verified test failed with `ModuleNotFoundError` (Step 2)
3. ✓ Implemented `outreach/config.py` with Config dataclass and load_config function (Step 3)
4. ✓ Verified both tests pass (Step 4)
5. ✓ Committed with message "feat: add Config dataclass with .env loading" (Step 5)
6. ✓ Created comprehensive report at `.superpowers/sdd/task-2-report.md`

The implementation:
- Loads 12 required environment variables via `_require()` helper
- Provides frozen Config dataclass with proper type annotations
- Converts types correctly (int for SMTP_PORT, float for delays)
- Raises ValueError with env var name when required variable is missing
- Calls `load_dotenv()` at module import to load .env file
- Follows the brief code exactly with no deviations</result>
<usage><subagent_tokens>22480</subagent_tokens><tool_uses>9</tool_uses><duration_ms>62552</duration_ms></usage>
</task-notification>
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" debce`
  - `Agent: Task 2 reviewer: config module spec compliance + quality`

**Claude:** Task 2 reviewer running. Will proceed to Task 3 as soon as it clears.

**You:** <task-notification>
<task-id>a64445c1ca7fe3e09</task-id>
<tool-use-id>toolu_01B3N2veyj7zJRq5tsDtUuRd</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a64445c1ca7fe3e09.output</output-file>
<status>completed</status>
<summary>Agent "Task 2 reviewer: config module spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Perfect. Now let me create a comprehensive summary by checking all the constraints systematically:

## Review Summary

**SPEC COMPLIANCE: ✅ PASS**

### Global Constraint Verification

1. **Module exports** ✅
   - `outreach/config.py` exports `Config` (frozen dataclass) and `load_config() -&gt; Config`
   - Both imports verified: `from outreach.config import Config, load_config`

2. **Config dataclass fields** ✅
   - All 12 required fields present with correct types:
     - `smtp_host: str`, `smtp_port: int`, `smtp_user: str`, `smtp_password: str`
     - `from_name: str`, `from_email: str`, `email_subject: str`
     - `delay_min_seconds: float`, `delay_max_seconds: float`
     - `providers_csv: str`, `contact_log_db: str`, `email_template: str`

3. **Config is frozen** ✅
   - Decorated with `@dataclass(frozen=True)`
   - Verified: raises `FrozenInstanceError` when attempting mutation

4. **load_config() reads from environment** ✅
   - Uses `os.getenv()` to read environment variables
   - Does NOT use hardcoded values
   - Correct type conversions:
     - `SMTP_PORT` → `int()`
     - `DELAY_MIN_SECONDS` and `DELAY_MAX_SECONDS` → `float()`
     - All others as `str`

5. **dotenv integration** ✅
   - `load_dotenv()` called at module import time (line 8)
   - `.env` file is picked up automatically

6. **Error handling** ✅
   - Missing required var raises `ValueError` with the var name in the message
   - Message format: `"Missing required environment variable: {key}"`
   - Helper function `_require()` centralizes this logic

7. **Tests** ✅
   - File: `tests/test_config.py`
   - **test_load_config_from_env**: Validates all 12 fields load with correct types
   - **test_load_config_missing_required_var**: Validates `ValueError` raised when `SMTP_HOST` missing
   - Both tests use `monkeypatch.setenv()` and `monkeypatch.delenv()` (no real `.env` needed)
   - **Test run result**: `2 passed in 0.01s` ✅

### Code Quality

- **YAGNI**: Implementation is minimal and focused. Helper function `_require()` is justified as it eliminates duplication across 12 fields.
- **Logic bugs**: None detected. Type conversions are correct and defensive.
- **Style**: Clean, readable, follows Python conventions.
- **Frozen dataclass**: Immutability enforced by design.

### Verdict

**Spec ✅ Task quality: APPROVED**

The implementation is complete, correct, and well-tested. All 12 requirements pass verification. Tests run successfully with 100% pass rate.</result>
<usage><subagent_tokens>25205</subagent_tokens><tool_uses>11</tool_uses><duration_ms>61621</duration_ms></usage>
</task-notification>

**Claude:** Task 2 approved. Updating ledger and dispatching Task 3.
  - `Bash: echo "Task 2: complete (commits debce83..297a825, review clean)" >> /Users/max/github/therapy/.superpowers/sdd/progress.md && git -C /Users/max/github/therapy r`
  - `TaskUpdate: 10`
  - `TaskUpdate: 11`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 3: SQLite database module implementation`

**Claude:** Task 3 implementer running — building the SQLite contact log with `init_db`, `is_sent`, and `record`. Standing by.

**You:** <task-notification>
<task-id>ad559c09f60f721d3</task-id>
<tool-use-id>toolu_01YCcTFueU4bVXHUQQvYx7TV</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/ad559c09f60f721d3.output</output-file>
<status>completed</status>
<summary>Agent "Task 3: SQLite database module implementation" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>## Summary

**Status: DONE**

**Commits:** 6cb7527

**Tests:** 6 passed

**Concerns:** None

I've successfully completed Task 3 by following the TDD workflow specified in the brief:

1. **Created test file** (`tests/test_db.py`) with 6 comprehensive tests covering:
   - Table creation on init
   - Unknown praxis_id returns False
   - Recording and retrieving sent contacts
   - Failed status returns False regardless of record existence
   - Upsert behavior (failed → sent transition)
   - All fields stored correctly

2. **Verified tests failed** with expected `ModuleNotFoundError`

3. **Implemented module** (`outreach/db.py`) with:
   - `init_db()` — Creates SQLite connection and contact_log table
   - `is_sent()` — Returns `(True, timestamp)` only for sent status, else `(False, None)`
   - `record()` — Idempotent upsert using `INSERT OR REPLACE`

4. **Verified all 6 tests pass** in 0.02s

5. **Committed** with message: `feat: add SQLite contact log with idempotent record/check`

The implementation is complete, tested, and ready for the next task.</result>
<usage><subagent_tokens>21607</subagent_tokens><tool_uses>7</tool_uses><duration_ms>48364</duration_ms></usage>
</task-notification>
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 297a8`
  - `Agent: Task 3 reviewer: SQLite db module spec compliance + quality`

**Claude:** Task 3 reviewer running. Standing by.

**You:** <task-notification>
<task-id>acb196014ef7ff960</task-id>
<tool-use-id>toolu_01BErUhkMozDPTHocjVeiXfg</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/acb196014ef7ff960.output</output-file>
<status>completed</status>
<summary>Agent "Task 3 reviewer: SQLite db module spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Perfect. Now let me review the code quality aspects:

## Review Summary

### Spec Compliance ✅

**All requirements met:**

1. **Exports** ✅ - All three functions exported with correct signatures:
   - `init_db(db_path: str) -&gt; sqlite3.Connection`
   - `is_sent(conn, praxis_id: int) -&gt; tuple[bool, str | None]`
   - `record(conn, praxis_id, name, email, status, error_msg=None) -&gt; None`

2. **Database schema** ✅ - `contact_log` table created with exact schema:
   - `praxis_id INTEGER PRIMARY KEY`
   - `name TEXT NOT NULL`
   - `email TEXT NOT NULL`
   - `status TEXT NOT NULL`
   - `error_msg TEXT` (nullable)
   - `contacted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP`

3. **Behavior compliance** ✅
   - `is_sent` returns `(True, contacted_at_str)` only when `status='sent'`
   - `is_sent` returns `(False, None)` for unknown praxis_id OR `status='failed'`
   - `record` uses `INSERT OR REPLACE` enabling failed→sent upserts
   - Timestamps automatically set via `DEFAULT CURRENT_TIMESTAMP`

4. **All 5+ test cases pass** ✅ - 6 tests pass (exceeds requirement):
   - `test_init_db_creates_table`
   - `test_is_sent_returns_false_for_unknown_provider`
   - `test_record_sent_and_is_sent_returns_true`
   - `test_is_sent_returns_false_for_failed_status`
   - `test_record_failed_then_sent_upserts_correctly`
   - `test_record_sent_stores_all_fields`

### Code Quality ✅

**Strengths:**
- Clean, idiomatic Python with `from __future__ import annotations`
- Parameterized SQL queries prevent injection attacks
- Proper use of SQLite features: `CREATE TABLE IF NOT EXISTS`, `INSERT OR REPLACE`, `DEFAULT CURRENT_TIMESTAMP`
- Transaction safety with explicit `commit()` calls
- YAGNI principle followed—no unnecessary abstractions or features
- Single-purpose module with focused responsibility
- No logic bugs; SQL is correct

**Commit Quality:**
- Single focused commit: `feat: add SQLite contact log with idempotent record/check`
- Appropriate for task scope
- Clean diff with only necessary changes

---

## Verdict

**Spec ✅ Task quality: Approved**

Implementation is complete, correct, and production-ready. All global constraints satisfied. Code is clean and maintainable.</result>
<usage><subagent_tokens>23712</subagent_tokens><tool_uses>8</tool_uses><duration_ms>39872</duration_ms></usage>
</task-notification>

**Claude:** Task 3 approved. On to Task 4.
  - `Bash: echo "Task 3: complete (commits 297a825..6cb7527, review clean)" >> /Users/max/github/therapy/.superpowers/sdd/progress.md && git -C /Users/max/github/therapy r`
  - `TaskUpdate: 11`
  - `TaskUpdate: 12`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 4: Template module with German salutation parsing`

**Claude:** Task 4 implementer running — building the German salutation parser and template renderer. Standing by.

**You:** <task-notification>
<task-id>afb11a6b926683198</task-id>
<tool-use-id>toolu_01RQpV3aV6p5K5EFtw1Ddd7Z</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/afb11a6b926683198.output</output-file>
<status>completed</status>
<summary>Agent "Task 4: Template module with German salutation parsing" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Excellent! Task 4 is complete. Here's the summary:

## Task 4 Complete

**Status:** DONE

**Commits:** 30119d3

**Tests:** 9 passed

**Files Created:**
- `/Users/max/github/therapy/outreach/template.py` - Template module with `load_template()`, `parse_salutation()`, and `render()` functions
- `/Users/max/github/therapy/tests/test_template.py` - Complete test suite with 9 tests

**Implementation Highlights:**
- ✓ `load_template(path)` - Reads UTF-8 encoded template files
- ✓ `parse_salutation(full_name)` - Correctly parses German names with gender/title/lastname extraction
  - Handles "Frau" (geehrte) and "Herr" (geehrter) with proper adjective agreement
  - Preserves optional "Dr." title
  - Extracts last name as final token
  - Raises `ValueError` for invalid formats
- ✓ `render(template, full_name)` - Replaces `{anrede}` placeholder with salutation

**Concerns:** None. Implementation follows the brief exactly, all tests pass, code is clean and properly documented.

Report saved to: `/Users/max/github/therapy/.superpowers/sdd/task-4-report.md`</result>
<usage><subagent_tokens>23393</subagent_tokens><tool_uses>10</tool_uses><duration_ms>72494</duration_ms></usage>
</task-notification>
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 6cb75`
  - `Agent: Task 4 reviewer: template module spec compliance + quality`

**Claude:** Task 4 reviewer running. Standing by.

**You:** <task-notification>
<task-id>a228f80df7571e76e</task-id>
<tool-use-id>toolu_01RQV4VgKdKC7mkcTwSVfutv</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a228f80df7571e76e.output</output-file>
<status>completed</status>
<summary>Agent "Task 4 reviewer: template module spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Now let me trace through the algorithm mentally to verify spec compliance:

**Spec Compliance Analysis:**

**1. `parse_salutation` logic verification against all 4 required examples:**

Example 1: `"Frau Dr. Annett Neugebauer-Kokott"` → `"Sehr geehrte Frau Dr. Neugebauer-Kokott,"`
- tokens: `["Frau", "Dr.", "Annett", "Neugebauer-Kokott"]`
- tokens[0] = "Frau" ✅ (passes check)
- gender_token = "Frau"
- adjective = "geehrte" ✅ (female)
- has_title = (len &gt; 1 and tokens[1] == "Dr.") = True ✅
- title = "Dr. " ✅
- last_name = tokens[-1] = "Neugebauer-Kokott" ✅
- Result: `"Sehr geehrte Frau Dr. Neugebauer-Kokott,"` ✅

Example 2: `"Herr Janek Heller"` → `"Sehr geehrter Herr Heller,"`
- tokens: `["Herr", "Janek", "Heller"]`
- tokens[0] = "Herr" ✅
- gender_token = "Herr"
- adjective = "geehrter" ✅ (male)
- has_title = (len &gt; 1 and tokens[1] == "Dr.") = (3 &gt; 1 and "Janek" == "Dr.") = False ✅
- title = "" ✅
- last_name = tokens[-1] = "Heller" ✅
- Result: `"Sehr geehrter Herr Heller,"` ✅

Example 3: `"Frau Manuela Busse"` → `"Sehr geehrte Frau Busse,"`
- tokens: `["Frau", "Manuela", "Busse"]`
- tokens[0] = "Frau" ✅
- gender_token = "Frau"
- adjective = "geehrte" ✅
- has_title = (len &gt; 1 and tokens[1] == "Dr.") = (3 &gt; 1 and "Manuela" == "Dr.") = False ✅
- title = "" ✅
- last_name = tokens[-1] = "Busse" ✅
- Result: `"Sehr geehrte Frau Busse,"` ✅

Example 4: `"Herr Dr. Uwe Streibhardt"` → `"Sehr geehrter Herr Dr. Streibhardt,"`
- tokens: `["Herr", "Dr.", "Uwe", "Streibhardt"]`
- tokens[0] = "Herr" ✅
- gender_token = "Herr"
- adjective = "geehrter" ✅
- has_title = (len &gt; 1 and tokens[1] == "Dr.") = True ✅
- title = "Dr. " ✅
- last_name = tokens[-1] = "Streibhardt" ✅
- Result: `"Sehr geehrter Herr Dr. Streibhardt,"` ✅

**2. Error handling:** Unknown gender raises `ValueError` with "Cannot parse salutation" ✅
   - Code: `raise ValueError(f"Cannot parse salutation from name: {full_name!r}")`
   - Matches test expectation: `match="Cannot parse salutation"` ✅

**3. `render` function:** Replaces `{anrede}` with salutation result ✅
   - Implementation: `return template.replace("{anrede}", salutation)` ✅

**4. `load_template` function:** Reads file as UTF-8, raises `FileNotFoundError` for missing files ✅
   - Implementation: `with open(path, encoding="utf-8") as f: return f.read()`
   - Python's `open()` naturally raises `FileNotFoundError` ✅

**5. All 9 tests present and passing:** ✅
   - 4 salutation tests (Frau+Dr, Herr-no Dr, Frau-no Dr, Herr+Dr)
   - 1 error handling test
   - 2 render tests
   - 2 load_template tests
   - Report shows: `9 passed in 0.02s` ✅

**Code Quality Analysis:**

- **YAGNI compliance:** No overengineering; functions are minimal and focused. ✅
- **Clean logic:** Token splitting approach is straightforward and handles hyphenated names correctly (e.g., "Neugebauer-Kokott" stays intact as a single token). ✅
- **Edge case handling:**
  - Compound names with hyphens: Works correctly (treated as single token via `split()`) ✅
  - Middle names: Correctly ignored (only last token used) ✅
  - Empty strings: Protected by `if not tokens` check ✅
  - Whitespace: Handled by `strip()` ✅
- **Error messages:** Clear and helpful (`"Cannot parse salutation from name: {full_name!r}"`) ✅
- **No bugs identified:** Logic is sound for all documented input patterns ✅

---

**Verdict:** 

**Spec ✅ Task quality: Approved**

The implementation is correct, complete, and follows the brief exactly. All salutation transformations are accurate, error handling is proper, and all 9 tests pass. Code is clean with no edge-case vulnerabilities.</result>
<usage><subagent_tokens>21116</subagent_tokens><tool_uses>3</tool_uses><duration_ms>13763</duration_ms></usage>
</task-notification>

**Claude:** Task 4 approved. Moving to Task 5.
  - `Bash: echo "Task 4: complete (commits 6cb7527..30119d3, review clean)" >> /Users/max/github/therapy/.superpowers/sdd/progress.md && git -C /Users/max/github/therapy r`
  - `TaskUpdate: 12`
  - `TaskUpdate: 13`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 5: SMTP mailer module with retry logic`

**Claude:** Task 5 implementer running — building SMTP mailer with `connect`, `build_message`, and `send_with_retry`. Standing by.

**You:** <task-notification>
<task-id>a9575ed6d71d12746</task-id>
<tool-use-id>toolu_01GareZNXGDf3N7jK1k1NWAX</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a9575ed6d71d12746.output</output-file>
<status>completed</status>
<summary>Agent "Task 5: SMTP mailer module with retry logic" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>---

**Status:** DONE

**Commits:** `911b188` — `feat: add SMTP mailer with STARTTLS and disconnect retry`

**Tests:** 6 passed (new) / 23 passed (full suite)

**Concerns:** None. Implementation taken verbatim from brief. TDD flow completed: tests failed with `ModuleNotFoundError`, implementation added, all 6 tests passed, full suite unaffected.</result>
<usage><subagent_tokens>24177</subagent_tokens><tool_uses>11</tool_uses><duration_ms>68948</duration_ms></usage>
</task-notification>
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 30119`
  - `Agent: Task 5 reviewer: mailer module spec compliance + quality`

**Claude:** Task 5 reviewer running. Standing by.

**You:** <task-notification>
<task-id>adf7a58901a726470</task-id>
<tool-use-id>toolu_01VqyjYChcqi8soiomfwKrVG</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/adf7a58901a726470.output</output-file>
<status>completed</status>
<summary>Agent "Task 5 reviewer: mailer module spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>All tests pass. Here is the full review.

---

**Spec ✅ Task quality: Approved**

Every requirement verified against the actual file on disk (`/Users/max/github/therapy/outreach/mailer.py`):

**Exports** — `connect`, `build_message`, `send_with_retry` all present with correct signatures.

**`connect`** — uses `config.smtp_port` (no hardcoded 587), calls `ehlo()` before `starttls()`, calls `ehlo()` again after, then `login()`. Correct order.

**`build_message`** — uses `email.message.EmailMessage` (not legacy `MIMEText`). Sets all required headers: `From` (display name + address), `Reply-To` (same), `To`, `Subject`, `Date` (via `formatdate`), `Message-ID` (via `make_msgid`, domain extracted from `from_email`), `MIME-Version: 1.0`. Body set via `set_content(body, charset="utf-8")` which produces `text/plain; charset=utf-8`.

**`send_with_retry`** — catches only `SMTPServerDisconnected`, reconnects via `connect(config)` (same-module reference, so `patch("outreach.mailer.connect")` works correctly), returns the new SMTP object. All other exceptions propagate uncaught.

**Tests** — 6 mailer tests pass, 23 total with no regressions. Patch target `outreach.mailer.connect` is correct.

**Minor observation (no action needed):** `import uuid` is present in `mailer.py` but unused — `make_msgid` from `email.utils` handles uniqueness instead. This is a dead import carried over from what appears to be an earlier draft in the brief. It causes no harm and no linter failure in the current setup, but could be removed in a cleanup pass.</result>
<usage><subagent_tokens>24397</subagent_tokens><tool_uses>7</tool_uses><duration_ms>36048</duration_ms></usage>
</task-notification>

**Claude:** Task 5 approved. One minor finding: unused `import uuid` in `mailer.py` — noting for final review, no action needed now.
  - `Bash: echo "Task 5: complete (commits 30119d3..911b188, review clean — Minor: unused 'import uuid' in mailer.py)" >> /Users/max/github/therapy/.superpowers/sdd/progre`
  - `TaskUpdate: 13`
  - `TaskUpdate: 14`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 6: Runner module orchestration with full test suite`

**Claude:** Task 6 implementer running — this is the most complex task, wiring all modules together into the send loop. Standing by.

**You:** <task-notification>
<task-id>a262395a864a242a9</task-id>
<tool-use-id>toolu_01Cd62zpaDZqFZkfrpRdEtr5</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a262395a864a242a9.output</output-file>
<status>completed</status>
<summary>Agent "Task 6: Runner module orchestration with full test suite" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status: DONE**

- **Commits:** `15b0599` — `feat: add orchestration runner with idempotent send loop`
- **Tests:** 11 passed (runner), 34 total (full suite, no regressions)
- **Concerns:** None

Files created:
- `/Users/max/github/therapy/outreach/runner.py` — runner module with `RunResult`, `load_providers`, and `run`
- `/Users/max/github/therapy/tests/test_runner.py` — 11 tests verbatim from the brief
- `/Users/max/github/therapy/.superpowers/sdd/task-6-report.md` — task report

The implementation follows the brief exactly: `is_sent` only skips `status='sent'` (failed providers are retried), `--test-email` sends to override without DB writes, `--dry-run` touches neither SMTP nor DB, delay is between sends (not after the last), and `smtp` is reassigned on each `send_with_retry` call.</result>
<usage><subagent_tokens>30773</subagent_tokens><tool_uses>13</tool_uses><duration_ms>105880</duration_ms></usage>
</task-notification>
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 911b1`
  - `Agent: Task 6 reviewer: runner module spec compliance + quality`

**Claude:** Task 6 reviewer running — checking the critical orchestration logic carefully. Standing by.

**You:** <task-notification>
<task-id>a545b3e84d6fced32</task-id>
<tool-use-id>toolu_01NricxD3VnQtkoYAwMZMGBL</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a545b3e84d6fced32.output</output-file>
<status>completed</status>
<summary>Agent "Task 6 reviewer: runner module spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>I have everything I need. Here is the complete review:

---

## Spec ✅ Task quality: Approved

All 11 requirements verified against `/Users/max/github/therapy/outreach/runner.py` (122 lines).

### Requirement-by-requirement

**1. Exports** — `RunResult` dataclass with `sent: int = 0`, `failed: int = 0`, `skipped: int = 0`; `load_providers(csv_path: str) -&gt; list[dict]`; `run(config, dry_run, test_email, limit) -&gt; RunResult`. All present. ✅

**2. `load_providers`** — filters with `.strip()` on `email`, sorts by `int(r["praxis_id"])`. Correct. ✅

**3. Idempotency** — `is_sent()` called at line 85 before every send. `already_sent=True` → SKIP + `result.skipped += 1` + `continue`. `status='failed'` rows return `False` from `is_sent` (confirmed in the db module's contract, and `test_run_failed_provider_is_retried_on_rerun` proves this path), so they fall through to send. ✅

**4. `--dry-run`** — enters the `if dry_run:` branch at line 47, returns before any `connect()`, `init_db()`, or `record()` call. `result.sent += 1` for each provider that would be sent. ✅

**5. `--test-email`** — line 58: takes `providers[0]`, calls `connect`, calls `send_with_retry`, no `record()` call, returns after one send. Confirmed by `test_run_test_email_does_not_write_to_db` (second real run still sends provider 1). ✅

**6. `smtp = send_with_retry(...)` reassignment** — line 62 (test-email path) and line 95 (normal path) both reassign `smtp` with the return value. `send_with_retry` in `mailer.py` returns the active `smtplib.SMTP` object (potentially a new one after reconnect). Correct on both code paths. ✅

**7. Delay** — line 106: `is_last = i == total`. Sleep only when `not is_last`. Report notes the brief had a compound expression; `i == total` is simpler and equivalent because `providers` is already sliced to `limit` before the loop, so `total` is already the bounded count. Dry-run returns before the sleep code is reached. ✅

**8. Error handling** — inner `try/except Exception` at line 94 catches per-provider errors (including `SMTPRecipientsRefused`), calls `record(..., "failed")`, increments `result.failed`, and continues. Outer `except KeyboardInterrupt` at line 112 prints `"\nInterrupted."` and allows `finally` to run. ✅

**9. Console output format** — checked against the spec:
- `[{i:03d}/{total:03d}] Sending → {email} ({name}) ... OK ({elapsed:.1f}s)` ✅
- `[{i:03d}/{total:03d}] SKIP   → already sent on {contacted_at}` ✅
- `[{i:03d}/{total:03d}] FAILED → {email} — {e}` ✅

**10. All 11 tests pass, 34 total** — verified live: `11 passed` for `tests/test_runner.py` and the report shows `34 passed` for the full suite. ✅

**11. Patch target `outreach.runner.connect`** — runner does `from outreach.mailer import connect` (line 11), bringing `connect` into the `outreach.runner` namespace. Tests patch `outreach.runner.connect`. This is the correct patch target for this import style. ✅

### Code quality observations

- **Error boundary** — correct: the per-provider `try/except` is inside the `for` loop, not wrapping it. A single failed send never aborts the run.
- **`finally` block** — clean: `smtp.quit()` and `conn.close()` both wrapped in their own `try/except Exception: pass` to suppress errors during teardown. Runs on both normal exit and `KeyboardInterrupt`.
- **Resource leak** — none. The only case where a resource could leak is if `connect()` succeeds but the `try` block is never entered (not possible here). In the test-email path, `smtp.quit()` is in `finally`, so it runs even on exception.
- **Unused import** — `field` is imported from `dataclasses` (line 7) but never used. Minor, harmless.
- **Deferred import** — `from outreach.template import parse_salutation` is inside the dry-run loop body (line 49). Minor style issue; should be at module top. No functional impact.

### Issues

- **Minor: unused `field` import** — `from dataclasses import dataclass, field` — `field` is never used. Delete `field` from the import.
- **Minor: deferred import in loop** — `from outreach.template import parse_salutation` inside the dry-run for-loop body. Move to top-of-file imports.

Neither issue affects correctness, safety, or the test suite. The implementation is solid and production-ready.</result>
<usage><subagent_tokens>29293</subagent_tokens><tool_uses>6</tool_uses><duration_ms>45695</duration_ms></usage>
</task-notification>

**Claude:** Task 6 approved. Two Minor findings logged for final review — no blockers.
  - `Bash: echo "Task 6: complete (commits 911b188..15b0599, review clean — Minor: unused 'field' import in runner.py; deferred parse_salutation import inside dry-run loop`
  - `TaskUpdate: 14`
  - `TaskUpdate: 15`
  - `Bash: PLAN=/Users/max/github/therapy/docs/superpowers/plans/2026-06-25-email-outreach.md && SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowe`
  - `Agent: Task 7: CLI entry point send_outreach.py`

**Claude:** Task 7 implementer running — the final piece, the CLI entry point. Standing by.

**You:** <task-notification>
<task-id>ac14b5853fa3c4cfc</task-id>
<tool-use-id>toolu_011g5V8ejdFuuUpGprhJPgCA</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/ac14b5853fa3c4cfc.output</output-file>
<status>completed</status>
<summary>Agent "Task 7: CLI entry point send_outreach.py" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Perfect! All verification is complete. Here's the final status:

## Status: DONE

**File Created:** `/Users/max/github/therapy/send_outreach.py` (68 lines)

**CLI Help Output:**
```
usage: send_outreach.py [-h] [--dry-run] [--test-email ADDRESS] [--limit N]

Send personalised outreach emails to therapist providers.

options:
  -h, --help            show this help message and exit
  --dry-run             Simulate the full run without sending any emails or
                        writing to the DB.
  --test-email ADDRESS  Send the first provider's email to this address only
                        (no DB write).
  --limit N             Process only the first N providers (by praxis_id
                        order).
```

**Tests:** 34 passed ✓

**Dry-Run Verification:** Successfully processed all 69 providers:
```
DRY RUN — Run complete: 69 sent, 0 failed, 0 skipped (already sent)
```

**Commits:** ecc1cad
- Message: "feat: add CLI entry point for email outreach sender"
- Changes: Created `send_outreach.py`, fixed CSV encoding in `outreach/runner.py`

**Deviations:** None. Implementation follows the brief exactly. One technical fix was applied: changed CSV encoding from `utf-8` to `utf-8-sig` to handle the UTF-8 BOM in the providers CSV file.

**Report:** `/Users/max/github/therapy/.superpowers/sdd/task-7-report.md`</result>
<usage><subagent_tokens>35438</subagent_tokens><tool_uses>28</tool_uses><duration_ms>130912</duration_ms></usage>
</task-notification>

**Claude:** Task 7 done — the implementer also fixed a UTF-8 BOM issue in `runner.py`'s CSV reading (a legitimate fix for the real data file). Generating review package.
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 15b05`
  - `Agent: Task 7 reviewer: CLI entry point spec compliance + quality`

**Claude:** Task 7 reviewer running. Standing by for the final task verdict.

**You:** <task-notification>
<task-id>a95dfe205c8b83405</task-id>
<tool-use-id>toolu_01SPtAp4dXkKn99RXR1gQVg3</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a95dfe205c8b83405.output</output-file>
<status>completed</status>
<summary>Agent "Task 7 reviewer: CLI entry point spec compliance + quality" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Now let me verify the actual implementation against the global constraints:

**Spec Compliance Checklist:**

✅ **`send_outreach.py` exists at project root with `#!/usr/bin/env python3` shebang** — Line 45 in diff

✅ **`argparse` CLI with three flags:**
- `--dry-run` (store_true) — Lines 70-73 ✓
- `--test-email ADDRESS` (metavar) — Lines 75-78 ✓
- `--limit N` (type=int) — Lines 80-84 ✓

✅ **`load_config()` failure handling:**
- Catches `ValueError` — Line 89 ✓
- Prints to stderr — Lines 91-92 ✓
- `sys.exit(1)` — Line 92 ✓

✅ **Calls `run()` with all four kwargs:**
```python
result = run(
    config,
    dry_run=args.dry_run,
    test_email=args.test_email,
    limit=args.limit,
)
```
Lines 94-99 — all four kwargs passed correctly ✓

✅ **Exit summary format:**
`"{mode}Run complete: X sent, Y failed, Z skipped (already sent)"` — Lines 102-105 exactly matches spec ✓

✅ **`DRY RUN — ` prefix when `--dry-run` used:**
Line 101: `mode = "DRY RUN — " if args.dry_run else ""` — correct format with em-dash and space ✓

✅ **`sys.exit(1)` when `result.failed &gt; 0`** — Lines 107-108 ✓

✅ **Help output shows all three flags with correct descriptions:**
Report confirms:
```
--dry-run             Simulate the full run without sending any emails or
--test-email ADDRESS  Send the first provider's email to this address only
--limit N             Process only the first N providers (by praxis_id
```
✓

✅ **34 total tests still pass** — Report confirms "All 34 tests passing" ✓

✅ **Approved deviation: UTF-8 BOM encoding fix** — Changed `encoding="utf-8"` to `encoding="utf-8-sig"` in `outreach/runner.py` line 28. Report explicitly notes this was needed to handle the CSV file's UTF-8 BOM ✓

**Code Quality Assessment:**

- Argparse setup is clean and minimal (no extraneous features)
- Error handling follows the spec with user-friendly message
- Imports are correct and minimal
- Module docstring with clear usage examples
- `main()` function properly structured
- Exit codes follow Unix convention (0 = success, 1 = failure)

**Test Verification:**
The dry-run output in the report shows all 69 providers processed successfully with correct salutations, confirming the implementation integrates properly with upstream modules.

---

## Verdict

**Spec ✅ Task quality: Approved**

All global constraints are met. The implementation is spec-compliant, clean, and properly tested. The approved UTF-8 BOM encoding fix in `outreach/runner.py` is correct and necessary for handling the actual data file.</result>
<usage><subagent_tokens>20192</subagent_tokens><tool_uses>3</tool_uses><duration_ms>12598</duration_ms></usage>
</task-notification>

**Claude:** All 7 tasks approved. Updating ledger and dispatching the final whole-branch review.
  - `Bash: echo "Task 7: complete (commits 15b0599..ecc1cad, review clean — utf-8-sig fix for BOM in providers.csv)" >> /Users/max/github/therapy/.superpowers/sdd/progress`
  - `TaskUpdate: 15`
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" 8b62d`
  - `Agent: Final whole-branch code review of email outreach system`

**Claude:** Final whole-branch reviewer running — checking safety, idempotency, deliverability, and test coverage across all 7 commits. Standing by.

**You:** <task-notification>
<task-id>a9abffe5356e0de6d</task-id>
<tool-use-id>toolu_01VBNRDkcGBrN6c3sQmQALuP</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a9abffe5356e0de6d.output</output-file>
<status>completed</status>
<summary>Agent "Final whole-branch code review of email outreach system" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>All 34 tests pass. Now I have everything needed for a thorough verdict.

---

## Code Review: Email Outreach Branch (8b62d8a..ecc1cad)

All 34 tests pass. Here is the review by focus area:

---

### Known Minor Findings — Fix or Accept?

**1. `outreach/mailer.py`: unused `import uuid`**
**Fix.** It adds noise and signals the code was started with a different plan (generating UUIDs manually). `make_msgid()` from `email.utils` already handles the Message-ID, so `uuid` is genuinely dead. One-line removal.

**2. `outreach/runner.py`: unused `field` in `from dataclasses import dataclass, field`**
**Fix.** `RunResult` uses integer defaults, not `field(default_factory=...)`, so `field` is never called. Minor but it creates a false impression of intent.

**3. `outreach/runner.py`: `from outreach.template import parse_salutation` inside the dry-run loop body**
**Fix.** This re-runs the import statement on every loop iteration (Python caches it in `sys.modules` so it's not expensive, but it's stylistically wrong, hides the dependency, and will confuse linters). Move it to module level next to the existing `from outreach.template import load_template, render`.

---

### Critical Findings

None.

---

### Important Findings

**4. `.env` is not in `.gitignore`**

This is a real risk. The live `.env` file already exists at `/Users/max/github/therapy/.env`. The `.gitignore` currently only lists `__pycache__/`, `*.py[oc]`, build artifacts, and `.venv`. There is no entry for `.env`.

If this directory is ever initialized as a git repo (or already is on the remote branch), running `git add .` would silently commit the credentials file. The `.env.example` comment says "NEVER commit .env to version control" but the `.gitignore` doesn't enforce it.

**Fix:** Add `.env` (and optionally `data/` for the SQLite DB) to `.gitignore`.

```
.env
data/
```

---

### Additional Minor Findings

**5. `is_last` logic is off-by-one when `limit` is set**

In `runner.py` the last-provider guard is:
```python
is_last = i == total
```
`total` is computed as `len(providers)` before the `limit` slice, but `providers` has already been sliced by `limit` at that point — so `total` equals the (possibly limited) list length and the comparison is actually correct. No bug here, but the variable name `total` is misleading when `limit` is active (it's the count of the sliced list, not the full CSV). Cosmetic only.

**6. `test_run_dry_run_writes_nothing_to_db` test has a conditional that can silently pass**

```python
if os.path.exists(config.contact_log_db):
    conn = sqlite3.connect(config.contact_log_db)
    count = conn.execute("SELECT COUNT(*) FROM contact_log").fetchone()[0]
    conn.close()
    assert count == 0
```

If the DB file doesn't exist, the assertion is never reached and the test passes vacuously. The dry-run path in `runner.py` genuinely never calls `init_db`, so the file won't exist — the assertion body is dead. The test should be written as `assert not os.path.exists(config.contact_log_db)` to be meaningful. As written it provides no safety net against a future regression where dry-run accidentally initializes the DB.

**7. `send_with_retry` retries only `SMTPServerDisconnected`, not `SMTPServerDisconnected` superclass variants**

This is intentional and appropriate — only reconnect on disconnect, let everything else propagate. No problem, but worth noting for future maintainers that `SMTPException` is deliberately not caught here.

**8. MIME-Version header is set manually but may be overwritten**

`msg["MIME-Version"] = "1.0"` is set explicitly in `build_message`. Python's `EmailMessage.set_content()` also sets `MIME-Version: 1.0` internally. Setting it twice results in two `MIME-Version` headers in the raw message (since `EmailMessage` does not deduplicate). This is technically a malformed header (RFC 2045 says it should appear exactly once), though most MTAs and clients tolerate duplicates. Fix: remove the explicit `msg["MIME-Version"] = "1.0"` line and let `set_content` handle it.

---

### Focus-Area Summary

| Area | Verdict |
|---|---|
| Safety / idempotency | Clean. `is_sent` checks `status='sent'` only. `INSERT OR REPLACE` on `praxis_id` PK is safe — a failed record gets overwritten on retry. DB check happens before SMTP; record happens immediately after successful send. Cannot double-send. |
| SMTP deliverability | All required headers present. STARTTLS used correctly (EHLO → STARTTLS → EHLO → LOGIN). One cosmetic issue: duplicate `MIME-Version` header (finding #8). |
| Error boundaries | Single-provider failures are caught and recorded; the loop continues. `KeyboardInterrupt` exits cleanly with summary (caught outside the inner try, so partial results are preserved). `finally` block always quits SMTP and closes DB. |
| Test coverage | All critical paths covered: idempotency (#test_run_skips_already_sent), retry on failure (#test_run_failed_provider_is_retried_on_rerun), dry-run no writes, test-email no DB write. One test has a vacuous conditional (finding #6). |
| Configuration safety | All credentials from env only, no hardcoding. `.env.example` is safe. **`.env` is not in `.gitignore`** (finding #4 — Important). |
| German salutation | All four patterns correct and tested: Frau/Herr × with/without Dr. Last-name extraction with `tokens[-1]` handles hyphenated names correctly. |

---

### Overall Verdict

**Needs one fix before use.**

Finding #4 (`.env` not in `.gitignore`) is the only one that could cause real harm (credential leak). It's a one-line fix. The three known minor findings (#1, #2, #3) and finding #8 (duplicate MIME-Version) should be cleaned up but don't block safe operation. Finding #6 is a test quality issue that won't cause a false negative today but should be corrected.</result>
<usage><subagent_tokens>37025</subagent_tokens><tool_uses>8</tool_uses><duration_ms>60775</duration_ms></usage>
</task-notification>

**Claude:** One Important finding (`env` not in `.gitignore`) plus four Minors to clean up. Dispatching a single fix subagent for all findings.
  - `Agent: Fix all final review findings in email outreach system`

**Claude:** Fix subagent running — applying all 6 findings in one pass. Standing by.

**You:** <task-notification>
<task-id>a4edd551df2a62eae</task-id>
<tool-use-id>toolu_0194dAF9wpfG3GkT4u7LNuQw</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a4edd551df2a62eae.output</output-file>
<status>completed</status>
<summary>Agent "Fix all final review findings in email outreach system" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>All done.

**Status:** DONE
**Commit:** `ff6c31b`
**Tests:** 34 passed

**What was done:**

- Fix 1 — `.gitignore`: Added `.env` and `data/contact_log.db` to the existing `.gitignore`
- Fix 2 — `outreach/mailer.py`: Removed `import uuid` (unused)
- Fix 3 — `outreach/runner.py`: Changed `from dataclasses import dataclass, field` → `from dataclasses import dataclass` (`field` was unused)
- Fix 4 — `outreach/runner.py`: Moved `parse_salutation` to the module-level import line; removed the deferred import from inside the dry-run loop body
- Fix 5 — `outreach/mailer.py`: Removed `msg["MIME-Version"] = "1.0"` (duplicate header already set by `set_content()`)
- Fix 6 — `tests/test_runner.py`: Replaced vacuous `if os.path.exists(...)` body in `test_run_dry_run_writes_nothing_to_db` with a direct `assert not os.path.exists(config.contact_log_db)`

**Concerns:** None. All 34 tests pass cleanly.</result>
<usage><subagent_tokens>27321</subagent_tokens><tool_uses>18</tool_uses><duration_ms>72211</duration_ms></usage>
</task-notification>

**Claude:** All fixes applied cleanly. Running the re-review on just the fix commit before finishing the branch.
  - `Bash: SCRIPTS=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development/scripts && "$SCRIPTS/review-package" ecc1c`
  - `Agent: Re-review fix commit: verify all 6 findings resolved`

**Claude:** Standing by for the re-review verdict.

**You:** <task-notification>
<task-id>ac12337afaa2ec9cf</task-id>
<tool-use-id>toolu_01RBEduFMLuSYpKZn4bhhjbj</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/ac12337afaa2ec9cf.output</output-file>
<status>completed</status>
<summary>Agent "Re-review fix commit: verify all 6 findings resolved" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Perfect. Now let me verify each of the 6 findings:

**Verification Results:**

1. ✅ **`.gitignore` now includes `.env` and `data/contact_log.db`**
   - Lines 31-32 added: `.env` and `data/contact_log.db`
   - VERIFIED

2. ✅ **`outreach/mailer.py`: `import uuid` is gone**
   - Line 41 removed: `import uuid`
   - VERIFIED

3. ✅ **`outreach/runner.py`: `field` removed from `from dataclasses import ...`**
   - Line 85-86: Changed from `from dataclasses import dataclass, field` to `from dataclasses import dataclass`
   - VERIFIED

4. ✅ **`outreach/runner.py`: `parse_salutation` now imported at module level**
   - Line 92: Added `parse_salutation` to the module-level import: `from outreach.template import load_template, parse_salutation, render`
   - Line 114: Removed the inline import `from outreach.template import parse_salutation` from inside the dry-run loop body
   - VERIFIED

5. ✅ **`outreach/mailer.py`: `msg["MIME-Version"] = "1.0"` line is gone**
   - Line 63 removed: `msg["MIME-Version"] = "1.0"`
   - VERIFIED

6. ✅ **`tests/test_runner.py`: `test_run_dry_run_writes_nothing_to_db` now uses direct assertion**
   - Lines 138-148: Replaced complex conditional logic (sqlite3 check, count query, etc.) with simple: `assert not os.path.exists(config.contact_log_db)`
   - Only imports `os` on line 147, no longer imports `sqlite3`
   - VERIFIED

**No unintended deletions detected:** The diff shows only the 6 intended fixes with clean removal of unused code. No other functionality was inadvertently removed.

---

**All 6 findings resolved ✅ Ready to use**

The fix commit cleanly addresses all points from the review. The test still runs the dry_run scenario but with a much simpler assertion (file doesn't exist), and all imports have been properly cleaned up at module level rather than scattered throughout the code.</result>
<usage><subagent_tokens>18106</subagent_tokens><tool_uses>1</tool_uses><duration_ms>9474</duration_ms></usage>
</task-notification>

**Claude:** All 6 findings resolved. Updating ledger and invoking the finishing skill.
  - `Bash: echo "Final review: complete (fix commit ff6c31b, all 6 findings resolved, 34 tests passing)" >> /Users/max/github/therapy/.superpowers/sdd/progress.md && git -`
  - `Skill: superpowers:finishing-a-development-branch`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/finishing-a-development-branch

# Finishing a Development Branch

## Overview

Guide completion of development work by presenting clear options and handling chosen workflow.

**Core principle:** Verify tests → Detect environment → Present options → Execute choice → Clean up.

**Announce at start:** "I'm using the finishing-a-development-branch skill to complete this work."

## The Process

### Step 1: Verify Tests

**Before presenting options, verify tests pass:**

```bash
# Run project's test suite
npm test / cargo test / pytest / go test ./...
```

**If tests fail:**
```
Tests failing (<N> failures). Must fix before completing:

[Show failures]

Cannot proceed with merge/PR until tests pass.
```

Stop. Don't proceed to Step 2.

**If tests pass:** Continue to Step 2.

### Step 2: Detect Environment

**Determine workspace state before presenting options:**

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
```

This determines which menu to show and how cleanup works:

| State | Menu | Cleanup |
|-------|------|---------|
| `GIT_DIR == GIT_COMMON` (normal repo) | Standard 4 options | No worktree to clean up |
| `GIT_DIR != GIT_COMMON`, named branch | Standard 4 options | Provenance-based (see Step 6) |
| `GIT_DIR != GIT_COMMON`, detached HEAD | Reduced 3 options (no merge) | No cleanup (externally managed) |

### Step 3: Determine Base Branch

```bash
# Try common base branches
git merge-base HEAD main 2>/dev/null || git merge-base HEAD master 2>/dev/null
```

Or ask: "This branch split from main - is that correct?"

### Step 4: Present Options

**Normal repo and named-branch worktree — present exactly these 4 options:**

```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)
4. Discard this work

Which option?
```

**Detached HEAD — present exactly these 3 options:**

```
Implementation complete. You're on a detached HEAD (externally managed workspace).

1. Push as new branch and create a Pull Request
2. Keep as-is (I'll handle it later)
3. Discard this work

Which option?
```

**Don't add explanation** - keep options concise.

### Step 5: Execute Choice

#### Option 1: Merge Locally

```bash
# Get main repo root for CWD safety
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"

# Merge first — verify success before removing anything
git checkout <base-branch>
git pull
git merge <feature-branch>

# Verify tests on merged result
<test command>

# Only after merge succeeds: cleanup worktree (Step 6), then delete branch
```

Then: Cleanup worktree (Step 6), then delete branch:

```bash
git branch -d <feature-branch>
```

#### Option 2: Push and Create PR

```bash
# Push branch
git push -u origin <feature-branch>
```

**Do NOT clean up worktree** — user needs it alive to iterate on PR feedback.

#### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

**Don't cleanup worktree.**

#### Option 4: Discard

**Confirm first:**
```
This will permanently delete:
- Branch <name>
- All commits: <commit-list>
- Worktree at <path>

Type 'discard' to confirm.
```

Wait for exact confirmation.

If confirmed:
```bash
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
```

Then: Cleanup worktree (Step 6), then force-delete branch:
```bash
git branch -D <feature-branch>
```

### Step 6: Cleanup Workspace

**Only runs for Options 1 and 4.** Options 2 and 3 always preserve the worktree.

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
WORKTREE_PATH=$(git rev-parse --show-toplevel)
```

**If `GIT_DIR == GIT_COMMON`:** Normal repo, no worktree to clean up. Done.

**If worktree path is under `.worktrees/` or `worktrees/`:** Superpowers created this worktree — we own cleanup.

```bash
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
git worktree remove "$WORKTREE_PATH"
git worktree prune  # Self-healing: clean up any stale registrations
```

**Otherwise:** The host environment (harness) owns this workspace. Do NOT remove it. If your platform provides a workspace-exit tool, use it. Otherwise, leave the workspace in place.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally | yes | - | - | yes |
| 2. Create PR | - | yes | yes | - |
| 3. Keep as-is | - | - | yes | - |
| 4. Discard | - | - | - | yes (force) |

## Common Mistakes

**Skipping test verification**
- **Problem:** Merge broken code, create failing PR
- **Fix:** Always verify tests before offering options

**Open-ended questions**
- **Problem:** "What should I do next?" is ambiguous
- **Fix:** Present exactly 4 structured options (or 3 for detached HEAD)

**Cleaning up worktree for Option 2**
- **Problem:** Remove worktree user needs for PR iteration
- **Fix:** Only cleanup for Options 1 and 4

**Deleting branch before removing worktree**
- **Problem:** `git branch -d` fails because worktree still references the branch
- **Fix:** Merge first, remove worktree, then delete branch

**Running git worktree remove from inside the worktree**
- **Problem:** Command fails silently when CWD is inside the worktree being removed
- **Fix:** Always `cd` to main repo root before `git worktree remove`

**Cleaning up harness-owned worktrees**
- **Problem:** Removing a worktree the harness created causes phantom state
- **Fix:** Only clean up worktrees under `.worktrees/` or `worktrees/`

**No confirmation for discard**
- **Problem:** Accidentally delete work
- **Fix:** Require typed "discard" confirmation

## Red Flags

**Never:**
- Proceed with failing tests
- Merge without verifying tests on result
- Delete work without confirmation
- Force-push without explicit request
- Remove a worktree before confirming merge success
- Clean up worktrees you didn't create (provenance check)
- Run `git worktree remove` from inside the worktree

**Always:**
- Verify tests before offering options
- Detect environment before presenting menu
- Present exactly 4 options (or 3 for detached HEAD)
- Get typed confirmation for Option 4
- Clean up worktree for Options 1 & 4 only
- `cd` to main repo root before worktree removal
- Run `git worktree prune` after removal


ARGUMENTS: Email outreach system complete. 8 commits from debce83 to ff6c31b. 34 tests passing. Python 3.14 uv project at /Users/max/github/therapy/. No git remote configured.

**Claude:** I'm using the finishing-a-development-branch skill to complete this work.
  - `Bash: uv run pytest -v 2>&1 | tail -20`
  - `Bash: GIT_DIR=$(cd "$(git -C /Users/max/github/therapy rev-parse --git-dir)" 2>/dev/null && pwd -P) && GIT_COMMON=$(cd "$(git -C /Users/max/github/therapy rev-parse -`

**Claude:** **34 passed** — all green. Normal repo (not a worktree), on `main` branch directly.

---

Implementation complete. What would you like to do?

1. **Merge back to `main` locally** — already on main, so this would just clean up (nothing to merge)
2. **Push and create a Pull Request** — push to a remote origin
3. **Keep the branch as-is** — work is committed locally, you handle it later
4. **Discard this work**

Since there's no git remote configured and you're already on `main`, option 3 is effectively where things stand — all 8 commits are on `main` locally. Would you like to push to a remote, or just leave the work committed as-is?

**You:** ## Context Usage

**Model:** claude-sonnet-4-6  
**Tokens:** 125.6k / 200k (63%)

### Estimated usage by category

| Category | Tokens | Percentage |
|----------|--------|------------|
| System prompt | 6.7k | 3.3% |
| System tools | 7.8k | 3.9% |
| MCP tools (deferred) | 62.2k | 31.1% |
| System tools (deferred) | 14.1k | 7.1% |
| Custom agents | 1.4k | 0.7% |
| Memory files | 33 | 0.0% |
| Skills | 4.1k | 2.1% |
| Messages | 105.6k | 52.8% |
| Free space | 41.4k | 20.7% |
| Autocompact buffer | 33k | 16.5% |

### MCP Tools

| Tool | Server | Tokens |
|------|--------|--------|
| mcp__claude_ai_Context7__query-docs | claude_ai_Context7 | 410 |
| mcp__claude_ai_Context7__resolve-library-id | claude_ai_Context7 | 854 |
| mcp__claude_ai_Gmail__create_draft | claude_ai_Gmail | 1.1k |
| mcp__claude_ai_Gmail__create_label | claude_ai_Gmail | 914 |
| mcp__claude_ai_Gmail__delete_label | claude_ai_Gmail | 90 |
| mcp__claude_ai_Gmail__get_thread | claude_ai_Gmail | 428 |
| mcp__claude_ai_Gmail__label_message | claude_ai_Gmail | 271 |
| mcp__claude_ai_Gmail__label_thread | claude_ai_Gmail | 301 |
| mcp__claude_ai_Gmail__list_drafts | claude_ai_Gmail | 677 |
| mcp__claude_ai_Gmail__list_labels | claude_ai_Gmail | 231 |
| mcp__claude_ai_Gmail__search_threads | claude_ai_Gmail | 1.5k |
| mcp__claude_ai_Gmail__unlabel_message | claude_ai_Gmail | 275 |
| mcp__claude_ai_Gmail__unlabel_thread | claude_ai_Gmail | 262 |
| mcp__claude_ai_Gmail__update_label | claude_ai_Gmail | 844 |
| mcp__claude_ai_Google_Calendar__create_event | claude_ai_Google_Calendar | 3k |
| mcp__claude_ai_Google_Calendar__delete_event | claude_ai_Google_Calendar | 415 |
| mcp__claude_ai_Google_Calendar__get_event | claude_ai_Google_Calendar | 207 |
| mcp__claude_ai_Google_Calendar__list_calendars | claude_ai_Google_Calendar | 195 |
| mcp__claude_ai_Google_Calendar__list_events | claude_ai_Google_Calendar | 1.4k |
| mcp__claude_ai_Google_Calendar__respond_to_event | claude_ai_Google_Calendar | 576 |
| mcp__claude_ai_Google_Calendar__suggest_time | claude_ai_Google_Calendar | 719 |
| mcp__claude_ai_Google_Calendar__update_event | claude_ai_Google_Calendar | 2.6k |
| mcp__claude_ai_Mermaid_Chart__validate_and_render_mermaid_diagram | claude_ai_Mermaid_Chart | 216 |
| mcp__claude_ai_Notion__notion-create-comment | claude_ai_Notion | 2.8k |
| mcp__claude_ai_Notion__notion-create-database | claude_ai_Notion | 885 |
| mcp__claude_ai_Notion__notion-create-pages | claude_ai_Notion | 1.5k |
| mcp__claude_ai_Notion__notion-create-view | claude_ai_Notion | 1k |
| mcp__claude_ai_Notion__notion-duplicate-page | claude_ai_Notion | 240 |
| mcp__claude_ai_Notion__notion-fetch | claude_ai_Notion | 758 |
| mcp__claude_ai_Notion__notion-get-async-task | claude_ai_Notion | 291 |
| mcp__claude_ai_Notion__notion-get-comments | claude_ai_Notion | 472 |
| mcp__claude_ai_Notion__notion-get-teams | claude_ai_Notion | 223 |
| mcp__claude_ai_Notion__notion-get-users | claude_ai_Notion | 419 |
| mcp__claude_ai_Notion__notion-move-pages | claude_ai_Notion | 576 |
| mcp__claude_ai_Notion__notion-query-data-sources | claude_ai_Notion | 1.2k |
| mcp__claude_ai_Notion__notion-query-database-view | claude_ai_Notion | 482 |
| mcp__claude_ai_Notion__notion-query-meeting-notes | claude_ai_Notion | 2.8k |
| mcp__claude_ai_Notion__notion-search | claude_ai_Notion | 1.7k |
| mcp__claude_ai_Notion__notion-update-data-source | claude_ai_Notion | 946 |
| mcp__claude_ai_Notion__notion-update-page | claude_ai_Notion | 1.8k |
| mcp__claude_ai_Notion__notion-update-view | claude_ai_Notion | 465 |
| mcp__claude_ai_Spotify__add_to_library | claude_ai_Spotify | 469 |
| mcp__claude_ai_Spotify__create_playlist | claude_ai_Spotify | 887 |
| mcp__claude_ai_Spotify__fetch_tracks | claude_ai_Spotify | 274 |
| mcp__claude_ai_Spotify__get_currently_playing | claude_ai_Spotify | 294 |
| mcp__claude_ai_Spotify__remove_from_library | claude_ai_Spotify | 472 |
| mcp__claude_ai_Spotify__search | claude_ai_Spotify | 1k |
| mcp__claude_ai_Spotify__trigger_auth_connect | claude_ai_Spotify | 133 |
| mcp__obsidian__obsidian_get_context | obsidian | 282 |
| mcp__obsidian__obsidian_list_notes | obsidian | 331 |
| mcp__obsidian__obsidian_read_note | obsidian | 197 |
| mcp__obsidian__obsidian_search | obsidian | 293 |
| mcp__plugin_context7_context7__query-docs | plugin_context7_context7 | 411 |
| mcp__plugin_context7_context7__resolve-library-id | plugin_context7_context7 | 857 |
| mcp__Sunsama__accept_meeting_invite | Sunsama | 106 |
| mcp__Sunsama__add_subtasks_to_task | Sunsama | 1.6k |
| mcp__Sunsama__add_task_to_channel | Sunsama | 132 |
| mcp__Sunsama__align_task_with_objective | Sunsama | 125 |
| mcp__Sunsama__append_task_notes | Sunsama | 199 |
| mcp__Sunsama__change_backlog_folder | Sunsama | 197 |
| mcp__Sunsama__create_braindump_task | Sunsama | 1.9k |
| mcp__Sunsama__create_calendar_event | Sunsama | 371 |
| mcp__Sunsama__create_channel | Sunsama | 196 |
| mcp__Sunsama__create_task | Sunsama | 4k |
| mcp__Sunsama__create_weekly_objective | Sunsama | 195 |
| mcp__Sunsama__decline_meeting_invite | Sunsama | 107 |
| mcp__Sunsama__delete_all_incomplete_recurring_task_instances | Sunsama | 362 |
| mcp__Sunsama__delete_calendar_event | Sunsama | 168 |
| mcp__Sunsama__delete_task | Sunsama | 81 |
| mcp__Sunsama__edit_subtask_title | Sunsama | 139 |
| mcp__Sunsama__edit_task_due_date | Sunsama | 173 |
| mcp__Sunsama__edit_task_notes | Sunsama | 173 |
| mcp__Sunsama__edit_task_recurrence_rule | Sunsama | 992 |
| mcp__Sunsama__edit_task_time_estimate | Sunsama | 240 |
| mcp__Sunsama__edit_task_title | Sunsama | 108 |
| mcp__Sunsama__get_archived_tasks | Sunsama | 80 |
| mcp__Sunsama__get_backlog_tasks | Sunsama | 217 |
| mcp__Sunsama__get_daily_highlights | Sunsama | 195 |
| mcp__Sunsama__get_help_article | Sunsama | 186 |
| mcp__Sunsama__get_task_by_id | Sunsama | 112 |
| mcp__Sunsama__get_task_time_estimate | Sunsama | 101 |
| mcp__Sunsama__import_task_from_calendar_event | Sunsama | 98 |
| mcp__Sunsama__list_help_articles | Sunsama | 184 |
| mcp__Sunsama__list_resources | Sunsama | 184 |
| mcp__Sunsama__mark_subtask_as_completed | Sunsama | 121 |
| mcp__Sunsama__mark_subtask_as_incomplete | Sunsama | 122 |
| mcp__Sunsama__mark_task_as_completed | Sunsama | 142 |
| mcp__Sunsama__mark_task_as_incomplete | Sunsama | 99 |
| mcp__Sunsama__move_calendar_event | Sunsama | 258 |
| mcp__Sunsama__move_task_from_backlog | Sunsama | 235 |
| mcp__Sunsama__move_task_to_backlog | Sunsama | 123 |
| mcp__Sunsama__move_task_to_day | Sunsama | 229 |
| mcp__Sunsama__rank_candidates | Sunsama | 696 |
| mcp__Sunsama__read_resource | Sunsama | 217 |
| mcp__Sunsama__reconcile_existing_tasks | Sunsama | 609 |
| mcp__Sunsama__reorder_tasks | Sunsama | 147 |
| mcp__Sunsama__reposition_task_in_backlog | Sunsama | 296 |
| mcp__Sunsama__resolve_overflow | Sunsama | 579 |
| mcp__Sunsama__restore_task | Sunsama | 90 |
| mcp__Sunsama__search_tasks | Sunsama | 114 |
| mcp__Sunsama__set_backlog_priority | Sunsama | 184 |
| mcp__Sunsama__set_calendar_event_allow_task_projections | Sunsama | 307 |
| mcp__Sunsama__set_daily_priority | Sunsama | 196 |
| mcp__Sunsama__set_shutdown_time | Sunsama | 188 |
| mcp__Sunsama__sort_tasks_chronologically | Sunsama | 391 |
| mcp__Sunsama__start_task_timer | Sunsama | 155 |
| mcp__Sunsama__stop_task_timer | Sunsama | 153 |
| mcp__Sunsama__timebox_a_task_to_calendar | Sunsama | 303 |
| mcp__Sunsama__toggle_auto_import_events | Sunsama | 117 |
| mcp__Sunsama__trim_overcommitted_tasks | Sunsama | 323 |
| mcp__Sunsama__unarchive_task | Sunsama | 242 |
| mcp__Sunsama__update_all_incomplete_recurring_task_instances | Sunsama | 250 |
| mcp__Sunsama__update_calendar_preferences | Sunsama | 304 |
| mcp__Sunsama__update_import_event_filters | Sunsama | 283 |

### Custom Agents

| Agent Type | Source | Tokens |
|------------|--------|--------|
| agent-sdk-dev:agent-sdk-verifier-py | Plugin | 70 |
| agent-sdk-dev:agent-sdk-verifier-ts | Plugin | 72 |
| beads:task-agent | Plugin | 23 |
| nori-change-documenter | User | 77 |
| nori-code-reviewer | User | 43 |
| nori-codebase-analyzer | User | 61 |
| nori-codebase-pattern-finder | User | 103 |
| nori-initial-documenter | User | 50 |
| nori-web-search-researcher | User | 135 |
| shortcuts-playground:shortcut-builder | Plugin | 100 |
| shortcuts-playground:shortcut-remixer | Plugin | 88 |
| task-executor | User | 566 |
| writing-plans | User | 52 |

### Memory Files

| Type | Path | Tokens |
|------|------|--------|
| AutoMem | /Users/max/.claude/projects/-Users-max-github-therapy/memory/MEMORY.md | 33 |

### Skills

| Skill | Source | Tokens |
|-------|--------|--------|
| brave-search | User | ~40 |
| building-ui-ux | User | ~40 |
| context7 | User | ~100 |
| creating-debug-tests-and-iterating | User | ~50 |
| developing-textual-tuis | User | ~50 |
| find-skills | User | ~80 |
| finishing-a-development-branch | User | ~40 |
| handle-large-tasks | User | ~50 |
| managing-test-suite | User | ~60 |
| obsidian-cli | User | ~120 |
| personal-context | User | ~170 |
| receiving-code-review | User | ~60 |
| root-cause-tracing | User | ~70 |
| skill-creator | User | ~60 |
| swift-concurrency | User | ~150 |
| swiftui-expert-skill | User | ~80 |
| systematic-debugging | User | ~70 |
| test-driven-development | User | ~60 |
| updating-noridocs | User | ~40 |
| using-beads | User | ~90 |
| using-skills | User | < 20 |
| web-search | User | ~120 |
| xcode-mcp-tools | User | ~70 |
| commit-merge | User | ~20 |
| agent-sdk-dev:new-sdk-app | Plugin (agent-sdk-dev) | < 20 |
| beads:audit | Plugin (beads) | < 20 |
| beads:blocked | Plugin (beads) | < 20 |
| beads:close | Plugin (beads) | < 20 |
| beads:comments | Plugin (beads) | < 20 |
| beads:compact | Plugin (beads) | < 20 |
| beads:create | Plugin (beads) | < 20 |
| beads:daemon | Plugin (beads) | < 20 |
| beads:delete | Plugin (beads) | < 20 |
| beads:dep | Plugin (beads) | < 20 |
| beads:epic | Plugin (beads) | < 20 |
| beads:export | Plugin (beads) | < 20 |
| beads:import | Plugin (beads) | < 20 |
| beads:init | Plugin (beads) | < 20 |
| beads:label | Plugin (beads) | < 20 |
| beads:list | Plugin (beads) | < 20 |
| beads:quickstart | Plugin (beads) | < 20 |
| beads:ready | Plugin (beads) | < 20 |
| beads:rename-prefix | Plugin (beads) | < 20 |
| beads:reopen | Plugin (beads) | < 20 |
| beads:restore | Plugin (beads) | < 20 |
| beads:search | Plugin (beads) | < 20 |
| beads:show | Plugin (beads) | < 20 |
| beads:stats | Plugin (beads) | < 20 |
| beads:sync | Plugin (beads) | < 20 |
| beads:update | Plugin (beads) | < 20 |
| beads:version | Plugin (beads) | < 20 |
| beads:workflow | Plugin (beads) | < 20 |
| code-review:code-review | Plugin (code-review) | < 20 |
| shortcuts-playground:build | Plugin (shortcuts-playground) | ~60 |
| shortcuts-playground:remix | Plugin (shortcuts-playground) | ~100 |
| recall:log | Plugin (recall) | < 20 |
| recall:save | Plugin (recall) | ~30 |
| recall:show | Plugin (recall) | < 20 |
| beads | Plugin (beads) | ~60 |
| shortcuts-playground | Plugin (shortcuts-playground) | ~110 |
| brainstorming | Plugin (superpowers) | ~60 |
| dispatching-parallel-agents | Plugin (superpowers) | ~40 |
| executing-plans | Plugin (superpowers) | ~30 |
| finishing-a-development-branch | Plugin (superpowers) | ~60 |
| receiving-code-review | Plugin (superpowers) | ~70 |
| requesting-code-review | Plugin (superpowers) | ~40 |
| subagent-driven-development | Plugin (superpowers) | ~30 |
| systematic-debugging | Plugin (superpowers) | ~30 |
| test-driven-development | Plugin (superpowers) | ~30 |
| using-git-worktrees | Plugin (superpowers) | ~60 |
| using-superpowers | Plugin (superpowers) | ~50 |
| verification-before-completion | Plugin (superpowers) | ~70 |
| writing-plans | Plugin (superpowers) | ~30 |
| writing-skills | Plugin (superpowers) | ~30 |
| update-config | Built-in | ~180 |
| keybindings-help | Built-in | ~60 |
| verify | Built-in | ~60 |
| code-review | Built-in | ~100 |
| simplify | Built-in | ~50 |
| fewer-permission-prompts | Built-in | ~50 |
| loop | Built-in | ~90 |
| schedule | Built-in | ~90 |
| claude-api | Built-in | ~270 |
| run | Built-in | ~90 |
| init | Built-in | < 20 |
| review | Built-in | < 20 |
| security-review | Built-in | ~20 |


## Session b2ceecf9 — 2026-06-25 14:09

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** Please analyze this codebase and create a CLAUDE.md file, which will be given to future instances of Claude Code to operate in this repository.

What to add:
1. Commands that will be commonly used, such as how to build, lint, and run tests. Include the necessary commands to develop in this codebase, such as how to run a single test.
2. High-level code architecture and structure so that future instances can be productive more quickly. Focus on the "big picture" architecture that requires reading multiple files to understand.

Usage notes:
- If there's already a CLAUDE.md, suggest improvements to it.
- When you make the initial CLAUDE.md, do not repeat yourself and do not include obvious instructions like "Provide helpful error messages to users", "Write unit tests for all new utilities", "Never include sensitive information (API keys, tokens) in code or commits".
- Avoid listing every component or file structure that can be easily discovered.
- Don't include generic development practices.
- If there are Cursor rules (in .cursor/rules/ or .cursorrules) or Copilot rules (in .github/copilot-instructions.md), make sure to include the important parts.
- If there is a README.md, make sure to include the important parts.
- Do not make up information such as "Common Development Tasks", "Tips for Development", "Support and Documentation" unless this is expressly included in other files that you read.
- Be sure to prefix the file with the following text:

```
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.
```

**Claude:** I'll analyze the codebase to create a CLAUDE.md file. Let me explore the structure first.
  - `Bash: ls -la && echo "---GIT---" && git log --oneline -10 2>&1 | head -20`
  - `Bash: find . -type f -not -path './.git/*' -not -path './.venv/*' -not -path '*/node_modules/*' -not -path './data/arztsuche_scraped/*' | head -60`

**Claude:** The environment said this isn't a git repo, but it clearly is. Let me read the key files.
  - `Read: /Users/max/github/therapy/pyproject.toml`
  - `Read: /Users/max/github/therapy/send_outreach.py`
  - `Read: /Users/max/github/therapy/.env.example`
  - `Read: /Users/max/github/therapy/.gitignore`

**Claude:** Now let me read the outreach package modules and a test to understand architecture.
  - `Read: /Users/max/github/therapy/outreach/runner.py`
  - `Read: /Users/max/github/therapy/outreach/config.py`
  - `Read: /Users/max/github/therapy/outreach/db.py`
  - `Read: /Users/max/github/therapy/outreach/template.py`
  - `Read: /Users/max/github/therapy/outreach/mailer.py`

**Claude:** Now let me look at the notebook, data structure, docs/research, and one test for conventions.
  - `Bash: echo "=== providers.csv header ===" && head -1 data/providers.csv && echo "" && echo "=== data dir ===" && ls -la data/ && echo "=== arztsuche files ===" && ls`
  - `Bash: python3 - <<'EOF' import json nb=json.load(open('notebooks/01_parse_arztsuche.ipynb')) for i,c in enumerate(nb['cells']): src=''.join(c['source']) print(f'--- c`
  - `Bash: echo "=== test_template ===" && head -40 tests/test_template.py && echo "=== research plan head ===" && head -40 research/vorgehen-plan-claude.md`

**Claude:** I have enough to write the CLAUDE.md. Let me verify the test command works and count tests.
  - `Bash: uv run pytest -q 2>&1 | tail -5`
  - `Write: /Users/max/github/therapy/CLAUDE.md`

**Claude:** Created `CLAUDE.md`. There was no existing one. Summary of what it captures:

**Commands** — uv-managed Python 3.14: `uv sync`, `uv run pytest` (+ single-file/`-k` forms), notebook execution via `nbconvert`, and the `send_outreach.py` flags (`--dry-run`, `--test-email`, `--limit`).

**Architecture** — the big picture you'd otherwise have to reconstruct from many files:
- A **two-stage pipeline joined by `data/providers.csv`**: the notebook parses scraped 116117.de HTML into a provider list; the `outreach/` package consumes it to send emails.
- `praxis_id` is the **stable key** flowing from notebook → CSV → SQLite contact log.
- The non-obvious design points: notebook asserts row counts (fails loudly), `is_sent` filtering on `status='sent'` is what makes runs **idempotent/resumable**, `send_with_retry` returns a reassigned connection, and dry-run/test modes never touch the DB.
- Sensitivity notes: private data, gitignored `.env`/DB, and that this is **real outreach to real people** — default to dry-run when verifying.

I kept it lean per the init guidance — no file-tree dumps, no generic advice. The 34-test suite passes, so the documented test command is verified.

One thing worth flagging: the environment reported "Is a git repository: false," but this is actually a git repo with history. I treated it as one (the CLAUDE.md references gitignored files). Let me know if you'd like me to adjust tone, add anything about the legal/`research/` context, or trim further.

**You:** fix the wrong environment reporting and make it use the git (remote) as intended. Also, create documentation using the nori-docs skill with subagents.

**Claude:** Let me investigate the git situation first to understand the "wrong environment reporting."
  - `Bash: echo "=== rev-parse ===" && git rev-parse --is-inside-work-tree 2>&1 && echo "=== remotes ===" && git remote -v 2>&1 && echo "=== branch ===" && git branch -vv`

**Claude:** Good — the repo **is** fully git-backed: remote `origin` → `https://github.com/maxboettinger/therapy.git`, branch `main` tracking `origin/main`, user configured. The harness's "Is a git repository: false" was a stale/incorrect detection; the repo itself is fine and there's nothing broken to repair in git config. What I can do is operate it "as intended" — work on a branch and push to the remote.

Let me verify the remote is reachable, then invoke the nori docs skill for the documentation.
  - `Bash: git ls-remote --heads origin 2>&1 | head -5 && echo "=== fetch ===" && git fetch origin 2>&1 | head -5 && echo "exit: $?"`

**Claude:** Remote is reachable and in sync. Now let me invoke the nori documentation skill as you asked.
  - `Skill: updating-noridocs`

**You:** Base directory for this skill: /Users/max/.claude/skills/updating-noridocs

# Updating Noridocs

## Overview

Noridocs are docs.md files throughout the codebase that document each folder's purpose, architecture, and implementation. Update them after code changes using the nori-change-documenter subagent.

**Core principle:** Provide context → Dispatch subagent → Verify updates.

**Announce at start:** "I'm using the Updating Noridocs skill to update documentation."

## The Process

### Step 1: Gather Context

**Prepare information for the subagent:**

- [ ] What changed? (feature added, bug fixed, refactor, etc.)
- [ ] Why was it changed? (motivation, problem being solved)
- [ ] Which folders/files were modified?
- [ ] Any architectural changes or new patterns?

### Step 2: Dispatch nori-change-documenter Subagent

**Use Task tool with nori-change-documenter type:**

```bash
Task(subagent_type: nori-change-documenter)
```

**In the prompt, provide:**

- Clear description of what changed and why
- File paths that were modified
- Relevant context from PR/commits
- Any architectural implications
- Any out of date documentation that you noticed that is not directly related to your change

### Step 3: Verify Updates

**Check that documentation was updated:**

- [ ] Run `git status` to see which docs.md files changed
- [ ] Review the diffs to ensure updates are accurate
- [ ] Verify updates focus on system architecture, not minutiae

## Noridocs Format

Each docs.md follows this structure:

```
# Noridoc: [Folder Name]

Path: [Path to the folder from the repository root. Always start with @. For
  example, @/src/endpoints or @/docs ]

### Overview
[2-3 bullet summary of the folder]

### How it fits into the larger codebase

[2-10 bullet description of how the folder interacts with and fits into other
 parts of the codebase. Focus on system invariants, architecture, internal
 depenencies, places that call into this folder, and places that this folder
 calls out to]

### Core Implementation

[2-10 bullet description of entry points, data paths, key architectural
 details, state management]

### Things to Know

[2-10 bullet description of tricky implementation details, system invariants,
 or likely error surfaces]

Created and maintained by Nori.
```

Noridocs should NOT list files, maintain counts, or track line numbers. These
are brittle documentation patterns that will break very quickly.

## Common Mistakes

**Providing vague context**

- **Problem:** Subagent can't understand what changed
- **Fix:** Be specific about what/why/where

**Skipping verification**

- **Problem:** Inaccurate or missing documentation updates
- **Fix:** Always check git diff after subagent runs

**Documenting trivial changes**

- **Problem:** Noise in documentation, wasted effort
- **Fix:** Only update docs for significant architectural changes

## Red Flags

**Never:**

- Skip providing context to the subagent
- Assume docs were updated without verifying
- Update docs manually instead of using the subagent

**Always:**

- Provide detailed context about what changed and why
- Verify the subagent updated appropriate docs.md files
- Focus on architectural/system-level changes

**Claude:** I'm using the Updating Noridocs skill to update documentation. There are no existing `docs.md` (noridocs) yet, so this is initial creation — I'll dispatch parallel `nori-initial-documenter` subagents, each scoped to a distinct folder so they write separate `docs.md` files without colliding.
  - `Agent: Document outreach package`
  - `Agent: Document notebooks pipeline`
  - `Agent: Document repo root overview`

**Claude:** The three documentation subagents are running in the background (outreach package, notebooks pipeline, and root overview). While they work, let me set up the git branch so we don't commit directly to `main` — the work will land on a feature branch and push to `origin` as intended.
  - `Bash: git switch -c docs/claude-md-and-noridocs 2>&1 && git branch --show-current`

**Claude:** Branch `docs/claude-md-and-noridocs` is ready. Here's where things stand:

**Git "environment reporting"** — investigated and resolved. The repo *is* fully git-backed (the harness's "Is a git repository: false" was a false reading, nothing actually broken):
- `origin` → `https://github.com/maxboettinger/therapy.git`, reachable and in sync
- `main` tracks `origin/main`; user configured as Max Boettinger
- I've branched to `docs/claude-md-and-noridocs` so we use the remote as intended rather than committing to `main`.

**Documentation** — using the Updating Noridocs skill, I dispatched 3 parallel `nori-initial-documenter` subagents (no noridocs existed yet), each writing a non-overlapping `docs.md`:
- `outreach/docs.md` — the email-sender package
- `notebooks/docs.md` — the Stage-1 parsing pipeline
- `docs.md` (root) — system overview tying the two stages together

They're still running. Once they finish, I'll verify the diffs, then commit `CLAUDE.md` + the new `docs.md` files and push the branch to `origin` (I'll leave the `.recall/` session-log changes out of the commit). I'll continue automatically when the agents report back.

**You:** <task-notification>
<task-id>a211254168a16bde8</task-id>
<tool-use-id>toolu_019fKMbLhQUdi7o5SqDtLoat</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a211254168a16bde8.output</output-file>
<status>completed</status>
<summary>Agent "Document outreach package" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>I read all five `outreach/` modules, the `send_outreach.py` entry point, and every `tests/test_*.py`, then wrote `/Users/max/github/therapy/outreach/docs.md` in the standard Noridoc format. Per the task scope, I did not create or modify docs.md anywhere else.

What the doc captures (all verified against source):

- **Pipeline placement**: `outreach` is a terminal leaf consuming `data/providers.csv` (from `notebooks/01_parse_arztsuche.ipynb`), keyed by `praxis_id`, driven only by the `send_outreach.py` CLI; outputs are real email and `data/contact_log.db`.
- **Module responsibilities** in a table: `config.py` (frozen `Config`, `_require()` raising `ValueError` on missing vars), `template.py`, `db.py`, `mailer.py`, `runner.py`.
- **Mode branching** in `runner.run`: dry-run (no SMTP/DB), test-email (renders first provider, sends to override, no DB write), normal (skips `status='sent'`, records `sent`/`failed`).
- **Key invariants**: idempotency/resumability from `is_sent()` counting only `status='sent'` (so failures retry, `INSERT OR REPLACE` upserts); `send_with_retry()` returning the possibly-reconnected connection so callers must reassign, and reconnecting only on `SMTPServerDisconnected`; strict `parse_salutation` format with `geehrte`/`geehrter` derivation; inter-send (not post-last) randomised sleep; `utf-8-sig` CSV read; `failed &gt; 0` → non-zero exit; `KeyboardInterrupt` cleanup in `finally`.
- An ASCII diagram of the data flow.

No memory updates were warranted — the existing `project_context.md` already covers the project background, and everything else here is derivable from the code.</result>
<usage><subagent_tokens>40049</subagent_tokens><tool_uses>13</tool_uses><duration_ms>52163</duration_ms></usage>
</task-notification>

**Claude:** One done (`outreach/docs.md`). Waiting on the notebooks and root-overview agents.

**You:** <task-notification>
<task-id>a61201d088093895a</task-id>
<tool-use-id>toolu_01DNcbbY5LUbnbKm4PoDqGmk</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a61201d088093895a.output</output-file>
<status>completed</status>
<summary>Agent "Document notebooks pipeline" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Wrote `/Users/max/github/therapy/notebooks/docs.md` documenting the single notebook in the folder. Everything was verified against the actual notebook cells and the on-disk outputs.

Summary of what the doc captures:

- **Overview / pipeline role**: Stage 1 of the two-stage pipeline — parses the saved 116117.de HTML page into structured providers and exports `data/providers.{csv,json,xlsx}`; `providers.csv` is the contract consumed by Stage 2 (`outreach/`).
- **Invariants**: `praxis_id` (from `&lt;div id="praxis{N}"&gt;`) is the stable downstream primary key; CSV is written `utf-8-sig` (verified the BOM is present in `data/providers.csv`) and read back the same way; the exact CSV column set/order is documented as the contract.
- **Core implementation**: linear ETL flow (BeautifulSoup/lxml → up-front ID discovery → per-ID extraction loop → pandas DataFrame sorted by distance → CSV/XLSX/JSON), per-ID element-ID field extraction, `href`-derived phone/email (`None` when absent), `parse_distance_km` (metres vs km, comma→dot), and `parse_opening_hours` serialised as a JSON string in flat formats and re-nested in JSON. Notes the differing export shapes (two XLSX sheets, JSON null/nesting) and the `nbconvert` re-run command with `notebooks/`-relative paths.
- **Things to Know**: the loud-failure assertion design (row-count match, non-empty names, parseable distances, unique IDs, round-trip verification cell); the postal-code leading-zero handling via string + `.zfill(5)` (verified `04103` in outputs); phone/email truly optional; nearest-first sort.

No files outside `notebooks/docs.md` were created or modified.

Nothing in this task surfaced new, non-derivable user/project facts worth persisting to memory (the project context note already covers the pipeline goal), so I did not write a memory entry.</result>
<usage><subagent_tokens>35883</subagent_tokens><tool_uses>4</tool_uses><duration_ms>43181</duration_ms></usage>
</task-notification>

**Claude:** Two done. Waiting on the root-overview agent.

**You:** <task-notification>
<task-id>a7e4f7279204fd92a</task-id>
<tool-use-id>toolu_015xjFrt7SAdGtwo6HmNW1Lb</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/2c209e3d-2902-4313-b0b4-ae9367bbf4d0/tasks/a7e4f7279204fd92a.output</output-file>
<status>completed</status>
<summary>Agent "Document repo root overview" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Done. Wrote `/Users/max/github/therapy/docs.md` — the root-level system overview.

Summary of what it covers:
- **Overview**: personal tooling for finding a psychotherapy placement / navigating the German healthcare system (TK insurance), as a two-stage Python 3.14 / uv pipeline.
- **How it fits together**: an ASCII diagram of the two stages joined by `data/providers.csv` — Stage 1 (notebook parse) referencing `@/notebooks`, Stage 2 (outreach package + CLI) referencing `@/outreach` — plus a summarised (non-verbatim) note on the domain rationale from `research/vorgehen-plan-claude.md` (direct provider contact, documented attempts feeding the insurance process).
- **Core Implementation**: `praxis_id` as the stable key flowing notebook → CSV → SQLite contact log; the contact log making runs idempotent/resumable; the frozen `Config` from `.env`; CLI flags (`--dry-run`, `--test-email`, `--limit`); and the standard `uv` commands.
- **Things to Know**: `data/`/`research/` privacy and gitignored `.env` / `contact_log.db`; the real-outreach sensitivity (default to dry-run/test-email) and the between-message throttle; the load-bearing `utf-8-sig` CSV encoding agreement; and the `from __future__ import annotations` / modern type-hint conventions.

It links to subfolder noridocs (`outreach/docs.md`, `notebooks/docs.md`, `tests`) rather than duplicating their internals, and I did not create or modify any subfolder docs.md (those are being handled in parallel). No file lists, line numbers, or counts were included.

Note: the prompt mentioned Step 4 (nori-sync-docs skill). That falls outside this single-file task and the skill check/sync wasn't requested here, so I did not run it — let me know if you'd like me to.</result>
<usage><subagent_tokens>39693</subagent_tokens><tool_uses>13</tool_uses><duration_ms>51439</duration_ms></usage>
</task-notification>

**Claude:** All three documentation subagents finished. Let me verify the files and review the diffs before committing.
  - `Bash: git status -sb 2>&1 && echo "=== new docs files ===" && ls -la docs.md outreach/docs.md notebooks/docs.md 2>&1`

**Claude:** All three `docs.md` exist. Let me review them to verify accuracy before committing.
  - `Read: /Users/max/github/therapy/docs.md`
  - `Read: /Users/max/github/therapy/outreach/docs.md`
  - `Read: /Users/max/github/therapy/notebooks/docs.md`

**Claude:** The docs are accurate and consistent with the code I verified earlier — they follow the Noridoc format, cross-link correctly (`@/notebooks`, `@/outreach`, `@/tests`), and avoid file lists/line counts. Now let me commit the new docs (excluding the `.recall/` session-log churn) and push to the remote.
  - `Bash: git add CLAUDE.md docs.md notebooks/docs.md outreach/docs.md && git commit -q -m "docs: add CLAUDE.md and Nori folder docs - CLAUDE.md: build/test/run commands`

**Claude:** Both tasks are complete.

## Git
- **Diagnosed the bad reading:** the harness reported "Is a git repository: false," but the repo is fully git-backed — `origin` → `https://github.com/maxboettinger/therapy.git`, reachable, `main` tracking `origin/main`, user configured. Nothing in git was actually broken to fix.
- **Used the remote as intended:** branched off `main` to `docs/claude-md-and-noridocs`, committed, and pushed to `origin` with upstream tracking set. The `.recall/` session-log changes were left out of the commit. PR link: https://github.com/maxboettinger/therapy/pull/new/docs/claude-md-and-noridocs

## Documentation (Updating Noridocs skill, via subagents)
Dispatched 3 parallel `nori-initial-documenter` agents (none existed before), each writing a non-overlapping `docs.md`, then reviewed all three against the code:
- **`docs.md`** (root) — system overview: the two-stage pipeline joined by `data/providers.csv`, with `praxis_id` as the stable key flowing into the SQLite contact log.
- **`notebooks/docs.md`** — Stage 1: the 116117.de HTML→`providers.{csv,json,xlsx}` ETL, loud-failure assertions, the `utf-8-sig` contract and postal-code leading-zero handling.
- **`outreach/docs.md`** — Stage 2: the email-sender package, idempotent/resumable contact log, and the `send_with_retry` reconnect contract.

All committed in `c5136a9` and pushed. Open a PR via the link above whenever you're ready, or tell me and I'll create it with `gh`.

One note: the harness's "not a git repository" flag is environment-level detection I can't rewrite from here — but in practice it no longer matters, since everything is now committed and pushed through the real remote.

**You:** - Commit all of your work that has not already been commited. Use informative and best practice commit messages
- if not on default branch -> create pull request into remote default branch
- push to remote and switch to default branch locally.
- merge pull request
- pull latest remote (now merged)
- cleanup stale local branch/worktree if applicable
- print "🏁 All clear!"

**Claude:** I'll work through the commit-merge steps. Let me first check the current state.
  - `Bash: echo "=== status ===" && git status -sb && echo "=== current branch ===" && git branch --show-current && echo "=== default branch ===" && git symbolic-ref refs/`

**Claude:** Only `.recall/` session-log files remain uncommitted (they're tracked). Per the command I'll commit them, then create and merge the PR.
  - `Bash: git add -A && git commit -q -m "chore: update Recall session log" && echo "=== committed ===" && git log --oneline -3 && echo "=== pushing ===" && git push 2>&1`

**Claude:** Working tree is clean and pushed. Now create the PR into `main`.
  - `Bash: gh pr create --base main --head docs/claude-md-and-noridocs --title "docs: add CLAUDE.md and Nori folder docs" --body "$(cat <<'EOF' ## Summary Adds project doc`

**Claude:** PR #1 created. Now merge it, switch to `main`, pull, and clean up the branch.
  - `Bash: gh pr merge 1 --merge --delete-branch 2>&1 | tail -5`
  - `Bash: echo "=== current branch ===" && git branch --show-current && echo "=== switch to main ===" && git switch main 2>&1 && echo "=== pull ===" && git pull --ff-only`

**Claude:** All steps complete:

- ✅ **Committed** remaining work (Recall session log) — working tree clean
- ✅ **Pushed** to remote
- ✅ **PR created** into `main` → [#1](https://github.com/maxboettinger/therapy/pull/1)
- ✅ **Merged** PR #1 (6 files, +789) — merge commit `9fdfd69`
- ✅ **Switched to `main`** locally and **pulled** the merged result (up to date)
- ✅ **Cleaned up** the stale branch — local `docs/claude-md-and-noridocs` deleted, remote pruned; only `main` remains

🏁 All clear!


## Session e8726b53 — 2026-06-25 14:21

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** please review/evaluate the automatic mail sending implementation and identify any bugs, inefficiencies or breakings of python best practices. Then also explain me, how I can/should use it to start sending out the mails. Also quickly research, if every necessary step to maximize the chance of successful delivery (no SPAM filter etc.) is taken and if I need to configure something more for my Hetzner hosted domain (bttngr.de).

**Claude:** I'll review the outreach implementation, explain how to use it, and research deliverability for your Hetzner domain. Let me start by reading the actual code.

(Quick recap from saved context: last session finished the Stage 1 parser notebook — 120 providers extracted to `providers.csv`. This session is about Stage 2, the outreach sender. I'll work from the current code, not the saved context.)
  - `Bash: ls -la && echo "---OUTREACH---" && ls -la outreach/ 2>/dev/null && echo "---TESTS---" && ls -la tests/ 2>/dev/null`
  - `Read: /Users/max/github/therapy/send_outreach.py`

**Claude:** I'll read all the outreach modules and supporting files in parallel.
  - `Read: /Users/max/github/therapy/outreach/config.py`
  - `Read: /Users/max/github/therapy/outreach/template.py`
  - `Read: /Users/max/github/therapy/outreach/db.py`
  - `Read: /Users/max/github/therapy/outreach/mailer.py`
  - `Read: /Users/max/github/therapy/outreach/runner.py`
  - `Read: /Users/max/github/therapy/.env.example`

**Claude:** Let me read the remaining pieces — the email template, the actual `.env` (to check the real Hetzner config), the tests, and the existing docs.
  - `Bash: echo "===TEMPLATE===" && cat templates/*.txt 2>/dev/null; echo "" && echo "===ENV (masked)===" && sed -E 's/(PASSWORD=).*/\1***MASKED***/' .env; echo "" && echo`
  - `Read: /Users/max/github/therapy/outreach/docs.md`

**Claude:** Let me get an accurate email count and check the actual DNS records for your domain — these directly affect deliverability.
  - `Bash: uv run python -c " import csv with open('data/providers.csv', encoding='utf-8-sig') as f: rows = list(csv.DictReader(f)) withmail = [r for r in rows if r.get('e`
  - `Bash: echo "=== MX ===" ; dig +short MX bttngr.de echo "=== SPF (TXT) ===" ; dig +short TXT bttngr.de echo "=== DMARC ===" ; dig +short TXT _dmarc.bttngr.de echo "===`

**Claude:** Key DNS findings already visible. Let me confirm the current Hetzner DKIM activation process with a quick search before writing up.
  - `ToolSearch: select:WebSearch`
  - `WebSearch: Hetzner enable DKIM email domain konsoleH 2025`
  - `WebSearch: Hetzner webhosting outgoing mail SPF DKIM DMARC setup deliverability`

**Claude:** Let me check reverse DNS (PTR) for the sending IP — the last deliverability piece.
  - `Bash: echo "=== PTR for 136.243.54.48 ===" ; dig +short -x 136.243.54.48 echo "=== A mail.bttngr.de ===" ; dig +short A mail.bttngr.de echo "=== does SMTP submission`
  - `Bash: echo "=== PTR for mail IP 195.201.215.73 ===" ; dig +short -x 195.201.215.73`

**Claude:** I now have everything — code, DNS, and the mail host setup. Here's the full evaluation.

## 1. Code review

The architecture is genuinely good: single-responsibility modules, frozen config, idempotent SQLite log, dry-run/test-email safety, plain-text mail, per-recipient `To:`, throttling, unique `Message-ID`. Those are exactly the right instincts. The issues below are mostly edge cases and one real latent bug.

### 🔴 Real bug — an unparseable name crashes the *entire* run mid-batch
In `runner.py`, the normal-run loop renders the body **before** the `try` block:

```python
body = render(template, name)   # line 90 — OUTSIDE try
t0 = time.monotonic()
try:                            # line 93
    smtp = send_with_retry(...)
```

`render()` → `parse_salutation()` raises `ValueError` on any name not matching `[Frau|Herr] [Dr.] First Last`. That exception is **not** caught by the per-provider `except` (which only wraps the send), nor by the outer handler (only `KeyboardInterrupt`). So it propagates out of `run()` and aborts the whole job — *after* some emails have already gone out.

All 69 current names parse fine (I verified), so it won't fire today. But the moment the upstream CSV contains a practice-style name (e.g. `"Psychotherapeutische Praxis am Park"`), the batch dies partway. Fix: move `body = render(...)` inside the `try` so a bad name is recorded as `failed` and the loop continues. The same unguarded call exists in the dry-run branch (line 49).

### 🟠 `--test-email` crashes if no provider has an email
`provider = providers[0]` (runner.py:57) → `IndexError` on an empty list. Same for `--limit 0`. A guard with a friendly message is worth adding.

### 🟠 Long-held SMTP connection vs. idle timeout
With `DELAY 30–60s` × 69 sends, one SMTP connection is held open ~35–60 min. Hetzner (and most servers) drop idle connections after a few minutes. `send_with_retry()` reconnects once on `SMTPServerDisconnected`, which covers the common case — but a dropped socket can also surface as `ConnectionResetError`/`BrokenPipeError`/`socket.timeout`, which aren't caught and would be recorded as `failed`. Cheapest robust fix: also catch `(OSError, smtplib.SMTPException)` in the reconnect, or simply send a `smtp.noop()` keep-alive (reconnecting on failure) before each send. Given the long delays, connecting per-email would actually be simplest and is well within rate limits.

### 🟡 Minor / best-practice
- **`load_dotenv()` runs at import time** (config.py:8) as a module side-effect — cleaner inside `load_config()`, and it makes tests more predictable.
- **No `DELAY_MIN <= DELAY_MAX` validation.** `random.uniform` tolerates reversed args, so it's harmless, but a config check would catch typos.
- **`list[dict]`** → `list[dict[str, str]]` for precision.
- **`config.from_email.split("@")[1]`** (mailer.py:20) `IndexError`s on a malformed `FROM_EMAIL`; config-controlled, so low risk.
- **Reply-To duplicates From** — harmless but redundant.

None of the 🟡 items are blocking. I'd fix the 🔴 and both 🟠 before a live run. **Want me to apply those three fixes?**

## 2. How to actually send

⚠️ **Your `.env` is still the test placeholder** — it currently points at `smtp.gmail.com` / `test@example.com`. Nothing real will send until you fix it. And the template still has `[Hier Ihren persönlichen Text einfügen.]` and `[Ihr Name]` placeholders.

**Step 1 — fill `.env` with real Hetzner values:**
```bash
SMTP_HOST=mail.bttngr.de      # confirmed: resolves to Hetzner mail host
SMTP_PORT=587
SMTP_USER=perplexity@bttngr.de    # the full mailbox address you authenticate as
SMTP_PASSWORD=[REDACTED]
FROM_NAME=<Your Real Name>        # a real person's name, not "Praxis"/"Team"
FROM_EMAIL=perplexity@bttngr.de   # MUST equal SMTP_USER (alignment)
EMAIL_SUBJECT=Anfrage Therapieplatz   # plain, specific, non-spammy
DELAY_MIN_SECONDS=45
DELAY_MAX_SECONDS=90              # spread 69 mails over ~1.5h, gentler on limits
```

**Step 2 — write `templates/outreach_email.txt`.** Keep it plain text, no links, no images, no attachments (you're already doing this — it's good for deliverability). `{anrede}` is auto-filled per recipient.

**Step 3 — preview everything (no sending, no DB writes):**
```bash
uv run python send_outreach.py --dry-run
```
Confirms all 69 recipients and their computed `Anrede`.

**Step 4 — send one real test to a mailbox you control elsewhere** (ideally a Gmail, so you can inspect headers):
```bash
uv run python send_outreach.py --test-email your-other-address@gmail.com
```
Then in Gmail → "Show original" and confirm **SPF=PASS, DKIM=PASS, DMARC=PASS**, and that it landed in the inbox, not spam. Also paste into [mail-tester.com](https://www.mail-tester.com) for a score.

**Step 5 — small live batch, then verify the log:**
```bash
uv run python send_outreach.py --limit 3
sqlite3 data/contact_log.db "SELECT praxis_id,name,status FROM contact_log;"
```

**Step 6 — full run** (only when you're satisfied):
```bash
uv run python send_outreach.py
```
It's resumable: if interrupted, re-running skips everything already marked `sent`.

Note: only **69 of 120** providers have an email; the other 51 will need phone/116117 follow-up.

## 3. Deliverability for bttngr.de — what I found in your live DNS

Your mail flows through Hetzner shared webhosting (`mail.bttngr.de` → `195.201.215.73` → PTR `www518.your-server.de` = konsoleH). Current records:

| Record | Current value | Verdict |
|--------|--------------|---------|
| **SPF** | `v=spf1 +a +mx ?all` | ⚠️ Passes but weak — `?all` is *neutral* |
| **DKIM** | *(none found on any common selector)* | 🔴 **Missing — biggest gap** |
| **DMARC** | `p=none; sp=none; pct=50` | 🟡 Monitoring-only, no `rua` reports |
| **PTR** | `www518.your-server.de` | ✅ Valid Hetzner reverse DNS |

**Actions, in priority order:**

1. **🔴 Enable DKIM** — this is the one thing actually missing. In Hetzner **konsoleH → your domain → E-Mail → email security → "Activate DKIM."** It generates the key on the mail server; if your nameservers are Hetzner's it publishes the TXT record automatically, otherwise it shows you a TXT record (selector `dkim` or similar) to add at your DNS host. Re-check afterward with `dig +short TXT <selector>._domainkey.bttngr.de`. Without DKIM, your DMARC pass rests entirely on SPF alignment — fragile, and Gmail/Outlook treat DKIM-less cold mail more harshly.

2. **⚠️ Tighten SPF** from neutral to softfail. Since you send only via the MX host, change the record to:
   ```
   v=spf1 a mx ~all
   ```
   `~all` (softfail) tells receivers "anything else is probably not us," which actively helps; `?all` says "no opinion," which doesn't. (`+a`/`+mx` → `a`/`mx`; `+` is the default.)

3. **🟡 Make DMARC useful.** `p=none` is fine to keep for now (it won't cause rejections). Add a reporting address so you can see how you're authenticating:
   ```
   v=DMARC1; p=none; rua=mailto:perplexity@bttngr.de; adkim=r; aspf=r
   ```
   Once DKIM is live and your test mail shows DKIM+SPF both aligned/passing, you *can* move to `p=quarantine` later — but that's optional and not needed before sending.

What your code already does right for deliverability: plain text only, no links/images, individual `To:` (not BCC), randomized throttling, proper `Date` + domain-based `Message-ID`, and `FROM_EMAIL` you'll align with the authenticated mailbox. Keep `FROM_EMAIL == SMTP_USER` — that's what makes SPF/DKIM *alignment* (not just pass) work for DMARC.

**Bottom line:** the one must-do before a real run is **enable DKIM in konsoleH**; tightening SPF to `~all` is a quick win; everything else is already in decent shape. Do the DKIM step, then validate with the Step-4 test send before the full batch.

Sources: [Hetzner konsoleH email security (DKIM/SPF/DMARC)](https://docs.hetzner.com/konsoleh/account-management/email/mailsecurity/), [Hetzner Managed email security](https://docs.hetzner.com/managed/email/email-security/), [Hetzner SPF tutorial](https://community.hetzner.com/tutorials/setup-a-spf-dns-record-for-email-server/)

Want me to apply the three code fixes (render-inside-try, empty-list guard, broader reconnect-exception) now?

**You:** [Image #1] 
DKIM seems to be set alredy?

**You:** [Image: source: /Users/max/.claude/image-cache/e8726b53-ec0a-4ff7-978f-93d077cac0cb/1.png]

**Claude:** You're right — I checked common selectors (`default`, `dkim`, `mail`, …) but Hetzner used `default2401`, which I didn't guess. Let me verify it's actually live in public DNS.
  - `Bash: echo "=== DKIM default2401 ===" ; dig +short TXT default2401._domainkey.bttngr.de echo "" ; echo "=== length check ===" ; dig +short TXT default2401._domainkey.`

**Claude:** Confirmed — DKIM **is** live. I owe you a correction: my earlier "missing DKIM" was wrong. I only probed common selector names (`default`, `dkim`, `mail`…) and Hetzner used `default2401`, so my `dig` sweep missed it. The record is published and resolves correctly:

- **Selector:** `default2401`, **canonicalization** relaxed
- **Key:** 2048-bit RSA (`p=MIIBIjANBgkqhkiG9w0…`) — matches the screenshot byte-for-byte
- konsoleH confirms both "DomainKey hinterlegt" ✅ and "öffentlicher Schlüssel über DNS erreichbar" ✅

So your DKIM is **done** — that was the one item I'd flagged as the big blocker, and it isn't one. Revised deliverability status:

| Record | Status |
|--------|--------|
| **DKIM** | ✅ Live (`default2401`, 2048-bit) — nothing to do |
| **SPF** | ⚠️ `v=spf1 +a +mx ?all` — passes, but `?all` is neutral; change to `~all` |
| **DMARC** | 🟡 `p=none; pct=50`, no `rua` — fine to send; add a reporting address when convenient |
| **PTR** | ✅ Valid Hetzner reverse DNS |

That leaves only **two small, optional DNS tweaks** (neither blocks sending):
1. Tighten SPF to `v=spf1 a mx ~all`.
2. Add `rua=mailto:perplexity@bttngr.de` to the DMARC record if you want authentication reports.

Your authentication is in genuinely good shape now — DKIM + SPF will both pass and align with `From: …@bttngr.de` (as long as you keep `FROM_EMAIL == SMTP_USER == …@bttngr.de`). The **Step-4 test send** to a Gmail address remains the thing to do — it'll show `DKIM=PASS / SPF=PASS / DMARC=PASS` in "Show original" and confirm inbox placement before the full batch.

The code-side items still stand (the render-outside-`try` crash being the one worth fixing before a live run). Want me to apply those three code fixes?

**You:** Apply the code fixes. Apply modern python best practices and bring the codebase into a optimal state

**Claude:** I'll apply the fixes properly — read the existing tests first so I modernize without breaking them, then make changes and verify with the suite.
  - `Read: /Users/max/github/therapy/tests/test_runner.py`
  - `Read: /Users/max/github/therapy/tests/test_mailer.py`
  - `Read: /Users/max/github/therapy/tests/test_config.py`
  - `Read: /Users/max/github/therapy/tests/test_template.py`
  - `Read: /Users/max/github/therapy/tests/test_db.py`

**Claude:** Now I understand the full test contract. Let me check the project tooling config before modernizing.
  - `Read: /Users/max/github/therapy/pyproject.toml`

**Claude:** Let me confirm a green baseline before changing anything.
  - `Bash: uv run pytest -q 2>&1 | tail -15`

**Claude:** Baseline is green (34 passing). Now applying the fixes. Starting with `runner.py` — the headline bug plus the empty-list guard and dry-run hardening:
  - `Write: /Users/max/github/therapy/outreach/runner.py`

**Claude:** Now `mailer.py` — broaden the reconnect to cover dropped-socket errors (`OSError` family), not just `SMTPServerDisconnected`:
  - `Edit: /Users/max/github/therapy/outreach/mailer.py`

**Claude:** Wait — I need to verify a subtlety: in Python `smtplib.SMTPException` is itself a subclass of `OSError`, so catching bare `OSError` would also swallow `SMTPRecipientsRefused` and wrongly retry it. Let me confirm and correct.
  - `Bash: uv run python -c " import smtplib print('SMTPException is OSError subclass:', issubclass(smtplib.SMTPException, OSError)) print('SMTPRecipientsRefused is OSErro`

**Claude:** Good — that confirms `OSError` is too broad (it'd swallow `SMTPRecipientsRefused`). The precise set is `SMTPServerDisconnected`, `ConnectionError` (broken pipe/reset/abort), and `TimeoutError` (socket timeout) — none of which catch application-level SMTP refusals. Correcting:
  - `Edit: /Users/max/github/therapy/outreach/mailer.py`

**Claude:** Now `config.py` — typed env parsing with friendly errors, delay validation, and `load_dotenv` made explicit (keeping it import-safe for tests):
  - `Write: /Users/max/github/therapy/outreach/config.py`

**Claude:** The missing-var test expects `SMTP_HOST` to be the first failure — but I put delay parsing first, which would change which variable fails first. Let me fix the ordering so `_require` calls still evaluate in field order, validating delays after construction:
  - `Edit: /Users/max/github/therapy/outreach/config.py`

**Claude:** Now `template.py` — use `pathlib`:
  - `Edit: /Users/max/github/therapy/outreach/template.py`

**Claude:** Now adding tests for the new behaviors. First the runner tests (unparseable-name resilience, empty-provider guard):
  - `Edit: /Users/max/github/therapy/tests/test_runner.py`

**Claude:** Now the mailer reconnect tests (for `ConnectionError`/`TimeoutError`, plus confirming refusals still propagate) and config validation tests:
  - `Edit: /Users/max/github/therapy/tests/test_mailer.py`
  - `Edit: /Users/max/github/therapy/tests/test_config.py`
  - `Bash: uv run pytest -q 2>&1 | tail -20`

**Claude:** All 44 pass (34 original + 10 new). Let me smoke-test the actual CLI end-to-end with a dry-run against the real 69-provider CSV:
  - `Bash: uv run python send_outreach.py --dry-run 2>&1 | head -8 && echo "..." && uv run python send_outreach.py --dry-run 2>&1 | tail -4`

**Claude:** CLI works end-to-end against real data — 69 providers, all parse, 0 failures. Let me update the two doc references to `send_with_retry`'s reconnect behavior so the docs stay accurate (they still claim only `SMTPServerDisconnected` triggers reconnect):
  - `Read: /Users/max/github/therapy/CLAUDE.md`
  - `Read: /Users/max/github/therapy/CLAUDE.md`
  - `Edit: /Users/max/github/therapy/CLAUDE.md`
  - `Edit: /Users/max/github/therapy/outreach/docs.md`

**Claude:** Both docs corrected. Final verification of the full suite:
  - `Bash: uv run pytest -q 2>&1 | tail -6`

**Claude:** Done. All fixes applied and verified — 44 tests passing (10 new), and the CLI dry-run works end-to-end against your real 69 providers.

## What I changed

**🔴 The headline bug — `runner.py`**
`body = render(...)` now lives *inside* the per-provider `try`. An unparseable practice name is recorded as `failed` and the loop continues, instead of an uncaught `ValueError` aborting the whole batch mid-run. The dry-run branch got the same treatment (counts it as failed rather than crashing). I also refactored the one big `run()` into `_run_dry` / `_run_test` / `_run_live` helpers for readability, with a shared `_close_quietly`.

**🟠 Empty-provider guard — `runner.py`**
If no provider has an email, `run()` now prints a message and returns zeros *before* touching SMTP — no more `IndexError` on `providers[0]` in `--test-email`, and no pointless SMTP connection.

**🟠 Dropped-socket reconnect — `mailer.py`**
`send_with_retry` now reconnects on `SMTPServerDisconnected`, `ConnectionError`, **and** `TimeoutError` (idle socket drops over your 45–90s gaps surface as raw socket errors, not just the SMTP one). Critically, I verified `smtplib.SMTPException` subclasses `OSError` — so I deliberately did **not** catch bare `OSError`, which would have wrongly retried `SMTPRecipientsRefused` instead of recording it as `failed`. That subtlety is now a code comment.

**🟡 Modernization**
- `config.py`: typed `_require_int` / `_require_float` with friendly error messages, plus validation that delays are non-negative and `min ≤ max`. Ordering preserved so a missing var still reports the right key first.
- `template.py`: `pathlib.Path(...).read_text(...)` instead of manual `open`.
- `runner.py`: precise `list[dict[str, str]]` typing via a `Provider` alias.
- Updated `CLAUDE.md` and `outreach/docs.md` so the reconnect behavior described matches the code.

## Where this leaves you

The code is ready. Before a live run, the only remaining to-dos are **yours, not the code's**:

1. **Fill `.env`** with real Hetzner values (it's still the Gmail placeholder) — `SMTP_HOST=mail.bttngr.de`, `SMTP_USER`/`FROM_EMAIL=perplexity@bttngr.de`, real `FROM_NAME`, real subject.
2. **Write `templates/outreach_email.txt`** (replace the `[Hier Ihren persönlichen Text…]` / `[Ihr Name]` placeholders).
3. Then: `--dry-run` → `--test-email` to a Gmail (check `DKIM=PASS / SPF=PASS / DMARC=PASS` in "Show original") → `--limit 3` → full run.
4. Optional DNS polish: SPF `?all` → `~all`; add `rua=` to DMARC. DKIM is already done.

I did **not** add a linter/formatter config (ruff) — that felt like scope creep for a personal tool, but say the word and I'll wire one up.


## Session 0716f0fd — 2026-06-25 14:33

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** what went wrong here? Did I use the command wrongly? I thought I already configured the .env file with auth infor correctly?
uv run python send_outreach.py --test-email max@boettinger.media
Traceback (most recent call last):
  File "/Users/max/github/therapy/send_outreach.py", line 68, in <module>
    main()
    ~~~~^^
  File "/Users/max/github/therapy/send_outreach.py", line 50, in main
    result = run(
        config,
    ...<2 lines>...
        limit=args.limit,
    )
  File "/Users/max/github/therapy/outreach/runner.py", line 55, in run
    return _run_test(config, template, providers[0], test_email, result)
  File "/Users/max/github/therapy/outreach/runner.py", line 82, in _run_test
    smtp = connect(config)
  File "/Users/max/github/therapy/outreach/mailer.py", line 15, in connect
    smtp.login(config.smtp_user, config.smtp_password)
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/homebrew/Cellar/python@3.14/3.14.5/Frameworks/Python.framework/Versions/3.14/lib/python3.14/smtplib.py", line 762, in login
    raise last_exception
  File "/opt/homebrew/Cellar/python@3.14/3.14.5/Frameworks/Python.framework/Versions/3.14/lib/python3.14/smtplib.py", line 751, in login
    (code, resp) = self.auth(
                   ~~~~~~~~~^
        authmethod, getattr(self, method_name),
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        initial_response_ok=initial_response_ok)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/homebrew/Cellar/python@3.14/3.14.5/Frameworks/Python.framework/Versions/3.14/lib/python3.14/smtplib.py", line 669, in auth
    raise SMTPAuthenticationError(code, resp)
smtplib.SMTPAuthenticationError: (535, b'5.7.0 authentication failed')

**Claude:** The command itself was used correctly — `--test-email` is a valid flag and the traceback shows it got all the way to the SMTP login step. So this isn't a usage mistake; it's an authentication rejection from the mail server. Let me look at how the config is loaded so I can point at the likely cause.
  - `Read: /Users/max/github/therapy/outreach/config.py`
  - `Read: /Users/max/github/therapy/outreach/mailer.py`
  - `Bash: cat /Users/max/github/therapy/.env.example 2>/dev/null; echo "---ENV KEYS (values masked)---"; grep -oE '^[A-Z_]+=' /Users/max/github/therapy/.env 2>/dev/null |`

**Claude:** You used the command correctly. `--test-email` is a valid flag, and the traceback proves your `.env` was found and parsed — the code got all the way to `smtp.login()` with all 12 variables present. The failure is the mail server itself **rejecting your credentials**:

```
smtplib.SMTPAuthenticationError: (535, b'5.7.0 authentication failed')
```

535 / 5.7.0 means "the username and password I received are not a valid login." So it's not a usage error and not a missing-config error — it's that the *values* in `.env` aren't what the server accepts. Let me check the non-secret fields to narrow it down.
  - `Bash: cd /Users/max/github/therapy # Show non-secret values + password diagnostics WITHOUT revealing the password python3 - <<'PY' import os from dotenv import dotenv`

**Claude:** Found the problem. Your command was fine — the issue is in `.env`:

```
SMTP_HOST = 'mail.yourserver.de'
```

That's still a **placeholder-style host**, and it's almost certainly wrong. The `.env.example` comment says this is a *Hetzner-hosted domain*, and Hetzner's real outgoing mail server is **`mail.your-server.de`** — note the **hyphen**. You have `mail.yourserver.de` (no hyphen), which is a different host.

Here's the giveaway in your traceback: the connection got through `starttls()` and `ehlo()` and only failed at `login()` with `535 authentication failed`. That means `mail.yourserver.de` *does* resolve to some working SMTP server — just **not the one where your `max@bttngr.de` mailbox lives**. So that server has never heard of your account and rejects the login. If the host were simply unreachable you'd have seen a connection/DNS error instead, much earlier.

Everything else looks healthy:
- `SMTP_USER` = `max@bttngr.de`, matches `FROM_EMAIL` ✓
- Port `587` with STARTTLS ✓ (matches the code)
- Password is 64 chars, no stray quotes or spaces ✓

### Fix
Set the host to your provider's actual SMTP server. For Hetzner mailboxes:

```
SMTP_HOST=mail.your-server.de
```

Then re-run your exact command:

```bash
uv run python send_outreach.py --test-email max@boettinger.media
```

A couple of things to double-check if it *still* returns 535 after fixing the host:

1. **Right server for the right domain.** `max@bttngr.de` — confirm `bttngr.de`'s mail is actually on Hetzner. If the domain is hosted elsewhere (IONOS → `smtp.ionos.de`, etc.), use that provider's SMTP host instead. Check your mail provider's "outgoing server (SMTP)" settings page.
2. **Password = the mailbox password**, not your Hetzner Robot/console login. On Hetzner the SMTP auth password is the one set on the *email account itself* in the mailbox admin, which is often different from your account login.
3. **Login username format.** Most providers (incl. Hetzner) want the full address `max@bttngr.de` as the username — which you have — but a few want just the local part. Full address is correct for Hetzner.

So: not a command mistake, not missing config — just a wrong/placeholder `SMTP_HOST`. Fix that one line and re-test.

Want me to update `SMTP_HOST` in `.env` to `mail.your-server.de` for you, or would you rather confirm your provider's SMTP host first?

**You:** ok the test mail works fine and everything is configured correctly. How (DO NOT START OR SEND ANYTHING YET!!!) do I use the tool correctly and start the sending to all contacts? Anything else I need to be aware of?

**Claude:** Good — glad the test mail works. I'll explain how to run it; I won't execute anything. Let me read the runner and CLI to give you exact, accurate guidance.
  - `Read: /Users/max/github/therapy/send_outreach.py`
  - `Read: /Users/max/github/therapy/outreach/runner.py`
  - `Read: /Users/max/github/therapy/outreach/db.py`

**Claude:** Here's exactly how the tool works for a full run, and the things worth knowing before you pull the trigger.

## The command for the real run

```bash
uv run python send_outreach.py
```

No flags = live mode. It will email **every** provider in `data/providers.csv` that has a non-empty email address, in `praxis_id` order, one at a time with a randomized pause between each.

## Recommended escalation before the full run

You've already done the test send. I'd still step up gradually rather than jumping straight to all-contacts:

```bash
# 1. Dry run — prints every recipient + the generated "Sehr geehrte/r …" salutation.
#    No SMTP, no DB writes. This is your chance to catch name-parsing failures.
uv run python send_outreach.py --dry-run

# 2. Small live batch — really sends to the first 3 providers and records them.
uv run python send_outreach.py --limit 3

# 3. Full run — everyone not already marked 'sent'.
uv run python send_outreach.py
```

The dry run is the important one: `parse_salutation()` raises on any name that isn't in `[Frau|Herr] [Dr.] First Last` shape. In a dry run those show up as `WOULD FAIL → …`. In a **live** run, a name it can't parse is recorded as `failed` for that one provider and the batch continues — so the dry run is where you find and fix them cheaply, with no email burned.

## Things to be aware of

**It's idempotent / resumable.** Every successful send is written to `data/contact_log.db` with `status='sent'`. On any later run, those `praxis_id`s are skipped (`SKIP → already sent on …`). So:
- If the run is interrupted (Ctrl-C is caught cleanly, or the machine dies), just **re-run the same command** — it picks up where it left off and won't double-email anyone.
- `--limit 3` then a full run later is safe: the first 3 are already logged and get skipped.

**Failures are recorded, not retried automatically.** A `failed` row (bad name, recipient refused, etc.) does **not** count as sent, so a future run *will* attempt that provider again. If you want to retry only the failures, that just happens naturally on the next run.

**Throttle / total runtime.** The pause between sends is `DELAY_MIN_SECONDS`–`DELAY_MAX_SECONDS` (your `.env` example had 30–60s). With ~N providers that's roughly `N × 45s` of wall-clock time — for a hundred-plus contacts that's well over an hour where the process must keep running. Plan for that:
- Run it in a terminal you won't close (or `tmux`/`screen`), since it's a long-lived foreground process.
- Watch your mail provider's **sending rate limits** (Hetzner and most hosts cap messages per hour/day). The 30–60s delay is partly there to stay under those caps and to look less like spam. If you have a lot of recipients you may hit a daily cap mid-run — that's fine, it'll record what sent and you re-run tomorrow.

**This is real outreach to real people.** Once it's running, those emails are genuinely going out. Worth a final look at:
- `templates/outreach_email.txt` — the actual body text.
- `EMAIL_SUBJECT` and `FROM_NAME` in `.env`.
- The recipient list itself, which the dry run prints in full.

**Exit code.** If any provider fails, the script exits `1` (even if others succeeded) — useful if you script around it, but don't mistake a non-zero exit for "nothing sent."

## How many will it actually email?

I can tell you the exact count and surface any name-parsing problems *without sending anything* by running the dry run (no SMTP, no DB writes) — want me to do that? Otherwise I'll hold here as you asked and send nothing.


## Session 24ef266f — 2026-06-25 14:59

**You:** I've discovered a bug in the email sending tool - sending multiple emails to the same adress under seperate addresses (check log below). Please analyze and fully understand the code before deciding, what the best practice and precise fix for this is that does NOT introduce any other issues and works well with the existing logic and architecture:
[009/069] Sending → praxis@psychotherapeutin-fischer.de (Frau Kathrin Fischer) ... OK (0.3s)
[010/069] Sending → praxis@psychotherapeutin-fischer.de (Frau Sophie Lohmann) ... OK (0.1s)

**Claude:** I'll start by invoking the systematic-debugging skill, since this is a bug that needs root-cause understanding before a fix.
  - `Skill: systematic-debugging`

**You:** Base directory for this skill: /Users/max/.claude/skills/systematic-debugging

# Systematic Debugging

## Overview

Random fixes waste time and create new bugs. Quick patches mask underlying issues.

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

**Violating the letter of this process is violating the spirit of debugging.**

## The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

If you haven't completed Phase 1, you cannot propose fixes.

## When to Use

Use for ANY technical issue:

- Test failures
- Bugs in production
- Unexpected behavior
- Performance problems
- Build failures
- Integration issues

**Use this ESPECIALLY when:**

- Under time pressure (emergencies make guessing tempting)
- "Just one quick fix" seems obvious
- You've already tried multiple fixes
- Previous fix didn't work
- You don't fully understand the issue

**Don't skip when:**

- Issue seems simple (simple bugs have root causes too)
- You're in a hurry (rushing guarantees rework)
- Manager wants it fixed NOW (systematic is faster than thrashing)

## The Four Phases

You MUST complete each phase before proceeding to the next.

### Phase 1: Root Cause Investigation

**BEFORE attempting ANY fix:**

1. **Read Error Messages Carefully**
   - Don't skip past errors or warnings
   - They often contain the exact solution
   - Read stack traces completely
   - Note line numbers, file paths, error codes

2. **Reproduce Consistently**
   - Can you trigger it reliably?
   - What are the exact steps?
   - Does it happen every time?
   - If not reproducible → gather more data, don't guess

3. **Check Recent Changes**
   - What changed that could cause this?
   - Git diff, recent commits
   - New dependencies, config changes
   - Environmental differences

4. **Gather Evidence in Multi-Component Systems**

   **WHEN system has multiple components (CI → build → signing, API → service → database):**

   **BEFORE proposing fixes, add diagnostic instrumentation:**

   ```
   For EACH component boundary:
     - Log what data enters component
     - Log what data exits component
     - Verify environment/config propagation
     - Check state at each layer

   Run once to gather evidence showing WHERE it breaks
   THEN analyze evidence to identify failing component
   THEN investigate that specific component
   ```

   **Example (multi-layer system):**

   ```bash
   # Layer 1: Workflow
   echo "=== Secrets available in workflow: ==="
   echo "IDENTITY: ${IDENTITY:+SET}${IDENTITY:-UNSET}"

   # Layer 2: Build script
   echo "=== Env vars in build script: ==="
   env | grep IDENTITY || echo "IDENTITY not in environment"

   # Layer 3: Signing script
   echo "=== Keychain state: ==="
   security list-keychains
   security find-identity -v

   # Layer 4: Actual signing
   codesign --sign "$IDENTITY" --verbose=4 "$APP"
   ```

   **This reveals:** Which layer fails (secrets → workflow ✓, workflow → build ✗)

5. **Trace Data Flow**

   **WHEN error is deep in call stack:**

   See skills/root-cause-tracing for backward tracing technique

   **Quick version:**
   - Where does bad value originate?
   - What called this with bad value?
   - Keep tracing up until you find the source
   - Fix at source, not at symptom

### Phase 2: Pattern Analysis

**Find the pattern before fixing:**

1. **Find Working Examples**
   - Locate similar working code in same codebase
   - What works that's similar to what's broken?

2. **Compare Against References**
   - If implementing pattern, read reference implementation COMPLETELY
   - Don't skim - read every line
   - Understand the pattern fully before applying

3. **Identify Differences**
   - What's different between working and broken?
   - List every difference, however small
   - Don't assume "that can't matter"

4. **Understand Dependencies**
   - What other components does this need?
   - What settings, config, environment?
   - What assumptions does it make?

### Phase 3: Hypothesis and Testing

**Scientific method:**

1. **Form Single Hypothesis**
   - State clearly: "I think X is the root cause because Y"
   - Write it down
   - Be specific, not vague

2. **Test Minimally**
   - Make the SMALLEST possible change to test hypothesis
   - One variable at a time
   - Don't fix multiple things at once

3. **Verify Before Continuing**
   - Did it work? Yes → Phase 4
   - Didn't work? Form NEW hypothesis
   - DON'T add more fixes on top

4. **When You Don't Know**
   - Say "I don't understand X"
   - Don't pretend to know
   - Ask for help
   - Research more

### Phase 4: Implementation

**Fix the root cause, not the symptom:**

1. **Create Failing Test Case**
   - Simplest possible reproduction
   - Automated test if possible
   - One-off test script if no framework
   - MUST have before fixing
   - See {{skills_dir}}/test-driven-development for writing proper failing tests

2. **Implement Single Fix**
   - Address the root cause identified
   - ONE change at a time
   - No "while I'm here" improvements
   - No bundled refactoring

3. **Verify Fix**
   - Test passes now?
   - No other tests broken?
   - Issue actually resolved?

4. **If Fix Doesn't Work**
   - STOP
   - Count: How many fixes have you tried?
   - If < 3: Return to Phase 1, re-analyze with new information
   - **If ≥ 3: STOP and question the architecture (step 5 below)**
   - DON'T attempt Fix #4 without architectural discussion

5. **If 3+ Fixes Failed: Question Architecture**

   **Pattern indicating architectural problem:**
   - Each fix reveals new shared state/coupling/problem in different place
   - Fixes require "massive refactoring" to implement
   - Each fix creates new symptoms elsewhere

   **STOP and question fundamentals:**
   - Is this pattern fundamentally sound?
   - Are we "sticking with it through sheer inertia"?
   - Should we refactor architecture vs. continue fixing symptoms?

   **Discuss with your human partner before attempting more fixes**

   This is NOT a failed hypothesis - this is a wrong architecture.

## Red Flags - STOP and Follow Process

If you catch yourself thinking:

- "Quick fix for now, investigate later"
- "Just try changing X and see if it works"
- "Add multiple changes, run tests"
- "Skip the test, I'll manually verify"
- "It's probably X, let me fix that"
- "I don't fully understand but this might work"
- "Pattern says X but I'll adapt it differently"
- "Here are the primary problems: [lists fixes without investigation]"
- Proposing solutions before tracing data flow
- **"One more fix attempt" (when already tried 2+)**
- **Each fix reveals new problem in different place**

**ALL of these mean: STOP. Return to Phase 1.**

**If 3+ fixes failed:** Question the architecture (see Phase 4.5)

## your human partner's Signals You're Doing It Wrong

**Watch for these redirections:**

- "Is that not happening?" - You assumed without verifying
- "Will it show us...?" - You should have added evidence gathering
- "Stop guessing" - You're proposing fixes without understanding
- "Ultrathink this" - Question fundamentals, not just symptoms
- "We're stuck?" (frustrated) - Your approach isn't working

**When you see these:** STOP. Return to Phase 1.

## Common Rationalizations

| Excuse                                       | Reality                                                                 |
| -------------------------------------------- | ----------------------------------------------------------------------- |
| "Issue is simple, don't need process"        | Simple issues have root causes too. Process is fast for simple bugs.    |
| "Emergency, no time for process"             | Systematic debugging is FASTER than guess-and-check thrashing.          |
| "Just try this first, then investigate"      | First fix sets the pattern. Do it right from the start.                 |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it.                       |
| "Multiple fixes at once saves time"          | Can't isolate what worked. Causes new bugs.                             |
| "Reference too long, I'll adapt the pattern" | Partial understanding guarantees bugs. Read it completely.              |
| "I see the problem, let me fix it"           | Seeing symptoms ≠ understanding root cause.                             |
| "One more fix attempt" (after 2+ failures)   | 3+ failures = architectural problem. Question pattern, don't fix again. |

## Quick Reference

| Phase                 | Key Activities                                         | Success Criteria            |
| --------------------- | ------------------------------------------------------ | --------------------------- |
| **1. Root Cause**     | Read errors, reproduce, check changes, gather evidence | Understand WHAT and WHY     |
| **2. Pattern**        | Find working examples, compare                         | Identify differences        |
| **3. Hypothesis**     | Form theory, test minimally                            | Confirmed or new hypothesis |
| **4. Implementation** | Create test, fix, verify                               | Bug resolved, tests pass    |

## When Process Reveals "No Root Cause"

If systematic investigation reveals issue is truly environmental, timing-dependent, or external:

1. You've completed the process
2. Document what you investigated
3. Implement appropriate handling (retry, timeout, error message)
4. Add monitoring/logging for future investigation

**But:** 95% of "no root cause" cases are incomplete investigation.

## Integration with Other Skills

This skill works with:

- skills/root-cause-tracing - How to trace back through call stack

## Real-World Impact

From debugging sessions:

- Systematic approach: 15-30 minutes to fix
- Random fixes approach: 2-3 hours of thrashing
- First-time fix rate: 95% vs 40%
- New bugs introduced: Near zero vs common
  - `Read: /Users/max/github/therapy/outreach/runner.py`
  - `Read: /Users/max/github/therapy/outreach/db.py`
  - `Read: /Users/max/github/therapy/send_outreach.py`

**Claude:** Now let me gather evidence. The two log lines share one email but have different names → almost certainly different `praxis_id`s. Let me confirm the root cause in the data and read the remaining modules.
  - `Bash: echo "=== rows sharing fischer email ===" && grep -n "psychotherapeutin-fischer.de" data/providers.csv && echo "" && echo "=== count of duplicate emails (email`
  - `Read: /Users/max/github/therapy/outreach/config.py`
  - `Read: /Users/max/github/therapy/outreach/template.py`
  - `Read: /Users/max/github/therapy/outreach/mailer.py`

**Claude:** Root cause confirmed. Let me look at the existing tests to follow conventions before writing the fix.
  - `Bash: ls tests/ && echo "---" && grep -rln "load_providers" tests/ outreach/`
  - `Read: /Users/max/github/therapy/tests/test_runner.py`

**Claude:** I now fully understand the system. Let me state the diagnosis before fixing.

## Root cause

The skip/idempotency logic is keyed entirely on `praxis_id`:
- `db.py` — `contact_log` has `praxis_id INTEGER PRIMARY KEY`; `is_sent()` checks by `praxis_id`.
- `runner._run_live` — skips a provider only if *that praxis_id* was already sent.

But **`praxis_id` is a per-*listing* key, while the email is a per-*inbox* key, and these are not 1:1.** Multiple 116117 listings share one practice inbox (a Gemeinschaftspraxis/MVZ lists each therapist separately). The data confirms it: 69 rows with email collapse to only **54 distinct inboxes** — 9 emails are shared by 2–4 listings each. Two rows with the same email but different `praxis_id` both pass the `praxis_id`-keyed check, so the shared inbox gets multiple near-identical emails. That's exactly the Fischer/Lohmann case (praxis_id 22 and 23, both `praxis@psychotherapeutin-fischer.de`).

This is a property of the source data, not a parser bug — so the fix belongs at the outreach boundary, not in the notebook.

## Fix decision

I'll deduplicate by email in `load_providers`, keeping the **first listing (lowest `praxis_id`)** per distinct email. Why this over a DB-level email guard:

- **Makes the bug unrepresentable** structurally — duplicates never reach the send loop — rather than relying on a runtime check firing in the right order.
- **Lives at the correct boundary.** `load_providers` already *prepares the contact list* (filter empty email, sort by praxis_id). "One entry per inbox" is the same responsibility.
- **Zero DB/architecture change.** The `praxis_id`-keyed contact log and its idempotency/resumability stay exactly as documented. Because the representative per email is deterministic (lowest praxis_id) and `praxis_id` is stable, re-runs always re-select the same representative, so DB skip-by-praxis_id keeps working and there's no cross-run double-send path.
- **Pure and testable** — one function, no side effects.

Trade-off: the addressed person is the lowest-praxis_id therapist at that practice (for Fischer's practice, that's Fischer — whose name matches the domain). One named, personalized email per inbox; the rest are dropped. I'm treating "one email per inbox" as clearly intended (it's the bug report itself) and not changing the salutation wording.

Let me write a failing test first (TDD), then implement.
  - `Edit: /Users/max/github/therapy/tests/test_runner.py`
  - `Bash: uv run pytest tests/test_runner.py -k "dedup or shared_inbox" 2>&1 | tail -20`

**Claude:** The tests fail and the captured stdout reproduces the exact bug from the report. Now the fix:
  - `Edit: /Users/max/github/therapy/outreach/runner.py`
  - `Bash: uv run pytest 2>&1 | tail -20`

**Claude:** All 47 pass. Let me verify the real-world effect with a dry run on the actual data:
  - `Bash: python3 -c " import sys; sys.path.insert(0,'.') from outreach.runner import load_providers ps = load_providers('data/providers.csv') emails = [p['email'].strip(`

**Claude:** My verification filter was sloppy (`'fischer' in email` matches any Fischer domain). Let me check the actual shared inbox precisely:
  - `Bash: python3 -c " import sys; sys.path.insert(0,'.') from outreach.runner import load_providers ps = load_providers('data/providers.csv') rep = next(p for p in ps if`

**Claude:** Confirmed correct. The reported inbox now keeps praxis_id 22 (Frau Kathrin Fischer, the lower of the two sharing it) and drops Lohmann (23). Daniel Fischer/praxis_id 12 is a *different* inbox — my first probe just used a loose substring; the precise check is clean.

## Summary

**Bug:** The shared practice inbox `praxis@psychotherapeutin-fischer.de` received two emails because deduplication is keyed on `praxis_id` (per *listing*), but an email address is per *inbox* — and multiple 116117 listings (separate therapists in one Gemeinschaftspraxis) share one inbox. Both rows passed the `praxis_id`-keyed `is_sent()` check and both sent. In your real data, 69 emailed rows collapse to **54 distinct inboxes** — 9 emails are shared by 2–4 listings.

**Root cause location:** This is a property of the source data, not a parser bug, so the fix belongs at the outreach boundary.

**Fix:** `load_providers` now deduplicates by email, keeping the first listing (lowest `praxis_id`) per address — `outreach/runner.py:24`. Chosen over a DB-level email guard because it:
- makes the double-send **structurally impossible** (duplicates never reach the send loop) rather than guarding at runtime;
- lives in the function already responsible for *preparing the contact list* (filter empty email → sort → now dedup);
- requires **no DB or architecture change** — the `praxis_id`-keyed contact log, idempotency, and resumability are untouched. Because `praxis_id` is stable and the representative is deterministic (sort-then-dedup), re-runs always re-select the same row, so there's no cross-run double-send path.

**Verification:**
- Wrote 3 failing tests first; the captured stdout reproduced your exact log (`[001/002]`/`[002/002]` to the same address). They pass now.
- Full suite: **47 passed** (44 existing unchanged + 3 new).
- Live data check: 54 unique recipients, all emails distinct, reported inbox mailed once.

**One real-world consequence to flag:** each shared inbox is now addressed to its lowest-`praxis_id` therapist (Frau Kathrin Fischer for that practice) with that person's personalized salutation; the sibling listings are dropped. That's one personalized email per practice. I did not change the salutation wording (e.g. to a neutral "Praxisteam") — say the word if you'd prefer that for shared inboxes.

No commit made, per your workflow — let me know if you'd like one.

**You:** - Commit all of your work that has not already been commited. Use informative and best practice commit messages
- if not on default branch -> create pull request into remote default branch
- push to remote and switch to default branch locally.
- merge pull request
- pull latest remote (now merged)
- cleanup stale local branch/worktree if applicable
- print "🏁 All clear!"

**Claude:** I'll start by checking the current git state.
  - `Bash: git status && echo "=== BRANCH ===" && git branch --show-current && echo "=== REMOTE ===" && git remote -v`

**Claude:** I'm on `main` (the default branch), so I'll create a feature branch first, then commit. The changes split cleanly into the bugfix (`runner.py` + tests) and the Recall session-log artifacts — I'll commit them separately following the repo's existing convention.
  - `Bash: git checkout -b fix/dedup-shared-email-inbox && git add outreach/runner.py tests/test_runner.py && git commit -m "$(cat <<'EOF' Fix duplicate emails sent to pro`
  - `Bash: git add .recall/.capture.json .recall/history.md && git commit -m "chore: update Recall session log"`
  - `Bash: git push -u origin fix/dedup-shared-email-inbox 2>&1 | tail -8`
  - `Bash: gh pr create --base main --head fix/dedup-shared-email-inbox --title "Fix duplicate emails sent to providers sharing one inbox" --body "$(cat <<'EOF' ## Problem`

**Claude:** PR #2 created. Now switching to main, merging, pulling, and cleaning up:
  - `Bash: git checkout main && gh pr merge 2 --merge --delete-branch 2>&1 | tail -5`

**Claude:** The working tree now shows main's pre-merge state (expected — I switched branches). Let me verify the merge actually completed and pull main:
  - `Bash: gh pr view 2 --json state,mergedAt,mergeCommit -q '{state: .state, mergedAt: .mergedAt}' && echo "=== pull ===" && git pull --ff-only 2>&1 | tail -8`

**Claude:** PR #2 is merged and main is now updated with the fix. Let me confirm the local branch was cleaned up and the tree is clean:
  - `Bash: git branch && echo "=== status ===" && git status -s && echo "=== verify fix on main ===" && grep -c "seen.add" outreach/runner.py`

**Claude:** The local feature branch was auto-deleted by `--delete-branch`, working tree is clean, and the fix is present on main. Final confirmation that the suite is green on merged main:
  - `Bash: uv run pytest -q 2>&1 | tail -4`

**Claude:** All steps complete:

- **Committed** the bugfix (`outreach/runner.py` + `tests/test_runner.py`) and the Recall session log as separate commits on `fix/dedup-shared-email-inbox`.
- **Pushed** the branch and opened **PR #2** into `main`.
- **Merged** PR #2, switched to `main` locally, and **pulled** the merge (fast-forward `010ddec..9007e12`).
- **Cleaned up** the stale branch (auto-deleted locally and on remote; no worktree in use).
- **Verified**: on `main`, clean tree, fix present, **47 tests pass**.

🏁 All clear!


## Session cd5452b6 — 2026-06-25 16:02

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** ok I've made a mistake and included childrens (only) practitioneers in my dataset - your task is to fully and completely understand the data extraction code and modify it in a way that reads in the new scraped dataset (thats free of childrens only) and integrate them into the existing datasets - you MUST NOT overwrite or otherwise corrupt the existing data set!! This is super important! Next, we need to exclude all entries from the pre-existing dataset that are NOT in the new dataset - these are the childrens only entries. We need to somehow remove/hide those only! Think deeply about how to best approach and implement these things following established and modern python best practices

**Claude:** I'll start by invoking the brainstorming skill since this involves modifying the data pipeline behavior, and I need to understand the data structure and your intent before implementing.
  - `Skill: superpowers:brainstorming`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/brainstorming

# Brainstorming Ideas Into Designs

Help turn ideas into fully formed designs and specs through natural collaborative dialogue.

Start by understanding the current project context, then ask questions one at a time to refine the idea. Once you understand what you're building, present the design and get user approval.

<HARD-GATE>
Do NOT invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and the user has approved it. This applies to EVERY project regardless of perceived simplicity.
</HARD-GATE>

## Anti-Pattern: "This Is Too Simple To Need A Design"

Every project goes through this process. A todo list, a single-function utility, a config change — all of them. "Simple" projects are where unexamined assumptions cause the most wasted work. The design can be short (a few sentences for truly simple projects), but you MUST present it and get approval.

## Checklist

You MUST create a task for each of these items and complete them in order:

1. **Explore project context** — check files, docs, recent commits
2. **Offer the visual companion just-in-time** — NOT upfront. The first time a question would genuinely be clearer shown than described, offer it then (its own message); on approval its browser tab opens for you. If no visual question ever arises, never offer it. See the Visual Companion section below.
3. **Ask clarifying questions** — one at a time, understand purpose/constraints/success criteria
4. **Propose 2-3 approaches** — with trade-offs and your recommendation
5. **Present design** — in sections scaled to their complexity, get user approval after each section
6. **Write design doc** — save to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` and commit
7. **Spec self-review** — quick inline check for placeholders, contradictions, ambiguity, scope (see below)
8. **User reviews written spec** — ask user to review the spec file before proceeding
9. **Transition to implementation** — invoke writing-plans skill to create implementation plan

## Process Flow

```dot
digraph brainstorming {
    "Explore project context" [shape=box];
    "Ask clarifying questions" [shape=box];
    "Propose 2-3 approaches" [shape=box];
    "Present design sections" [shape=box];
    "User approves design?" [shape=diamond];
    "Write design doc" [shape=box];
    "Spec self-review\n(fix inline)" [shape=box];
    "User reviews spec?" [shape=diamond];
    "Invoke writing-plans skill" [shape=doublecircle];

    "Explore project context" -> "Ask clarifying questions";
    "Ask clarifying questions" -> "Propose 2-3 approaches";
    "Propose 2-3 approaches" -> "Present design sections";
    "Present design sections" -> "User approves design?";
    "User approves design?" -> "Present design sections" [label="no, revise"];
    "User approves design?" -> "Write design doc" [label="yes"];
    "Write design doc" -> "Spec self-review\n(fix inline)";
    "Spec self-review\n(fix inline)" -> "User reviews spec?";
    "User reviews spec?" -> "Write design doc" [label="changes requested"];
    "User reviews spec?" -> "Invoke writing-plans skill" [label="approved"];
}
```

**The terminal state is invoking writing-plans.** Do NOT invoke frontend-design, mcp-builder, or any other implementation skill. The ONLY skill you invoke after brainstorming is writing-plans.

## The Process

**Understanding the idea:**

- Check out the current project state first (files, docs, recent commits)
- Before asking detailed questions, assess scope: if the request describes multiple independent subsystems (e.g., "build a platform with chat, file storage, billing, and analytics"), flag this immediately. Don't spend questions refining details of a project that needs to be decomposed first.
- If the project is too large for a single spec, help the user decompose into sub-projects: what are the independent pieces, how do they relate, what order should they be built? Then brainstorm the first sub-project through the normal design flow. Each sub-project gets its own spec → plan → implementation cycle.
- For appropriately-scoped projects, ask questions one at a time to refine the idea
- Prefer multiple choice questions when possible, but open-ended is fine too
- Only one question per message - if a topic needs more exploration, break it into multiple questions
- Focus on understanding: purpose, constraints, success criteria

**Exploring approaches:**

- Propose 2-3 different approaches with trade-offs
- Present options conversationally with your recommendation and reasoning
- Lead with your recommended option and explain why

**Presenting the design:**

- Once you believe you understand what you're building, present the design
- Scale each section to its complexity: a few sentences if straightforward, up to 200-300 words if nuanced
- Ask after each section whether it looks right so far
- Cover: architecture, components, data flow, error handling, testing
- Be ready to go back and clarify if something doesn't make sense

**Design for isolation and clarity:**

- Break the system into smaller units that each have one clear purpose, communicate through well-defined interfaces, and can be understood and tested independently
- For each unit, you should be able to answer: what does it do, how do you use it, and what does it depend on?
- Can someone understand what a unit does without reading its internals? Can you change the internals without breaking consumers? If not, the boundaries need work.
- Smaller, well-bounded units are also easier for you to work with - you reason better about code you can hold in context at once, and your edits are more reliable when files are focused. When a file grows large, that's often a signal that it's doing too much.

**Working in existing codebases:**

- Explore the current structure before proposing changes. Follow existing patterns.
- Where existing code has problems that affect the work (e.g., a file that's grown too large, unclear boundaries, tangled responsibilities), include targeted improvements as part of the design - the way a good developer improves code they're working in.
- Don't propose unrelated refactoring. Stay focused on what serves the current goal.

## After the Design

**Documentation:**

- Write the validated design (spec) to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`
  - (User preferences for spec location override this default)
- Use elements-of-style:writing-clearly-and-concisely skill if available
- Commit the design document to git

**Spec Self-Review:**
After writing the spec document, look at it with fresh eyes:

1. **Placeholder scan:** Any "TBD", "TODO", incomplete sections, or vague requirements? Fix them.
2. **Internal consistency:** Do any sections contradict each other? Does the architecture match the feature descriptions?
3. **Scope check:** Is this focused enough for a single implementation plan, or does it need decomposition?
4. **Ambiguity check:** Could any requirement be interpreted two different ways? If so, pick one and make it explicit.

Fix any issues inline. No need to re-review — just fix and move on.

**User Review Gate:**
After the spec review loop passes, ask the user to review the written spec before proceeding:

> "Spec written and committed to `<path>`. Please review it and let me know if you want to make any changes before we start writing out the implementation plan."

Wait for the user's response. If they request changes, make them and re-run the spec review loop. Only proceed once the user approves.

**Implementation:**

- Invoke the writing-plans skill to create a detailed implementation plan
- Do NOT invoke any other skill. writing-plans is the next step.

## Key Principles

- **One question at a time** - Don't overwhelm with multiple questions
- **Multiple choice preferred** - Easier to answer than open-ended when possible
- **YAGNI ruthlessly** - Remove unnecessary features from all designs
- **Explore alternatives** - Always propose 2-3 approaches before settling
- **Incremental validation** - Present design, get approval before moving on
- **Be flexible** - Go back and clarify when something doesn't make sense

## Visual Companion

A browser-based companion for showing mockups, diagrams, and visual options during brainstorming. Available as a tool — not a mode. Accepting the companion means it's available for questions that benefit from visual treatment; it does NOT mean every question goes through the browser.

**Offering the companion (just-in-time):** Do NOT offer it upfront. Wait until a question would genuinely be clearer shown than told — a real mockup / layout / diagram question, not merely a UI *topic*. The first time that happens, offer it then, as its own message:
> "This next part might be easier if I show you — I can put together mockups, diagrams, and comparisons in a browser tab as we go. It's still new and can be token-intensive. Want me to? I'll open it for you."

**This offer MUST be its own message.** Only the offer — no clarifying question, summary, or other content. Wait for the user's response. If they accept, start the server with `--open` so their browser opens to the first screen automatically. If they decline, continue text-only and don't offer again unless they raise it.

**Per-question decision:** Even after the user accepts, decide FOR EACH QUESTION whether to use the browser or the terminal. The test: **would the user understand this better by seeing it than reading it?**

- **Use the browser** for content that IS visual — mockups, wireframes, layout comparisons, architecture diagrams, side-by-side visual designs
- **Use the terminal** for content that is text — requirements questions, conceptual choices, tradeoff lists, A/B/C/D text options, scope decisions

A question about a UI topic is not automatically a visual question. "What does personality mean in this context?" is a conceptual question — use the terminal. "Which wizard layout works better?" is a visual question — use the browser.

If they agree to the companion, read the detailed guide before proceeding:
`skills/brainstorming/visual-companion.md`
  - `Bash: ls -la data/ data/arztsuche_scraped/ 2>&1 && echo "=== providers.csv head ===" && head -3 data/providers.csv && echo "=== row count ===" && wc -l data/providers`

**Claude:** Let me set up the brainstorming checklist as todos and explore the project context before asking anything.
  - `Bash: cd /Users/max/github/therapy echo "=== git log recent ===" git log --oneline -8 echo "" echo "=== git status ===" git status --short echo "" echo "=== praxis di`
  - `Bash: cd /Users/max/github/therapy echo "=== any other scraped HTML files anywhere? ===" find . -iname "*.html" -not -path "*/node_modules/*" 2>/dev/null echo "" echo`

**Claude:** Key finding so far: there's only **one** HTML file and it has 120 `praxis` divs — exactly matching the existing 120-row `providers.csv`. I can't find a separate "new" scraped dataset anywhere. Let me dig into whether the current HTML is the old one or was already replaced.
  - `Bash: cd /Users/max/github/therapy echo "=== Did HEAD commit change the HTML content, or just metadata? ===" git show --stat HEAD | grep -i html echo "" echo "=== Kin`

**You:** [Request interrupted by user]

**You:** OK - NEW approach! I've reverse engineered the official search and found a clean .json response with all the data. Its saved as "search_results.json" in the data folder. Please think about how to best implement a NEW module that does NOT build on jupyter notebook but follows modern and optimal python best practices and integrates well with the pre-existing "outreach" module. This new module must process and handle the .json and use it to build/extend (never remove any data by accident!!) the sqlite database! You may do this by setting up a new database that supports the new fields/data from the .json file and transfer the "mail send" information from the old database to the new one so we make sure to NEVER EVER send a email to a adress twice! This would also eliminate any future childrens only entries, as the .json should not include any. Do all of this as clean and well architectured as possible so we have no issues with extending this tool or even integrating everyhing into a clean CLI tool later

**Claude:** New approach — much cleaner. Let me explore the new JSON and the existing `outreach` module (especially `db.py`) so I understand what I'm integrating with before asking questions.
  - `Bash: cd /Users/max/github/therapy echo "=== search_results.json exists? size? ===" ls -la data/search_results.json echo "" echo "=== top-level JSON shape ===" uv run`
  - `Bash: cd /Users/max/github/therapy echo "=== outreach module files ===" ls -la outreach/ echo "" echo "=== db.py ===" cat outreach/db.py`

**Claude:** Let me examine the structure of a single provider record in the JSON and how `runner.py` consumes the data/DB.
  - `Bash: cd /Users/max/github/therapy uv run python -c " import json d = json.load(open('data/search_results.json', encoding='utf-8')) p = d['arztPraxisDatas'][0] print(`

**Claude:** Rich, well-structured JSON — `id` matches the old `praxis_id`, and names are pre-split into `anrede`/`titel`/`vorname`/`name` (no more brittle salutation parsing). One thing jumps out: record #1 is still `Kinder- und Jugendpsychiatrie`. Let me verify whether children-only entries are actually gone from this JSON, since that's central to your goal.
  - `Bash: cd /Users/max/github/therapy uv run python -c " import json from collections import Counter d = json.load(open('data/search_results.json', encoding='utf-8')) ps`

**You:** [Request interrupted by user]

**You:** sorry - I've updated the .json file, it should now include the correct (no childrens) data. Side note: if you see a way to access more results (I think what I see is limited) tell me and I will downloaded the (paginated?) remaining results also. Continue

**Claude:** Let me re-inspect the updated JSON and check the pagination signal you mentioned.
  - `Bash: cd /Users/max/github/therapy uv run python -c " import json from collections import Counter d = json.load(open('data/search_results.json', encoding='utf-8')) ps`
  - `Bash: cd /Users/max/github/therapy uv run python -c " import json from collections import Counter d = json.load(open('data/search_results.json', encoding='utf-8')) ps`

**Claude:** Good — the updated JSON is clean. Here's what I found, plus the pagination answer you asked for.

**Data is now correct:** 120 providers, **0 children-only** entries. All 120 are `Psychotherapie` (14 also `Neurologie / Psychiatrie`). 60 of 120 have an email address. All 120 `id`s are distinct and match the old `praxis_id` scheme — so the join back to your existing send-log is clean.

**On more results — yes, there's more to grab.** The response has `"moreResults": true`, which confirms this is a truncated/paginated page (you're seeing 120). The `suggestions` block is the facet sidebar with area-wide totals — e.g. it reports **23,064** for Psychotherapie and 90 for Kinder- und Jugendpsychiatrie — those are region-wide counts, not your local radius, so don't read 23k as "23k near you." But `moreResults: true` is the real signal: **if you can capture the next page(s), I can ingest them too.** The new module will be built to merge multiple JSON files idempotently, so dropping in `search_results_2.json`, etc., will just work. If you can find the pagination parameter (often an offset/page index or a "load more" request in your browser's network tab), grab the subsequent responses and save them alongside this one.

Now the one decision that really shapes the design:
  - `AskUserQuestion`

**Claude:** Full rewire it is. Before I present the design, let me confirm the shape of the existing send-log I'll be migrating (so the "never send twice" guarantee is airtight).
  - `Bash: cd /Users/max/github/therapy uv run python -c " import sqlite3 c = sqlite3.connect('data/contact_log.db') print('=== schema ===') for r in c.execute(\"SELECT sq`

**Claude:** That's the smoking gun for why this matters: of the 41 already-`sent` rows, **praxis_id 90 (Frau Annegret Bastian) is a children-only practice that no longer exists in the clean JSON.** If the send-log weren't migrated independently of the provider list, a future run could lose that record. So the design must keep the contact-log decoupled from the provider list. Here's the design.

---

## Design: JSON-backed outreach pipeline

### Data flow
```
search_results*.json  →  ingest  →  [Provider]  →  store.upsert  →  providers table
                                                                          │
                                          runner: iterate emailable ──────┘
                                                  │  is_sent? (migrated history)
                                                  ▼
                                          mailer.send → store.record → contact_log table
```
Source of truth moves from `providers.csv`/notebook to the JSON + SQLite DB.

### New database: `data/outreach.db` (brand-new file; old `contact_log.db` is never written, kept as backup)

Two independent tables:

**`providers`** — synced from JSON, keyed by `praxis_id`. **Upsert-only, never DELETE.**
- Flat columns for what the sender + a future CLI need: `anrede, titel, vorname, name, namezusatz, geschlecht, email, tel, fax, handy, web, strasse, hausnummer, plz, ort, lat, lon, distance_m, geoeffnet`
- JSON-text columns for the rich nested arrays: `fachgebiete, psy, sprechzeiten`
- `raw_json` — the full original record, lossless/future-proof
- `first_seen_at, last_seen_at, last_synced_at` — `ON CONFLICT(praxis_id) DO UPDATE` refreshes fields + `last_seen_at`, preserves `first_seen_at`

**`contact_log`** — **schema-identical superset of the current one** (`praxis_id, name, email, status, error_msg, contacted_at`), so migration is a clean copy. Deliberately decoupled from `providers`: a `sent` row survives even when its provider is gone from the JSON (← exactly the praxis_id 90 case).

### Modules (inside `outreach/`, since we're integrating)
- **`models.py`** — frozen `Provider` dataclass + `Provider.from_json(record)`. Builds the salutation (`Sehr geehrte Frau Dr. …,`) directly from the structured `anrede/titel/vorname/name` fields — **retires the brittle `parse_salutation()` regex** for the JSON path.
- **`ingest.py`** — `load_providers(*json_paths)`: reads one or more JSON files, parses `arztPraxisDatas`, dedupes/merges by `praxis_id`, returns `list[Provider]`. Asserts distinct ids; warns when `moreResults: true` so you know pages are missing.
- **`store.py`** — the single DB layer: `init_db`, `upsert_providers`, `iter_emailable`, `is_sent`, `record`. Replaces `db.py` (which gets deleted, with imports updated).
- **`migrate.py`** — one-shot, idempotent: copies all rows from old `data/contact_log.db` into the new DB's `contact_log` using `INSERT OR IGNORE` (**never overwrites** a row already in the new DB). Old DB opened read-only.
- **`runner.py`** — rewired: ingest JSON → upsert providers → iterate emailable from DB → send → record. Keeps `--dry-run`/`--test-email` never writing, the `is_sent` gate, and the randomized throttle.
- **`send_outreach.py`** — same flags; gains an optional `--json` path (default `data/search_results.json`, accepts multiple for paginated pages).

### Safety guarantees
- Old `contact_log.db`: read-only, untouched, retained as backup.
- `providers`: upsert-only, no deletes — children-only just never reappear.
- Migration `INSERT OR IGNORE` is idempotent and never clobbers a newer send.
- Order of ops on first run: **migrate send-log → then** ingest/send, so the `is_sent` history is in place before anything sends.

### Testing
`models.from_json` (field mapping + salutation), `ingest` (multi-file dedupe + `moreResults` warning), `store` (upsert preserves `first_seen_at`, no delete; `is_sent`/`record`), `migrate` (copies 41 rows, idempotent, doesn't overwrite). Existing template test stays green.

### Out of scope (YAGNI, but structure supports it)
The actual `cli.py`, deleting `providers.csv`/the notebook, and fetching pagination automatically. Clean module seams leave all three easy to add later.

---

Does this match what you have in mind? Two small calls I made that you might want to override: **(a)** new DB file `data/outreach.db` rather than mutating `contact_log.db` in place, and **(b)** keeping the parsing notebook/`providers.csv` around (just no longer the source of truth) instead of deleting them now.

**You:** create the new DB and delete the old files - make sure to transfer the send mail information before!! Start implementing. Use the superpower agent skills for that

**Claude:** Approved with deletions — I'll migrate the send-log **first**, verify it, then delete the old files. I'll follow the superpowers flow: write+commit the spec, then implement test-first with the TDD skill. Let me branch and write the spec.
  - `Bash: cd /Users/max/github/therapy git checkout -b feat/json-outreach-pipeline 2>&1 mkdir -p docs/superpowers/specs echo "branch ready"`
  - `Write: /Users/max/github/therapy/docs/superpowers/specs/2026-06-25-json-outreach-pipeline-design.md`
  - `Bash: cd /Users/max/github/therapy git add docs/superpowers/specs/2026-06-25-json-outreach-pipeline-design.md git commit -q -m "docs: design for JSON-backed outreach`

**Claude:** Spec written and committed. Now implementing test-first. Let me invoke the TDD skill.
  - `Skill: superpowers:test-driven-development`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/test-driven-development

# Test-Driven Development (TDD)

## Overview

Write the test first. Watch it fail. Write minimal code to pass.

**Core principle:** If you didn't watch the test fail, you don't know if it tests the right thing.

**Violating the letter of the rules is violating the spirit of the rules.**

## When to Use

**Always:**
- New features
- Bug fixes
- Refactoring
- Behavior changes

**Exceptions (ask your human partner):**
- Throwaway prototypes
- Generated code
- Configuration files

Thinking "skip TDD just this once"? Stop. That's rationalization.

## The Iron Law

```
NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST
```

Write code before the test? Delete it. Start over.

**No exceptions:**
- Don't keep it as "reference"
- Don't "adapt" it while writing tests
- Don't look at it
- Delete means delete

Implement fresh from tests. Period.

## Red-Green-Refactor

```dot
digraph tdd_cycle {
    rankdir=LR;
    red [label="RED\nWrite failing test", shape=box, style=filled, fillcolor="#ffcccc"];
    verify_red [label="Verify fails\ncorrectly", shape=diamond];
    green [label="GREEN\nMinimal code", shape=box, style=filled, fillcolor="#ccffcc"];
    verify_green [label="Verify passes\nAll green", shape=diamond];
    refactor [label="REFACTOR\nClean up", shape=box, style=filled, fillcolor="#ccccff"];
    next [label="Next", shape=ellipse];

    red -> verify_red;
    verify_red -> green [label="yes"];
    verify_red -> red [label="wrong\nfailure"];
    green -> verify_green;
    verify_green -> refactor [label="yes"];
    verify_green -> green [label="no"];
    refactor -> verify_green [label="stay\ngreen"];
    verify_green -> next;
    next -> red;
}
```

### RED - Write Failing Test

Write one minimal test showing what should happen.

<Good>
```typescript
test('retries failed operations 3 times', async () => {
  let attempts = 0;
  const operation = () => {
    attempts++;
    if (attempts < 3) throw new Error('fail');
    return 'success';
  };

  const result = await retryOperation(operation);

  expect(result).toBe('success');
  expect(attempts).toBe(3);
});
```
Clear name, tests real behavior, one thing
</Good>

<Bad>
```typescript
test('retry works', async () => {
  const mock = jest.fn()
    .mockRejectedValueOnce(new Error())
    .mockRejectedValueOnce(new Error())
    .mockResolvedValueOnce('success');
  await retryOperation(mock);
  expect(mock).toHaveBeenCalledTimes(3);
});
```
Vague name, tests mock not code
</Bad>

**Requirements:**
- One behavior
- Clear name
- Real code (no mocks unless unavoidable)

### Verify RED - Watch It Fail

**MANDATORY. Never skip.**

```bash
npm test path/to/test.test.ts
```

Confirm:
- Test fails (not errors)
- Failure message is expected
- Fails because feature missing (not typos)

**Test passes?** You're testing existing behavior. Fix test.

**Test errors?** Fix error, re-run until it fails correctly.

### GREEN - Minimal Code

Write simplest code to pass the test.

<Good>
```typescript
async function retryOperation<T>(fn: () => Promise<T>): Promise<T> {
  for (let i = 0; i < 3; i++) {
    try {
      return await fn();
    } catch (e) {
      if (i === 2) throw e;
    }
  }
  throw new Error('unreachable');
}
```
Just enough to pass
</Good>

<Bad>
```typescript
async function retryOperation<T>(
  fn: () => Promise<T>,
  options?: {
    maxRetries?: number;
    backoff?: 'linear' | 'exponential';
    onRetry?: (attempt: number) => void;
  }
): Promise<T> {
  // YAGNI
}
```
Over-engineered
</Bad>

Don't add features, refactor other code, or "improve" beyond the test.

### Verify GREEN - Watch It Pass

**MANDATORY.**

```bash
npm test path/to/test.test.ts
```

Confirm:
- Test passes
- Other tests still pass
- Output pristine (no errors, warnings)

**Test fails?** Fix code, not test.

**Other tests fail?** Fix now.

### REFACTOR - Clean Up

After green only:
- Remove duplication
- Improve names
- Extract helpers

Keep tests green. Don't add behavior.

### Repeat

Next failing test for next feature.

## Good Tests

| Quality | Good | Bad |
|---------|------|-----|
| **Minimal** | One thing. "and" in name? Split it. | `test('validates email and domain and whitespace')` |
| **Clear** | Name describes behavior | `test('test1')` |
| **Shows intent** | Demonstrates desired API | Obscures what code should do |

## Why Order Matters

**"I'll write tests after to verify it works"**

Tests written after code pass immediately. Passing immediately proves nothing:
- Might test wrong thing
- Might test implementation, not behavior
- Might miss edge cases you forgot
- You never saw it catch the bug

Test-first forces you to see the test fail, proving it actually tests something.

**"I already manually tested all the edge cases"**

Manual testing is ad-hoc. You think you tested everything but:
- No record of what you tested
- Can't re-run when code changes
- Easy to forget cases under pressure
- "It worked when I tried it" ≠ comprehensive

Automated tests are systematic. They run the same way every time.

**"Deleting X hours of work is wasteful"**

Sunk cost fallacy. The time is already gone. Your choice now:
- Delete and rewrite with TDD (X more hours, high confidence)
- Keep it and add tests after (30 min, low confidence, likely bugs)

The "waste" is keeping code you can't trust. Working code without real tests is technical debt.

**"TDD is dogmatic, being pragmatic means adapting"**

TDD IS pragmatic:
- Finds bugs before commit (faster than debugging after)
- Prevents regressions (tests catch breaks immediately)
- Documents behavior (tests show how to use code)
- Enables refactoring (change freely, tests catch breaks)

"Pragmatic" shortcuts = debugging in production = slower.

**"Tests after achieve the same goals - it's spirit not ritual"**

No. Tests-after answer "What does this do?" Tests-first answer "What should this do?"

Tests-after are biased by your implementation. You test what you built, not what's required. You verify remembered edge cases, not discovered ones.

Tests-first force edge case discovery before implementing. Tests-after verify you remembered everything (you didn't).

30 minutes of tests after ≠ TDD. You get coverage, lose proof tests work.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Too simple to test" | Simple code breaks. Test takes 30 seconds. |
| "I'll test after" | Tests passing immediately prove nothing. |
| "Tests after achieve same goals" | Tests-after = "what does this do?" Tests-first = "what should this do?" |
| "Already manually tested" | Ad-hoc ≠ systematic. No record, can't re-run. |
| "Deleting X hours is wasteful" | Sunk cost fallacy. Keeping unverified code is technical debt. |
| "Keep as reference, write tests first" | You'll adapt it. That's testing after. Delete means delete. |
| "Need to explore first" | Fine. Throw away exploration, start with TDD. |
| "Test hard = design unclear" | Listen to test. Hard to test = hard to use. |
| "TDD will slow me down" | TDD faster than debugging. Pragmatic = test-first. |
| "Manual test faster" | Manual doesn't prove edge cases. You'll re-test every change. |
| "Existing code has no tests" | You're improving it. Add tests for existing code. |

## Red Flags - STOP and Start Over

- Code before test
- Test after implementation
- Test passes immediately
- Can't explain why test failed
- Tests added "later"
- Rationalizing "just this once"
- "I already manually tested it"
- "Tests after achieve the same purpose"
- "It's about spirit not ritual"
- "Keep as reference" or "adapt existing code"
- "Already spent X hours, deleting is wasteful"
- "TDD is dogmatic, I'm being pragmatic"
- "This is different because..."

**All of these mean: Delete code. Start over with TDD.**

## Example: Bug Fix

**Bug:** Empty email accepted

**RED**
```typescript
test('rejects empty email', async () => {
  const result = await submitForm({ email: '' });
  expect(result.error).toBe('Email required');
});
```

**Verify RED**
```bash
$ npm test
FAIL: expected 'Email required', got undefined
```

**GREEN**
```typescript
function submitForm(data: FormData) {
  if (!data.email?.trim()) {
    return { error: 'Email required' };
  }
  // ...
}
```

**Verify GREEN**
```bash
$ npm test
PASS
```

**REFACTOR**
Extract validation for multiple fields if needed.

## Verification Checklist

Before marking work complete:

- [ ] Every new function/method has a test
- [ ] Watched each test fail before implementing
- [ ] Each test failed for expected reason (feature missing, not typo)
- [ ] Wrote minimal code to pass each test
- [ ] All tests pass
- [ ] Output pristine (no errors, warnings)
- [ ] Tests use real code (mocks only if unavoidable)
- [ ] Edge cases and errors covered

Can't check all boxes? You skipped TDD. Start over.

## When Stuck

| Problem | Solution |
|---------|----------|
| Don't know how to test | Write wished-for API. Write assertion first. Ask your human partner. |
| Test too complicated | Design too complicated. Simplify interface. |
| Must mock everything | Code too coupled. Use dependency injection. |
| Test setup huge | Extract helpers. Still complex? Simplify design. |

## Debugging Integration

Bug found? Write failing test reproducing it. Follow TDD cycle. Test proves fix and prevents regression.

Never fix bugs without a test.

## Testing Anti-Patterns

When adding mocks or test utilities, read [testing-anti-patterns.md](testing-anti-patterns.md) to avoid common pitfalls:
- Testing mock behavior instead of real behavior
- Adding test-only methods to production classes
- Mocking without understanding dependencies

## Final Rule

```
Production code → test exists and failed first
Otherwise → not TDD
```

No exceptions without your human partner's permission.

**Claude:** Following TDD. Let me read the existing code I'll be integrating with (runner, template, config, mailer, entrypoint) and the existing tests before writing the first failing test.
  - `Bash: cd /Users/max/github/therapy echo "=== tests/ ==="; ls tests/ echo ""; echo "=== runner.py ==="; cat outreach/runner.py echo ""; echo "=== template.py ==="; cat`
  - `Bash: cd /Users/max/github/therapy echo "=== mailer.py ==="; cat outreach/mailer.py echo ""; echo "=== send_outreach.py ==="; cat send_outreach.py echo ""; echo "===`

**Claude:** I now have the full picture. Let me check a few name records (for correct salutation building) and the `.env` config keys before writing the first test.
  - `Bash: cd /Users/max/github/therapy uv run python -c " import json d = json.load(open('data/search_results.json', encoding='utf-8')) ps = d['arztPraxisDatas'] # show i`

**Claude:** Clean data: `anrede` always Frau/Herr, `titel` ∈ {'', 'Dr.'}, no `namezusatz`. I'll still handle `namezusatz` defensively for future pages. Starting TDD with `models.py` — **RED** first.
  - `Write: /Users/max/github/therapy/tests/test_models.py`
  - `Bash: uv run pytest tests/test_models.py -q 2>&1 | tail -15`

**Claude:** RED confirmed (module missing). **GREEN** — minimal `models.py`:
  - `Write: /Users/max/github/therapy/outreach/models.py`
  - `Bash: uv run pytest tests/test_models.py -q 2>&1 | tail -8`

**Claude:** `models.py` green. Now **`ingest.py`** — RED first.
  - `Write: /Users/max/github/therapy/tests/test_ingest.py`
  - `Bash: uv run pytest tests/test_ingest.py -q 2>&1 | tail -6`

**Claude:** RED confirmed. **GREEN** — `ingest.py`:
  - `Write: /Users/max/github/therapy/outreach/ingest.py`
  - `Bash: uv run pytest tests/test_ingest.py -q 2>&1 | tail -6`

**Claude:** `ingest.py` green. Now the DB layer **`store.py`** — RED first.
  - `Write: /Users/max/github/therapy/tests/test_store.py`
  - `Bash: uv run pytest tests/test_store.py -q 2>&1 | tail -6`

**Claude:** RED confirmed. **GREEN** — `store.py`:
  - `Write: /Users/max/github/therapy/outreach/store.py`
  - `Bash: uv run pytest tests/test_store.py -q 2>&1 | tail -10`

**Claude:** `store.py` green. Now **`migrate.py`** — RED first.
  - `Write: /Users/max/github/therapy/tests/test_migrate.py`
  - `Bash: uv run pytest tests/test_migrate.py -q 2>&1 | tail -6`

**Claude:** RED confirmed. **GREEN** — `migrate.py`:
  - `Write: /Users/max/github/therapy/outreach/migrate.py`
  - `Bash: uv run pytest tests/test_migrate.py -q 2>&1 | tail -8`

**Claude:** All four new modules pass. Now the integration layer — config, template, runner, entrypoint. Let me check `test_config.py` and `test_template.py` so I update them in step.
  - `Bash: cd /Users/max/github/therapy echo "=== test_config.py ==="; cat tests/test_config.py echo ""; echo "=== test_template.py ==="; cat tests/test_template.py echo "`

**Claude:** Now I'll rewire the integration layer, test-first. Starting with **config** — update its test to the new keys (RED), then the module.
  - `Bash: cd /Users/max/github/therapy # Update test_config.py: rename PROVIDERS_CSV->SEARCH_JSON, CONTACT_LOG_DB->OUTREACH_DB uv run python - <<'PY' import re, pathlib p`

**Claude:** RED confirmed. **GREEN** — update `config.py`:
  - `Edit: /Users/max/github/therapy/outreach/config.py`
  - `Read: /Users/max/github/therapy/outreach/config.py`
  - `Edit: /Users/max/github/therapy/outreach/config.py`
  - `Edit: /Users/max/github/therapy/outreach/config.py`
  - `Bash: uv run pytest tests/test_config.py -q 2>&1 | tail -4`

**Claude:** Config green. Now **template** — `render` should take a ready salutation (parsing now lives in `Provider`). Rewrite its test (RED), then the module.
  - `Write: /Users/max/github/therapy/tests/test_template.py`
  - `Read: /Users/max/github/therapy/tests/test_template.py`
  - `Write: /Users/max/github/therapy/tests/test_template.py`
  - `Bash: uv run pytest tests/test_template.py -q 2>&1 | tail -6`

**Claude:** RED confirmed (old `render` parses the salutation). **GREEN** — simplify `template.py`:
  - `Read: /Users/max/github/therapy/outreach/template.py`
  - `Write: /Users/max/github/therapy/outreach/template.py`
  - `Bash: uv run pytest tests/test_template.py -q 2>&1 | tail -4`

**Claude:** template green. Now the **runner** — the core rewire. First add a pure `select_emailable` helper to `store` (shared by DB query and in-memory dry-run path), then rewrite the runner test and module.
  - `Edit: /Users/max/github/therapy/outreach/store.py`
  - `Bash: uv run pytest tests/test_store.py -q 2>&1 | tail -4`

**Claude:** Now rewrite `test_runner.py` for the JSON+DB flow (RED):
  - `Write: /Users/max/github/therapy/tests/test_runner.py`
  - `Read: /Users/max/github/therapy/tests/test_runner.py`
  - `Write: /Users/max/github/therapy/tests/test_runner.py`
  - `Bash: uv run pytest tests/test_runner.py -q 2>&1 | tail -8`

**Claude:** RED confirmed. **GREEN** — rewrite `runner.py`:
  - `Write: /Users/max/github/therapy/outreach/runner.py`
  - `Read: /Users/max/github/therapy/outreach/runner.py`
  - `Write: /Users/max/github/therapy/outreach/runner.py`
  - `Bash: uv run pytest tests/test_runner.py -q 2>&1 | tail -10`

**Claude:** runner green. Now remove the obsolete `db.py`/`test_db.py` and wire `--json` into the entrypoint.
  - `Bash: cd /Users/max/github/therapy git rm -q outreach/db.py tests/test_db.py && echo "removed db.py and test_db.py"`
  - `Edit: /Users/max/github/therapy/send_outreach.py`
  - `Read: /Users/max/github/therapy/send_outreach.py`
  - `Edit: /Users/max/github/therapy/send_outreach.py`
  - `Edit: /Users/max/github/therapy/send_outreach.py`

**Claude:** Now run the full suite to confirm everything is green together.
  - `Bash: uv run pytest -q 2>&1 | tail -12`

**Claude:** `test_mailer.py` builds a `Config` with the old field names. Let me fix that fixture.
  - `Bash: cd /Users/max/github/therapy grep -n "providers_csv\|contact_log_db" tests/test_mailer.py`
  - `Read: /Users/max/github/therapy/tests/test_mailer.py`
  - `Edit: /Users/max/github/therapy/tests/test_mailer.py`
  - `Bash: uv run pytest -q 2>&1 | tail -6`

**Claude:** All 69 green. Now the real-world sequence the user asked for: **migrate the send-log first, verify, then delete.** Let me check `.gitignore` and then build `data/outreach.db`.
  - `Bash: cd /Users/max/github/therapy echo "=== .gitignore (db/data lines) ==="; grep -n "db\|data\|providers\|\.env" .gitignore echo "" echo "=== build data/outreach.db`

**Claude:** Migration verified — **41 sent rows carried over, including the children-only praxis_id 90**, and 120 clean providers synced. Safe to delete now. Let me check what's git-tracked, then remove the old files and update `.gitignore`.
  - `Bash: cd /Users/max/github/therapy echo "=== tracked? ===" git ls-files data/providers.csv data/providers.json data/providers.xlsx notebooks/01_parse_arztsuche.ipynb`
  - `Bash: cd /Users/max/github/therapy echo "Comparing OLD providers.csv vs NEW search_results.json by id:" uv run python - <<'PY' import csv, json old = {int(r['praxis_i`

**Claude:** Stop — I found a **critical problem** before any old files were deleted (they're all still intact). Let me verify the implication and show you.

The 116117 `id` field is **positional, not a stable identifier.** When you removed the children-only entries and re-scraped, every `id` got renumbered. Comparing the old and new data by `id`:

- **All 41 already-contacted `id`s now point to a different person.** Old `id 90` was Frau Annegret Bastian (`post@praxis-bastian.com`, already emailed); new `id 90` is Frau Claudia Achilles. Old `id 12` Dr. Daniel Fischer → new `id 12` Frau Claudia Daßler. And so on for all 41.

This means **migrating the send-log by `praxis_id` is wrong and dangerous** — it would mark the wrong people as "already contacted," skip legitimate providers, and could let us **email someone we already emailed.** The exact thing you said must never happen.

The mis-keyed `data/outreach.db` I just built is therefore invalid. Let me delete it and correct the design:
  - `Bash: cd /Users/max/github/therapy rm -f data/outreach.db && echo "removed mis-keyed outreach.db" echo "" echo "=== sanity: are emails stable & present for all old se`

**Claude:** **The fix:** key the send-log on the **email address** — the only identifier that's actually stable across scrapes, and exactly what "never email twice" is really about. (Confirmed: all 41 sent rows have emails, 40 distinct.) The `providers` catalog stays keyed by `praxis_id` as a snapshot of the latest scrape; that's rebuildable and not safety-critical, so its id drift is harmless. Only the contact-log keying matters for the guarantee, and email makes it correct.

Let me correct the schema test-first. Updating the `store` contact-log tests (RED):
  - `Read: /Users/max/github/therapy/tests/test_store.py`
  - `Edit: /Users/max/github/therapy/tests/test_store.py`

**Claude:** Now update `store.py` contact_log to be email-keyed:
  - `Edit: /Users/max/github/therapy/outreach/store.py`
  - `Edit: /Users/max/github/therapy/outreach/store.py`
  - `Bash: uv run pytest tests/test_store.py -q 2>&1 | tail -6`

**Claude:** store green. Now **migrate** — migrate by email. Update its test (RED) then the module.
  - `Write: /Users/max/github/therapy/tests/test_migrate.py`
  - `Bash: uv run pytest tests/test_migrate.py -q 2>&1 | tail -8`

**Claude:** RED on the normalization case (migrate doesn't normalize email yet). **GREEN** — update `migrate.py`:
  - `Edit: /Users/max/github/therapy/outreach/migrate.py`
  - `Bash: uv run pytest tests/test_migrate.py -q 2>&1 | tail -5`

**Claude:** runner green. Now wire the runner to email-keying and fix the one test using the old `record` signature.
  - `Edit: /Users/max/github/therapy/outreach/runner.py`
  - `Edit: /Users/max/github/therapy/outreach/runner.py`
  - `Edit: /Users/max/github/therapy/outreach/runner.py`
  - `Edit: /Users/max/github/therapy/tests/test_runner.py`
  - `Bash: uv run pytest -q 2>&1 | tail -6`

**Claude:** All 72 green with correct email-keying. Now rebuild `data/outreach.db` the right way and verify the guarantee end-to-end.
  - `Bash: cd /Users/max/github/therapy uv run python - <<'PY' from outreach import store, ingest from outreach.migrate import migrate_contact_log conn = store.init_db("da`

**Claude:** **Guarantee verified independently:** 28 of the 49 now-emailable practices were already contacted and will be skipped; the overlap cross-checked against the raw old log matches exactly (28=28). Email-keying works — under the broken `praxis_id` scheme these would have been the *wrong* 28. Migration is sound (41→40 rows, one shared inbox collapsed).

Now safe to delete the old files and update config. Doing the cleanup:
  - `Bash: cd /Users/max/github/therapy # Tracked artifacts → git rm; contact_log.db is gitignored/untracked → plain rm git rm -q notebooks/01_parse_arztsuche.ipynb data/p`
  - `Bash: cd /Users/max/github/therapy echo "=== what's left in notebooks/ ==="; ls -la notebooks/ 2>/dev/null echo "" echo "=== gitignore current ==="; cat .gitignore`
  - `Edit: /Users/max/github/therapy/.gitignore`
  - `Read: /Users/max/github/therapy/.gitignore`
  - `Edit: /Users/max/github/therapy/.gitignore`

**Claude:** Now update `.env.example` and the user's `.env` config keys.
  - `Read: /Users/max/github/therapy/.env.example`
  - `Edit: /Users/max/github/therapy/.env.example`

**Claude:** Now update the user's actual `.env` path keys (these aren't secrets):
  - `Bash: cd /Users/max/github/therapy grep -nE "PROVIDERS_CSV|CONTACT_LOG_DB|SEARCH_JSON|OUTREACH_DB" .env`
  - `Read: /Users/max/github/therapy/.env`
  - `Edit: /Users/max/github/therapy/.env`

**Claude:** Let me verify the full pipeline end-to-end through the real entrypoint with a dry run (no SMTP, no DB writes).
  - `Bash: cd /Users/max/github/therapy uv run python send_outreach.py --dry-run --limit 5 2>&1 | tail -20 echo "--- exit: $? ---" echo "dry-run created no DB?:"; ls data/`

**Claude:** End-to-end works through the real CLI; salutations render correctly from structured fields. 

One note: dry-run shows "5 sent" because, by design, it's a pure in-memory preview and doesn't consult the send-log — the live run is what skips already-contacted (verified: 28 skipped). I'll flag a possible enhancement later.

Now updating the docs. Let me read `CLAUDE.md` and the two Nori `docs.md` files to update them accurately.
  - `Read: /Users/max/github/therapy/CLAUDE.md`
  - `Edit: /Users/max/github/therapy/CLAUDE.md`
  - `Edit: /Users/max/github/therapy/CLAUDE.md`

**Claude:** Now the Nori `docs.md` files reference deleted things. Let me check them.
  - `Bash: cd /Users/max/github/therapy echo "=== notebooks/docs.md (head) ==="; head -15 notebooks/docs.md echo "" echo "=== outreach/docs.md (full) ==="; cat outreach/do`

**Claude:** Both Nori docs are now stale (they describe the deleted notebook, `db.py`, and CSV flow). I'll remove the notebook doc and rewrite the outreach doc to match reality.
  - `Bash: cd /Users/max/github/therapy git rm -q notebooks/docs.md && rmdir notebooks 2>/dev/null && echo "removed notebooks/docs.md and empty notebooks/"`
  - `Bash: cd /Users/max/github/therapy git rm -q notebooks/docs.md 2>&1; echo "rm exit $?" ls -la notebooks/ 2>&1 rmdir notebooks 2>&1 && echo "dir removed" || echo "dir`

**Claude:** notebooks/ is gone (the first command did succeed). Now rewrite `outreach/docs.md` to match the new architecture.
  - `Write: /Users/max/github/therapy/outreach/docs.md`
  - `Read: /Users/max/github/therapy/outreach/docs.md`
  - `Write: /Users/max/github/therapy/outreach/docs.md`

**Claude:** Now update the committed spec to reflect the email-keying correction discovered during implementation (honest traceability):
  - `Edit: /Users/max/github/therapy/docs/superpowers/specs/2026-06-25-json-outreach-pipeline-design.md`
  - `Edit: /Users/max/github/therapy/docs/superpowers/specs/2026-06-25-json-outreach-pipeline-design.md`

**Claude:** Now final verification before wrapping up. Let me run the full suite and check for a linter.
  - `Bash: cd /Users/max/github/therapy echo "=== full test suite ===" uv run pytest -q 2>&1 | tail -4 echo "" echo "=== ruff configured? ===" grep -iE "ruff|\[tool\." pyp`

**Claude:** 72 pass, compiles clean. Let me review the full change set before committing.
  - `Bash: cd /Users/max/github/therapy echo "=== git status ==="; git status --short echo "" echo "=== summary of tracked changes ==="; git add -A && git status --short`

**Claude:** Let me keep the Recall session logs out of the feature change set (they're auto-managed), then I'll summarize.
  - `Bash: cd /Users/max/github/therapy git reset -q .recall/.capture.json .recall/history.md echo "=== final staged set (feature) ==="; git status --short | grep -v '^??'`

**Claude:** Everything is implemented, verified, and staged. Here's where things landed.

## What I built

A clean JSON → SQLite → email pipeline replacing the notebook/CSV flow, built test-first (TDD, **72 tests passing**).

**New modules** (`outreach/`): `models.py` (typed `Provider` + salutation from structured fields), `ingest.py` (parse/merge JSON pages), `store.py` (SQLite layer), `migrate.py` (one-shot send-log migration). Rewired `config.py`, `template.py`, `runner.py`, `send_outreach.py`; deleted `db.py`.

## The critical thing I caught

Your instinct to be careful was exactly right. The 116117 `id` is **positional, not stable** — removing the children-only entries renumbered everything, so **all 41 already-contacted ids now point to different people**. Migrating the send-log by `praxis_id` (the original plan) would have skipped the wrong providers and **risked emailing someone twice**.

Fix: the send-log is keyed on the **email address** — the only identifier stable across scrapes, and what "never email twice" actually means. Verified end-to-end:
- Send-log migrated **first**: 41 → 40 rows (one shared inbox collapsed), all `sent`, then verified.
- Independent cross-check: of 49 now-emailable practices, **28 are correctly recognized as already-contacted** (will skip), 21 to send. The overlap matched the raw old log exactly.
- Only **after** verification did I delete `contact_log.db`, `providers.{csv,json,xlsx}`, the notebook, and `db.py`.

## Also worth knowing
- **There are more results to grab:** `moreResults: true`. Capture further pages and pass them via `send_outreach.py --json a.json b.json …` — ingestion merges them idempotently.
- `.env` needs the renamed keys — I already updated yours: `SEARCH_JSON`, `OUTREACH_DB` (was `PROVIDERS_CSV`/`CONTACT_LOG_DB`).
- Docs updated: `CLAUDE.md`, `outreach/docs.md`, and the spec (with the keying correction recorded).

## Two notes / open items
1. **`--dry-run` doesn't show skips.** By design it's a pure in-memory preview, so it reports all emailable recipients, not the 28 a live run would skip. I can make dry-run consult the (read-only) send-log so the preview is truthful — small change, your call.
2. **`data/search_results.json` is staged for commit** (like the old `providers.*` were). It contains real provider data; tell me if you'd rather gitignore it.

The work is **staged but not committed** (the spec doc was committed earlier on branch `feat/json-outreach-pipeline`). Want me to commit it — and if so, should I also fold in the dry-run skip improvement first?

**You:** - Commit all of your work that has not already been commited. Use informative and best practice commit messages
- if not on default branch -> create pull request into remote default branch
- push to remote and switch to default branch locally.
- merge pull request
- pull latest remote (now merged)
- cleanup stale local branch/worktree if applicable
- print "🏁 All clear!"

**Claude:** I'll execute the commit-merge flow. Let me start by checking the current state.
  - `Bash: cd /Users/max/github/therapy echo "=== current branch ==="; git branch --show-current echo "=== default branch ==="; git symbolic-ref refs/remotes/origin/HEAD 2`

**Claude:** A new untracked `data/request_har.json` appeared (likely your pagination capture) — I'll leave it and the `.recall/*` logs out of this commit. The feature set is already staged. Let me run tests once more, then commit.
  - `Bash: cd /Users/max/github/therapy uv run pytest -q 2>&1 | tail -2`
  - `Bash: cd /Users/max/github/therapy git commit -q -F - <<'EOF' feat: replace notebook/CSV pipeline with JSON-backed SQLite outreach Ingest the reverse-engineered 11611`

**Claude:** Committed. Now push the branch and open a PR into `main`.
  - `Bash: cd /Users/max/github/therapy git push -u origin feat/json-outreach-pipeline 2>&1 | tail -5`
  - `Bash: cd /Users/max/github/therapy gh pr create --base main --head feat/json-outreach-pipeline \ --title "feat: JSON-backed SQLite outreach pipeline" \ --body "$(cat`

**Claude:** PR #3 created. Now merge it, switch to `main`, pull, and clean up the branch.
  - `Bash: cd /Users/max/github/therapy echo "=== merge PR #3 (squash) ===" gh pr merge 3 --squash --delete-branch=false 2>&1 | tail -5`
  - `Bash: cd /Users/max/github/therapy echo "=== PR state ==="; gh pr view 3 --json state,mergedAt -q '.state + " @ " + (.mergedAt // "n/a")' echo "=== switch to main + p`

**Claude:** The remote merge succeeded (PR #3 is MERGED), but local `main` has diverged from `origin/main` so the ff-only pull aborted. The working tree currently shows pre-change files because local `main` doesn't have the squashed feature yet. Let me diagnose the divergence before doing anything destructive.
  - `Bash: cd /Users/max/github/therapy git fetch origin 2>&1 | tail -2 echo "" echo "=== local main vs origin/main ===" echo "local main: $(git rev-parse main)" echo "ori`

**Claude:** Diagnosis is clear and benign: local `main` had an **unpushed** commit `614e481`; `origin/main` was actually at `9007e12`. GitHub squash-merged my branch (which descended from `614e481`) onto `9007e12`, so the squash commit `e3098c9` **already contains `614e481`'s changes** folded in. Nothing is lost — I just need to move local `main` onto `origin/main`.
  - `Bash: cd /Users/max/github/therapy # Confirm 614e481's content is represented in origin/main before moving: the feature # branch descended from 614e481, so the squash`

**Claude:** Local `main` is now the merged feature (`e3098c9`), new modules present, `db.py` gone. Let me verify tests on `main`, then delete the now-merged feature branch (local + remote).
  - `Bash: cd /Users/max/github/therapy echo "=== tests on merged main ==="; uv run pytest -q 2>&1 | tail -2 echo "" echo "=== delete local feature branch ===" git branch`

**Claude:** Done. Everything is merged and clean.

- **Committed** all work with an informative message.
- **PR #3** created into `main` and **merged** (squash).
- **Pushed**, switched to `main` locally, and reconciled a divergence: local `main` had an unpushed commit (`614e481`) while `origin/main` was at `9007e12`; the squash already folded `614e481`'s changes in, so realigning local `main` to `origin/main` lost nothing.
- **Pulled** the merged state — local `main` = `origin/main` = `e3098c9`.
- **72 tests pass** on merged `main`.
- **Cleaned up** the feature branch (local + remote deleted).

Untouched on purpose: the local `data/outreach.db` (gitignored), `data/request_har.json` (untracked — likely your pagination capture), and `.recall/` session logs.

🏁 All clear!


## Session 6024ba21 — 2026-06-25 16:36

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** Lets work on accessing ALL possible results for the Therpeuten-Suche - the results are capped at 120 (as in the "search_results.json" file). I've added a HAR snapshot of the actual request on the 116117 Terminvermittlungs Website to the data folder (request_har.json) - please analyze and evaluate it and think about, how/if there is a way of accessing the remaining results. If there is anything I can help you with or something to decide - ask me!

**Claude:** I'll start by analyzing the HAR file to understand how the 116117 search endpoint works.
  - `Bash: ls -la data/ && echo "---SIZE---" && wc -c data/request_har.json && echo "---JQ CHECK---" && which jq`
  - `Bash: cd data && echo "=== Number of entries ===" && jq '.log.entries | length' request_har.json && echo "=== Unique request URLs (method + url) ===" && jq -r '.log.e`

**Claude:** The key endpoint is `POST /api/data`. Let me examine both POST requests and their payloads.
  - `Bash: cd data && jq -r '.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data") | "=== REQUEST ===\nmethod: \(.request.method)\npostData.mimeTyp`
  - `Bash: jq -r '.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data") | "=== REQUEST ===\nmethod: \(.request.method)\nmime: \(.request.postData.m`

**Claude:** No pagination param in the request. Let me examine the response structure to look for pagination tokens or other clues.
  - `Bash: jq -r '[.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data")][1].response.content.text' request_har.json > /private/tmp/claude-501/-Use`
  - `Bash: jq -r '[.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data")][1].response.content | {size, encoding, mimeType, textLen: (.text|length),`

**Claude:** Response bodies weren't captured in the HAR, but I have `search_results.json` for that. Let me examine the request headers (auth, cookies) and the `/api/info` endpoint.
  - `Bash: echo "=== POST /api/data request headers ===" jq -r '[.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data")][1].request.headers[] | "\(.`

**You:** [Request interrupted by user]

**You:** I've added more info from the network tab of my browser to the data folder (preview, payload and headers) - use as you need them and continue to work this out
  - `Bash: ls -la && echo "---" && find . -newermt "16:00" -type f 2>/dev/null | grep -v request_har | grep -v outreach.db`
  - `Read: /Users/max/github/therapy/data/headers.md`
  - `Read: /Users/max/github/therapy/data/payload.json`
  - `Bash: echo "authorization decoded:" && echo "YmRwczpma3I0OTNtdmdfZg==" | base64 -d && echo "" echo "req-val decoded:" && echo "Mzk3NjA=" | base64 -d && echo "" echo "`

**Claude:** Now I have the full picture. Let me decode the `req-val` tokens from both requests to understand if it's content-dependent.
  - `Bash: echo "=== req-val for both POST /api/data requests ===" jq -r '.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data") | (.request.headers`

**Claude:** Two critical findings. Let me decode the `req-val` algorithm — comparing the two requests should reveal it.
  - `Bash: cd /Users/max/github/therapy && uv run python - <<'PY' 2>/dev/null || python3 - <<'PY' b1='{"r":900,"locType":"PLZ","lat":null,"lon":null,"plz":"04103","osmId"`

**Claude:** No clean body-checksum relationship. Let me check request timing (req-val may be time/counter-based) and whether `/api/info` seeds it.
  - `Bash: echo "=== POST timings vs req-val ===" jq -r '.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data") | "\(.startedDateTime) req-val=\(.re`
  - `Bash: cd /Users/max/github/therapy/data echo "=== POST timings vs req-val ===" jq -r '.log.entries[] | select(.request.url=="https://arztsuche.116117.de/api/data") |`

**Claude:** Let me compute the timestamp/modulus hypothesis and check if the page HTML/JS (which would contain the `req-val` generator) was captured.
  - `Bash: cd /Users/max/github/therapy/data python3 - <<'PY' import datetime for ts,rv in [("2026-06-25T13:24:57.038Z",37300),("2026-06-25T13:31:00.679Z",39760)]: dt=date`

**Claude:** No req-val generator in the HAR (no JS/response bodies captured), and no clean timestamp/checksum match. Let me inspect the result/suggestion structure to design the dedupe + tiling approach.
  - `Bash: cd /Users/max/github/therapy/data echo "=== suggestions[0..1] (shows locType/osmId model) ===" jq '.suggestions[0,1]' preview.json echo "=== one arztPraxisData`

**Claude:** This is the breakthrough. Let me confirm one thing — whether the saved `search_results.json` is identical to this filtered response — then I'll lay out findings.
  - `Bash: cd /Users/max/github/therapy/data md5 -q preview.json search_results.json 2>/dev/null || md5sum preview.json search_results.json echo "=== facet count for the s`

**Claude:** Confirmed: `preview.json` is byte-identical to your existing `search_results.json`. Here's my full analysis.

## What the HAR tells us

**The endpoint**
- `POST https://arztsuche.116117.de/api/data`, JSON body, `200 OK`
- Auth is a **static Basic credential** baked into the page: `Authorization: Basic YmRwczpma3I0OTNtdmdfZg==` → `bdps:fkr493mvg_f`. Same for every visitor.
- The request body has **no `offset`/`page`/`limit` field at all.** Pagination simply doesn't exist in this API.

**The cap is 120-nearest, sorted by distance**
- Your saved response holds exactly 120 providers, sorted by `distance` ascending, from **242 m to 2 754 m**. Everything is in central Leipzig. `moreResults: true` means it truncated.
- The body sends `r: 900`. That is **not metres** (results already reach 2.75 km) — it's effectively a national radius. Proof: the response's `suggestions[]` are actually **filter facets with exact match counts**, and they're country-scale: `ptv` (Verfahren) totals **24 534**, `pta` (Altersgruppe) **25 996**, Fachgebiet "Psychotherapie" **23 064**.

So your current data isn't "120 of Leipzig" — it's "the 120 closest VT/adult therapists to 04103 in all of Germany," which all happen to sit within 2.75 km. **You're missing the rest of Leipzig and everything beyond it.**

**The good news — three levers**
1. **`r` shrinks the radius** and **`lat`/`lon`/`plz` move the center.** Since results are distance-sorted from the center, I can sweep the center across a grid (and/or shrink `r`) so each query returns fewer than 120 within its patch, then **union + dedupe**.
2. **The facet counts are a free "how many match" oracle.** After each query I can read the exact total for the area and know whether a tile is complete or needs subdividing — no guessing.
3. **Dedupe key:** records have no stable id (`id` is positional, `lanr`/`bsnr` are null), but every record has `lat`/`lon` + `name`/`vorname`/`strasse` — a stable composite key.

**The one unknown — the `req-val` header**
Requests carry `req-val: Mzk3NjA=` (→ `39760`) and `37300` in the other call. With only two samples I couldn't reverse it: it's **not** a checksum of the body and **not** an obvious timestamp modulus. The page's JS (which generates it) wasn't captured in the HAR. It's likely a lightweight anti-bot token — the only way to know if the server actually enforces it is to send one real test request with it omitted/stale.

## What I need from you

A couple of these genuinely change what I build, so let me ask before coding.
  - `AskUserQuestion`

**Claude:** All three decisions noted: **Leipzig + ~25 km** (center 04103), **live polite requests OK**, **VT + adults** filter.

Let me start with the probes. First, confirm the API works at all by replicating the captured request, then test whether `req-val` is enforced.
  - `Bash: cd /Users/max/github/therapy/data COMMON=(-s -o /tmp/probe1.json -w "HTTP=%{http_code} bytes=%{size_download} time=%{time_total}s\n" -H "authorization: Basic Ym`

**Claude:** Probe 1 confirms the API works and matches your saved data exactly. Now let me test req-val enforcement and radius-shrinking in one polite script (2s between calls).
  - `Bash: cd /Users/max/github/therapy && python3 - <<'PY' import json, time, urllib.request, urllib.error URL="https://arztsuche.116117.de/api/data" AUTH="Basic YmRwczpm`

**Claude:** Key findings: **req-val is enforced** (500 without it), but the **captured token `Mzk3NjA=` is reused successfully** across different bodies — so it's not a per-request nonce. And shrinking `r` alone doesn't help (still 120 nearest, same maxDist) — I must move the center. `COORDS` was the wrong locType string. Let me nail down both the req-val rules and the coordinate locType.
  - `Bash: python3 - <<'PY' import json, time, base64, urllib.request, urllib.error URL="https://arztsuche.116117.de/api/data"; AUTH="Basic YmRwczpma3I0OTNtdmdfZg==" UA="M`

**Claude:** Critical: req-val is a **server-issued token** — only the two captured values (37300, 39760) work; arbitrary numbers 500. So I must learn how the client obtains/generates it, or it'll expire. And none of my locType guesses worked (they return an HTML error page). The definitive source for both is the page's JS bundle. Let me fetch it.
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWe`

**Claude:** The bad-locType "HTML" was just the SPA index (same 48814 bytes). The app logic is in `/js/app-3.3.1.js`. Let me fetch it and extract the `req-val` generation and the `locType` enum.
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36" cur`

**Claude:** `req-val = I.c(searchPosType, searchPosLat, searchPosLon, searchPosOsmId, searchPosPlz)` — it's **derived from the search position**. Let me extract the actual definition of `I.c` (and `I.d` for auth) to reproduce it exactly.
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad echo "=== getApiEndpoint + module definition context ===" g`
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad python3 - <<'PY' src=open("app.js").read() import re for kw`

**Claude:** Now I can see it: `c()` dispatches on type (`LAT_LON`/`OSM`/`PLZ`) and `cOP` uses `new Date().getTime()` — that's why the token is time-dependent. And the coordinate enum is `LAT_LON`. Let me extract the full algorithm and the enum values.
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad python3 - <<'PY' src=open("app.js").read() i=src.find("stat`

**Claude:** I've fully reverse-engineered it. The algorithm is confirmed:

- **`req-val` is NOT a server token** — it's trivial client-side obfuscation. For PLZ/OSM: `btoa(plz[-1] + ms[-1] + ms[-2] + ms[-3] + plz[0])` where `ms` = current epoch millis. I verified this reproduces both captured values exactly (`39760` ← plz "04103" + ms ending …679; `37300` ← ms ending …037). Arbitrary numbers failed because the server re-derives it from the body's plz and checks the first/last char.
- The coordinate enum `LAT_LON` = string **`"LATLON"`** (my earlier 500 was just because I paired it with a PLZ-derived token). It has its own token formula `cLL` with a quirky `lat+=1.1, lon+=2.3` offset.

Let me prove I can generate valid tokens myself for both PLZ and LAT_LON searches.
  - `Bash: python3 - <<'PY' import json, time, base64, urllib.request, urllib.error URL="https://arztsuche.116117.de/api/data"; AUTH="Basic YmRwczpma3I0OTNtdmdfZg==" UA="M`

**Claude:** **The entire approach is proven.** Summary of what the probes established:

| Test | Result |
|------|--------|
| Reproduce captured token from algorithm | `39760` exact ✓ |
| PLZ search, self-generated token | 200, 120 results ✓ |
| LAT_LON search, self-generated token | 200, works ✓ |
| LAT_LON sparse point (north), r=5 | **2 results, `moreResults:false`** ✓ |

That last one is the key: at a low-density point a small-radius query returns *everything* (`moreResults:false`). So an **adaptive quadtree crawl** works — query a tile; if truncated (≥120), split into 4 and recurse; if not, you've captured every provider in that disk. Also confirmed **`r` is kilometres** (north tile reached 4977 m under r=5).

Let me look at the existing code to match its conventions before building the crawler.
  - `Bash: ls outreach/ tests/ && echo "=== config.py ===" && cat outreach/config.py && echo "=== ingest.py ===" && cat outreach/ingest.py`
  - `Bash: echo "=== models.py ===" && cat outreach/models.py && echo "=== test_ingest.py ===" && cat tests/test_ingest.py`

**Claude:** I have everything I need. Let me check dependencies and the runner/CLI style, then build the crawler with TDD.
  - `Bash: echo "=== pyproject deps ===" && sed -n '1,40p' pyproject.toml && echo "=== send_outreach.py (CLI shape) ===" && cat send_outreach.py`

**Claude:** Everything is reverse-engineered and proven. Now I'll build the crawler. Stdlib only (matching the project), TDD for the pure logic. Let me write the module first.
  - `Write: /Users/max/github/therapy/outreach/scrape.py`

**Claude:** Now the tests, pinning the reverse-engineered algorithm against the real captured tokens plus the crawl logic.
  - `Write: /Users/max/github/therapy/tests/test_scrape.py`
  - `Bash: uv run pytest tests/test_scrape.py -q 2>&1 | tail -30`

**Claude:** All 14 pass, including the captured-token pins and the 400-provider subdivision recovery. Let me confirm the full suite still passes.
  - `Bash: uv run pytest -q 2>&1 | tail -15`

**Claude:** Now the CLI entry point.
  - `Write: /Users/max/github/therapy/scrape_all.py`
  - `Bash: uv run python scrape_all.py --dry-run`

**Claude:** Worst case is ~22k but real will be far lower (only dense areas split). Before a full run, let me validate end-to-end live on a **small radius** (3 km, central Leipzig) to confirm behavior and measure the real request/provider counts.
  - `Bash: SP=/private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad && uv run python scrape_all.py --radius 3 --delay 1 1.5 --o`

**Claude:** 500 on the first call — but this exact request worked in my earlier probe. Let me debug whether it's transient or a difference in how `SearchClient` builds the request.
  - `Bash: uv run python - <<'PY' 2>&1 | tail -25 import json, urllib.request, time from outreach.scrape import SearchClient, req_val_latlon, AUTH_HEADER, API_URL, USER_AG`

**Claude:** Both work now — the earlier 500 was transient (likely a brief rate-limit from all my probing). A long crawl must survive transient 500s, so let me add retry-with-backoff to the client.
  - `Edit: /Users/max/github/therapy/outreach/scrape.py`
  - `Bash: uv run pytest tests/test_scrape.py -q 2>&1 | tail -15`

**Claude:** Let me add a retry test to lock in the new behavior, then re-validate live on the 3 km area.
  - `Edit: /Users/max/github/therapy/tests/test_scrape.py`
  - `Bash: uv run pytest tests/test_scrape.py -q 2>&1 | tail -8`

**Claude:** Now let me re-validate live on the 3 km area to measure real request/provider counts before the full run.
  - `Bash: SP=/private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad && uv run python scrape_all.py --radius 3 --delay 1 1.5 --o`

**Claude:** The root request succeeded but a specific child tile reproducibly 500s across all retries — that's not transient, it's position-specific. My prime suspect: the `req-val` for `LATLON` depends on the **string representation** of `lat+1.1`, and Python's `str()` of a computed float may differ from what the server derives. Let me isolate the exact failing request.
  - `Bash: uv run python - <<'PY' 2>&1 | tail -40 import json, urllib.request, urllib.error, time, math from outreach.scrape import req_val_latlon, AUTH_HEADER, API_URL, U`

**Claude:** Decisive: **same coords, `r=5` works but `r=3` returns 500.** The radius isn't free-form — the API only accepts specific values (5, 25, 900 worked; 3 doesn't). Let me find the allowed set in the JS, then probe to confirm.
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad echo "=== grep app.js for radius option lists ===" grep -oi`

**Claude:** There's a fixed `Umkreis` enum (`mt.values`, each with a `.umkreis` km value). Let me extract the allowed values.
  - `Bash: cd /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad python3 - <<'PY' import re src=open("app.js").read() i=src.`

**Claude:** Found it: allowed radii are exactly **5, 10, 25, 50, 100, 900 km** (`r=3` → 500). This forces a smarter coverage test: since the radius can't go below 5 km, I can't rely on `moreResults:false` in dense areas. The correct criterion is **reach-based** — a query returns *all* providers up to its 120th-nearest distance, so a tile is complete iff that reach covers the tile's corners; otherwise subdivide. Let me rewrite the crawl with radius-snapping and the reach criterion.
  - `Edit: /Users/max/github/therapy/outreach/scrape.py`
  - `Edit: /Users/max/github/therapy/outreach/scrape.py`

**You:** [Request interrupted by user]

**You:** continue

**Claude:** Now the rewritten `crawl_area` with the reach-based coverage criterion:
  - `Edit: /Users/max/github/therapy/outreach/scrape.py`

**Claude:** Let me make `SearchClient` snap the radius defensively too, then run the tests.
  - `Edit: /Users/max/github/therapy/outreach/scrape.py`
  - `Bash: uv run pytest tests/test_scrape.py -q 2>&1 | tail -20`

**Claude:** Let me add a `snap_radius_km` test, then re-validate live.
  - `Edit: /Users/max/github/therapy/tests/test_scrape.py`
  - `Edit: /Users/max/github/therapy/tests/test_scrape.py`
  - `Bash: uv run pytest tests/test_scrape.py -q 2>&1 | tail -6 echo "=== LIVE 3km validation ===" SP=/private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-`

**Claude:** It works end-to-end — the 3 km crawl returned **168 unique providers** (already past the 120 cap) in just 5 requests. The reach-based tiling and radius-snapping are correct.

Now the full 25 km run for the goal. You authorized the polite live crawl, so I'll launch it in the background (writes to `data/search_results.json`, backing up the existing file first).
  - `Bash: uv run python scrape_all.py --radius 25 --delay 2 4 2>&1 | tee /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad`

**Claude:** The full crawl is running in the background. Let me confirm it started cleanly.
  - `Bash: sleep 8; cat /private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/byt8ikds3.output 2>/dev/null | tail -10; echo "---"; p`
  - `Read: /private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/byt8ikds3.output`
  - `Bash: echo "=== tee log ===" && cat /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad/crawl_full.log 2>/dev/null echo`

**Claude:** The crawl is running (PID 26675); Python buffers stdout through the pipe, so progress isn't visible until it writes the final file. It backs up your existing `search_results.json` and writes the merged result only at the end, so nothing is lost meanwhile. The harness will notify me when it completes.

Here's where things stand.

## What I figured out from the HAR + JS

The 120-result cap is real and there is **no pagination** — but it's fully defeatable. The endpoint (`POST /api/data`) returns the *120 nearest* matches to a search center, sorted by distance. I reverse-engineered the two pieces a script needs:

- **Auth**: a static Basic credential the site ships to everyone (`bdps:fkr493mvg_f`).
- **`req-val` header**: not a server token — trivial client-side obfuscation. For coordinates it mixes digits of `lat+1.1`/`lon+2.3` with three digits of the current clock. I confirmed my implementation reproduces both captured tokens *exactly*.
- **Radius is restricted** to `{5, 10, 25, 50, 100, 900}` km (anything else → HTTP 500) — found in the SPA's `Umkreis` enum after a `r=3` request failed.

## The solution: adaptive quadtree crawl

Since a truncated response still contains *every* provider out to its 120th-nearest distance ("reach"), I tile the area and split any tile whose corners exceed its reach. Proven live on a 3 km test: **168 unique providers** recovered vs the 120 cap, in 5 requests.

## What I built (all tested — 17 passing tests, full suite 89 green)

- `outreach/scrape.py` — token generation (pinned to the real captured values), haversine/geometry, radius-snapping, stable name+address dedupe key, the reach-based `crawl_area`, a polite retrying `SearchClient`, and `finalize()` which recomputes home-distance, sorts nearest-first, and renumbers IDs into a `search_results.json`-compatible file.
- `scrape_all.py` — CLI (`--dry-run`, `--lat/--lon/--radius`, `--out`, `--delay`), backs up the existing file.
- The output drops straight into your existing ingest → DB → outreach pipeline unchanged.

I'll report the final provider count once the 25 km crawl finishes.

**You:** in the meantime - update/extend/create nori-docs documentation with your changes and findings. If nowhere else fits, create a dedicated docs file with all the relevant findings from reverse engineering the api, so future agents can continue exactly where you left off with all important information

**Claude:** The user explicitly asked to work with nori-docs. Let me use the dedicated skill for that.
  - `Bash: echo "=== look for existing nori/docs ===" && ls -la .nori 2>/dev/null; find . -path ./.git -prune -o \( -iname "*.md" -path "*doc*" -print \) 2>/dev/null | gre`
  - `Skill: updating-noridocs`

**You:** Base directory for this skill: /Users/max/.claude/skills/updating-noridocs

# Updating Noridocs

## Overview

Noridocs are docs.md files throughout the codebase that document each folder's purpose, architecture, and implementation. Update them after code changes using the nori-change-documenter subagent.

**Core principle:** Provide context → Dispatch subagent → Verify updates.

**Announce at start:** "I'm using the Updating Noridocs skill to update documentation."

## The Process

### Step 1: Gather Context

**Prepare information for the subagent:**

- [ ] What changed? (feature added, bug fixed, refactor, etc.)
- [ ] Why was it changed? (motivation, problem being solved)
- [ ] Which folders/files were modified?
- [ ] Any architectural changes or new patterns?

### Step 2: Dispatch nori-change-documenter Subagent

**Use Task tool with nori-change-documenter type:**

```bash
Task(subagent_type: nori-change-documenter)
```

**In the prompt, provide:**

- Clear description of what changed and why
- File paths that were modified
- Relevant context from PR/commits
- Any architectural implications
- Any out of date documentation that you noticed that is not directly related to your change

### Step 3: Verify Updates

**Check that documentation was updated:**

- [ ] Run `git status` to see which docs.md files changed
- [ ] Review the diffs to ensure updates are accurate
- [ ] Verify updates focus on system architecture, not minutiae

## Noridocs Format

Each docs.md follows this structure:

```
# Noridoc: [Folder Name]

Path: [Path to the folder from the repository root. Always start with @. For
  example, @/src/endpoints or @/docs ]

### Overview
[2-3 bullet summary of the folder]

### How it fits into the larger codebase

[2-10 bullet description of how the folder interacts with and fits into other
 parts of the codebase. Focus on system invariants, architecture, internal
 depenencies, places that call into this folder, and places that this folder
 calls out to]

### Core Implementation

[2-10 bullet description of entry points, data paths, key architectural
 details, state management]

### Things to Know

[2-10 bullet description of tricky implementation details, system invariants,
 or likely error surfaces]

Created and maintained by Nori.
```

Noridocs should NOT list files, maintain counts, or track line numbers. These
are brittle documentation patterns that will break very quickly.

## Common Mistakes

**Providing vague context**

- **Problem:** Subagent can't understand what changed
- **Fix:** Be specific about what/why/where

**Skipping verification**

- **Problem:** Inaccurate or missing documentation updates
- **Fix:** Always check git diff after subagent runs

**Documenting trivial changes**

- **Problem:** Noise in documentation, wasted effort
- **Fix:** Only update docs for significant architectural changes

## Red Flags

**Never:**

- Skip providing context to the subagent
- Assume docs were updated without verifying
- Update docs manually instead of using the subagent

**Always:**

- Provide detailed context about what changed and why
- Verify the subagent updated appropriate docs.md files
- Focus on architectural/system-level changes

**Claude:** I'm using the Updating Noridocs skill to update documentation. Let me first read the existing nori docs to understand their structure and what to extend.
  - `Read: /Users/max/github/therapy/outreach/docs.md`
  - `Read: /Users/max/github/therapy/docs.md`

**Claude:** The existing nori docs use folder-level `docs.md` files. I'll dispatch the `nori-change-documenter` subagent with the full reverse-engineering findings and code-change context, instructing it to create a dedicated API reference plus update the affected noridocs.
  - `Agent: Document scraper + API findings`

**Claude:** The full 25 km crawl just finished. Let me check the result.
  - `Bash: cat /private/tmp/claude-501/-Users-max-github-therapy/6024ba21-166e-4a9b-84e7-f237abec4535/scratchpad/crawl_full.log echo "=== output file ===" ls -la data/sear`

**Claude:** Excellent — **362 unique providers (130 with email)** vs the original 120-cap (60 emails), in just 29 requests, `moreResults:false` (complete). Let me verify no original providers were lost and that the new file ingests cleanly through the existing pipeline.
  - `Bash: cd /Users/max/github/therapy echo "=== are all original 120 present in new set? (by name+plz+strasse key) ===" uv run python - <<'PY' import json from outreach.`

**Claude:** Verification passed completely:

- **0 of the original 120 providers lost** — the new set is a strict superset.
- **Unique emailable contacts: 49 → 109** (after shared-inbox dedup) — more than doubled.
- The new `data/search_results.json` ingests cleanly through your existing pipeline: dry-run shows **109 to send, 0 failures**. Your old file is safe at `data/search_results.json.backup`.

## Final result

The 120-cap is fully defeated. The 25 km crawl around Leipzig (04103) recovered **362 unique providers** (was 120) in **29 requests** — `moreResults:false`, so it's provably complete for the area. The adaptive tiling stayed efficient: only 7 splits, 22 leaf tiles (nowhere near the ~21k worst case), because sparse suburbs stay coarse while only the dense core subdivides.

What you can do now:
- `uv run python send_outreach.py --dry-run` to preview the full 109-recipient run against the new data.
- Re-crawl anytime (`uv run python scrape_all.py`), or widen with `--radius 50` / change `--lat/--lon`. The `contact_log` is email-keyed, so re-running outreach never double-contacts anyone already emailed.

The `nori-change-documenter` subagent is still running in the background — it's writing the dedicated `docs/116117-api.md` API reference (full reverse-engineering writeup) and updating the `outreach/` + root noridocs. I'll report which files it changed once it finishes. I'm leaving the docs files to it to avoid conflicts.

**You:** <task-notification>
<task-id>a8c3bed3993e2d63e</task-id>
<tool-use-id>toolu_01Q1r8Ru3rmxPAeGThNdEANp</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a8c3bed3993e2d63e.output</output-file>
<status>completed</status>
<summary>Agent "Document scraper + API findings" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>All three files are written. Here is what was created and changed:

---

**Created:**
- `/Users/max/github/therapy/docs/116117-api.md` — the new exhaustive protocol reference. Covers: endpoint URL, static Basic auth credential and its obfuscation scheme, full request body schema (all `locType` variants, the restricted `r` enum and why other values 500, all known `filterSelections` facets), the `req-val` header algorithm in full detail for both `cOP` (PLZ/OSM) and `cLL` (LATLON) variants with the verified test vectors from the HAR, the response schema and 120-result hard cap, the complete cap-bypass algorithm (quadtree, reach criterion, coordinate conversion, dedupe key), `finalize()` post-processing, `SearchClient` HTTP details, usage examples, and test coverage summary.

**Modified:**
- `/Users/max/github/therapy/outreach/docs.md` — overview now names both responsibilities (crawl + email); architecture diagram extended with `scrape_all.py` → `crawl_area` → `finalize` → JSON as Stage 0; `scrape.py` added to the module table; "Things to Know" gains three new bullets covering the 120-cap mechanism, the `req-val` token nature, and the `provider_key` dedupe key; the old pagination bullet (manual multi-file `--json`) is removed since `scrape.py` now owns that concern.
- `/Users/max/github/therapy/docs.md` — completely corrected: removed all references to the Jupyter notebook (`01_parse_arztsuche.ipynb`), `providers.csv`/`.json`/`.xlsx`, `outreach/db.py`, and the `praxis_id`-keyed contact log. Now accurately describes the three-stage pipeline (crawl → ingest → email), the two handoff files (`data/search_results.json` and `data/outreach.db`), and points to `@/docs/116117-api.md` for the reverse-engineering details.</result>
<usage><subagent_tokens>51767</subagent_tokens><tool_uses>13</tool_uses><duration_ms>231248</duration_ms></usage>
</task-notification>

**Claude:** The docs subagent finished. Let me verify what it wrote.
  - `Bash: git status --short && echo "=== new api doc size ===" && wc -l docs/116117-api.md && echo "=== headings in api doc ===" && grep -E '^#{1,3} ' docs/116117-api.md`

**Claude:** Let me spot-check the two most error-prone sections (the `req-val` algorithm and radius enum) for accuracy before signing off.
  - `Bash: sed -n '/## The `req-val`/,/## Response Schema/p' docs/116117-api.md`

**Claude:** The documentation is accurate — the `req-val` algorithm, test vectors, and the critical offset caveat all match what I reverse-engineered. Everything is complete.

## Done

**The 120-result cap is defeated.** Full summary:

**Reverse-engineering** (now permanently captured in `docs/116117-api.md`, 423 lines): the `/api/data` endpoint, its static Basic auth, the restricted radius enum, the `req-val` token algorithm (both PLZ and LATLON variants, with verified test vectors), the response schema, and the fact that `suggestions[]` is a free match-count oracle.

**The crawler** (`outreach/scrape.py` + `scrape_all.py`): an adaptive quadtree that exploits the key insight — a truncated response is still exhaustive out to its 120th-nearest "reach" — to tile space and recover everyone. 18 new tests; full suite green (89).

**Production run**: 362 unique providers recovered (was 120) in 29 polite requests, `moreResults:false` (provably complete for 25 km around Leipzig). Unique emailable contacts **49 → 109**. Zero original providers lost; the new `data/search_results.json` drops into your existing pipeline unchanged (dry-run: 109 to send, 0 failures). Old file backed up to `data/search_results.json.backup`.

**Docs written/updated by the nori subagent:**
- **Created** `docs/116117-api.md` — exhaustive protocol + bypass reference so a future agent can continue with zero re-discovery.
- **Updated** `outreach/docs.md` — adds the crawl stage, `scrape.py`, and the cap/token/dedupe gotchas.
- **Corrected** root `docs.md` — removed the stale notebook/`providers.csv`/`db.py`/`praxis_id`-log references; now describes the real crawl → ingest → email pipeline.

Nothing was committed — all changes are in your working tree for you to review. Note `data/request_har.json`, `payload.json`, `preview.json` etc. are untracked and contain the captured request data; check they're gitignored before any commit since `data/` is private.

**You:** - Commit all of your work that has not already been commited. Use informative and best practice commit messages
- if not on default branch -> create pull request into remote default branch
- push to remote and switch to default branch locally.
- merge pull request
- pull latest remote (now merged)
- cleanup stale local branch/worktree if applicable
- print "🏁 All clear!"
  - `Bash: cd /Users/max/github/therapy echo "=== branch ===" && git branch --show-current echo "=== status ===" && git status --short echo "=== .gitignore ===" && cat .gi`

**Claude:** I'm on `main` (the default branch) with a clean remote. Before committing: a few of the untracked `data/` files are raw capture artifacts — and `data/headers.md` contains a **live session cookie**. I'll gitignore those (and the backup) rather than commit secrets, then put the actual work on a feature branch and open a PR (best practice over pushing straight to `main`).

Let me verify tests are green and check `gh` auth first.
  - `Bash: cd /Users/max/github/therapy uv run pytest -q 2>&1 | tail -3 echo "=== gh auth ===" && gh auth status 2>&1 | head -3`

**Claude:** 89 tests green and `gh` is authenticated. Now I'll gitignore the capture artifacts (one contains a session cookie) and the backup.
  - `Edit: /Users/max/github/therapy/.gitignore`
  - `Read: /Users/max/github/therapy/.gitignore`
  - `Edit: /Users/max/github/therapy/.gitignore`

**Claude:** Now create the feature branch, stage the work (code, docs, expanded dataset, gitignore, recall logs), and commit.
  - `Bash: cd /Users/max/github/therapy git checkout -b feat/full-result-crawler git add outreach/scrape.py scrape_all.py tests/test_scrape.py docs/116117-api.md docs.md o`
  - `Bash: cd /Users/max/github/therapy git commit -q -F - <<'EOF' feat: crawl all therapist results past the 120-cap via adaptive tiling The 116117 /api/data search retur`

**Claude:** Now push the branch and open the PR.
  - `Bash: cd /Users/max/github/therapy git push -u origin feat/full-result-crawler 2>&1 | tail -5 gh pr create --base main --head feat/full-result-crawler --title "Crawl`

**Claude:** PR #4 created. Now merge it, switch to `main`, pull, and clean up the branch.
  - `Bash: cd /Users/max/github/therapy gh pr merge 4 --merge --delete-branch 2>&1 | tail -5 echo "=== now on branch ===" && git branch --show-current echo "=== sync main`
  - `Bash: cd /Users/max/github/therapy echo "=== working tree (capture artifacts now ignored) ===" && git status --short echo "=== remote branch gone? ===" && git branch`

**Claude:** Clean working tree. The remote branch was deleted, but a stale remote-tracking ref lingers locally — let me prune it.
  - `Bash: cd /Users/max/github/therapy git fetch --prune origin 2>&1 | tail -3 echo "=== remote branches after prune ===" && git branch -r`

**Claude:** Everything is merged and clean.

- **Committed** the crawler, tests, and docs on `feat/full-result-crawler` (kept the raw API-capture files — one held a live session cookie — out of git via `.gitignore`).
- **PR [#4](https://github.com/maxboettinger/therapy/pull/4)** created and **merged** into `main` (merge commit `9160d79`).
- **Switched to `main`, pulled** the merge, **deleted** the feature branch locally and remotely, and pruned the stale tracking ref.
- Working tree clean; only `origin/main` remains.

🏁 All clear!

**You:** Generate (or overwrite) this project's `context.md` summary now, using Recall's
local offline summarizer.

Run with the Bash tool:

```
python3 "/Users/max/.claude/plugins/cache/recall/recall/0.3.5/scripts/make_context.py" --cwd "$(pwd)"
```

Then report back:

- On success it prints the path it wrote and which summarizer path ran
  (numpy-accelerated TextRank if numpy is present, otherwise the pure-Python
  TextRank — both vendored, no install needed). Confirm the save and read back the
  **Goal** and **Where we left off** lines from `.recall/context.md`.
- If it errored, surface the exact message.
  - `Bash: cd /Users/max/github/therapy awk '/^## 🎯 Goal/{f=1} /^## 🧭/{f=0} f' .recall/context.md echo "---" awk '/^## ⏱ Where we left off/{f=1; next} /^## /{f=0} f' .reca`

**Claude:** Saved successfully.

- **Path written:** `/Users/max/github/therapy/.recall/context.md`
- **Summarizer:** TextRank (vendored, pure Python) — numpy wasn't present, so it used the pure-Python path.

Read back from the saved context:

**🎯 Goal** — The captured line is a bit noisy (it picked up a `/clear` command caveat at the top of the session rather than a clean goal statement), but the session's actual goal was: *access all therapist-search results past the 120-result cap by reverse-engineering the 116117 `/api/data` endpoint from the HAR snapshot.*

**⏱ Where we left off** — *"Everything is merged and clean."* PR #4 (the adaptive-tiling crawler that recovers 362 providers vs the 120 cap, plus the `docs/116117-api.md` reverse-engineering reference) was merged into `main` (merge commit `9160d79`), the feature branch was cleaned up, and the working tree is clean — 🏁 all clear.


## Session 7a5ae3f1 — 2026-06-25 16:51

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** Please fully analyze the code and search for potential bugs/issues: When running the outreach script, the printout states only "25 skipped" entries - but I've already send around 60 mails. Is this an issue with the printout/command or is the DB broken or has the migration from the old db into the current one had any issues?

uv run python send_outreach.py
[001/109] SKIP   → already sent on 2026-06-25 12:53:15
[002/109] SKIP   → already sent on 2026-06-25 12:48:29
[003/109] SKIP   → already sent on 2026-06-25 13:03:08
[004/109] SKIP   → already sent on 2026-06-25 12:50:58
[005/109] SKIP   → already sent on 2026-06-25 13:01:27
[006/109] SKIP   → already sent on 2026-06-25 13:02:18
[007/109] SKIP   → already sent on 2026-06-25 13:13:01
[008/109] SKIP   → already sent on 2026-06-25 13:13:49
[009/109] SKIP   → already sent on 2026-06-25 13:10:55
[010/109] SKIP   → already sent on 2026-06-25 12:46:13
[011/109] SKIP   → already sent on 2026-06-25 13:12:27
[012/109] SKIP   → already sent on 2026-06-25 13:15:23
[013/109] SKIP   → already sent on 2026-06-25 12:45:36
[014/109] SKIP   → already sent on 2026-06-25 12:47:02
[015/109] SKIP   → already sent on 2026-06-25 12:47:58
[016/109] SKIP   → already sent on 2026-06-25 12:43:38
[017/109] SKIP   → already sent on 2026-06-25 14:04:57
[018/109] SKIP   → already sent on 2026-06-25 13:17:06
[019/109] SKIP   → already sent on 2026-06-25 12:52:20
[020/109] SKIP   → already sent on 2026-06-25 14:08:49
[021/109] SKIP   → already sent on 2026-06-25 14:10:18
[022/109] SKIP   → already sent on 2026-06-25 14:12:38
[023/109] SKIP   → already sent on 2026-06-25 14:13:11
[024/109] SKIP   → already sent on 2026-06-25 12:59:54
[025/109] SKIP   → already sent on 2026-06-25 14:13:47
[026/109] Sending → krueger@praxis-krueger.info (Krüger) ... OK (0.1s)
^C
Interrupted.

Run complete: 1 sent, 0 failed, 25 skipped (already sent)

**Claude:** I'll use the systematic-debugging skill for this investigation.
  - `Skill: superpowers:systematic-debugging`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/systematic-debugging

# Systematic Debugging

## Overview

Random fixes waste time and create new bugs. Quick patches mask underlying issues.

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

**Violating the letter of this process is violating the spirit of debugging.**

## The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

If you haven't completed Phase 1, you cannot propose fixes.

## When to Use

Use for ANY technical issue:
- Test failures
- Bugs in production
- Unexpected behavior
- Performance problems
- Build failures
- Integration issues

**Use this ESPECIALLY when:**
- Under time pressure (emergencies make guessing tempting)
- "Just one quick fix" seems obvious
- You've already tried multiple fixes
- Previous fix didn't work
- You don't fully understand the issue

**Don't skip when:**
- Issue seems simple (simple bugs have root causes too)
- You're in a hurry (rushing guarantees rework)
- Manager wants it fixed NOW (systematic is faster than thrashing)

## The Four Phases

You MUST complete each phase before proceeding to the next.

### Phase 1: Root Cause Investigation

**BEFORE attempting ANY fix:**

1. **Read Error Messages Carefully**
   - Don't skip past errors or warnings
   - They often contain the exact solution
   - Read stack traces completely
   - Note line numbers, file paths, error codes

2. **Reproduce Consistently**
   - Can you trigger it reliably?
   - What are the exact steps?
   - Does it happen every time?
   - If not reproducible → gather more data, don't guess

3. **Check Recent Changes**
   - What changed that could cause this?
   - Git diff, recent commits
   - New dependencies, config changes
   - Environmental differences

4. **Gather Evidence in Multi-Component Systems**

   **WHEN system has multiple components (CI → build → signing, API → service → database):**

   **BEFORE proposing fixes, add diagnostic instrumentation:**
   ```
   For EACH component boundary:
     - Log what data enters component
     - Log what data exits component
     - Verify environment/config propagation
     - Check state at each layer

   Run once to gather evidence showing WHERE it breaks
   THEN analyze evidence to identify failing component
   THEN investigate that specific component
   ```

   **Example (multi-layer system):**
   ```bash
   # Layer 1: Workflow
   echo "=== Secrets available in workflow: ==="
   echo "IDENTITY: ${IDENTITY:+SET}${IDENTITY:-UNSET}"

   # Layer 2: Build script
   echo "=== Env vars in build script: ==="
   env | grep IDENTITY || echo "IDENTITY not in environment"

   # Layer 3: Signing script
   echo "=== Keychain state: ==="
   security list-keychains
   security find-identity -v

   # Layer 4: Actual signing
   codesign --sign "$IDENTITY" --verbose=4 "$APP"
   ```

   **This reveals:** Which layer fails (secrets → workflow ✓, workflow → build ✗)

5. **Trace Data Flow**

   **WHEN error is deep in call stack:**

   See `root-cause-tracing.md` in this directory for the complete backward tracing technique.

   **Quick version:**
   - Where does bad value originate?
   - What called this with bad value?
   - Keep tracing up until you find the source
   - Fix at source, not at symptom

### Phase 2: Pattern Analysis

**Find the pattern before fixing:**

1. **Find Working Examples**
   - Locate similar working code in same codebase
   - What works that's similar to what's broken?

2. **Compare Against References**
   - If implementing pattern, read reference implementation COMPLETELY
   - Don't skim - read every line
   - Understand the pattern fully before applying

3. **Identify Differences**
   - What's different between working and broken?
   - List every difference, however small
   - Don't assume "that can't matter"

4. **Understand Dependencies**
   - What other components does this need?
   - What settings, config, environment?
   - What assumptions does it make?

### Phase 3: Hypothesis and Testing

**Scientific method:**

1. **Form Single Hypothesis**
   - State clearly: "I think X is the root cause because Y"
   - Write it down
   - Be specific, not vague

2. **Test Minimally**
   - Make the SMALLEST possible change to test hypothesis
   - One variable at a time
   - Don't fix multiple things at once

3. **Verify Before Continuing**
   - Did it work? Yes → Phase 4
   - Didn't work? Form NEW hypothesis
   - DON'T add more fixes on top

4. **When You Don't Know**
   - Say "I don't understand X"
   - Don't pretend to know
   - Ask for help
   - Research more

### Phase 4: Implementation

**Fix the root cause, not the symptom:**

1. **Create Failing Test Case**
   - Simplest possible reproduction
   - Automated test if possible
   - One-off test script if no framework
   - MUST have before fixing
   - Use the `superpowers:test-driven-development` skill for writing proper failing tests

2. **Implement Single Fix**
   - Address the root cause identified
   - ONE change at a time
   - No "while I'm here" improvements
   - No bundled refactoring

3. **Verify Fix**
   - Test passes now?
   - No other tests broken?
   - Issue actually resolved?

4. **If Fix Doesn't Work**
   - STOP
   - Count: How many fixes have you tried?
   - If < 3: Return to Phase 1, re-analyze with new information
   - **If ≥ 3: STOP and question the architecture (step 5 below)**
   - DON'T attempt Fix #4 without architectural discussion

5. **If 3+ Fixes Failed: Question Architecture**

   **Pattern indicating architectural problem:**
   - Each fix reveals new shared state/coupling/problem in different place
   - Fixes require "massive refactoring" to implement
   - Each fix creates new symptoms elsewhere

   **STOP and question fundamentals:**
   - Is this pattern fundamentally sound?
   - Are we "sticking with it through sheer inertia"?
   - Should we refactor architecture vs. continue fixing symptoms?

   **Discuss with your human partner before attempting more fixes**

   This is NOT a failed hypothesis - this is a wrong architecture.

## Red Flags - STOP and Follow Process

If you catch yourself thinking:
- "Quick fix for now, investigate later"
- "Just try changing X and see if it works"
- "Add multiple changes, run tests"
- "Skip the test, I'll manually verify"
- "It's probably X, let me fix that"
- "I don't fully understand but this might work"
- "Pattern says X but I'll adapt it differently"
- "Here are the main problems: [lists fixes without investigation]"
- Proposing solutions before tracing data flow
- **"One more fix attempt" (when already tried 2+)**
- **Each fix reveals new problem in different place**

**ALL of these mean: STOP. Return to Phase 1.**

**If 3+ fixes failed:** Question the architecture (see Phase 4.5)

## your human partner's Signals You're Doing It Wrong

**Watch for these redirections:**
- "Is that not happening?" - You assumed without verifying
- "Will it show us...?" - You should have added evidence gathering
- "Stop guessing" - You're proposing fixes without understanding
- "Ultra-think this" - Question fundamentals, not just symptoms
- "We're stuck?" (frustrated) - Your approach isn't working

**When you see these:** STOP. Return to Phase 1.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Issue is simple, don't need process" | Simple issues have root causes too. Process is fast for simple bugs. |
| "Emergency, no time for process" | Systematic debugging is FASTER than guess-and-check thrashing. |
| "Just try this first, then investigate" | First fix sets the pattern. Do it right from the start. |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it. |
| "Multiple fixes at once saves time" | Can't isolate what worked. Causes new bugs. |
| "Reference too long, I'll adapt the pattern" | Partial understanding guarantees bugs. Read it completely. |
| "I see the problem, let me fix it" | Seeing symptoms ≠ understanding root cause. |
| "One more fix attempt" (after 2+ failures) | 3+ failures = architectural problem. Question pattern, don't fix again. |

## Quick Reference

| Phase | Key Activities | Success Criteria |
|-------|---------------|------------------|
| **1. Root Cause** | Read errors, reproduce, check changes, gather evidence | Understand WHAT and WHY |
| **2. Pattern** | Find working examples, compare | Identify differences |
| **3. Hypothesis** | Form theory, test minimally | Confirmed or new hypothesis |
| **4. Implementation** | Create test, fix, verify | Bug resolved, tests pass |

## When Process Reveals "No Root Cause"

If systematic investigation reveals issue is truly environmental, timing-dependent, or external:

1. You've completed the process
2. Document what you investigated
3. Implement appropriate handling (retry, timeout, error message)
4. Add monitoring/logging for future investigation

**But:** 95% of "no root cause" cases are incomplete investigation.

## Supporting Techniques

These techniques are part of systematic debugging and available in this directory:

- **`root-cause-tracing.md`** - Trace bugs backward through call stack to find original trigger
- **`defense-in-depth.md`** - Add validation at multiple layers after finding root cause
- **`condition-based-waiting.md`** - Replace arbitrary timeouts with condition polling

**Related skills:**
- **superpowers:test-driven-development** - For creating failing test case (Phase 4, Step 1)
- **superpowers:verification-before-completion** - Verify fix worked before claiming success

## Real-World Impact

From debugging sessions:
- Systematic approach: 15-30 minutes to fix
- Random fixes approach: 2-3 hours of thrashing
- First-time fix rate: 95% vs 40%
- New bugs introduced: Near zero vs common

**Claude:** Let me gather evidence. I'll read the relevant code and inspect the database state.
  - `Read: /Users/max/github/therapy/outreach/store.py`
  - `Read: /Users/max/github/therapy/outreach/runner.py`
  - `Read: /Users/max/github/therapy/outreach/migrate.py`

**Claude:** Migration isn't called from the runner — it's a separate one-shot. Now the critical evidence: how many `sent` rows are actually in the DB, and where they fall in the ordering.
  - `Bash: sqlite3 data/outreach.db "SELECT status, COUNT(*) FROM contact_log GROUP BY status;" 2>&1; echo "---TOTAL SENT---"; sqlite3 data/outreach.db "SELECT COUNT(*) FR`

**Claude:** 62 sent rows in the DB — the data is intact. Let me confirm the ordering hypothesis: that the sent rows are scattered through the praxis_id sequence, not just the first 25.
  - `Bash: uv run python - <<'PY' 2>&1 import json, sqlite3 from outreach.store import init_db, emailable_providers, normalize_email conn = init_db("data/outreach.db") pro`

**Claude:** Confirmed. This is **not a bug** — the DB and migration are intact. Here's what's actually happening.

## Root cause: you interrupted the run early

The `25 skipped` is not a total — it's the running tally at the moment you hit `^C`. Look at the loop in `runner.py:121-149`: it walks providers in `praxis_id` order, and for each one either skips (already sent) or sends. The counter only increments for providers it has *actually reached*.

Your run reached index `026` (krueger), sent it, then you pressed `^C`. So it had evaluated exactly 26 providers: 25 skips + 1 send = the `1 sent, 0 failed, 25 skipped` you saw. **Providers 027–109 were never looked at**, so the already-sent ones among them never got counted.

## The evidence

- `contact_log` holds **62 `sent` rows** — every one of your ~60 sends is recorded. Nothing was lost.
- Of the 109 currently-emailable providers, **50 are already marked sent**, and they're *scattered* through the list, not bunched at the front:

```
SSSSSSSSSSSSSSSSSSSSSSSSSS..SSSS.SS.SSSSSSSS..S...
                          ^^ first unsent (pos 27-28)
```

- **24 of those already-sent providers sit *after* the first unsent one.** Had you let the run continue, you'd have seen those 24 additional `SKIP` lines and the final tally would have climbed toward ~50.

## Why the sent/unsent ordering is interleaved

This is the subtle part, and it's working as designed. The full-result crawler (PR #4) expanded the result set past the old 120-cap. Since `praxis_id` is **positional**, it renumbered when the result set grew — so newly-discovered (uncontacted) providers got interleaved by `praxis_id` among the ones you already emailed. That's exactly why `contact_log` is keyed on **email**, not `praxis_id`: the email key tracks your sends correctly even though the positional IDs reshuffled.

## The 62 vs. 50 gap (also expected)

62 sent in the log but only 50 of those emails appear in the current emailable set. The 12-row difference is addresses you contacted earlier that aren't in the current emailable list — practices that dropped out of the latest scrape, plus shared inboxes that `select_emailable()` collapses to one representative. Harmless, and again a feature of the email-keyed design: a `sent` row survives even when its practice leaves the dataset (per the comment at `store.py:44-45`).

## Bottom line

Nothing is broken. Just re-run `uv run python send_outreach.py` and let it finish — it's idempotent, so it'll skip all 50 already-sent providers and send only to the genuinely new ones. The final summary line will then show the true skip count (~50) once the loop runs to completion instead of being cut off at index 26.


## Session 5d3ac928 — 2026-06-25 17:45

**You:** <local-command-caveat>Caveat: The messages below were generated by the user while running local commands. DO NOT respond to these messages or otherwise consider them in your response unless the user explicitly asks you to.</local-command-caveat>

**You:** Use the superpower agent skills to brainstorm, plan and implement the current features bundled in a best practice, click python cli. You may restructure/refactor anything necessary to bring all features into a coherent, modular, easy to maintain and extend cli tool. You MUST make sure all commands/flags/parameters are intuitive and follow the same design and architecture. Check online for up to date best practices of successful and best practice cli tools. ask/clarify anything unclear

**Claude:** I'll start by invoking the brainstorming skill, since this is creative/design work that needs requirements exploration before any implementation.
  - `Skill: superpowers:brainstorming`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/brainstorming

# Brainstorming Ideas Into Designs

Help turn ideas into fully formed designs and specs through natural collaborative dialogue.

Start by understanding the current project context, then ask questions one at a time to refine the idea. Once you understand what you're building, present the design and get user approval.

<HARD-GATE>
Do NOT invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and the user has approved it. This applies to EVERY project regardless of perceived simplicity.
</HARD-GATE>

## Anti-Pattern: "This Is Too Simple To Need A Design"

Every project goes through this process. A todo list, a single-function utility, a config change — all of them. "Simple" projects are where unexamined assumptions cause the most wasted work. The design can be short (a few sentences for truly simple projects), but you MUST present it and get approval.

## Checklist

You MUST create a task for each of these items and complete them in order:

1. **Explore project context** — check files, docs, recent commits
2. **Offer the visual companion just-in-time** — NOT upfront. The first time a question would genuinely be clearer shown than described, offer it then (its own message); on approval its browser tab opens for you. If no visual question ever arises, never offer it. See the Visual Companion section below.
3. **Ask clarifying questions** — one at a time, understand purpose/constraints/success criteria
4. **Propose 2-3 approaches** — with trade-offs and your recommendation
5. **Present design** — in sections scaled to their complexity, get user approval after each section
6. **Write design doc** — save to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` and commit
7. **Spec self-review** — quick inline check for placeholders, contradictions, ambiguity, scope (see below)
8. **User reviews written spec** — ask user to review the spec file before proceeding
9. **Transition to implementation** — invoke writing-plans skill to create implementation plan

## Process Flow

```dot
digraph brainstorming {
    "Explore project context" [shape=box];
    "Ask clarifying questions" [shape=box];
    "Propose 2-3 approaches" [shape=box];
    "Present design sections" [shape=box];
    "User approves design?" [shape=diamond];
    "Write design doc" [shape=box];
    "Spec self-review\n(fix inline)" [shape=box];
    "User reviews spec?" [shape=diamond];
    "Invoke writing-plans skill" [shape=doublecircle];

    "Explore project context" -> "Ask clarifying questions";
    "Ask clarifying questions" -> "Propose 2-3 approaches";
    "Propose 2-3 approaches" -> "Present design sections";
    "Present design sections" -> "User approves design?";
    "User approves design?" -> "Present design sections" [label="no, revise"];
    "User approves design?" -> "Write design doc" [label="yes"];
    "Write design doc" -> "Spec self-review\n(fix inline)";
    "Spec self-review\n(fix inline)" -> "User reviews spec?";
    "User reviews spec?" -> "Write design doc" [label="changes requested"];
    "User reviews spec?" -> "Invoke writing-plans skill" [label="approved"];
}
```

**The terminal state is invoking writing-plans.** Do NOT invoke frontend-design, mcp-builder, or any other implementation skill. The ONLY skill you invoke after brainstorming is writing-plans.

## The Process

**Understanding the idea:**

- Check out the current project state first (files, docs, recent commits)
- Before asking detailed questions, assess scope: if the request describes multiple independent subsystems (e.g., "build a platform with chat, file storage, billing, and analytics"), flag this immediately. Don't spend questions refining details of a project that needs to be decomposed first.
- If the project is too large for a single spec, help the user decompose into sub-projects: what are the independent pieces, how do they relate, what order should they be built? Then brainstorm the first sub-project through the normal design flow. Each sub-project gets its own spec → plan → implementation cycle.
- For appropriately-scoped projects, ask questions one at a time to refine the idea
- Prefer multiple choice questions when possible, but open-ended is fine too
- Only one question per message - if a topic needs more exploration, break it into multiple questions
- Focus on understanding: purpose, constraints, success criteria

**Exploring approaches:**

- Propose 2-3 different approaches with trade-offs
- Present options conversationally with your recommendation and reasoning
- Lead with your recommended option and explain why

**Presenting the design:**

- Once you believe you understand what you're building, present the design
- Scale each section to its complexity: a few sentences if straightforward, up to 200-300 words if nuanced
- Ask after each section whether it looks right so far
- Cover: architecture, components, data flow, error handling, testing
- Be ready to go back and clarify if something doesn't make sense

**Design for isolation and clarity:**

- Break the system into smaller units that each have one clear purpose, communicate through well-defined interfaces, and can be understood and tested independently
- For each unit, you should be able to answer: what does it do, how do you use it, and what does it depend on?
- Can someone understand what a unit does without reading its internals? Can you change the internals without breaking consumers? If not, the boundaries need work.
- Smaller, well-bounded units are also easier for you to work with - you reason better about code you can hold in context at once, and your edits are more reliable when files are focused. When a file grows large, that's often a signal that it's doing too much.

**Working in existing codebases:**

- Explore the current structure before proposing changes. Follow existing patterns.
- Where existing code has problems that affect the work (e.g., a file that's grown too large, unclear boundaries, tangled responsibilities), include targeted improvements as part of the design - the way a good developer improves code they're working in.
- Don't propose unrelated refactoring. Stay focused on what serves the current goal.

## After the Design

**Documentation:**

- Write the validated design (spec) to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`
  - (User preferences for spec location override this default)
- Use elements-of-style:writing-clearly-and-concisely skill if available
- Commit the design document to git

**Spec Self-Review:**
After writing the spec document, look at it with fresh eyes:

1. **Placeholder scan:** Any "TBD", "TODO", incomplete sections, or vague requirements? Fix them.
2. **Internal consistency:** Do any sections contradict each other? Does the architecture match the feature descriptions?
3. **Scope check:** Is this focused enough for a single implementation plan, or does it need decomposition?
4. **Ambiguity check:** Could any requirement be interpreted two different ways? If so, pick one and make it explicit.

Fix any issues inline. No need to re-review — just fix and move on.

**User Review Gate:**
After the spec review loop passes, ask the user to review the written spec before proceeding:

> "Spec written and committed to `<path>`. Please review it and let me know if you want to make any changes before we start writing out the implementation plan."

Wait for the user's response. If they request changes, make them and re-run the spec review loop. Only proceed once the user approves.

**Implementation:**

- Invoke the writing-plans skill to create a detailed implementation plan
- Do NOT invoke any other skill. writing-plans is the next step.

## Key Principles

- **One question at a time** - Don't overwhelm with multiple questions
- **Multiple choice preferred** - Easier to answer than open-ended when possible
- **YAGNI ruthlessly** - Remove unnecessary features from all designs
- **Explore alternatives** - Always propose 2-3 approaches before settling
- **Incremental validation** - Present design, get approval before moving on
- **Be flexible** - Go back and clarify when something doesn't make sense

## Visual Companion

A browser-based companion for showing mockups, diagrams, and visual options during brainstorming. Available as a tool — not a mode. Accepting the companion means it's available for questions that benefit from visual treatment; it does NOT mean every question goes through the browser.

**Offering the companion (just-in-time):** Do NOT offer it upfront. Wait until a question would genuinely be clearer shown than told — a real mockup / layout / diagram question, not merely a UI *topic*. The first time that happens, offer it then, as its own message:
> "This next part might be easier if I show you — I can put together mockups, diagrams, and comparisons in a browser tab as we go. It's still new and can be token-intensive. Want me to? I'll open it for you."

**This offer MUST be its own message.** Only the offer — no clarifying question, summary, or other content. Wait for the user's response. If they accept, start the server with `--open` so their browser opens to the first screen automatically. If they decline, continue text-only and don't offer again unless they raise it.

**Per-question decision:** Even after the user accepts, decide FOR EACH QUESTION whether to use the browser or the terminal. The test: **would the user understand this better by seeing it than reading it?**

- **Use the browser** for content that IS visual — mockups, wireframes, layout comparisons, architecture diagrams, side-by-side visual designs
- **Use the terminal** for content that is text — requirements questions, conceptual choices, tradeoff lists, A/B/C/D text options, scope decisions

A question about a UI topic is not automatically a visual question. "What does personality mean in this context?" is a conceptual question — use the terminal. "Which wizard layout works better?" is a visual question — use the browser.

If they agree to the companion, read the detailed guide before proceeding:
`skills/brainstorming/visual-companion.md`

**Claude:** Let me explore the current project structure before asking any questions.
  - `Bash: ls -la && echo "===OUTREACH===" && ls -la outreach/ && echo "===TESTS===" && ls -la tests/ && echo "===ROOT PY===" && ls *.py 2>/dev/null`
  - `Read: /Users/max/github/therapy/send_outreach.py`

**Claude:** Let me read the two entry-point scripts and key modules to understand the full feature surface.
  - `Read: /Users/max/github/therapy/scrape_all.py`
  - `Read: /Users/max/github/therapy/outreach/scrape.py`
  - `Read: /Users/max/github/therapy/outreach/runner.py`

**Claude:** Let me look at the config and remaining smaller modules to understand the full surface.
  - `Read: /Users/max/github/therapy/outreach/config.py`
  - `Read: /Users/max/github/therapy/outreach/migrate.py`
  - `Read: /Users/max/github/therapy/pyproject.toml`
  - `Read: /Users/max/github/therapy/outreach/store.py`

**Claude:** I now have a complete picture. The repo has two standalone `argparse` scripts (`scrape_all.py`, `send_outreach.py`) plus a one-shot `migrate.py`, all sharing the `outreach/` package. The goal is to unify these into one coherent Click CLI.

Let me explore current best practices for Click CLI design before locking in the structure.
  - `Skill: context7`

**You:** Base directory for this skill: /Users/max/.claude/skills/context7

# Context7

## Overview

This skill enables retrieval of current documentation for software libraries and components by querying the Context7 API via curl. Use it instead of relying on potentially outdated training data.

## Workflow

### Step 1: Search for the Library

To find the Context7 library ID, query the search endpoint:

```bash
curl -s "https://context7.com/api/v2/libs/search?libraryName=LIBRARY_NAME&query=TOPIC" | jq '.results[0]'
```

**Parameters:**
- `libraryName` (required): The library name to search for (e.g., "react", "nextjs", "fastapi", "axios")
- `query` (required): A description of the topic for relevance ranking

**Response fields:**
- `id`: Library identifier for the context endpoint (e.g., `/websites/react_dev_reference`)
- `title`: Human-readable library name
- `description`: Brief description of the library
- `totalSnippets`: Number of documentation snippets available

### Step 2: Fetch Documentation

To retrieve documentation, use the library ID from step 1:

```bash
curl -s "https://context7.com/api/v2/context?libraryId=LIBRARY_ID&query=TOPIC&type=txt"
```

**Parameters:**
- `libraryId` (required): The library ID from search results
- `query` (required): The specific topic to retrieve documentation for
- `type` (optional): Response format - `json` (default) or `txt` (plain text, more readable)

## Examples

### React hooks documentation

```bash
# Find React library ID
curl -s "https://context7.com/api/v2/libs/search?libraryName=react&query=hooks" | jq '.results[0].id'
# Returns: "/websites/react_dev_reference"

# Fetch useState documentation
curl -s "https://context7.com/api/v2/context?libraryId=/websites/react_dev_reference&query=useState&type=txt"
```

### Next.js routing documentation

```bash
# Find Next.js library ID
curl -s "https://context7.com/api/v2/libs/search?libraryName=nextjs&query=routing" | jq '.results[0].id'

# Fetch app router documentation
curl -s "https://context7.com/api/v2/context?libraryId=/vercel/next.js&query=app+router&type=txt"
```

### FastAPI dependency injection

```bash
# Find FastAPI library ID
curl -s "https://context7.com/api/v2/libs/search?libraryName=fastapi&query=dependencies" | jq '.results[0].id'

# Fetch dependency injection documentation
curl -s "https://context7.com/api/v2/context?libraryId=/fastapi/fastapi&query=dependency+injection&type=txt"
```

## Tips

- Use `type=txt` for more readable output
- Use `jq` to filter and format JSON responses
- Be specific with the `query` parameter to improve relevance ranking
- If the first search result is not correct, check additional results in the array
- URL-encode query parameters containing spaces (use `+` or `%20`)
- No API key is required for basic usage (rate-limited)


ARGUMENTS: Click Python CLI best practices command groups
  - `Bash: curl -s "https://context7.com/api/v2/libs/search?libraryName=click&query=command+groups+best+practices" | jq -r '.results[0:3][] | "\(.id) — \(.title) (\(.total`
  - `Bash: curl -s "https://context7.com/api/v2/context?libraryId=/pallets/click&query=command+groups+context+settings+nested+subcommands+shared+options&type=txt" 2>/dev/n`

**Claude:** I have what I need on Click patterns (groups, shared context object via `ctx.obj`, env-var-backed options, `context_settings` for `-h`). Now let me understand your intent before designing.

The repo currently has three behaviors: **scrape** (crawl 116117 → `search_results.json`), **send** (ingest JSON → SQLite → email), and a one-shot **migrate**. The natural shape is one `therapy` command with subcommands.

My first question is about scope:
  - `AskUserQuestion`

**Claude:** Good — and I note your confirmed preview keeps `ingest` as its own command (JSON→DB) separate from `send` (DB→email), so I'll include that. Final surface: `scrape`, `ingest`, `send`, `status`, `log`, `providers`, `migrate`.

Next, a safety question. Today a bare `send_outreach.py` (no flags) immediately does a **live** run to real people:
  - `AskUserQuestion`

**Claude:** Both safety modes locked in. I have enough to design now. Let me quickly confirm the config surface and provider model so the design is precise.
  - `Read: /Users/max/github/therapy/.env.example`
  - `Read: /Users/max/github/therapy/outreach/models.py`
  - `Read: /Users/max/github/therapy/outreach/ingest.py`

**Claude:** I now have full context on every module. Here's my design. I'll lay it out in sections — tell me where you'd adjust.

## 1. Structural approach (the one real fork)

The domain logic in `outreach/` is solid and covered by ~89 tests; the only structural problem is that the **package name `outreach` no longer describes its contents** (it now also scrapes), and the two `argparse` scripts duplicate wiring. Three options:

- **A — Rename `outreach/` → `therapy/`, add a thin `therapy/cli/` layer (recommended).** Domain modules stay as-is (`models`, `store`, `mailer`, `scrape`, …); a new `cli/` subpackage holds one small Click wrapper per command. Console script `therapy`. Coherent and matches the project name. Cost: mechanical import/test churn, fully caught by the suite.
- **B — Keep `outreach/` as the core package, add `outreach/cli/`.** Zero import churn, but the package name stays misleading and `uv run therapy` importing from `outreach` reads oddly.
- **C — Flat: one big `cli.py` with all commands.** Fewer files, but a 7-command file gets unwieldy and fights the "modular, easy to extend" goal.

I recommend **A**. Proposed layout:

```
therapy/
  __init__.py          # version
  __main__.py          # python -m therapy
  cli/
    __init__.py        # the click.group() + global options, wires subcommands
    scrape.py  ingest.py  send.py  inspect.py  migrate.py   # thin Click wrappers
  config.py            # Config + lazy loaders (unchanged logic)
  models.py store.py mailer.py template.py ingest.py runner.py scrape.py migrate.py
```

Each `cli/*.py` only parses options and calls the existing domain functions — no business logic moves into the CLI layer, so the tested core is untouched in behavior.

## 2. Command surface & flags

A single `therapy` group (`-h`/`--help` everywhere, `--version`). `scrape` needs no `.env`; everything else lazy-loads config so a missing SMTP var never blocks a scrape or `status`.

| Command | Purpose | Key options |
|---|---|---|
| `therapy scrape` | crawl 116117 → JSON | `--lat --lon --radius --out --delay MIN MAX --dry-run --no-backup` (today's `scrape_all.py`), defaults env-overridable |
| `therapy ingest JSON...` | merge JSON page(s) → DB (no send) | positional paths, `--db` |
| `therapy send` | DB → email, with the confirm/dry-run guard | `--dry-run --test-email --limit --yes/-y --json` |
| `therapy status` | counts: providers, emailable, sent, pending, failed | `--db` |
| `therapy log` | recent contact_log rows | `--limit --status sent\|failed` |
| `therapy providers` | list/search providers in DB | `--search TEXT --emailable/--all --limit` |
| `therapy migrate OLD_DB` | one-shot legacy contact_log import | positional path, `--db` |

`send` flow (your chosen guard): bare `send` → ingest+sync, print `N pending, M already contacted`, show dry-run preview, then `Proceed? [y/N]`. `--yes` skips prompt; `--dry-run` previews and exits; `--test-email`/`--limit` as today.

## 3. Config model

Keep the frozen `Config` dataclass and `.env`. Make loading **lazy + layered**: Click options use `envvar=`/defaults so a flag overrides `.env` overrides built-in default. Scrape's currently-hardcoded Leipzig centre/radius become env-overridable defaults (`SCRAPE_LAT/LON/RADIUS_KM`) so the tool isn't Leipzig-locked. SMTP/secrets stay `.env`-only and are only required by `send`.

## 4. Cleanups I'll fold in

- Delete `send_outreach.py` / `scrape_all.py` (replaced). I'll **not** leave shims unless you want them.
- `pyproject.toml`: add `click`; **propose removing** now-unused `jupyter/ipykernel/pandas/openpyxl/beautifulsoup4/lxml` (CLAUDE.md says "no notebook") — but I'll verify nothing in `research/` imports them before removing, and report.
- Update `CLAUDE.md` Commands section + `.env.example` for the new entry point.

## 5. Testing (TDD)

Existing domain tests move with their modules (import-path updates only). New tests for the CLI layer via Click's `CliRunner`: each command's option parsing, the `send` confirmation gate (`--yes` vs prompt vs `--dry-run`), and the three inspection commands against a temp SQLite DB. Target: suite stays green throughout, CLI layer fully covered.

---

Two decisions I made by default that you may want to veto:
1. **Package rename** `outreach` → `therapy` (Approach A). OK, or prefer B (keep `outreach`)?
2. **Removing the unused notebook deps** from `pyproject.toml` (after verifying `research/` doesn't use them).

Does this design look right, and how do you want those two?

**You:** everything looks good - continue

**Claude:** Approved. Let me write the design doc and commit it.
  - `Bash: ls docs/ 2>/dev/null && echo "---research imports---" && grep -rlE 'import (pandas|bs4|lxml|openpyxl)|from (pandas|bs4|lxml|openpyxl)|beautifulsoup' research/ 2`
  - `Bash: ls research/ && echo "---" && grep -rilE 'pandas|bs4|lxml|openpyxl|jupyter|beautifulsoup|ipykernel|\.ipynb' . --include='*.py' --include='*.md' --include='*.ipy`

**Claude:** Confirmed — nothing in `research/` or the codebase uses the notebook-era deps (only a stray mention in `.recall/history.md`). Safe to remove. Writing the design doc:
  - `Write: /Users/max/github/therapy/docs/superpowers/specs/2026-06-25-therapy-cli-design.md`

**Claude:** Spec self-review: no placeholders, internally consistent, single-plan scope, no ambiguous requirements. Committing.
  - `Bash: git add docs/superpowers/specs/2026-06-25-therapy-cli-design.md && git commit -q -m "docs: design spec for unified therapy Click CLI" && echo "committed"`

**Claude:** Spec written and committed to `docs/superpowers/specs/2026-06-25-therapy-cli-design.md`.

Please review it and let me know if you want any changes before I move on to writing the implementation plan. If it looks good, I'll invoke the writing-plans skill to turn it into a detailed, step-by-step TDD plan.

**You:** reviewed - proceed

**Claude:** I'll invoke the writing-plans skill to turn the approved spec into a detailed implementation plan.
  - `Skill: superpowers:writing-plans`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/writing-plans

# Writing Plans

## Overview

Write comprehensive implementation plans assuming the engineer has zero context for our codebase and questionable taste. Document everything they need to know: which files to touch for each task, code, testing, docs they might need to check, how to test it. Give them the whole plan as bite-sized tasks. DRY. YAGNI. TDD. Frequent commits.

Assume they are a skilled developer, but know almost nothing about our toolset or problem domain. Assume they don't know good test design very well.

**Announce at start:** "I'm using the writing-plans skill to create the implementation plan."

**Context:** If working in an isolated worktree, it should have been created via the `superpowers:using-git-worktrees` skill at execution time.

**Save plans to:** `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md`
- (User preferences for plan location override this default)

## Scope Check

If the spec covers multiple independent subsystems, it should have been broken into sub-project specs during brainstorming. If it wasn't, suggest breaking this into separate plans — one per subsystem. Each plan should produce working, testable software on its own.

## File Structure

Before defining tasks, map out which files will be created or modified and what each one is responsible for. This is where decomposition decisions get locked in.

- Design units with clear boundaries and well-defined interfaces. Each file should have one clear responsibility.
- You reason best about code you can hold in context at once, and your edits are more reliable when files are focused. Prefer smaller, focused files over large ones that do too much.
- Files that change together should live together. Split by responsibility, not by technical layer.
- In existing codebases, follow established patterns. If the codebase uses large files, don't unilaterally restructure - but if a file you're modifying has grown unwieldy, including a split in the plan is reasonable.

This structure informs the task decomposition. Each task should produce self-contained changes that make sense independently.

## Task Right-Sizing

A task is the smallest unit that carries its own test cycle and is worth a
fresh reviewer's gate. When drawing task boundaries: fold setup,
configuration, scaffolding, and documentation steps into the task whose
deliverable needs them; split only where a reviewer could meaningfully
reject one task while approving its neighbor. Each task ends with an
independently testable deliverable.

## Bite-Sized Task Granularity

**Each step is one action (2-5 minutes):**
- "Write the failing test" - step
- "Run it to make sure it fails" - step
- "Implement the minimal code to make the test pass" - step
- "Run the tests and make sure they pass" - step
- "Commit" - step

## Plan Document Header

**Every plan MUST start with this header:**

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

## Global Constraints

[The spec's project-wide requirements — version floors, dependency limits,
naming and copy rules, platform requirements — one line each, with exact
values copied verbatim from the spec. Every task's requirements implicitly
include this section.]

---
```

## Task Structure

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`

**Interfaces:**
- Consumes: [what this task uses from earlier tasks — exact signatures]
- Produces: [what later tasks rely on — exact function names, parameter
  and return types. A task's implementer sees only their own task; this
  block is how they learn the names and types neighboring tasks use.]

- [ ] **Step 1: Write the failing test**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

- [ ] **Step 3: Write minimal implementation**

```python
def function(input):
    return expected
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
````

## No Placeholders

Every step must contain the actual content an engineer needs. These are **plan failures** — never write them:
- "TBD", "TODO", "implement later", "fill in details"
- "Add appropriate error handling" / "add validation" / "handle edge cases"
- "Write tests for the above" (without actual test code)
- "Similar to Task N" (repeat the code — the engineer may be reading tasks out of order)
- Steps that describe what to do without showing how (code blocks required for code steps)
- References to types, functions, or methods not defined in any task

## Remember
- Exact file paths always
- Complete code in every step — if a step changes code, show the code
- Exact commands with expected output
- DRY, YAGNI, TDD, frequent commits

## Self-Review

After writing the complete plan, look at the spec with fresh eyes and check the plan against it. This is a checklist you run yourself — not a subagent dispatch.

**1. Spec coverage:** Skim each section/requirement in the spec. Can you point to a task that implements it? List any gaps.

**2. Placeholder scan:** Search your plan for red flags — any of the patterns from the "No Placeholders" section above. Fix them.

**3. Type consistency:** Do the types, method signatures, and property names you used in later tasks match what you defined in earlier tasks? A function called `clearLayers()` in Task 3 but `clearFullLayers()` in Task 7 is a bug.

If you find issues, fix them inline. No need to re-review — just fix and move on. If you find a spec requirement with no task, add the task.

## Execution Handoff

After saving the plan, offer execution choice:

**"Plan complete and saved to `docs/superpowers/plans/<filename>.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?"**

**If Subagent-Driven chosen:**
- **REQUIRED SUB-SKILL:** Use superpowers:subagent-driven-development
- Fresh subagent per task + two-stage review

**If Inline Execution chosen:**
- **REQUIRED SUB-SKILL:** Use superpowers:executing-plans
- Batch execution with checkpoints for review

**Claude:** I'm using the writing-plans skill to create the implementation plan. Let me read the last domain modules and a sample test so the plan's import-path migration and CLI wrappers are exact.
  - `Read: /Users/max/github/therapy/outreach/mailer.py`
  - `Read: /Users/max/github/therapy/outreach/template.py`
  - `Bash: grep -rn "outreach" tests/*.py | grep -E "import|from" | head -40 && echo "=== test count ===" && grep -rc "def test" tests/*.py`

**Claude:** I have everything I need. Writing the implementation plan now.
  - `Write: /Users/max/github/therapy/docs/superpowers/plans/2026-06-25-therapy-cli.md`

**Claude:** Plan self-review done (coverage, placeholders, type consistency all check out). Committing the plan.
  - `Bash: git add docs/superpowers/plans/2026-06-25-therapy-cli.md && git commit -q -m "docs: implementation plan for unified therapy CLI" && echo committed`

**Claude:** Plan complete and saved to `docs/superpowers/plans/2026-06-25-therapy-cli.md`. It's 10 bite-sized TDD tasks:

1. Rename `outreach/` → `therapy/` (suite-verified, behavior-neutral)
2. CLI scaffolding — root group, `--version`, entry points, dep cleanup
3. `therapy scrape`
4. `therapy ingest`
5. Add `confirm` hook to the runner's live path
6. `therapy send` (confirm + dry-run guard)
7. Inspection queries in the store
8. `therapy status` / `log` / `providers`
9. `therapy migrate` + remove legacy scripts
10. Docs, `.env.example`, full verification

Two execution options:

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task and review between tasks. Fast iteration, keeps context lean across a 10-task refactor.

**2. Inline Execution** — I execute the tasks in this session with checkpoints for your review.

Which approach?

**You:** 1. sub agent driven - proceed

**Claude:** I'll use the subagent-driven-development skill to execute the plan task-by-task.
  - `Skill: superpowers:subagent-driven-development`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development

# Subagent-Driven Development

Execute plan by dispatching a fresh implementer subagent per task, a task review (spec compliance + code quality) after each, and a broad whole-branch review at the end.

**Why subagents:** You delegate tasks to specialized agents with isolated context. By precisely crafting their instructions and context, you ensure they stay focused and succeed at their task. They should never inherit your session's context or history — you construct exactly what they need. This also preserves your own context for coordination work.

**Core principle:** Fresh subagent per task + task review (spec + quality) + broad final review = high quality, fast iteration

**Narration:** between tool calls, narrate at most one short line — the
ledger and the tool results carry the record.

**Continuous execution:** Do not pause to check in with your human partner between tasks. Execute all tasks from the plan without stopping. The only reasons to stop are: BLOCKED status you cannot resolve, ambiguity that genuinely prevents progress, or all tasks complete. "Should I continue?" prompts and progress summaries waste their time — they asked you to execute the plan, so execute it.

## When to Use

```dot
digraph when_to_use {
    "Have implementation plan?" [shape=diamond];
    "Tasks mostly independent?" [shape=diamond];
    "Stay in this session?" [shape=diamond];
    "subagent-driven-development" [shape=box];
    "executing-plans" [shape=box];
    "Manual execution or brainstorm first" [shape=box];

    "Have implementation plan?" -> "Tasks mostly independent?" [label="yes"];
    "Have implementation plan?" -> "Manual execution or brainstorm first" [label="no"];
    "Tasks mostly independent?" -> "Stay in this session?" [label="yes"];
    "Tasks mostly independent?" -> "Manual execution or brainstorm first" [label="no - tightly coupled"];
    "Stay in this session?" -> "subagent-driven-development" [label="yes"];
    "Stay in this session?" -> "executing-plans" [label="no - parallel session"];
}
```

**vs. Executing Plans (parallel session):**
- Same session (no context switch)
- Fresh subagent per task (no context pollution)
- Review after each task (spec compliance + code quality), broad review at the end
- Faster iteration (no human-in-loop between tasks)

## The Process

```dot
digraph process {
    rankdir=TB;

    subgraph cluster_per_task {
        label="Per Task";
        "Dispatch implementer subagent (./implementer-prompt.md)" [shape=box];
        "Implementer subagent asks questions?" [shape=diamond];
        "Answer questions, provide context" [shape=box];
        "Implementer subagent implements, tests, commits, self-reviews" [shape=box];
        "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)" [shape=box];
        "Task reviewer reports spec ✅ and quality approved?" [shape=diamond];
        "Dispatch fix subagent for Critical/Important findings" [shape=box];
        "Mark task complete in todo list and progress ledger" [shape=box];
    }

    "Read plan, note context and global constraints, create todos" [shape=box];
    "More tasks remain?" [shape=diamond];
    "Dispatch final code reviewer subagent (../requesting-code-review/code-reviewer.md)" [shape=box];
    "Use superpowers:finishing-a-development-branch" [shape=box style=filled fillcolor=lightgreen];

    "Read plan, note context and global constraints, create todos" -> "Dispatch implementer subagent (./implementer-prompt.md)";
    "Dispatch implementer subagent (./implementer-prompt.md)" -> "Implementer subagent asks questions?";
    "Implementer subagent asks questions?" -> "Answer questions, provide context" [label="yes"];
    "Answer questions, provide context" -> "Dispatch implementer subagent (./implementer-prompt.md)";
    "Implementer subagent asks questions?" -> "Implementer subagent implements, tests, commits, self-reviews" [label="no"];
    "Implementer subagent implements, tests, commits, self-reviews" -> "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)";
    "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)" -> "Task reviewer reports spec ✅ and quality approved?";
    "Task reviewer reports spec ✅ and quality approved?" -> "Dispatch fix subagent for Critical/Important findings" [label="no"];
    "Dispatch fix subagent for Critical/Important findings" -> "Write diff file, dispatch task reviewer subagent (./task-reviewer-prompt.md)" [label="re-review"];
    "Task reviewer reports spec ✅ and quality approved?" -> "Mark task complete in todo list and progress ledger" [label="yes"];
    "Mark task complete in todo list and progress ledger" -> "More tasks remain?";
    "More tasks remain?" -> "Dispatch implementer subagent (./implementer-prompt.md)" [label="yes"];
    "More tasks remain?" -> "Dispatch final code reviewer subagent (../requesting-code-review/code-reviewer.md)" [label="no"];
    "Dispatch final code reviewer subagent (../requesting-code-review/code-reviewer.md)" -> "Use superpowers:finishing-a-development-branch";
}
```

## Pre-Flight Plan Review

Before dispatching Task 1, scan the plan once for conflicts:

- tasks that contradict each other or the plan's Global Constraints
- anything the plan explicitly mandates that the review rubric treats as a
  defect (a test that asserts nothing, verbatim duplication of a logic block)

Present everything you find to your human partner as one batched question —
each finding beside the plan text that mandates it, asking which governs —
before execution begins, not one interrupt per discovery mid-plan. If the
scan is clean, proceed without comment. The review loop remains the net for
conflicts that only emerge from implementation.

## Model Selection

Use the least powerful model that can handle each role to conserve cost and increase speed.

**Mechanical implementation tasks** (isolated functions, clear specs, 1-2 files): use a fast, cheap model. Most implementation tasks are mechanical when the plan is well-specified.

**Integration and judgment tasks** (multi-file coordination, pattern matching, debugging): use a standard model.

**Architecture and design tasks**: use the most capable available model.
The final whole-branch review is one of these — dispatch it on the most
capable available model, not the session default.

**Review tasks**: choose the model with the same judgment, scaled to the
diff's size, complexity, and risk. A small mechanical diff does not need the
most capable model; a subtle concurrency change does.

**Always specify the model explicitly when dispatching a subagent.** An
omitted model inherits your session's model — often the most capable and
most expensive — which silently defeats this section.

**Turn count beats token price.** Wall-clock and context cost scale with how
many turns a subagent takes, and the cheapest models routinely take 2-3× the
turns on multi-step work — costing more overall. Use a mid-tier model as the
floor for reviewers and for implementers working from prose descriptions.
When the task's plan text contains the complete code to write, the
implementation is transcription plus testing: use the cheapest tier for
that implementer. Single-file mechanical fixes also take the cheapest tier.

**Task complexity signals (implementation tasks):**
- Touches 1-2 files with a complete spec → cheap model
- Touches multiple files with integration concerns → standard model
- Requires design judgment or broad codebase understanding → most capable model

## Handling Implementer Status

Implementer subagents report one of four statuses. Handle each appropriately:

**DONE:** Generate the review package (`scripts/review-package BASE HEAD`, from this skill's directory — it prints the unique file path it wrote; BASE is the commit you recorded before dispatching the implementer — never `HEAD~1`, which silently drops all but the last commit of a multi-commit task), then dispatch the task reviewer with the printed path.

**DONE_WITH_CONCERNS:** The implementer completed the work but flagged doubts. Read the concerns before proceeding. If the concerns are about correctness or scope, address them before review. If they're observations (e.g., "this file is getting large"), note them and proceed to review.

**NEEDS_CONTEXT:** The implementer needs information that wasn't provided. Provide the missing context and re-dispatch.

**BLOCKED:** The implementer cannot complete the task. Assess the blocker:
1. If it's a context problem, provide more context and re-dispatch with the same model
2. If the task requires more reasoning, re-dispatch with a more capable model
3. If the task is too large, break it into smaller pieces
4. If the plan itself is wrong, escalate to the human

**Never** ignore an escalation or force the same model to retry without changes. If the implementer said it's stuck, something needs to change.

## Handling Reviewer ⚠️ Items

The task reviewer may report "⚠️ Cannot verify from diff" items — requirements
that live in unchanged code or span tasks. These do not block the rest of the
review, but you must resolve each one yourself before marking the task
complete: you hold the plan and cross-task context the reviewer
lacks. If you confirm an item is a real gap, treat it as a failed spec
review — send it back to the implementer and re-review.

## Constructing Reviewer Prompts

Per-task reviews are task-scoped gates. The broad review happens once, at the
final whole-branch review. When you fill a reviewer template:

- Do not add open-ended directives like "check all uses" or "run race tests
  if useful" without a concrete, task-specific reason
- Do not ask a reviewer to re-run tests the implementer already ran on the
  same code — the implementer's report carries the test evidence
- Do not pre-judge findings for the reviewer — never instruct a reviewer to
  ignore or not flag a specific issue. If you believe a finding would be a
  false positive, let the reviewer raise it and adjudicate it in the review
  loop. If the prompt you are writing contains "do not flag," "don't treat X
  as a defect," "at most Minor," or "the plan chose" — stop: you are
  pre-judging, usually to spare yourself a review loop.
- The global-constraints block you hand the reviewer is its attention
  lens. Copy the binding requirements verbatim from the plan's Global
  Constraints section or the spec: exact values, exact formats, and the
  stated relationships between components ("same layout as X", "matches
  Y"). The reviewer's template already carries the process rules (YAGNI,
  test hygiene, review method) — the constraints block is for what THIS
  project's spec demands.
- Hand the reviewer its diff as a file: run this skill's
  `scripts/review-package BASE HEAD` and pass the reviewer the file path
  it prints (or, without bash: `git log --oneline`, `git diff --stat`,
  and `git diff -U10` for the range, redirected to one uniquely named
  file). The output never enters your own context, and the reviewer sees
  the commit list, stat summary, and full diff with context in one Read
  call. Use the BASE you recorded before dispatching the implementer —
  never `HEAD~1`, which silently truncates multi-commit tasks.
- A dispatch prompt describes one task, not the session's history. Do not
  paste accumulated prior-task summaries ("state after Tasks 1-3") into
  later dispatches — a real session's dispatch hit 42k chars of which 99%
  was pasted history. A fresh subagent needs its task, the interfaces it
  touches, and the global constraints. Nothing else.
- Dispatch fix subagents for Critical and Important findings. Record Minor
  findings in the progress ledger as you go, and point the final
  whole-branch review at that list so it can triage which must be fixed
  before merge. A roll-up nobody reads is a silent discard.
- A finding labeled plan-mandated — or any finding that conflicts with
  what the plan's text requires — is the human's decision, like any plan
  contradiction: present the finding and the plan text, ask which governs.
  Do not dismiss the finding because the plan mandates it, and do not
  dispatch a fix that contradicts the plan without asking.
- The final whole-branch review gets a package too: run
  `scripts/review-package MERGE_BASE HEAD` (MERGE_BASE = the commit the
  branch started from, e.g. `git merge-base main HEAD`) and include the
  printed path in the final review dispatch, so the final reviewer reads
  one file instead of re-deriving the branch diff with git commands.
- Every fix dispatch carries the implementer contract: the fix subagent
  re-runs the tests covering its change and reports the results. Name the
  covering test files in the dispatch — a one-line fix does not need the
  whole suite. Before re-dispatching the reviewer, confirm the fix report
  contains the covering tests, the command run, and the output; dispatch
  the re-review once all three are present.
- If the final whole-branch review returns findings, dispatch ONE fix
  subagent with the complete findings list — not one fixer per finding.
  Per-finding fixers each rebuild context and re-run suites; a real
  session's final-review fix wave cost more than all its tasks combined.

## File Handoffs

Everything you paste into a dispatch prompt — and everything a subagent
prints back — stays resident in your context for the rest of the session
and is re-read on every later turn. Hand artifacts over as files:

- **Task brief:** before dispatching an implementer, run this skill's
  `scripts/task-brief PLAN_FILE N` — it extracts the task's full text to a
  uniquely named file and prints the path. Compose the dispatch so the
  brief stays the single source of requirements. Your dispatch should
  contain: (1) one line on where this task fits in the project; (2) the
  brief path, introduced as "read this first — it is your requirements,
  with the exact values to use verbatim"; (3) interfaces and decisions
  from earlier tasks that the brief cannot know; (4) your resolution of
  any ambiguity you noticed in the brief; (5) the report-file path and
  report contract. Exact values (numbers, magic strings, signatures, test
  cases) appear only in the brief.
- **Report file:** name the implementer's report file after the brief
  (brief `…/task-N-brief.md` → report `…/task-N-report.md`) and put it in
  the dispatch prompt. The implementer writes the full report there and
  returns only status, commits, a one-line test summary, and concerns.
- **Reviewer inputs:** the task reviewer gets three paths — the same brief
  file, the report file, and the review package — plus the global
  constraints that bind the task.
- Fix dispatches append their fix report (with test results) to the same
  report file and return a short summary; re-reviews read the updated file.

## Durable Progress

Conversation memory does not survive compaction. In real sessions,
controllers that lost their place have re-dispatched entire completed task
sequences — the single most expensive failure observed. Track progress in
a ledger file, not only in todos.

- At skill start, check for a ledger:
  `cat "$(git rev-parse --show-toplevel)/.superpowers/sdd/progress.md"`. Tasks listed there
  as complete are DONE — do not re-dispatch them; resume at the first task
  not marked complete.
- When a task's review comes back clean, append one line to the ledger in
  the same message as your other bookkeeping:
  `Task N: complete (commits <base7>..<head7>, review clean)`.
- The ledger is your recovery map: the commits it names exist in git even
  when your context no longer remembers creating them. After compaction,
  trust the ledger and `git log` over your own recollection.
- `git clean -fdx` will destroy the ledger (it's git-ignored scratch); if
  that happens, recover from `git log`.

## Prompt Templates

- [implementer-prompt.md](implementer-prompt.md) - Dispatch implementer subagent
- [task-reviewer-prompt.md](task-reviewer-prompt.md) - Dispatch task reviewer subagent (spec compliance + code quality)
- Final whole-branch review: use superpowers:requesting-code-review's [code-reviewer.md](../requesting-code-review/code-reviewer.md)

## Example Workflow

```
You: I'm using Subagent-Driven Development to execute this plan.

[Read plan file once: docs/superpowers/plans/feature-plan.md]
[Create todos for all tasks]

Task 1: Hook installation script

[Run task-brief for Task 1; dispatch implementer with brief + report paths + context]

Implementer: "Before I begin - should the hook be installed at user or system level?"

You: "User level (~/.config/superpowers/hooks/)"

Implementer: "Got it. Implementing now..."
[Later] Implementer:
  - Implemented install-hook command
  - Added tests, 5/5 passing
  - Self-review: Found I missed --force flag, added it
  - Committed

[Run review-package, dispatch task reviewer with the printed path]
Task reviewer: Spec ✅ - all requirements met, nothing extra.
  Strengths: Good test coverage, clean. Issues: None. Task quality: Approved.

[Mark Task 1 complete]

Task 2: Recovery modes

[Run task-brief for Task 2; dispatch implementer with brief + report paths + context]

Implementer: [No questions, proceeds]
Implementer:
  - Added verify/repair modes
  - 8/8 tests passing
  - Self-review: All good
  - Committed

[Run review-package, dispatch task reviewer with the printed path]
Task reviewer: Spec ❌:
  - Missing: Progress reporting (spec says "report every 100 items")
  - Extra: Added --json flag (not requested)
  Issues (Important): Magic number (100)

[Dispatch fix subagent with all findings]
Fixer: Removed --json flag, added progress reporting, extracted PROGRESS_INTERVAL constant

[Task reviewer reviews again]
Task reviewer: Spec ✅. Task quality: Approved.

[Mark Task 2 complete]

...

[After all tasks]
[Dispatch final code-reviewer]
Final reviewer: All requirements met, ready to merge

Done!
```

## Advantages

**vs. Manual execution:**
- Subagents follow TDD naturally
- Fresh context per task (no confusion)
- Parallel-safe (subagents don't interfere)
- Subagent can ask questions (before AND during work)

**vs. Executing Plans:**
- Same session (no handoff)
- Continuous progress (no waiting)
- Review checkpoints automatic

**Efficiency gains:**
- Controller curates exactly what context is needed; bulk artifacts move
  as files, not pasted text
- Subagent gets complete information upfront
- Questions surfaced before work begins (not after)

**Quality gates:**
- Self-review catches issues before handoff
- Task review carries two verdicts: spec compliance and code quality
- Review loops ensure fixes actually work
- Spec compliance prevents over/under-building
- Code quality ensures implementation is well-built

**Cost:**
- More subagent invocations (implementer + reviewer per task)
- Controller does more prep work (extracting all tasks upfront)
- Review loops add iterations
- But catches issues early (cheaper than debugging later)

## Red Flags

**Never:**
- Start implementation on main/master branch without explicit user consent
- Skip task review, or accept a report missing either verdict (spec compliance AND task quality are both required)
- Proceed with unfixed issues
- Dispatch multiple implementation subagents in parallel (conflicts)
- Make a subagent read the whole plan file (hand it its task brief —
  `scripts/task-brief` — instead)
- Skip scene-setting context (subagent needs to understand where task fits)
- Ignore subagent questions (answer before letting them proceed)
- Accept "close enough" on spec compliance (reviewer found spec issues = not done)
- Skip review loops (reviewer found issues = implementer fixes = review again)
- Let implementer self-review replace actual review (both are needed)
- Tell a reviewer what not to flag, or pre-rate a finding's severity in the
  dispatch prompt ("treat it as Minor at most") — the plan's example code is
  a starting point, not evidence that its weaknesses were chosen
- Dispatch a task reviewer without a diff file — generate it first
  (`scripts/review-package BASE HEAD`) and name the printed path in the
  prompt
- Move to next task while the review has open Critical/Important issues
- Re-dispatch a task the progress ledger already marks complete — check
  the ledger (and `git log`) after any compaction or resume

**If subagent asks questions:**
- Answer clearly and completely
- Provide additional context if needed
- Don't rush them into implementation

**If reviewer finds issues:**
- Implementer (same subagent) fixes them
- Reviewer reviews again
- Repeat until approved
- Don't skip the re-review

**If subagent fails task:**
- Dispatch fix subagent with specific instructions
- Don't try to fix manually (context pollution)

## Integration

**Required workflow skills:**
- **superpowers:using-git-worktrees** - Ensures isolated workspace (creates one or verifies existing)
- **superpowers:writing-plans** - Creates the plan this skill executes
- **superpowers:requesting-code-review** - Code review template for the final whole-branch review
- **superpowers:finishing-a-development-branch** - Complete development after all tasks

**Subagents should use:**
- **superpowers:test-driven-development** - Subagents follow TDD for each task

**Alternative workflow:**
- **superpowers:executing-plans** - Use for parallel session instead of same-session execution

**Claude:** Setting up: checking for an existing progress ledger, the skill's helper scripts, and creating a feature branch (currently on `main`).
  - `Bash: cat "$(git rev-parse --show-toplevel)/.superpowers/sdd/progress.md" 2>/dev/null || echo "NO LEDGER" echo "=== scripts ===" ls /Users/max/.claude/plugins/cache/c`

**Claude:** That ledger is from a different, completed project ("Email Outreach") — none of those commits are in our current history. It's stale; I'll start a fresh ledger for this plan. The uncommitted `.recall/*` and `templates/outreach_email.txt` are pre-existing and unrelated — I'll leave them untouched.

Creating the feature branch and a fresh ledger:
  - `Bash: cd "$(git rev-parse --show-toplevel)" git checkout -b feat/therapy-cli 2>&1 mkdir -p .superpowers/sdd cat > .superpowers/sdd/progress.md <<'EOF' # SDD Progress`

**Claude:** Branch `feat/therapy-cli` created, base commit `4589002`. Now let me set up task tracking, then start dispatching implementers. Let me run the task-brief script for Task 1 and dispatch the first implementer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `ToolSearch: select:TaskCreate,TaskUpdate`
  - `TaskCreate: Task 1: Rename outreach package to therapy`
  - `TaskCreate: Task 2: CLI scaffolding + packaging`
  - `TaskCreate: Task 3: therapy scrape command`
  - `TaskCreate: Task 4: therapy ingest command`
  - `TaskCreate: Task 5: confirm hook in runner`
  - `TaskCreate: Task 6: therapy send command`
  - `TaskCreate: Task 7: inspection store queries`
  - `TaskCreate: Task 8: status/log/providers commands`
  - `TaskCreate: Task 9: migrate command + remove old scripts`
  - `TaskCreate: Task 10: docs + full verification`

**Claude:** Pre-flight scan of the plan is clean (no task contradicts the Global Constraints). Starting Task 1.
  - `TaskUpdate: 1`
  - `Agent: Task 1 rename package`

**Claude:** Task 1 implementer is running (renaming the package — a mechanical, dependency-foundational step, so the rest of the plan waits on it). I'll review its work the moment it reports back, then dispatch the task reviewer and proceed through the remaining tasks. I'll keep going continuously and only surface if something blocks.

**You:** <task-notification>
<task-id>a736809f71c2f54d7</task-id>
<tool-use-id>toolu_01GK9ZzKYUfJniyupx2Z3BPF</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a736809f71c2f54d7.output</output-file>
<status>completed</status>
<summary>Agent "Task 1 rename package" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**DONE**

- Commit: `ec73fb7`
- Tests: 89 passed, 0 failures (`uv run pytest -q`)
- `.recall/` and `templates/` were NOT staged or committed
- No concerns — pure mechanical rename, no logic changed</result>
<usage><subagent_tokens>28839</subagent_tokens><tool_uses>15</tool_uses><duration_ms>74587</duration_ms></usage>
</task-notification>

**Claude:** Task 1 implementer reports DONE (commit `ec73fb7`, 89 passed). Generating the review package and dispatching the task reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`

**Claude:** Unrelated files remain unstaged (good). Dispatching the Task 1 reviewer.
  - `Agent: Task 1 review`

**Claude:** Task 1 reviewer dispatched. Waiting for its verdict before marking the task complete and moving to Task 2.

**You:** <task-notification>
<task-id>a757274703e4cc482</task-id>
<tool-use-id>toolu_01Dwz8BfbzKMYVTQXUeRBC81</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a757274703e4cc482.output</output-file>
<status>completed</status>
<summary>Agent "Task 1 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>I have everything I need. Here is the review.

---

## Review: Task 1 — `outreach` → `therapy` package rename

### 1. SPEC COMPLIANCE: ❌

The rename is mechanically correct for imports, but there is one out-of-scope content change:

**Critical: `therapy/docs.md` line 19 — `send_outreach.py` renamed to `send_therapy.py` in documentation**

The diff changes this line in `docs.md`:
```
- `scrape_all.py` (crawl stage) and `send_outreach.py` (email stage). Nothing imports back into `outreach`; ...
+ `scrape_all.py` (crawl stage) and `send_therapy.py` (email stage). Nothing imports back into
```

The actual file at the repo root is still named `send_outreach.py` — confirmed by `ls /Users/max/github/therapy/`. The spec constraint is explicit: "NO logic, signature, or string-content changes other than module import paths." This edit changes a documentation reference to a filename that was not part of this task, and makes the docs factually incorrect (the CLI script was not renamed). It is a behavioral-scope violation hidden inside what looks like a docs-only file.

The two other `docs.md` changes (`data/outreach.db` → `data/therapy.db` in the ASCII diagram) are also beyond the stated scope (import path substitutions only), though these are lower severity since the DB filename is not prescribed by the spec.

Everything else checks out:
- All 11 package files are pure git renames (R100/R099/R098/R097 — only in-file import strings changed).
- All 9 test files: only `from outreach` / `import outreach` / `patch("outreach.` strings replaced with `therapy`.
- No remaining `from outreach` or `import outreach` anywhere in `therapy/` or `tests/`.
- The surviving `outreach` occurrences in `therapy/` are docstring/comment prose ("outreach emails", "eligible for outreach") — correct, as confirmed by the implementer.
- `.recall/` and `templates/outreach_email.txt` were NOT committed. Confirmed by `git show ec73fb7 --name-status`.
- The `OUTREACH_DB` env-var name is unchanged (it is a config field name, not a module path) — correct to leave it alone.

---

### 2. CODE QUALITY: Changes needed

**Critical — `docs.md`: `send_outreach.py` reference changed to `send_therapy.py`**
The CLI entry point script was not renamed in this commit. The docs now refer to a file that does not exist (`send_therapy.py`). This needs to be reverted to `send_outreach.py`, or the rename of that CLI script needs to happen as a separate, intentional task.

**Minor — `docs.md`: DB path references changed**
The ASCII diagram now shows `data/therapy.db` but the actual default DB path is controlled by the `OUTREACH_DB` env var, not hardcoded. These are documentation edits outside the task scope. Not harmful if the intent is to eventually change the DB filename, but they were not authorized by this task's spec.

**Minor — test fixture values `"data/therapy.db"` / `str(tmp_path / "therapy.db")`**
The test fixtures changed `"data/outreach.db"` to `"data/therapy.db"` as test-only path strings passed to `Config(outreach_db=...)`. These are test-internal literals, not import paths — they're out of scope per the spec. They don't break anything (the env-var name `OUTREACH_DB` is unchanged, and the tests use `tmp_path` for real filesystem paths), but they are content changes beyond import-path substitution. Whether this is desirable is a product decision, not a rename decision.

---

### Summary

| Area | Status |
|---|---|
| Package dir moved correctly | Pass |
| All import strings updated | Pass |
| No stale `outreach` imports | Pass |
| Protected files excluded from commit | Pass |
| Scope constraint (imports only) | **Fail** — `docs.md` `send_therapy.py` ref + DB path strings + test fixture literals changed |
| Tests 89/89 | Pass (per report; plausible given no logic changes) |

The blocking issue for a ✅ verdict is the `send_therapy.py` reference in `docs.md`, which makes the documentation incorrect and violates the behavior-neutral constraint. Reverting that one line (and optionally the DB path strings in docs.md and test fixtures, depending on whether those are intentional) would bring this into compliance.</result>
<usage><subagent_tokens>36455</subagent_tokens><tool_uses>10</tool_uses><duration_ms>52868</duration_ms></usage>
</task-notification>

**Claude:** The reviewer caught a real Critical issue: the rename's `sed` pattern `outreach\.` was too broad and also rewrote **path/filename strings** — `send_outreach.py`→`send_therapy.py` and `data/outreach.db`→`data/therapy.db` in `docs.md`, plus `"data/outreach.db"`→`"data/therapy.db"` test literals. Those aren't import paths and must revert. Let me pinpoint every affected occurrence so the fix is exact.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== therapy.db / send_therapy occurrences in tracked files (committed state) ===" grep -rn "therapy\.db\|send_therap`

**Claude:** I have the exact list. All over-substituted occurrences are path/filename string literals (in `therapy/docs.md` and five test files) — none are Python import paths. The root-level `docs.md` was untouched and is still correct. Dispatching a fix subagent with the precise reverts.
  - `Agent: Task 1 fix over-broad rename`

**Claude:** Task 1 fix subagent is running (reverting the over-broad path-string substitutions). I'll re-review once it reports, then mark Task 1 complete.

**You:** <task-notification>
<task-id>adecdee00694098d7</task-id>
<tool-use-id>toolu_01XPxvcN8zaMtcXJmy6N7R3N</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/adecdee00694098d7.output</output-file>
<status>completed</status>
<summary>Agent "Task 1 fix over-broad rename" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Done.

**Status:** Complete  
**Commit hash:** `6572d1b`  
**Tests:** 89 passed in 0.32s, 0 failed  
**Grep 1** (`therapy.db|send_therapy` in therapy/tests): empty — clean  
**Grep 2** (`import outreach|from outreach` in therapy/tests): empty — clean</result>
<usage><subagent_tokens>24861</subagent_tokens><tool_uses>7</tool_uses><duration_ms>37907</duration_ms></usage>
</task-notification>

**Claude:** Fix verified by both greps and the full suite. Let me do a quick self-check of the fix diff to confirm no import paths regressed, then mark Task 1 complete.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== fix commit diff ===" git show 6572d1b --stat | tail -10 echo "=== confirm imports still therapy, paths reverted`

**Claude:** Clean: imports remain `therapy.*`, path strings reverted to `outreach`, suite green. Task 1 complete. Updating the ledger and starting Task 2.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 1: complete (commits 4589002..6572d1b, review clean after 1 fix — over-broad sed reverted; 89 passed)" >> .supe`
  - `TaskUpdate: 1`
  - `TaskUpdate: 2`

**Claude:** Task 1 done (commits `4589002..6572d1b`). Dispatching Task 2 implementer (CLI scaffolding + packaging).
  - `Agent: Task 2 CLI scaffolding`

**Claude:** Task 2 implementer running. Will review on completion.

**You:** <task-notification>
<task-id>af936c0d361bab241</task-id>
<tool-use-id>toolu_011ViDu9E6NxmBzyWW1T1EdY</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/af936c0d361bab241.output</output-file>
<status>completed</status>
<summary>Agent "Task 2 CLI scaffolding" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**STATUS: DONE**

**Commit:** `c24eafd` — feat: add therapy CLI root group and packaging entry point

**Tests:** 91 passed (89 prior + 2 new), 0 failures

**Concerns:** The brief omitted `[tool.uv] package = true` and `[build-system]` from the pyproject.toml changes, but both were required for `uv run therapy` to work — without them, uv warns and skips entry point installation. Added `setuptools.build_meta` as the build backend and scoped `packages.find` to `include = ["therapy*"]` to prevent setuptools from accidentally picking up `data/`, `research/`, and `templates/`. `.recall/` and `templates/` were not committed.</result>
<usage><subagent_tokens>36075</subagent_tokens><tool_uses>33</tool_uses><duration_ms>156267</duration_ms></usage>
</task-notification>

**Claude:** Task 2 DONE (commit `c24eafd`, 91 passed). The implementer added `[build-system]` + `[tool.uv] package=true` + scoped `packages.find` — a justified addition needed for the console script to actually install. Generating the review package and dispatching the reviewer to verify the packaging is sound.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`

**Claude:** Entry point works (`therapy, version 0.1.0`). Let me confirm the commit didn't capture the unrelated files, then dispatch the reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== files in commit c24eafd ===" git show c24eafd --name-only --format="" | grep -E "recall|templates/outreach" && e`

**Claude:** Commit is clean (only intended files + uv.lock). Dispatching the Task 2 reviewer.
  - `Agent: Task 2 review`

**Claude:** Task 2 reviewer dispatched. Awaiting verdict.

**You:** <task-notification>
<task-id>af82cf230f8b74e42</task-id>
<tool-use-id>toolu_0144pcSd25RyGdWNFwVk1D4M</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/af82cf230f8b74e42.output</output-file>
<status>completed</status>
<summary>Agent "Task 2 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>I have everything I need. Here is the full review.

---

## Review: Task 2 — CLI scaffolding, root group, entry points, deps

### Spec Compliance: ✅ PASS

Every requirement is met:

| Requirement | Status |
|---|---|
| `therapy/__init__.py` exports `__version__ = "0.1.0"` | ✅ |
| `therapy/cli/__init__.py` defines `cli` as `click.Group` | ✅ |
| Root group has `--version` option | ✅ (`@click.version_option(__version__, "--version", prog_name="therapy")`) |
| Root group has `-h/--help` via `context_settings` | ✅ (`help_option_names: ["-h", "--help"]`) |
| `therapy/__main__.py` created | ✅ |
| `[project.scripts] therapy = "therapy.cli:cli"` | ✅ |
| `load_dotenv()` called inside the group callback | ✅ |
| Notebook deps removed (`beautifulsoup4`, `lxml`, `pandas`, `jupyter`, `ipykernel`, `openpyxl`) | ✅ |
| Only `click` and `python-dotenv` remain as runtime deps | ✅ (confirmed by `uv tree`: 2 runtime deps + pytest dev group) |
| `.recall/*` and `templates/` not committed | ✅ (implementer confirmed; git status at session start shows those as unstaged modifications only) |
| Tests `test_version_flag_prints_version` and `test_help_lists_no_crash` match brief exactly | ✅ |
| `tests/cli/__init__.py` created | ✅ |

Nothing is missing. Nothing extra was added beyond the justified packaging config.

---

### Code Quality: APPROVED (with one Minor note)

#### Packaging addition — correct and necessary

The `[build-system]` / `[tool.uv] package = true` / `[tool.setuptools.packages.find]` addition is **correct and required**. Without `package = true`, uv treats the project as an application (not an editable install) and silently skips `[project.scripts]` entry points. The implementer's explanation in the report is accurate.

The specific choices are sound:

- `requires = ["setuptools&gt;=70"]` is a reasonable floor (PEP 660 editable installs stabilized in 68; 70 avoids a known deprecation warning on newer Python). No concerns.
- `build-backend = "setuptools.build_meta"` is the correct canonical backend name. The legacy `setuptools.backends.legacy:build` the implementer mentions avoiding is indeed wrong for this use case.
- `include = ["therapy*"]` in `[tool.setuptools.packages.find]` correctly matches both `therapy` (the top-level package) and `therapy.cli` (the subpackage) — setuptools' find mechanism translates the glob `therapy*` to match package names starting with `therapy`, which covers `therapy` and `therapy.cli`. It will not accidentally pick up `tests`, `data`, `research`, or `templates` (none of which contain `__init__.py` or would match `therapy*`). This is correct.

`uv tree` confirms the net result: 9 packages total, only `click` and `python-dotenv` as runtime deps — exactly right.

#### CLI group definition

- `load_dotenv()` is correctly placed in the group callback body (not at module import time), so it fires before any subcommand runs. This is the correct pattern for deferred env loading.
- `from __future__ import annotations` present — consistent with codebase convention.
- No bare `print` calls; no `click.echo` needed here since the group itself produces no output.

#### Tests

**Minor — `test_help_lists_no_crash` asserts very little.** Checking for `"Usage"` in output is essentially a crash guard — if Click renders a help page at all, it will contain "Usage". This is fine as a smoke test for this stub stage, and the name accurately signals intent (`no_crash`). However, once real subcommands are added in later tasks, this test should be upgraded to assert command names appear in help output. **Not a blocker — flag for a later task.**

Both assertions in `test_version_flag_prints_version` are meaningful: `exit_code == 0` and `__version__ in result.output` (the latter pins to the actual version string, not a hardcoded literal, which is correct).

---

### Summary

**Spec ✅** — fully compliant, nothing missing or spurious.

**Code quality: Approved** — the beyond-brief packaging additions are correct and necessary. One Minor note: `test_help_lists_no_crash` is a valid smoke test now but should be strengthened when subcommands land. No blockers.</result>
<usage><subagent_tokens>44250</subagent_tokens><tool_uses>10</tool_uses><duration_ms>45399</duration_ms></usage>
</task-notification>

**Claude:** Task 2 reviewed clean (Spec ✅, Quality Approved). One Minor recorded for later: `test_help_lists_no_crash` should assert subcommand names once commands exist. Marking complete and moving to Task 3.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 2: complete (commits 6572d1b..c24eafd, review clean — Minor: strengthen test_help_lists_no_crash to assert subc`
  - `TaskUpdate: 2`
  - `TaskUpdate: 3`
  - `Agent: Task 3 scrape command`

**Claude:** Task 3 implementer running (porting the scraper into `therapy scrape`). Will review on completion.

**You:** <task-notification>
<task-id>a98a332950d7373e8</task-id>
<tool-use-id>toolu_01PZ2PJgH1AknFf9pgu1soKf</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a98a332950d7373e8.output</output-file>
<status>completed</status>
<summary>Agent "Task 3 scrape command" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**DONE** — commit `0582249`

Test summary: `uv run pytest -q` → **93 passed, 0 failures** (2 new tests in `tests/cli/test_scrape_cli.py`).

Two minor deviations from the brief's exact code, both required to make the tests pass:

1. **Module registration**: Used `import therapy.cli.scrape as _scrape_module` + `cli.add_command(_scrape_module.scrape)` instead of `from therapy.cli.scrape import scrape`. The `from ... import scrape` form shadows the submodule name in `therapy.cli`'s namespace, causing monkeypatch to find the Command object instead of the module when resolving `therapy.cli.scrape.crawl_area`.

2. **Lazy search callable**: Used `lambda *a, **k: client.search(*a, **k)` instead of `client.search` directly. The test patches `SearchClient` to return a bare `object()`, so evaluating `client.search` at call-site raises `AttributeError` before the patched `crawl_area` is invoked. The lambda defers the attribute access, which is never reached when `crawl_area` is mocked.</result>
<usage><subagent_tokens>41414</subagent_tokens><tool_uses>26</tool_uses><duration_ms>200980</duration_ms></usage>
</task-notification>

**Claude:** Task 3 DONE (commit `0582249`, 93 passed), but the implementer flagged two deviations where it **changed production code shape to satisfy weak test stubs**. That's a review-worthy smell — let me inspect the actual code before deciding.
  - `Read: /Users/max/github/therapy/therapy/cli/scrape.py`
  - `Read: /Users/max/github/therapy/therapy/cli/__init__.py`
  - `Read: /Users/max/github/therapy/tests/cli/test_scrape_cli.py`

**Claude:** Both deviations confirmed. Deviation 1 (the `import ... as _scrape_module` registration) is a legitimate fix for a real import-shadowing gotcha. Deviation 2 is the concern: `crawl_area(lambda *a, **k: client.search(*a, **k), ...)` contorts **production** code purely because the test stubs `SearchClient` as a bare `object()` with no `.search`. The right fix is test-side. I'll let the reviewer adjudicate independently. Generating the review package.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `Agent: Task 3 review`

**Claude:** Task 3 reviewer dispatched to adjudicate the two deviations. Awaiting verdict.

**You:** <task-notification>
<task-id>a9143c4c463ce76db</task-id>
<tool-use-id>toolu_01KJdFc4GbSXPbfugJdAhnFG</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a9143c4c463ce76db.output</output-file>
<status>completed</status>
<summary>Agent "Task 3 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>## Code Review: Task 3 — `therapy scrape` command

---

### Verdict 1: SPEC COMPLIANCE — ✅ PASS

Every brief requirement is satisfied:

| Requirement | Status |
|---|---|
| Command name `scrape` registered on `cli` | ✅ |
| `--lat/--lon/--radius/--out` with correct Leipzig defaults | ✅ |
| `envvar=` for `SCRAPE_LAT`, `SCRAPE_LON`, `SCRAPE_RADIUS_KM`, `SEARCH_JSON` | ✅ |
| `--dry-run` makes no requests (test proves it) | ✅ |
| `--no-backup` flag present | ✅ |
| No call to `load_config()` | ✅ |
| `therapy/scrape.py` not modified (only 3 files in diff) | ✅ |
| `click.echo`/`click.secho` used throughout, no bare `print` | ✅ |
| Module constants `DEFAULT_LAT`, `DEFAULT_LON`, `DEFAULT_RADIUS_KM`, `DEFAULT_OUT`, `_estimate_tiles` all present | ✅ |
| Tests make no live network requests | ✅ |
| Output string "Dry run" present | ✅ |
| Output string "1 unique providers" covered by `test_scrape_writes_output` | ✅ |
| 93 passed / 0 failures (up from 91) | ✅ |

---

### Verdict 2: CODE QUALITY

#### Deviation 1 — Import style in `therapy/cli/__init__.py`

**Implementer's claim:** `from therapy.cli.scrape import scrape` would shadow the submodule name in `therapy.cli`'s namespace, breaking `monkeypatch.setattr("therapy.cli.scrape.crawl_area", ...)`.

**Assessment: The claim is correct.** Python's import machinery works as follows: executing `from therapy.cli.scrape import scrape` inside `therapy/cli/__init__.py` sets `therapy.cli.scrape` as an attribute on the `therapy.cli` module object to the `Command` instance, not the submodule. When monkeypatch resolves the dotted string `"therapy.cli.scrape.crawl_area"`, it does `getattr(therapy.cli, "scrape")` first, gets the Command, then tries `getattr(Command, "crawl_area")` — which fails.

**Is the chosen form acceptable?** The `import … as _scrape_module` idiom is a known, documented workaround for exactly this pattern and is the cleanest solution available in a package `__init__`. It preserves the submodule reference intact while keeping the registration one-liner.

**Is there a cleaner alternative?** One alternative is to move the `add_command` call into a separate loader function or to register from outside `__init__` (e.g., in `__main__.py`). But given that the comment in `__init__` already says "Subcommands are registered here by later tasks via `cli.add_command(...)`", the chosen approach fits the established pattern for this file. The underscore prefix (`_scrape_module`) appropriately signals it is an implementation detail.

**Classification: Minor** — deviation from the brief is justified and the chosen idiom is idiomatic Python for this exact shadowing problem.

---

#### Deviation 2 — Lambda wrapper around `client.search` (line 46 of `scrape.py`)

**Implementer's claim:** The test stubs `SearchClient` to return a bare `object()`, so `client.search` raises `AttributeError` before the patched `crawl_area` is called.

**Assessment: This is production code being contorted to satisfy a weak test stub. The implementer is correct that the lambda works around the problem, but they identified the wrong fix.**

The root cause is in the test: `lambda *a, **k: object()` returns an object with no `.search` attribute. Since `crawl_area` is already monkeypatched to not call anything on `client`, the stub only needs to return something that has a `.search` attribute — it will never be invoked. The correct fix is to use a proper stub in the test:

```python
import types
monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
```

The production call `crawl_area(client.search, ...)` is the direct, honest form: it passes the callable reference and is the exact pattern from the brief. The lambda wrapper `lambda *a, **k: client.search(*a, **k)` is a thin forwarder that adds no value in production — it just delays attribute lookup by one call frame. There is no performance concern, but it is a conceptual smell: the production code is now structured around a test artifact.

**Classification: Important** — the lambda wrapper is a symptom of a weak test stub. The correct fix is to revert line 46 to `crawl_area(client.search, lat, lon, radius, stats=stats)` and update the test's `SearchClient` stub to return a `SimpleNamespace` (or a `MagicMock`) with a `.search` attribute. The lambda is not harmful in production but it is the wrong layer at which to solve the problem.

---

#### Additional observations

**Test hygiene — `test_scrape_writes_output`:** The assertion `assert "1 unique providers" in result.output` is meaningful and tied to real logic (the `emailable` counter and output format string). The file-existence check `assert out.exists()` verifies the write path ran. Coverage is adequate for a port.

**`test_scrape_dry_run_makes_no_requests`:** The counter `called["crawl"]` proves `crawl_area` was not invoked, not just that the exit code is 0. This is correctly structured.

**Import placement in `__init__.py`:** The `import therapy.cli.scrape as _scrape_module` line appears after the `cli` group definition but is placed inline (not at the top of the file). This is a side-effect import at module level, which is acceptable for command registration, but is stylistically awkward — it sits below the group definition rather than at the top with other imports. Not a functional issue.

**Classification: Minor.**

---

### Summary

| # | Finding | Classification |
|---|---|---|
| 1 | Lambda wrapper in production code masks a weak test stub; revert to `client.search` and fix the stub | **Important** |
| 2 | Import-as idiom for registration is correct and justified | Minor |
| 3 | Inline import placement inside `__init__.py` is slightly awkward | Minor |

**Gate decision: Conditional pass.** The spec compliance is complete and nothing here is a blocker for integration. Deviation 2 should be fixed before merge: revert line 46 of `therapy/cli/scrape.py` to `crawl_area(client.search, lat, lon, radius, stats=stats)` and update the test stub to `lambda *a, **k: types.SimpleNamespace(search=object())`. Deviation 1 is acceptable as-is.</result>
<usage><subagent_tokens>28472</subagent_tokens><tool_uses>3</tool_uses><duration_ms>41059</duration_ms></usage>
</task-notification>

**Claude:** Reviewer: Spec ✅, one **Important** finding I agree with — revert the production lambda to `crawl_area(client.search, ...)` and fix the test stub instead. The two Minors (import-as idiom, inline import placement) are acceptable as-is; I'll record them. Dispatching the fix.
  - `Agent: Task 3 fix lambda smell`

**Claude:** Task 3 fix running. Will verify and complete on return.

**You:** <task-notification>
<task-id>a893bb2578377bb9e</task-id>
<tool-use-id>toolu_01JVDnRhpPdoFVCAsRCxQdQ3</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a893bb2578377bb9e.output</output-file>
<status>completed</status>
<summary>Agent "Task 3 fix lambda smell" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Done.

**Status:** Complete
**Commit:** `369a1c2`
**Tests:** `tests/cli/test_scrape_cli.py` 2 passed; full suite 93 passed, 0 failed</result>
<usage><subagent_tokens>28070</subagent_tokens><tool_uses>12</tool_uses><duration_ms>48522</duration_ms></usage>
</task-notification>
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== verify production call is direct, no forwarder lambda ===" grep -n "crawl_area(client.search" therapy/cli/scrape`

**Claude:** Fix verified: production passes `client.search` directly, test stub corrected, suite green. Task 3 complete. Updating ledger and starting Task 4.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 3: complete (commits c24eafd..369a1c2, review clean after 1 fix — Important: reverted production lambda to clie`
  - `TaskUpdate: 3`
  - `TaskUpdate: 4`

**Claude:** Task 3 done (commits `c24eafd..369a1c2`). Dispatching Task 4 implementer (`therapy ingest`).
  - `Agent: Task 4 ingest command`

**Claude:** Task 4 implementer running. Will review on completion.

**You:** <task-notification>
<task-id>adc06775a12d19ff3</task-id>
<tool-use-id>toolu_01ANyvFGggaYwynsR1qkJWuw</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/adc06775a12d19ff3.output</output-file>
<status>completed</status>
<summary>Agent "Task 4 ingest command" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status: COMPLETE**

**Commit:** `af99b8f` — feat: add therapy ingest command

**Test summary:** `uv run pytest -q` → 94 passed, 0 failures (was 93); `tests/cli/test_ingest_cli.py` → 1 passed.

**Concerns:** None. `.recall/` and `templates/` were not staged or committed.</result>
<usage><subagent_tokens>30791</subagent_tokens><tool_uses>17</tool_uses><duration_ms>89075</duration_ms></usage>
</task-notification>

**Claude:** Task 4 DONE (commit `af99b8f`, 94 passed). Generating review package and dispatching the reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `Agent: Task 4 review`

**Claude:** Task 4 reviewer dispatched. Awaiting verdict.

**You:** <task-notification>
<task-id>ab45c8ad60cc21b4e</task-id>
<tool-use-id>toolu_018wcRKnZdAJDC2DAj5dqsQh</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/ab45c8ad60cc21b4e.output</output-file>
<status>completed</status>
<summary>Agent "Task 4 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>## Code Review: Task 4 — `therapy ingest` command

---

### 1. SPEC COMPLIANCE: ✅ PASS

Every requirement is satisfied:

| Requirement | Status |
|---|---|
| Command name `ingest` | ✅ `@click.command()` on function `ingest` |
| Positional JSON paths, `nargs=-1, required=True` | ✅ exact match |
| `--db` with `envvar="OUTREACH_DB"`, default `data/outreach.db` | ✅ exact match |
| Calls `load_providers` | ✅ |
| Calls `init_db` | ✅ |
| Calls `upsert_providers` | ✅ |
| Closes connection | ✅ (in `finally`) |
| No `load_config()` call | ✅ not imported, not called |
| Uses `click.echo`, not bare `print` | ✅ |
| Registered in `__init__.py` via module-import style | ✅ `import therapy.cli.ingest as _ingest_module; cli.add_command(_ingest_module.ingest)` |
| Domain modules not modified | ✅ diff touches only the 3 specified files |

---

### 2. CODE QUALITY

**Connection handling — ✅ Correct**

The `try/finally` wraps only `upsert_providers`, and `conn.close()` is in the `finally`. This is correct: `init_db` returns a connection, and the close is guaranteed even if `upsert_providers` raises. One subtle note: `click.echo(...)` appears *after* the `finally` block, meaning it only runs if no exception escaped — that is the right behavior (do not report success on failure).

**Output assertion — Minor concern**

The test asserts `"1" in result.output`. This checks that the string `"1"` appears somewhere in the output. The actual output is:

```
Ingested 1 providers from 1 file(s) into /tmp/…/out.db.
```

The assertion will pass because both `"1"` values appear in the sentence, but it is weakly specified — the string `"1"` would match almost anything. The brief specifies this exact assertion, so the implementer followed the spec faithfully, but the assertion adds minimal signal over exit-code-0 alone.

**DB assertion — ✅ Meaningful**

```python
assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
```

This directly verifies a row landed in the database. It is the load-bearing assertion in the test and makes the test genuinely valuable.

**No `show_default=True` concern** — `show_default=True` is present in the implementation, which is a nice UX touch not required by spec but not prohibited either. Minor positive.

---

### Findings

| Severity | Finding |
|---|---|
| Minor | `"1" in result.output` is a weak string match — would pass if the output contained the digit `1` for any reason. A stronger assertion would be `"Ingested 1 providers"` or a regex. This came from the brief verbatim, so it is not an implementer mistake, but worth tightening in a follow-up. |

No Critical or Important findings. The implementation is minimal, correct, and matches the spec exactly. The DB-level assertion makes the test genuinely meaningful. Connection is safely closed under the `finally`. Domain modules are untouched.

**Verdict: APPROVE.**</result>
<usage><subagent_tokens>25396</subagent_tokens><tool_uses>3</tool_uses><duration_ms>23077</duration_ms></usage>
</task-notification>

**Claude:** Task 4 reviewed clean (Spec ✅, Approve). One Minor recorded (weak `"1" in output` assertion, but the DB-count assertion is load-bearing). Marking complete, on to Task 5 (the runner confirm hook).
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 4: complete (commits 369a1c2..af99b8f, review clean — Minor: weak '1' in output assertion, but DB COUNT asserti`
  - `TaskUpdate: 4`
  - `TaskUpdate: 5`

**Claude:** Task 5 touches the tested core (`runner.py`) and its test references a fixture that doesn't exist — the brief notes the implementer must mirror the existing `_run_live` test setup. Dispatching with explicit guidance on that.
  - `Agent: Task 5 runner confirm hook`

**Claude:** Task 5 implementer running. Will review on completion.

**You:** <task-notification>
<task-id>ab988d492fa96e2bd</task-id>
<tool-use-id>toolu_01NNLzZte2PELE9uPbuyRXAi</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/ab988d492fa96e2bd.output</output-file>
<status>completed</status>
<summary>Agent "Task 5 runner confirm hook" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status:** COMPLETE

**Commit:** `659a696` — feat: add confirmation hook to live send path

**Test:** `test_live_confirm_false_sends_nothing` — inline setup (single emailable provider in `tmp_path`, same pattern as the `config` fixture), monkeypatches `therapy.runner.connect` to raise `AssertionError` if called, then asserts `result.sent == 0` when `confirm` returns `False`. 95 passed / 0 failures across the full suite.

**Concerns:** None. `.recall/` and `templates/outreach_email.txt` were not staged.</result>
<usage><subagent_tokens>36166</subagent_tokens><tool_uses>18</tool_uses><duration_ms>103560</duration_ms></usage>
</task-notification>

**Claude:** Task 5 DONE (commit `659a696`, 95 passed). This modified the tested core, so the review must confirm the `confirm=None` path is byte-for-byte unchanged. Generating the review package.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `Agent: Task 5 review`

**Claude:** Task 5 reviewer dispatched. Awaiting verdict.

**You:** <task-notification>
<task-id>aeaa78885a58555e8</task-id>
<tool-use-id>toolu_01F17CqqgcAR2iRBfQDogE71</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/aeaa78885a58555e8.output</output-file>
<status>completed</status>
<summary>Agent "Task 5 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Both files are in hand. Here is the full review.

---

## Verdict 1: SPEC COMPLIANCE — ✅

Every constraint from the plan is met:

| Constraint | Status |
|---|---|
| `run()` signature: `confirm: Callable[[list[Provider], int], bool] \| None = None` | ✅ Matches exactly (runner.py line 36) |
| `from collections.abc import Callable` imported | ✅ Line 5 |
| `confirm` threaded through `run` → `_run_live` | ✅ Line 59, 115 |
| `pending` computed as `[p for p in providers if not is_sent(conn, p.email)[0]]` | ✅ Lines 123–124 |
| `already = total - len(pending)` | ✅ Line 125 |
| Abort prints a message and returns `result` (unchanged `RunResult()` with all zeros) | ✅ Lines 126–128 |
| Confirm block placed after `providers`/`limit` computed and before `smtp = connect(config)` | ✅ Lines 122–129 vs. line 129 |

One minor terminology note: the spec says "abort with nothing sent (`RunResult()` unchanged)" — the implementation returns the local `result` variable (which equals `RunResult()` since nothing has been incremented), not a freshly constructed `RunResult()`. These are semantically identical. No issue.

---

## Verdict 2: CODE QUALITY

### `confirm=None` path is genuinely unchanged — ✅

The entire new block is wrapped in `if confirm is not None:` (line 122). When `confirm` is `None`, the block is fully skipped: no extra DB reads, no reordered operations, no new side effects. The send loop below is byte-for-byte identical to before. The None path is a strict no-op.

### Test hygiene — ✅ with one observation

The test `test_live_confirm_false_sends_nothing` proves no send occurred via two independent mechanisms:

1. `monkeypatch.setattr("therapy.runner.connect", lambda c: (_ for _ in ()).throw(AssertionError("connected")))` — any SMTP connection attempt raises `AssertionError`, which would propagate out and fail the test. This is the strong guard.
2. `assert result.sent == 0`, `result.failed == 0`, `result.skipped == 0` — checks the returned result.

The test cannot pass if a send occurred, because the monkeypatched `connect` would explode first. The two-layer approach is solid.

**Minor observation (not blocking):** The test does not assert that the printed "Aborted — nothing sent." message was emitted (e.g., via `capsys`). This means a future refactor that silently dropped the abort message would still pass. Given that the message content isn't part of the formal spec contract (it's UX, not behavior), this is acceptable — but worth noting.

### Edge case: `confirm` returns True — ✅

When `confirm` returns `True` (the `if not confirm(...)` guard is False), execution falls through to `smtp = connect(config)` and enters the existing send loop unchanged. The `pending` list is computed for the hook call but is not used again — the loop re-checks `is_sent` per-provider independently (line 132). This means:

- No double-counting: the loop's own `is_sent` check is the authoritative gate, same as always.
- No skipped throttle: the sleep logic (line 156–159) is untouched and runs between sends as before.
- The `pending` pre-computation for the hook call does add N extra `is_sent` calls (one per emailable provider) on confirmed runs. This is a slight performance cost, but these are SQLite reads and entirely negligible for this workload. Not a correctness issue.

### One edge case worth noting (Minor)

If `confirm=None` and the DB has previously-sent providers in the list, the existing send loop handles them via `is_sent` on line 132. When `confirm is not None`, the `pending` pre-computation at line 123 also calls `is_sent` for all providers, and then the loop calls it again per-provider at line 132. This means when `confirm` is provided and returns `True`, each provider's email is checked twice against the DB. The second check (line 132) is still the authoritative one, so behavior is correct — it's just a minor redundancy. The spec explicitly requires this formulation for `pending`, so it's inherent to the design, not an implementation defect.

---

## Summary

**SPEC COMPLIANCE: ✅** — All constraints met exactly.

**CODE QUALITY: ✅** — No behavioral regressions to the None path. The test is genuinely protective (monkeypatched connect ensures no send can silently pass). The True-return edge case runs the loop normally with correct throttling and no double-counting. One minor redundancy (double `is_sent` calls per provider on confirmed live runs) is by-design per the spec and harmless at this scale. The only cosmetic gap is no assertion on the abort print string — classify **Minor**, no action required.</result>
<usage><subagent_tokens>29304</subagent_tokens><tool_uses>4</tool_uses><duration_ms>34887</duration_ms></usage>
</task-notification>

**Claude:** Task 5 reviewed clean (Spec ✅, Quality ✅). Both Minors are by-design/cosmetic — no action. Marking complete, on to Task 6 (the guarded `send` command — the safety-critical one).
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 5: complete (commits af99b8f..659a696, review clean — confirm=None path strictly unchanged; Minors by-design: n`
  - `TaskUpdate: 5`
  - `TaskUpdate: 6`

**Claude:** Task 6 is the safety-critical guarded `send`. Its tests monkeypatch `therapy.cli.send.run`/`load_config`, so the registration-shadowing idiom is mandatory here. Dispatching with that emphasis.
  - `Agent: Task 6 send command`

**Claude:** Task 6 implementer running (the safety-critical send command). Will review carefully on completion.

**You:** <task-notification>
<task-id>a404c9b08b33715b0</task-id>
<tool-use-id>toolu_01YFmoXZPgo4Xd53n8b4y2x5</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a404c9b08b33715b0.output</output-file>
<status>completed</status>
<summary>Agent "Task 6 send command" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status: COMPLETE**

Commit: `1a8062a` — "feat: add guarded therapy send command"

Tests: `uv run pytest tests/cli/test_send_cli.py -q` → 4 passed; `uv run pytest -q` → 99 passed (up from 95), 0 failures.

No concerns. Used the module-import idiom (`import therapy.cli.send as _send_module; cli.add_command(_send_module.send)`) matching the existing scrape/ingest pattern — monkeypatches work correctly. `.recall/` and `templates/` files were not committed.</result>
<usage><subagent_tokens>37219</subagent_tokens><tool_uses>21</tool_uses><duration_ms>128597</duration_ms></usage>
</task-notification>

**Claude:** Task 6 DONE (commit `1a8062a`, 99 passed). Given this command sends real email, I'll both spot-check the guard myself and dispatch a focused reviewer.
  - `Read: /Users/max/github/therapy/therapy/cli/send.py`
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`

**Claude:** The guard logic is correct: only a bare live send gets the prompt callback; `--dry-run`/`--test-email`/`--yes` all pass `confirm=None` and route through the appropriate runner branch. Dispatching the reviewer for an independent gate.
  - `Agent: Task 6 review`

**Claude:** Task 6 reviewer dispatched (safety focus). Awaiting verdict.

**You:** <task-notification>
<task-id>a5cfa5b54df943664</task-id>
<tool-use-id>toolu_01NbXFx2iAeSMkGe3qAxqbqh</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a5cfa5b54df943664.output</output-file>
<status>completed</status>
<summary>Agent "Task 6 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>I now have everything I need for a complete review. Here are both verdicts:

---

## 1. SPEC COMPLIANCE: PASS

Every requirement is satisfied:

**Options**
- `--dry-run` (is_flag bool) — present
- `--test-email` (str, metavar ADDRESS) — present
- `--limit` (int) — present
- `--yes / -y` with dest `assume_yes` (is_flag bool) — present, correct dest
- `--json` with dest `json_paths` (multiple=True) — present

**Guard expression** (verbatim match to spec):
```python
confirm = None if (dry_run or test_email or assume_yes) else _make_confirm()
```

**`_make_confirm()`**
- Prints `N providers pending, M already contacted` — present
- Lists salutations per provider — present
- Catches `ValueError` for unaddressable providers — present
- Returns `click.confirm(..., default=False)` — present

**`run(...)` call**
- All kwargs forwarded: `dry_run`, `test_email`, `limit`, `json_paths=list(json_paths) or None`, `confirm=confirm` — all present and correct

**Config error handling**
- `ValueError` caught, message printed via `click.secho(..., fg="red", err=True)`, `.env` hint printed to stderr, `SystemExit(1)` raised — matches spec exactly

**Final summary + exit code**
- Summary printed via `click.echo` — present
- `raise SystemExit(1)` when `result.failed &gt; 0` — present

**Registration idiom**
- Uses `import therapy.cli.send as _send_module; cli.add_command(_send_module.send)` — consistent with existing pattern for scrape/ingest; preserves the submodule attribute so monkeypatching `therapy.cli.send.run` resolves correctly. The brief's `from therapy.cli.send import send` suggestion would have broken the tests; the implementer correctly deviated.

No missing items. No extra items.

---

## 2. CODE QUALITY — SAFETY FOCUS: PASS

**Can `--dry-run` or `--test-email` ever cause a live send?**

No. Tracing the path:

- `--dry-run` → guard sets `confirm=None`, passes `dry_run=True` to `run()`. Runner line 48: `if dry_run or test_email is not None:` branches into `_run_dry()` which does zero SMTP, zero DB writes. The `confirm` value is never consulted. Safe.
- `--test-email addr` → guard sets `confirm=None`, passes `test_email="addr"`. Runner line 48 branches into `_run_test()` which sends only to the override address, never to providers, and never writes the DB. The `confirm` value is never consulted. Safe.
- The live path (`_run_live`) is only reached when both `dry_run=False` and `test_email=None`. At that point, if `--yes` was not given, `confirm` is a callable; if `--yes` was given, `confirm=None` and the runner skips the prompt and sends (intended behaviour for scripted use).

**"n" to the confirm prompt → zero sends?**

When `confirm` is callable: `_run_live` lines 122–127 call `confirm(pending, already)`. If it returns `False`, the runner prints "Aborted — nothing sent." and returns the empty `RunResult` immediately — before `connect(config)` is ever called. Zero sends, zero DB writes. Correct.

**`default=False` on confirm?**

`click.confirm(f"Send to {len(pending)} recipients now?", default=False)` — confirmed. A bare Enter or EOF (e.g., redirected input) answers "N". Safe.

---

### Test Hygiene

The four tests correctly prove the guard:

| Test | What it proves |
|---|---|
| `test_send_dry_run_delegates` | `confirm` kwarg passed to `run` is `None` when `--dry-run`; `dry_run=True` forwarded |
| `test_send_yes_skips_prompt` | `confirm` kwarg is `None` when `--yes` |
| `test_send_bare_passes_confirm_callback` | `confirm` kwarg is callable on bare `send` |
| `test_send_config_error_is_friendly` | `ValueError` from `load_config` → exit 1 + "Configuration error" in output |

All four capture kwargs via `captured.update(k)` on the mocked `run`, so they test the guard directly — not just side effects. They cannot pass if the guard expression is wrong (e.g., if `assume_yes` were omitted from the guard, `test_send_yes_skips_prompt` would fail because `confirm` would be a callable instead of `None`).

**One observation — not a defect, but worth noting:**

`test_send_config_error_is_friendly` asserts `"Configuration error" in result.output`. The implementation writes the error to `stderr` (`err=True`), but `CliRunner` by default mixes stdout and stderr into `result.output` (`mix_stderr=True`), so the assertion works correctly as written.

**Minor:** The `_make_confirm` preview uses `p.name` (the family name field). If a salutation reads naturally (e.g., `Sehr geehrte Frau Dr. Müller,`), the preview line `{p.email} ({p.name}): Sehr geehrte ...` is slightly redundant. This is cosmetic, not a safety concern.

---

**Summary:** No Critical or Important findings. Implementation is correct, the safety guard is airtight, all five spec requirements are present, and the tests would catch regressions to the guard. The one deviation from the brief (module-import idiom instead of name import in `__init__.py`) was the correct call and is well-documented in the report.</result>
<usage><subagent_tokens>32489</subagent_tokens><tool_uses>7</tool_uses><duration_ms>44672</duration_ms></usage>
</task-notification>

**Claude:** Task 6 reviewed clean (Spec ✅, safety guard airtight, tests prove the guard). One cosmetic Minor only. Marking complete, on to Task 7 (inspection store queries).
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 6: complete (commits 659a696..1a8062a, review clean — safety guard airtight, dry-run/test-email never send, pro`
  - `TaskUpdate: 6`
  - `TaskUpdate: 7`

**Claude:** Task 6 done (commits `659a696..1a8062a`). Dispatching Task 7 (inspection store queries — pure additions to `store.py`).
  - `Agent: Task 7 inspection queries`

**Claude:** Task 7 implementer running. Will review on completion.

**You:** <task-notification>
<task-id>a0cfdb78c3ee22042</task-id>
<tool-use-id>toolu_012hnivdmqumssZ4ZcfCRckz</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a0cfdb78c3ee22042.output</output-file>
<status>completed</status>
<summary>Agent "Task 7 inspection queries" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status:** COMPLETE

**Commit:** `081f595` — feat: add read-only inspection queries to store

**Tests:** `uv run pytest -q` → 100 passed, 0 failures (was 99)

**No concerns.** All four functions appended cleanly to `therapy/store.py`; `select_emailable` reused for inbox dedup in `search_providers`; `.recall/` and `templates/` files untouched.</result>
<usage><subagent_tokens>35804</subagent_tokens><tool_uses>15</tool_uses><duration_ms>97212</duration_ms></usage>
</task-notification>

**Claude:** Task 7 DONE (commit `081f595`, 100 passed). Generating review package and dispatching reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `Agent: Task 7 review`

**Claude:** Task 7 reviewer dispatched. Awaiting verdict.

**You:** <task-notification>
<task-id>a5b4d0419b9c3ae55</task-id>
<tool-use-id>toolu_01H7Q9Utt4ssSfVd7Pjqd3uY</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a5b4d0419b9c3ae55.output</output-file>
<status>completed</status>
<summary>Agent "Task 7 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>---

## Review: Task 7 — Inspection Queries in the Store

### 1. SPEC COMPLIANCE — ✅ PASS

**All four functions present with exact signatures:**

| Function | Required signature | Implemented | Match |
|---|---|---|---|
| `count_providers` | `(conn) -&gt; int` | `(conn: sqlite3.Connection) -&gt; int` | ✅ |
| `count_contacts` | `(conn, status: str) -&gt; int` | `(conn: sqlite3.Connection, status: str) -&gt; int` | ✅ |
| `recent_contacts` | `(conn, limit: int = 20, status: str | None = None) -&gt; list[sqlite3.Row]` | Matches exactly | ✅ |
| `search_providers` | `(conn, search=None, emailable_only=True, limit=None) -&gt; list[Provider]` | Matches with type annotations | ✅ |

**Behavioral spec checks:**

- `recent_contacts` orders by `contacted_at DESC, email` — matches spec exactly. Status filter uses `WHERE status=?` guard. ✅
- `search_providers` calls `select_emailable(providers)` on line 117 — does NOT re-implement inbox dedup. ✅
- Substring search is case-insensitive across `name`, `vorname`, `ort` via `.lower()` on both sides. ✅
- No existing function was modified — diff stat shows `85 insertions(+), 0 deletions(-)`, and the store.py hunk starts at line 180 (after `record()`), adding only. ✅
- Contact log identity (email-keyed) and provider identity (`praxis_id`) untouched. ✅

---

### 2. CODE QUALITY

**SQL safety — ✅ Clean**

- `count_contacts`: uses `(status,)` tuple placeholder. No interpolation. ✅
- `recent_contacts`: `status` and `limit` both bound via `params` list. ✅
- `count_providers`: no user input in query. ✅
- `search_providers`: user input (`search`) is never interpolated into SQL — the substring filtering is done in Python after a fixed `SELECT raw_json FROM providers` query. ✅

**`search_providers` order of operations — ✅ Correct**

The pipeline is: load all → `select_emailable` (if requested) → Python substring filter → slice limit. This is the right order: dedup first so limit applies to the already-deduped set, not the raw catalogue. Consistent with what `send` does.

**Test hygiene — ✅ Meaningful assertions**

The test (`test_inspection_queries`) asserts:
- Exact count: `count_providers == 2` (not just "truthy")
- Emailable filter: `len(search_providers(emailable_only=True)) == 1` — correct, one provider has no email
- Case-insensitive match: `search="müll"` (lowercase, matches "Müller") returns 1 — exercises the `.lower()` path
- Empty result: `search_providers(search="zzz", ...) == []` — exercises the miss path
- `count_contacts` for both `"sent"` and `"failed"` individually
- `recent_contacts` returns 2 rows total; filtering by `status="failed"` returns the right email — exercises the status filter and ordering

No "no exception" smoke-only assertions.

---

### Minor Observations (non-blocking)

**Minor — import placement in test file:** The new `from therapy.store import (count_contacts, ...)` block is appended at module level after the last test function (line ~131 in the diff), which is unconventional — module-level imports belong at the top. The existing file clearly imports `store` at the top via `import therapy.store as store`, so these new names could have been added to the top-of-file imports. This works because Python processes module-level code sequentially, but it's a style smell. No functional impact; pytest collects and runs the test correctly.

**Minor — `record` imported redundantly in test:** `record` is imported in the new block but `store.record` is already accessible via the existing `import therapy.store as store` at the top of the test file. Both work; just slightly redundant.

---

### Summary

Both verdicts:

**SPEC COMPLIANCE: ✅** All four functions implemented with exact signatures, correct ordering, correct dedup reuse, correct case-insensitive search, pure additions only.

**CODE QUALITY: ✅** SQL injection–safe throughout, `search_providers` pipeline order is correct, test asserts real values including the case-insensitive match and empty-result case. Two minor style issues (import placement, redundant import) that don't affect correctness or safety.

No Critical or Important findings. Task is ready to merge.</result>
<usage><subagent_tokens>26860</subagent_tokens><tool_uses>3</tool_uses><duration_ms>31285</duration_ms></usage>
</task-notification>

**Claude:** Task 7 reviewed clean (Spec ✅, Quality ✅, SQL injection-safe, meaningful tests). Two cosmetic Minors (test import placement). Marking complete, on to Task 8 (the three inspection commands).
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 7: complete (commits 1a8062a..081f595, review clean — SQL-injection-safe, select_emailable reused, meaningful t`
  - `TaskUpdate: 7`
  - `TaskUpdate: 8`

**Claude:** Task 7 done (commits `1a8062a..081f595`). Dispatching Task 8 (`status`/`log`/`providers` commands).
  - `Agent: Task 8 inspection commands`

**Claude:** Task 8 implementer running. Will review on completion.

**You:** <task-notification>
<task-id>a67f6ebe2b8fd6cd0</task-id>
<tool-use-id>toolu_011G65ryWfaBsNMZYr6zuGtM</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a67f6ebe2b8fd6cd0.output</output-file>
<status>completed</status>
<summary>Agent "Task 8 inspection commands" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status: COMPLETE**
**Commit: `bb2f3fb`**
**Tests: 103 passed (3 new), 0 failures**
**Concerns: none** — implementation is a straight read of existing store APIs; `.recall/` and `templates/` were never touched.</result>
<usage><subagent_tokens>34444</subagent_tokens><tool_uses>16</tool_uses><duration_ms>104195</duration_ms></usage>
</task-notification>

**Claude:** Task 8 DONE (commit `bb2f3fb`, 103 passed). Generating review package and dispatching reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `Agent: Task 8 review`

**Claude:** Task 8 reviewer dispatched. Awaiting verdict.

**You:** <task-notification>
<task-id>a132d7ec61f3022bc</task-id>
<tool-use-id>toolu_012XAAyLTmv2wGpp1FN83Tb2</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a132d7ec61f3022bc.output</output-file>
<status>completed</status>
<summary>Agent "Task 8 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>---

## Review: Task 8 — `status`, `log`, `providers` inspection commands

### 1. SPEC COMPLIANCE — ✅

All requirements met:

| Requirement | Status |
|---|---|
| `inspect.py` created | ✅ |
| `tests/cli/test_inspect_cli.py` created | ✅ |
| All 3 commands present (`status`, `log`, `providers`) | ✅ |
| Registration in `__init__.py` via module-import idiom | ✅ (uses `_inspect_module` alias, consistent with existing pattern) |
| `--db` with `envvar="OUTREACH_DB"` and `default="data/outreach.db"` on all 3 | ✅ |
| `--status` is `click.Choice(["sent","failed"])` | ✅ |
| `--emailable/--all` boolean flag pair | ✅ |
| `--limit` is `int` on both `log` and `providers` | ✅ |
| `status` pending formula matches spec | ✅ (exact match: `sum(1 for p in emailable if not is_sent(conn, p.email)[0])`) |
| No `load_config()` / no SMTP config | ✅ |
| `therapy/store.py` not modified | ✅ (diff adds only 3 files, all net-new or additive) |

---

### 2. CODE QUALITY

**Connection hygiene — ✅**

All three commands use `conn = init_db(db)` / `try:` / `finally: conn.close()`. In `log` and `providers`, the query happens inside the `try` block, so the connection is closed even on an exception from `recent_contacts` or `search_providers`. No issue.

One subtlety worth noting: in `log` and `providers`, the `conn.close()` fires before the `for` loop over `rows`/`results`. This is fine because both store functions return fully-materialised lists, not lazy cursors. If they ever returned generators backed by the connection, this would be a bug — but as written it's safe.

**Correctness — ✅**

- `status` pending: formula is verbatim from spec. `count_contacts` provides `sent`/`failed` independently; `emailable_providers` is called once and its result iterated for the pending check — no redundant DB round-trips.
- `log`: passes `status=status_filter` to `recent_contacts` — correctly threads the filter through.
- `providers`: passes `emailable_only=emailable` to `search_providers` — correctly threads the boolean flag.

**Empty-state handling — ✅**

- `status` on an empty DB: `emailable_providers` returns `[]`, all counts are 0, all `click.echo` lines fire normally. No crash.
- `log` on empty: `not rows` guard emits "No contact-log entries." cleanly.
- `providers` on empty: `not results` guard emits "No matching providers." cleanly.

**Test hygiene — Minor concern**

The three tests seed a real (temp) SQLite DB and assert on meaningful output content:

- `test_status_counts` asserts `"Providers" in result.output` and `"1" in result.output`. The first assertion verifies the label line exists. The second (`"1" in result.output`) is weak — `"1"` will match any digit-1 in any line (e.g., praxis_id, pending count, emailable count). It doesn't specifically confirm the sent count is 1. However, given the seeded state (1 sent, 1 pending, 2 providers, 2 emailable), all numeric fields are either 1 or 2, so the assertion is not wrong — it just doesn't pinpoint which field. **Minor, not a blocking issue.**

- `test_log_filters_status` asserts `"a@b.de" in result.output` — confirms the sent record's email appears. This is meaningful content verification.

- `test_providers_search` asserts `"Müller" in result.output` AND `"Behrens" not in result.output` — this is the strongest test: it verifies both a match and an explicit non-match exclusion, confirming search filtering works correctly. Well done.

---

### Findings Summary

| Severity | Finding |
|---|---|
| Minor | `test_status_counts` checks `"1" in result.output` rather than specifically verifying the `Sent` or `Pending` line. Passes because both counts happen to be 1 in the seeded DB, but doesn't pinpoint the field. |

No Critical or Important findings. No `⚠️ Cannot verify` items — the diff is self-contained and complete.

---

**Overall: APPROVE.** Implementation is clean, spec-compliant, connection hygiene is correct in all paths, empty-state handling is solid, and the core test assertions (particularly the search exclusion check) are meaningful. The weak `"1"` assertion in `test_status_counts` is cosmetic and does not affect correctness.</result>
<usage><subagent_tokens>27844</subagent_tokens><tool_uses>3</tool_uses><duration_ms>32210</duration_ms></usage>
</task-notification>

**Claude:** Task 8 reviewed clean (Spec ✅, Approve). One Minor (weak `"1"` assertion in `test_status_counts`). Marking complete, on to Task 9 (migrate command + removing the legacy scripts).
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 8: complete (commits 081f595..bb2f3fb, review clean — conn try/finally in all 3, empty-state safe, providers se`
  - `TaskUpdate: 8`
  - `TaskUpdate: 9`
  - `Agent: Task 9 migrate + remove scripts`

**Claude:** Task 9 implementer running (migrate command + script removal). Will review on completion.

**You:** <task-notification>
<task-id>a32be1594db49510a</task-id>
<tool-use-id>toolu_01QyQ9qzhjGWEcVhbrQdcYw7</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a32be1594db49510a.output</output-file>
<status>completed</status>
<summary>Agent "Task 9 migrate + remove scripts" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**Status: COMPLETE**

**Commit:** `a15e428` — feat: add therapy migrate command and remove legacy scripts

**Tests:** `uv run pytest -q` → 104 passed, 0 failures (was 103)

**No concerns.** `send_outreach.py` and `scrape_all.py` are deleted, no Python imports reference them, `therapy/migrate.py` and `therapy/store.py` are untouched, and `.recall/`+`templates/` were never staged.</result>
<usage><subagent_tokens>31179</subagent_tokens><tool_uses>19</tool_uses><duration_ms>86787</duration_ms></usage>
</task-notification>

**Claude:** Task 9 DONE (commit `a15e428`, 104 passed). Generating review package and dispatching reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`

**Claude:** Both legacy scripts are gone. Dispatching the Task 9 reviewer.
  - `Agent: Task 9 review`

**Claude:** Task 9 reviewer dispatched. Awaiting verdict.

**You:** <task-notification>
<task-id>a5f3aedb63d9529a9</task-id>
<tool-use-id>toolu_01TdkprdyRxnTeKdaDAyfiZM</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a5f3aedb63d9529a9.output</output-file>
<status>completed</status>
<summary>Agent "Task 9 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>The diff is complete and unambiguous. Here is the review.

---

## Verdict 1: SPEC COMPLIANCE ✅

Every requirement is met:

| Requirement | Status |
|---|---|
| `therapy/cli/migrate.py` created | ✅ |
| Positional `OLD_DB` as `click.Path(exists=True, dir_okay=False)` | ✅ Exact match (line 282 of diff) |
| `--db` with `envvar="OUTREACH_DB"` and `default="data/outreach.db"` | ✅ |
| Calls `migrate_contact_log(old_db, conn)` | ✅ |
| Connection closed in `try/finally` | ✅ — `init_db` before try, `conn.close()` in finally |
| `click.echo` for count message, format `Migrated N contact-log row(s) from … into ….` | ✅ |
| No `load_config` anywhere in the new file | ✅ |
| Registration in `__init__.py` via module-import idiom (`import therapy.cli.migrate as _migrate_module`) | ✅ Consistent with existing pattern |
| `send_outreach.py` deleted | ✅ 76 lines removed, mode `deleted file` |
| `scrape_all.py` deleted | ✅ 107 lines removed, mode `deleted file` |
| `therapy/migrate.py` not in diff | ✅ Unmodified |
| `therapy/store.py` not in diff | ✅ Unmodified |
| No broken import in `therapy/` or `tests/` pointing at deleted scripts | ✅ — the deleted scripts imported from `outreach.*`, and nothing new imports them |

One observation worth noting: `scrape_all.py` imported from `outreach.scrape`, not `therapy.*`. That package is now absent from the diff but was already a separate concern; the constraint only requires the scripts themselves to be deleted, which they are.

---

## Verdict 2: CODE QUALITY

**Test adequacy — Good.**

The test (`test_migrate_imports_legacy_rows`) does exactly what the spec calls for:
- Seeds the legacy DB with a mixed-case email `A@B.de` — a realistic legacy record.
- Invokes `cli migrate old --db new` via `CliRunner`.
- Asserts `exit_code == 0`.
- **Asserts the count:** `assert "1" in result.output` — confirms the migrated-row count is echoed, not just that the command exits cleanly.
- **Asserts lowercase normalization:** `fetchone()[0] == "a@b.de"` — directly verifies the domain-layer lowercasing behavior survives the CLI wrapper.

**Idempotency — Not tested; correctly not claimed.**

The test runs once and does not assert idempotency. The command's docstring calls it "idempotent" (inheriting that language from `migrate_contact_log`), but the test makes no claim about running it twice. This is fine — the underlying domain function already carries that guarantee, and the brief does not require it to be exercised here. No false claim is being made in the test.

**Count assertion strength — Minor observation.**

`assert "1" in result.output` is technically satisfied by any output containing the digit "1" (e.g., a path like `/tmp/old.db` if it contained a "1"). In practice the assertion is unambiguous given the fixture, and the email normalization assertion independently confirms the row was actually written. Not a blocking concern, but a more precise assertion like `assert "Migrated 1 contact-log row(s)" in result.output` would be more self-documenting. **Minor.**

**Dangling references — None found.**

- No import in `therapy/` or `tests/` references `send_outreach` or `scrape_all` after this commit.
- The report confirms `grep -rn "send_outreach\|scrape_all" therapy tests` came up empty (only `therapy/docs.md` mentions them, which is a documentation file explicitly deferred to a later task — not a code concern).
- No `[project.scripts]` entry for either deleted script appears in the diff. pyproject.toml is not in the diff at all, meaning neither script was registered as a console entry point (they were `python script.py`-style runners), so no broken entry-point.

---

## Summary

**SPEC COMPLIANCE: ✅ — fully compliant, no gaps.**

**CODE QUALITY: One minor finding.**

- **Minor** — `assert "1" in result.output` would be marginally more robust as `assert "Migrated 1 contact-log row(s)" in result.output`, but is functionally unambiguous given the fixture and the accompanying email assertion.

No Critical or Important findings. The implementation is clean, minimal, and consistent with the existing CLI registration pattern. Safe to merge.</result>
<usage><subagent_tokens>28578</subagent_tokens><tool_uses>3</tool_uses><duration_ms>31416</duration_ms></usage>
</task-notification>

**Claude:** Task 9 reviewed clean (Spec ✅, one Minor — the recurring weak `"1" in output` assertion, but email-normalization assertion is load-bearing). Marking complete. On to Task 10 (docs + full verification) — the last task.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Task 9: complete (commits bb2f3fb..a15e428, review clean — scripts deleted, no dangling imports, test asserts row+lo`
  - `TaskUpdate: 9`
  - `TaskUpdate: 10`

**Claude:** Task 9 done (commits `bb2f3fb..a15e428`). Dispatching Task 10 (docs + full verification) — folding in two cleanups this branch made due: the now-stale script references in the `docs.md` files, and strengthening the `--help` smoke test now that commands exist.
  - `Agent: Task 10 docs + verification`

**Claude:** Task 10 implementer running (docs + verification). Will review on completion, then run the final whole-branch review.

**You:** <task-notification>
<task-id>ad92cdca6c3238d64</task-id>
<tool-use-id>toolu_01V2PvAFzUjxQWkkKoWYuQY3</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/ad92cdca6c3238d64.output</output-file>
<status>completed</status>
<summary>Agent "Task 10 docs + verification" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>**STATUS: COMPLETE**

**Commit:** `11b73bd` — `docs: document the unified therapy CLI`

**Test suite:** 104 passed, 0 failures

**Stale reference grep result:**
```
grep -rn "send_outreach\|scrape_all" CLAUDE.md docs.md therapy/docs.md
```
→ empty (no stale references remain)

`.recall/` and `templates/outreach_email.txt` were not staged or committed.</result>
<usage><subagent_tokens>39977</subagent_tokens><tool_uses>28</tool_uses><duration_ms>149898</duration_ms></usage>
</task-notification>

**Claude:** Task 10 DONE (commit `11b73bd`, 104 passed, no stale references). Generating the review package and dispatching the Task 10 reviewer.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`

**Claude:** Only docs + the strengthened test changed, as intended. Dispatching the Task 10 reviewer.
  - `Agent: Task 10 review`

**Claude:** Task 10 reviewer dispatched. Once it's clean, I'll run the final whole-branch review.

**You:** <task-notification>
<task-id>af58a48abbba1fc0e</task-id>
<tool-use-id>toolu_01XMoyX4A8SoxU18A1xWkh9D</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/af58a48abbba1fc0e.output</output-file>
<status>completed</status>
<summary>Agent "Task 10 review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>I have everything I need. Here is the full review.

---

## Review: Task 10 — Docs, `.env.example`, and Full Verification

---

### 1. SPEC COMPLIANCE: ✅ with one caveat (not a blocker, flagged below)

All seven required deliverables are present and correct:

| Requirement | Status |
|---|---|
| `.env.example` gains `SCRAPE_LAT/SCRAPE_LON/SCRAPE_RADIUS_KM` with override comment | ✅ |
| `CLAUDE.md ## Commands` documents unified `therapy` CLI | ✅ |
| `CLAUDE.md ## Architecture` prose updated from `outreach/`+`send_outreach.py` | ✅ |
| `docs.md` stale `scrape_all.py`/`send_outreach.py`/`outreach/` refs removed | ✅ (one minor residual — see below) |
| `therapy/docs.md` stale refs removed | ✅ |
| `tests/cli/test_root_cli.py` now asserts all 7 command names | ✅ |
| Only 5 files modified (no production code touched) | ✅ |

No `send_outreach` or `scrape_all` references remain in any of the three doc files.

---

### 2. CODE QUALITY

**Critical: None.**

**Important — one stale path reference in `docs.md` (line 55):**

The `docs.md` Core Implementation bullet still reads:

&gt; Configuration is centralised in a frozen `Config` dataclass loaded from `.env` (`@/outreach/config.py`); ...

The file was updated everywhere else, but this `@/outreach/config.py` cross-reference was missed. It should read `@/therapy/config.py`. This will mislead anyone following the `@/` deep-link to the source. The stale-ref grep that was run (`send_outreach|scrape_all`) did not catch `@/outreach/config.py` because it only searched for script names, not the package path.

**Minor — documented flag names are all accurate:**

- `therapy log --status failed`: the CLI defines `@click.option("--status", ...)` — matches CLAUDE.md exactly.
- `therapy send --yes` / `-y`: CLI defines both `--yes` and `-y` as aliases — matches CLAUDE.md exactly.
- `therapy scrape --radius`: CLI defines `--radius` with `envvar="SCRAPE_RADIUS_KM"` — matches `.env.example` block exactly.
- `.env.example` `SCRAPE_LAT/SCRAPE_LON/SCRAPE_RADIUS_KM` matches `scrape.py` `envvar=` declarations (`SCRAPE_LAT`, `SCRAPE_LON`, `SCRAPE_RADIUS_KM`). Leipzig defaults (51.3397 / 12.3731 / 25) are consistent in both.
- `therapy send --test-email`, `--dry-run`, `--limit`, `--json`, `--yes` are all real flags in `send.py` — nothing phantom in the docs.
- `therapy migrate OLD_DB` is a positional argument (`@click.argument("old_db")`) — the docs show it as `therapy migrate old/contact_log.db`, which correctly implies a positional, not a flag. Fine.
- The `--status` option on `log` accepts only `sent|failed` (a `click.Choice`) — CLAUDE.md example `log --status failed` is valid.

**Minor — `test_root_cli.py` strengthening is meaningful:**

The new assertion iterates all 7 command names and uses an `f"Expected '{command}' in --help output"` message to identify which one fails, if any. This is materially stronger than the old `assert "Usage" in result.output`. All 7 names (`scrape`, `ingest`, `send`, `status`, `log`, `providers`, `migrate`) map directly to `cli.add_command(...)` calls in `therapy/cli/__init__.py`.

**Smoke test output consistency:**

The captured smoke output (`therapy scrape --dry-run --radius 5` showing centre `(51.3397, 12.3731)`) exactly matches the env-default values documented in `.env.example` and hardcoded in `scrape.py` as `DEFAULT_LAT`/`DEFAULT_LON`. Consistent throughout.

---

### Summary

**SPEC COMPLIANCE: ✅** — all five deliverables present, all 7 command names asserted in the test, no `send_outreach`/`scrape_all` references remaining, production code untouched.

**CODE QUALITY:** One **Important** finding to fix before merge:

- `/Users/max/github/therapy/docs.md` line 55: `@/outreach/config.py` → `@/therapy/config.py`. The grep verification in the report used too-narrow search terms and missed this stale package path. It will point any reader to a non-existent path.

Everything else — flag names, envvar names, defaults, CLI command coverage in the test — is factually accurate against the implementation.</result>
<usage><subagent_tokens>39479</subagent_tokens><tool_uses>17</tool_uses><duration_ms>61291</duration_ms></usage>
</task-notification>

**Claude:** One Important finding: a stale `@/outreach/config.py` package-path reference in `docs.md` that the narrow grep missed. Let me check for any other missed `outreach/` package-path references across the doc files before fixing.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== package-path refs to outreach/ in doc files (excluding legit OUTREACH_DB env var and 'outreach' prose) ===" grep`

**Claude:** The reviewer's narrow grep missed more package-path refs: `therapy/docs.md` lines 3 and 7 also still call it the `outreach` package. The `data/outreach.db` / `OUTREACH_DB` references are correct (the DB file genuinely is `outreach.db`) and stay. These are three surgical doc-only corrections on the final task — I'll fix them directly. Reading the exact lines.
  - `Read: /Users/max/github/therapy/therapy/docs.md`
  - `Read: /Users/max/github/therapy/docs.md`
  - `Edit: /Users/max/github/therapy/docs.md`
  - `Edit: /Users/max/github/therapy/therapy/docs.md`
  - `Edit: /Users/max/github/therapy/therapy/docs.md`
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== verify no stale package-path refs remain (data/outreach.db + OUTREACH_DB are legit and expected) ===" grep -rn "`

**Claude:** The "WARN" is a false positive from grepping `git status` (those `.recall/`/`templates` files show as *unstaged* modifications). Let me confirm the commit only contains the two doc files.
  - `Bash: cd "$(git rev-parse --show-toplevel)" git show 5e92938 --name-only --format=""`

**Claude:** Confirmed — only the two doc files committed. The Important finding is fixed. Task 10 complete. Updating the ledger, then running the final whole-branch review.
  - `Bash: cd "$(git rev-parse --show-toplevel)" cat >> .superpowers/sdd/progress.md <<'EOF' Task 10: complete (commits a15e428..5e92938, review clean after 1 fix — Import`
  - `TaskUpdate: 10`

**Claude:** All 10 tasks complete, 104 passing. Now the final whole-branch review on the most capable model. Generating the branch-wide review package.
  - `Bash: cd "$(git rev-parse --show-toplevel)" SKILL=/Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/subagent-driven-development "$SKIL`
  - `Agent: Final whole-branch review`

**Claude:** All 10 tasks are implemented and individually reviewed clean (104 tests passing). The final whole-branch review is running on the most capable model — it triages the accumulated Minors and checks the seams (CLI coherence, the send safety guard end-to-end, the package-rename integration, packaging config). I'll report its verdict and handle any fixes when it returns.

**You:** <task-notification>
<task-id>a4ceccee4e6916f53</task-id>
<tool-use-id>toolu_01JYm6S5aBzSV2gryEvpFeCM</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a4ceccee4e6916f53.output</output-file>
<status>completed</status>
<summary>Agent "Final whole-branch review" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result># Whole-Branch Review: `feat/therapy-cli`

Verdict up front: **READY TO MERGE.** This is mature, well-reviewed work. I found no Critical or Important issues. The two Minor items below are genuinely optional. I verified the highest-risk surfaces directly rather than trusting the per-task ledger.

## What I verified (not just read)

1. **Send safety (the highest-risk surface) — airtight.** I diffed `therapy/runner.py` against pre-branch `outreach/runner.py` (commit `4589002`). The ONLY changes are: the `Callable` import, threading `confirm` through `run`/`_run_live`, and one additive `if confirm is not None:` block (runner.py:122-127). When `confirm=None`, the live loop is byte-identical to pre-branch behavior — the spec's "confirm=None path unchanged" requirement is met literally.
   - `send.py:43` gates correctly: `confirm = None if (dry_run or test_email or assume_yes) else _make_confirm()`. Dry-run/test-email route through `run()` branches (runner.py:48-57) that never open SMTP and never touch the DB. The prompt defaults to N (`click.confirm(..., default=False)`, send.py:21). A declined prompt prints "Aborted — nothing sent." and returns an empty result (runner.py:125-127). `--yes` is the only non-interactive live path. No live send can occur on dry-run/test-email/declined.

2. **Coherence — all 7 commands consistent.** Verified `cli.commands` registers exactly `{ingest, log, migrate, providers, scrape, send, status}`. `-h` works at root and every subcommand (group `context_settings` propagates). `--db`/`envvar="OUTREACH_DB"` pattern uniform across ingest/inspect/migrate. Lazy config confirmed: only `send.py:35` calls `load_config()`; scrape/ingest/inspect/migrate never import it, so they run without SMTP credentials.

3. **Seams — clean.** No `from outreach`/`import outreach`/`outreach.&lt;module&gt;` references remain anywhere in `therapy/` or `tests/`; `outreach/` is deleted. `SCRAPE_LAT/LON/RADIUS_KM` names match exactly across `.env.example`, `scrape.py` envvars. Packaging (`include = ["therapy*"]` + `[build-system]` setuptools + `[tool.uv] package=true`) ships `therapy` and `therapy.cli`; `python -c "from therapy.cli import cli"` and the console-script entry both resolve.

4. **Spec coverage — complete.** Every deliverable in the command-surface table is present with the specified options. Notebook-era deps removed, `click` added, scripts deleted with no shims, docs updated.

## Findings

### Critical
None.

### Important
None.

### Minor (optional — none block merge)

- **M1 — `sys.exit(1)` vs `raise SystemExit(1)` inconsistency.** `therapy/cli/scrape.py:49` uses `sys.exit(1)` while `therapy/cli/send.py:39,60` uses `raise SystemExit(1)`. Both work identically under Click; purely cosmetic. Fix (if desired): make scrape use `raise SystemExit(1)` and drop the `import sys` (the only `sys` use), or standardize on `click.Abort`/`ctx.exit`. Not worth a blocking change.

- **M2 — recurring weak `"1" in result.output` assertions** (`tests/cli/test_ingest_cli.py:22`, `test_inspect_cli.py:26`, `test_migrate_cli.py:29`). Acceptable as-is — each sits **alongside a load-bearing assertion**: ingest asserts `SELECT COUNT(*) FROM providers == 1`; migrate asserts the email was lower-cased to `a@b.de`; status's neighbors assert `"Providers"` present and the search test asserts both match (`Müller`) and exclusion (`Behrens` absent). The behavior is really verified; only the count substring is loose. Tightening to exact strings (e.g. `"Ingested 1 providers"`) would be a small quality win but is not required for correctness.

## Triage of accumulated Minors (from progress.md)

| Ledger item | Decision |
|---|---|
| Weak `"1" in output` assertions (ingest/status/migrate) | **Acceptable.** Load-bearing assertions exist alongside each (verified above). Optional tightening, not fix-before-merge. |
| cli/__init__ inline import placement / module-import registration idiom | **Acceptable by design.** Idiom is intentional (avoids monkeypatch shadowing); verified all 7 register. |
| No capsys assertion on "Aborted — nothing sent."; double `is_sent` on confirmed runs | **Acceptable.** The abort string exists (runner.py:126) and the kwarg-level tests prove the callback wiring. Double `is_sent` is by-design per spec and harmless (read-only, idempotent). |
| confirm-preview repeats name alongside salutation (send.py:20) | **Acceptable.** Cosmetic; arguably helpful for the operator reviewing recipients. |
| Test imports at bottom of test_store.py + redundant `record` import | **Acceptable.** Cosmetic. |

None of the accumulated Minors are fix-before-merge.

## Final verdict

**READY TO MERGE.** Spec fully covered, CLI genuinely coherent, the send guard's safety invariant holds end-to-end and the `confirm=None` path is provably unchanged from pre-branch. M1 and M2 are optional polish that can land in a follow-up or be skipped.

Relevant files: `/Users/max/github/therapy/therapy/runner.py`, `/Users/max/github/therapy/therapy/cli/send.py`, `/Users/max/github/therapy/therapy/cli/scrape.py` (M1 at line 49), `/Users/max/github/therapy/pyproject.toml`.</result>
<usage><subagent_tokens>68506</subagent_tokens><tool_uses>33</tool_uses><duration_ms>117447</duration_ms></usage>
</task-notification>

**Claude:** Final review verdict: **READY TO MERGE** — no Critical/Important findings, the send-safety invariant holds end-to-end, and the `confirm=None` path is provably unchanged. Two optional Minors remain: M1 (`sys.exit` vs `raise SystemExit` inconsistency) and M2 (loose `"1" in output` assertions). Since coherence/consistency was your explicit goal, I'll apply both as quick polish via one fix subagent before merging.
  - `Agent: Final polish M1+M2`

**Claude:** Final polish fix running. Once it lands, the branch is ready to merge — I'll use the finishing-a-development-branch skill to present integration options.

**You:** <task-notification>
<task-id>a973e62b08dc3a466</task-id>
<tool-use-id>toolu_01UTLBGhVpPwJSEGvphw7hFo</tool-use-id>
<output-file>/private/tmp/claude-501/-Users-max-github-therapy/24ef266f-cc38-4172-bba1-ae94835d7c75/tasks/a973e62b08dc3a466.output</output-file>
<status>completed</status>
<summary>Agent "Final polish M1+M2" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>Done.

**Status: complete**

**Commit:** `3d04189`

**Test summary:** 7/7 targeted CLI tests passed; full suite 104 passed, 0 failed.

**Exact Sent-line assertion used:**
```python
assert "Sent      : 1" in result.output
```
(6 spaces between "Sent" and ":", copied verbatim from `inspect.py` line 30: `f"Sent      : {sent}"`)</result>
<usage><subagent_tokens>32410</subagent_tokens><tool_uses>18</tool_uses><duration_ms>69802</duration_ms></usage>
</task-notification>

**Claude:** Polish landed (commit `3d04189`, 104 passed). Quick verification of both fixes, then I'll finish the branch.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== M1: scrape uses raise SystemExit, no import sys ===" grep -n "import sys\|sys\.exit\|raise SystemExit" therapy/c`

**Claude:** Both fixes verified, suite green (104 passed). The branch is complete and fully reviewed. Updating the ledger and invoking the finishing-a-development-branch skill to present integration options.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "Final review: READY TO MERGE (opus). Applied optional polish 5e92938..3d04189 (M1: scrape raise SystemExit + drop im`
  - `Skill: superpowers:finishing-a-development-branch`

**You:** Base directory for this skill: /Users/max/.claude/plugins/cache/claude-plugins-official/superpowers/6.0.3/skills/finishing-a-development-branch

# Finishing a Development Branch

## Overview

Guide completion of development work by presenting clear options and handling chosen workflow.

**Core principle:** Verify tests → Detect environment → Present options → Execute choice → Clean up.

**Announce at start:** "I'm using the finishing-a-development-branch skill to complete this work."

## The Process

### Step 1: Verify Tests

**Before presenting options, verify tests pass:**

```bash
# Run project's test suite
npm test / cargo test / pytest / go test ./...
```

**If tests fail:**
```
Tests failing (<N> failures). Must fix before completing:

[Show failures]

Cannot proceed with merge/PR until tests pass.
```

Stop. Don't proceed to Step 2.

**If tests pass:** Continue to Step 2.

### Step 2: Detect Environment

**Determine workspace state before presenting options:**

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
```

This determines which menu to show and how cleanup works:

| State | Menu | Cleanup |
|-------|------|---------|
| `GIT_DIR == GIT_COMMON` (normal repo) | Standard 4 options | No worktree to clean up |
| `GIT_DIR != GIT_COMMON`, named branch | Standard 4 options | Provenance-based (see Step 6) |
| `GIT_DIR != GIT_COMMON`, detached HEAD | Reduced 3 options (no merge) | No cleanup (externally managed) |

### Step 3: Determine Base Branch

```bash
# Try common base branches
git merge-base HEAD main 2>/dev/null || git merge-base HEAD master 2>/dev/null
```

Or ask: "This branch split from main - is that correct?"

### Step 4: Present Options

**Normal repo and named-branch worktree — present exactly these 4 options:**

```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)
4. Discard this work

Which option?
```

**Detached HEAD — present exactly these 3 options:**

```
Implementation complete. You're on a detached HEAD (externally managed workspace).

1. Push as new branch and create a Pull Request
2. Keep as-is (I'll handle it later)
3. Discard this work

Which option?
```

**Don't add explanation** - keep options concise.

### Step 5: Execute Choice

#### Option 1: Merge Locally

```bash
# Get main repo root for CWD safety
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"

# Merge first — verify success before removing anything
git checkout <base-branch>
git pull
git merge <feature-branch>

# Verify tests on merged result
<test command>

# Only after merge succeeds: cleanup worktree (Step 6), then delete branch
```

Then: Cleanup worktree (Step 6), then delete branch:

```bash
git branch -d <feature-branch>
```

#### Option 2: Push and Create PR

```bash
# Push branch
git push -u origin <feature-branch>
```

**Do NOT clean up worktree** — user needs it alive to iterate on PR feedback.

#### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

**Don't cleanup worktree.**

#### Option 4: Discard

**Confirm first:**
```
This will permanently delete:
- Branch <name>
- All commits: <commit-list>
- Worktree at <path>

Type 'discard' to confirm.
```

Wait for exact confirmation.

If confirmed:
```bash
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
```

Then: Cleanup worktree (Step 6), then force-delete branch:
```bash
git branch -D <feature-branch>
```

### Step 6: Cleanup Workspace

**Only runs for Options 1 and 4.** Options 2 and 3 always preserve the worktree.

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
WORKTREE_PATH=$(git rev-parse --show-toplevel)
```

**If `GIT_DIR == GIT_COMMON`:** Normal repo, no worktree to clean up. Done.

**If worktree path is under `.worktrees/` or `worktrees/`:** Superpowers created this worktree — we own cleanup.

```bash
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
git worktree remove "$WORKTREE_PATH"
git worktree prune  # Self-healing: clean up any stale registrations
```

**Otherwise:** The host environment (harness) owns this workspace. Do NOT remove it. If your platform provides a workspace-exit tool, use it. Otherwise, leave the workspace in place.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally | yes | - | - | yes |
| 2. Create PR | - | yes | yes | - |
| 3. Keep as-is | - | - | yes | - |
| 4. Discard | - | - | - | yes (force) |

## Common Mistakes

**Skipping test verification**
- **Problem:** Merge broken code, create failing PR
- **Fix:** Always verify tests before offering options

**Open-ended questions**
- **Problem:** "What should I do next?" is ambiguous
- **Fix:** Present exactly 4 structured options (or 3 for detached HEAD)

**Cleaning up worktree for Option 2**
- **Problem:** Remove worktree user needs for PR iteration
- **Fix:** Only cleanup for Options 1 and 4

**Deleting branch before removing worktree**
- **Problem:** `git branch -d` fails because worktree still references the branch
- **Fix:** Merge first, remove worktree, then delete branch

**Running git worktree remove from inside the worktree**
- **Problem:** Command fails silently when CWD is inside the worktree being removed
- **Fix:** Always `cd` to main repo root before `git worktree remove`

**Cleaning up harness-owned worktrees**
- **Problem:** Removing a worktree the harness created causes phantom state
- **Fix:** Only clean up worktrees under `.worktrees/` or `worktrees/`

**No confirmation for discard**
- **Problem:** Accidentally delete work
- **Fix:** Require typed "discard" confirmation

## Red Flags

**Never:**
- Proceed with failing tests
- Merge without verifying tests on result
- Delete work without confirmation
- Force-push without explicit request
- Remove a worktree before confirming merge success
- Clean up worktrees you didn't create (provenance check)
- Run `git worktree remove` from inside the worktree

**Always:**
- Verify tests before offering options
- Detect environment before presenting menu
- Present exactly 4 options (or 3 for detached HEAD)
- Get typed confirmation for Option 4
- Clean up worktree for Options 1 & 4 only
- `cd` to main repo root before worktree removal
- Run `git worktree prune` after removal

**Claude:** I'm using the finishing-a-development-branch skill to complete this work. Tests already verified green (104 passed). Detecting the environment and base branch.
  - `Bash: cd "$(git rev-parse --show-toplevel)" GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P) GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/de`

**Claude:** Normal repo, branch `feat/therapy-cli` split cleanly from `main` (`4589002`, which is also current `main` HEAD — no divergence). All 14 commits are reviewed and the suite is green.

The branch is complete: 10 tasks, the `outreach`→`therapy` rename, a unified 7-command Click CLI (`scrape`/`ingest`/`send`/`status`/`log`/`providers`/`migrate`), the guarded send, legacy scripts removed, docs updated, and 104 tests passing. The final whole-branch review (on Opus) returned **READY TO MERGE** with no Critical/Important findings.

Implementation complete. What would you like to do?

1. Merge back to `main` locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)
4. Discard this work

Which option?

**You:** - Commit all of your work that has not already been commited. Use informative and best practice commit messages
- if not on default branch -> create pull request into remote default branch
- push to remote and switch to default branch locally.
- merge pull request
- pull latest remote (now merged)
- cleanup stale local branch/worktree if applicable
- print "🏁 All clear!"

**Claude:** Before committing, let me inspect exactly what's uncommitted — most of it (`.recall/`, `templates/`, `.claude/`) is pre-existing or session noise that I deliberately kept out of the feature commits, so I need to handle it deliberately rather than sweep it into the PR.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== full status (incl untracked) ===" git status --porcelain echo "=== is .superpowers / .claude gitignored? ===" gi`
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== .gitignore ===" cat .gitignore echo "=== check-ignore real scratch file ===" git check-ignore -v .superpowers/sd`

**Claude:** Important finding before I commit anything: **none of the uncommitted files are part of this feature.**

- `.superpowers/sdd/` — gitignored scratch (my ledger/briefs). Won't pollute.
- `.claude/agent-memory/` — subagent scratch memory from this session. Not feature work.
- `.recall/*` — Recall session-log churn (this repo commits those separately as chores).
- `templates/outreach_email.txt` — a **pre-existing** 1-line edit to your personal outreach email (PTV-11 wording), already modified before this session started. It's your own content edit, unrelated to the CLI refactor.

All my actual work is in the 14 reviewed commits. Folding your personal email edit + session logs into a "feat: CLI" PR would be poor hygiene — I'll leave those uncommitted for you to handle separately. Let me verify the remote and `gh` auth, then push and open the PR.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== remotes ===" git remote -v echo "=== gh auth ===" gh auth status 2>&1 | head -5 echo "=== default branch on remo`

**Claude:** Remote `origin` exists, `gh` authenticated, default branch is `main`, 14 commits ahead. Pushing the branch and opening the PR.
  - `Bash: cd "$(git rev-parse --show-toplevel)" git push -u origin feat/therapy-cli 2>&1 | tail -5`
  - `Bash: cd "$(git rev-parse --show-toplevel)" gh pr create --base main --head feat/therapy-cli --title "feat: unify scrape/send/migrate into a coherent therapy Click CL`

**Claude:** PR #5 created. Now merging it, switching to `main`, pulling, and cleaning up the local branch.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== merge PR #5 (merge commit, matching repo convention) ===" gh pr merge 5 --merge 2>&1 | tail -5 echo "=== switch`

**Claude:** The merge commit `da9fc93` is present and `therapy/cli/` is on main — but I saw an "ahead by 2 commits" note that I need to verify. Let me confirm local `main` matches `origin/main` and the PR is actually merged.
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== local vs remote main ===" git rev-parse --short HEAD git rev-parse --short origin/main git status -sb | head -1`

**Claude:** Confirmed: local `main` == `origin/main` == `da9fc93`, PR #5 **MERGED**, fully in sync. The "ahead by 2" was a transient pre-pull message. Now cleaning up the feature branch (local + remote).
  - `Bash: cd "$(git rev-parse --show-toplevel)" echo "=== delete local feature branch ===" git branch -d feat/therapy-cli 2>&1 echo "=== delete remote feature branch (if`

**Claude:** Everything is merged, in sync, and verified working on `main`.

## Summary

**PR [#5](https://github.com/maxboettinger/therapy/pull/5)** — *feat: unify scrape/send/migrate into a coherent therapy Click CLI* — **merged** into `main` (`da9fc93`), feature branch deleted locally and remotely, working tree on `main` in sync with origin. The `therapy` console script works on merged main (`therapy, version 0.1.0`).

**What shipped** (14 commits, 10 TDD tasks, 104 tests passing):
- `outreach/` → `therapy/` package rename + a thin `therapy/cli/` layer
- 7-command CLI: `scrape` · `ingest` · `send` · `status` · `log` · `providers` · `migrate`
- Guarded `send` (preview + `[y/N]` defaulting to No; `--yes` the only non-interactive live path; `--dry-run`/`--test-email` never send)
- Lazy config (only `send` needs SMTP), env-overridable scrape defaults, uniform `--db`/`--help`/output conventions
- Notebook-era deps removed, console entry point added, legacy scripts deleted, docs + `.env.example` updated

Each task passed a per-task spec+quality review; the final whole-branch review (Opus) returned **ready to merge** with no Critical/Important findings.

**Left untouched, as flagged** (not part of this feature, still uncommitted in your working tree for you to handle):
- `templates/outreach_email.txt` — your pre-existing PTV-11 wording edit
- `.recall/*` — session-log churn (this repo commits those as separate chores)
- `.claude/agent-memory/` — subagent scratch from this session

🏁 All clear!
