<div align="center">

<img src="assets/banner.svg" alt="Hyenovel" width="100%">

<br>

![runs on Claude Code](https://img.shields.io/badge/runs%20on-Claude%20Code-d97757?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square)
![React](https://img.shields.io/badge/React-61DAFB?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square)
![runtime](https://img.shields.io/badge/runtime-localhost%20only-6B7280?style=flat-square)

[繁體中文](README.md) · **English**

</div>

<p align="center"><b>A reading and discussion tool for literary short fiction.</b><br>
Runs on <a href="https://claude.com/claude-code">Claude Code</a> using the author's own subscription, with no separate per-token API charges.</p>

## Key features

- **Companion discussion**: a reading companion reads the full work and discusses it with the author over multiple turns, describing what it read, where it was uncertain, and asking about the author's intentions. It does not assign scores or rewrite the draft.
- **Observation separated from judgment**: analysis runs as two separate calls. Structure is observed first; a neutral reader then writes notes. The reviewer sees only the finished analysis, so judgment cannot leak back into observation.
- **Verbatim citations**: every note quotes the source at least once. A citation gate checks every quotation in the analysis and notes against the original and rejects any that cannot be matched.

Intended for short works of up to 10,000 characters.

## Interface

![Work page: vertical draft and companion conversation](assets/shot-work.png)

**Work page**: the draft appears on the left (vertical text by default) and the conversation with the companion on the right. Sentences the companion quotes are marked on the draft with a pencil-style wavy underline.

| Notes | Version comparison | Companions |
|:---:|:---:|:---:|
| <img src="assets/shot-notes.png" alt="Notes tab"> | <img src="assets/shot-compare.png" alt="Version comparison"> | <img src="assets/shot-companions.png" alt="Companion list in Settings"> |
| The neutral reader's notes, each with source quotations and a question | A marked-up proof; the right panel shows where each previous note's quotations went | Built-in water buffalo, deer, and hyena; create or import more |

## Features

- **Submission and analysis**: drag in or paste a .md / .txt draft. Analysis runs in the background, the current step is shown above the draft, and it can be stopped at any time.
- **Discussion with the companion**: each reply can be regenerated, edited directly, or marked "Sounds like it" to serve as a voice example in later conversations. Sentences from the draft can be quoted in the conversation.
- **Notes and structure**: notes are ranked by importance and anchored to the source; the structure view shows the chain of intent (technique → effect → theme) and the tension of the text.
- **Versions and comparison**: new versions of a work can be submitted at any time, optionally saved without analysis. When comparison is open, the companion also receives the changes.
- **Memory**: press "Remember" in a conversation (on a whole reply or a selected passage) to save it. Memories about the author apply to every conversation; memories about a work apply only to conversations about that work. Memories can be viewed, edited, and archived in Settings. The system may also suggest up to three memories from a conversation, each backed by a quotation of the author's own words; none is saved without the author's confirmation.
- **Prior-session digests**: a new conversation starts with a summary of the three most recent conversations and the topics left open. The summary can be edited or left out of the current conversation.
- **Unbound conversations**: conversations do not require a work; a draft added during such a conversation can later be turned into a work.
- **Companion creation**: after two questions (the companion's form and how it reads), the system generates three candidates; the chosen one can then be adjusted. Character cards use the Character Card V3 format and can be imported and exported.
- **Claude Code integration**: through MCP, works can be submitted and discussed from a Claude Code session in any directory.
- **Usage**: every LLM call is recorded in a usage ledger, including failed and cancelled calls. The Usage section in Settings and `python -m marrow.usage` show tokens, cache hits and latency by kind, character or work.
- **Export**: analysis and notes can be exported as Markdown and a standalone HTML file.

## Compared with a typical AI review

| Aspect | Hyenovel | Typical AI review |
|---|---|---|
| **Observation and judgment** | Two isolated steps: observation first, then judgment | One model writes everything at once, so observation is colored by judgment |
| **Citations** | Notes cite verbatim text; every citation is checked by a citation gate and unmatched ones are rejected | Often summarizes from impression and is hard to trace back to the text |
| **Billing** | Runs on Claude Code using subscription usage, with no separate per-token charges | Billed per API token |
| **Privacy** | Runs locally for a single user; drafts are sent to Anthropic through the author's own Claude Code and stored in a local database, with no third-party service involved | Drafts are uploaded to third-party websites |
| **Interaction** | Multi-turn discussion of the same work, continuing across new versions; companions can be switched or created | A one-time summary |

## Installation

### Requirements

| Requirement | How to install |
|---|---|
| Claude Code (signed in, with a subscription) | See [claude.com/claude-code](https://claude.com/claude-code); after installing, run `claude` once to sign in |
| git | Install with the system package manager, e.g. `sudo apt install git` |
| Python 3.12 or later, and uv | See the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/); uv downloads the required Python version automatically |
| Node.js 22 | Install [nvm](https://github.com/nvm-sh/nvm), then run `nvm install` in the project directory (uses `.nvmrc`) |

Platforms: verified on Linux and WSL; not yet verified on macOS; on Windows, run it inside WSL.

### Steps

```bash
git clone https://github.com/randyxu0711/hyenovel.git
cd hyenovel

uv venv --python 3.14
uv pip install -r pyproject.toml

cd web && npm install && npm run build && cd ..
```

## Usage

### Starting

```bash
.venv/bin/python -m den.open
```

This command ensures that the background service, den, is running, obtains a one-time sign-in code, and opens the dashboard in a browser. If no browser opens (common under WSL), open the printed URL manually; the code is valid for 120 seconds. den exits on its own after 3 hours of inactivity and starts again the next time `den.open` is run.

### First use

1. Run `den.open` to open the dashboard.
2. Drag a .md / .txt draft onto the page, or paste it. The draft is first added to the conversation, so the companion can read and discuss it right away.
3. Press "Make it a work", then press "Analyze" on the work page. While analysis runs, the current step is shown above the draft.
4. When analysis is complete, discuss the work with the companion in the right panel, or open the notes and structure views.
5. After revising, press "New version" (or drag the new file onto the work page), then open the comparison to review the changes.

### In Claude Code

First register the MCP server (replace the path with your clone location):

```bash
claude mcp add hyenovel -- <path to your clone>/.venv/bin/python -m den.mcp
# or, from inside the project directory:
claude mcp add hyenovel -- "$(pwd)/.venv/bin/python" -m den.mcp
```

After registration, the following commands are available in Claude Code from any directory:

- `/hyenovel:companion`: start a discussion. Provide a .md / .txt path to submit a work, or discuss the most recent one.
- `/hyenovel:continue`: continue the discussion of the most recent work.

Other operations can be requested in plain language, for example "list my works" or "show the notes for the sea story".

<details>
<summary>Available MCP tools</summary>

| tool | Purpose |
|---|---|
| `submit_work` | Submit a work (.md / .txt path), or resume an unfinished analysis |
| `talk_to_companion` | Talk to the companion |
| `find_works` | List works and their analysis status |
| `read_work` | Read the source text, analysis, or notes |
| `cancel_work` | Stop an analysis |
| `list_characters` | List the available companions |
| `set_character` | Change the companion for the current conversation |
| `create_character` | Generate candidates for a new companion |
| `save_character` | Save the chosen candidate |
| `manage_chat` | Clear or compact the conversation, or turn a draft in the conversation into a work |

</details>

### Export

```bash
.venv/bin/python -m export <slug> [--out DIR]
```

This writes `<slug>.md` (notes and analysis) and `<slug>.html` (chain of intent and text axis). `<slug>` is the work's identifier, available from `find_works` or the dashboard URL (`/w/<slug>`).

### Updating

```bash
git pull
uv pip install -r pyproject.toml
cd web && npm install && npm run build && cd ..
```

Then run `/mcp` in Claude Code to reconnect to hyenovel. den restarts automatically when it detects a new version; if an analysis is running, it waits for the analysis to finish first.

### Data location

All data is stored in `~/.local/share/hyenovel/` (or `$XDG_DATA_HOME/hyenovel/` if `XDG_DATA_HOME` is set; `HYENOVEL_DATA_DIR` can also be used to choose a location):

- `hyenovel.db`: works, analyses, notes, conversations, memories, and companions.
- `den.token`, `den.json`: connection details for den.

To back up, copy `hyenovel.db`. While den is running, `sqlite3 hyenovel.db ".backup backup.db"` is the safer option.

## Development

```bash
./dev.sh                         # ensure den is running and start the frontend dev server (http://localhost:5173)
.venv/bin/python -m pytest       # run the tests (requires uv pip install -r requirements-dev.txt first)
```

## How it works

```mermaid
flowchart LR
  A["Submit<br>dashboard / submit_work"] --> B["analyst<br>observation"] --> C["reviewer<br>judgment"] --> D[("SQLite")]
  D --> E["dashboard"]
  D --> F["Companion<br>dashboard / MCP"]
  D --> G["python -m export<br>md + html"]
```

The analyst (observation) identifies themes, motifs, techniques, effects, characters, and beats; the reviewer (judgment) records a neutral reader's responses as notes ranked by importance. The two run in separate contexts. Discussion with the companion can begin as soon as observation is complete, without waiting for the notes. The companion receives the source text and a condensed analysis; of the notes it receives only the categories and quotations and **does not see their content**, which keeps its reading independent.

### Design notes

- **Workers have no tools**: every LLM call (a "worker" in den) is a separate `claude -p --safe-mode --tools "" --strict-mcp-config --no-session-persistence` process with an allowlisted environment. The model cannot read or write files or run commands; its capabilities are set by the command line, not by the prompt.
- **Gates and retries**: analysis and notes must conform to a JSON Schema, and every quotation must be found in the source (exact, punctuation-normalized, then whitespace-insensitive matching). A rejected output is rewritten in a new call that receives the previous output and the errors; after two failed retries the job pauses and the output is not accepted. The gate checks structure and sources; it does not assess the quality of the reading.
- **No `--json-schema`**: the CLI retries internally when this option is set; one test run took 4 turns and about 130,000 output tokens, none of it visible to the gate or the logs. Output is parsed by den instead, so a malformed response is recorded as an attempt.
- **Runner in one module**: command-line flags, output parsing, error classification and usage-field mapping all live in `den/runner.py`; prompts, JSON Schemas and gates do not pass through the CLI. The schemas use a strict shape (every field required, optional fields nullable). Each ledger row records which runner made the call. Claude Code is the only runner implemented.
- **Resumable analysis**: each step is committed to the database when it succeeds, and an interrupted analysis reruns only the unfinished steps. On restart, den marks jobs left running by the previous process as interrupted.
- **Usage ledger**: a row is written before each call and completed afterwards, so failures, cancellations, gate rejections and den crashes are all recorded. The ledger stores numbers only, never prompts or outputs; the logs follow the same rule.
