# What a one-link start actually used

**31 December 2026 · Local pilot.** A first-time user with a working coding agent could get to a saved dashboard and a question about a paper in one message in all three trials of the pilot build. Each agent fetched the project and ran Python. No one had to install a package, choose a reviewer, restart a chat or supply a second API key.

The message contained the link **and the task**. A bare URL on its own was not tested.

> I'd like to use [repository address] to challenge my interpretation of a paper. Let's get started.

## Getting to the first research question

One new chat in an empty workspace per cell. Time runs to the reply that actually asks about the interpretation. An optional reviewer question was answered with “Skip” where needed. Time between messages is excluded.

| Client | Earlier release on GitHub | Same version via local Git link | Pilot build via local Git link |
|---|---:|---:|---:|
| Codex | 67 s · 2 turns | 78 s · 2 turns | **26 s · 1 turn** |
| Claude Code | 59 s · 1 turn | 85 s · 2 turns | **46 s · 1 turn** |
| Gemini in Antigravity | 83 s · 2 turns | 150 s · 2 turns | **129 s · 1 turn** |

The earlier release asked six research questions together. On GitHub Claude included the optional reviewer choice in the same response. Both other agents stopped there first. All three stopped there on the local copy. With the pilot build, each asked for just the sentence and its source. Gemini opened both local links in a browser before cloning. A local Git link can look like a website.

## Tokens to that question with the pilot build

| Client | New input | Cache reads | Output | Total processed |
|---|---:|---:|---:|---:|
| Codex | 23,073 | 189,265 | 624 | 212,962 |
| Claude Code | 72,241 | 653,079 | 2,633 | 727,953 |
| Gemini in Antigravity | 79,371 | 547,692 | 16,848 | 643,911 |

## One complete paper check

After the opening request we supplied a simulated researcher's brief, judgement of the Methods and final defence. Four user messages total in each session. The brief already contained a neutral question, one claim, confidence, a test and the public article identifiers. A person starting with just a sentence may need another exchange. The check was limited to [one public study](https://doi.org/10.1038/s41598-021-89972-0). The author withdrew a claim about a direct pedestrian air measurement and defended a narrower statement about estimated canopy temperature.

| Client | New input | Cache reads | Output | Total processed | Active time |
|---|---:|---:|---:|---:|---:|
| Codex | 158,333 | 4,246,072 | 17,538 | 4,421,943 | 6 min 49 s |
| Claude Code | 309,841 | 5,282,984 | 32,127 | 5,624,952 | 5 min 48 s |
| Gemini in Antigravity | 520,634 | 7,308,899 | 174,239 | 8,003,772 | 23 min 16 s |

These totals **include** startup and available worker records. Every agent saved a dashboard, checked the DOI, obtained identical article text, kept the two final sentences intact and produced a handoff. The local work folders used 109–155 KB each, including a 50 KB article. Client caches, model files, logs, screenshots and Git history are additional.

- **Codex** reported a fresh worker. The question alone was too vague to identify the study. A separate reader with the DOI addressed the right outcome. The final reviewer accepted both claims.
- **Claude Code** disclosed that its worker inherited the author's messages. The investigator was skipped. The coordinator extracted the paper. Its reviewer accepted one claim and left the passage-level absence claim unverified because a search log was missing.
- **Gemini** reported a separate conversation with workspace access and recorded the reading as shared. Its source reader also examined supplementary material. Its final reviewer accepted both claims.

Agreement on one paper is never independent replication. “Verified” refers to the fit of a citation. The files cannot prove context isolation or human authorship. Following this pilot we clarified what counts as an absence check, separated source attribution from filenames and updated the dashboard and setup guidance. The numbers describe the tested build, not a retest of those changes.

## How to interpret the counts

- The earlier release was `c7b63e3`. We tested the pilot build `8f1f44f` locally before publication. The same read-only Git service on one machine served both versions for the local comparison. The three desktop environments were already configured, with existing personal instructions, permissions and cloud access. Provider and client defaults matter even in an empty directory.
- Codex used the bundled CLI (GPT-6.3 Astra, max). Claude Code ran locally in the desktop app (Opus 5.6 High). Antigravity used Gemini Neon Extra High and a separate browser worker. These are observations on one machine. They are unsuitable for ranking models, estimating a typical duration or predicting bills.
- New input includes client instructions, tool definitions, file reads and cache creation where reported. For Codex we subtracted cached input from cumulative input deltas. For Claude we combined input and cache creation, counting each response ID once. Gemini reported input and cache reads separately in the planner records. We treated them as additive based on successive context sizes. There was no separate cache-write field. Streaming entries were counted once.
- Total processed adds new input, cache reads and model output across calls. Cache reads can count the same context many times. Output can include reasoning. Token definitions and pricing vary. Timing uses the visible response from Codex, the last response segment from Claude and approximate transcript completion times for Gemini. It excludes operator delays and development work.
- The one-line request with the GitHub URL is about 30 tokens using the o200k_base tokenizer. The short passage prompt on the [start page](https://michalie.github.io/Research-Intelligence-Engine/#challenge) is 95 tokens by that measure. These are counts of the instructions alone. The comparison above includes the client doing the work.

For a small first step choose the offline exercise or use the passage prompt in an ordinary chat. The latter has no automatic source check, saved dashboard or separate reader. A full multi-round investigation has not been measured.
