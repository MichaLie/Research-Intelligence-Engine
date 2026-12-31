# Research Intelligence Engine

**What can I actually write on the strength of these papers?**

Give a coding agent the repository link and say **“I’d like to challenge my interpretation of a paper. Let’s get started.”** Bring one sentence and a public source. Your agent can fetch the engine, check Python and save a dashboard.

**For agents starting a session** · Read [START.md](START.md) now. From the workspace run `python3 -B RIE/start.py challenge` for one paper or claim. Inside this repository omit `RIE/`. Stop at the launcher's question. No reviewer choice up front.

**Try it without an agent** · Open [the local start page](docs/index.html) and choose **Try a worked example**. No account or model tokens. For a smaller live check, copy **Just check a passage in chat**.

**Local preview** · The public repository and [published concept page](https://michalie.github.io/Research-Intelligence-Engine/) still describe the earlier release. To use this preview, point your agent at this folder or extract its ZIP.

**What it takes** · Under 1 MB of extracted files, Python 3.9+ with no extra packages and an agent with file and web access for live checks. In our [three-client pilot](FIRST-RUN.md) a saved start took 26–129 seconds and about 23,000–80,000 new input tokens, plus output and cache reads. A full paper check used considerably more. [Setup, space and privacy](SETUP.md)

## Three ways in

| What you bring | Choose | What you do |
|---|---|---|
| A sentence, an interpretation or a decision | **Challenge** | Put your view on record. Read the crucial evidence, compare another explanation and defend one conclusion. One focused round by default. |
| An open question | **Investigate** | State competing hypotheses, search for evidence on both sides, choose what to pursue over two to five rounds and compare your final argument with a separate synthesis. |
| A class, a journal club or some time to practise | **Practise** | Check five claims against fictional excerpts. Give reasons before seeing the key. Try the second case later. [Teaching notes](PRACTICE.md) |

The worked example and practice cases run offline. For your own question the page prepares two requests. You choose what to copy. Open the **project folder** in a coding agent, then paste the complete request there. You can also start in the agent by saying **“Challenge my interpretation”** or **“Start a full investigation”**. See [setup and privacy](SETUP.md).

## What the different readers see

1. **You** write the question, your interpretation, your confidence and what would change your mind. The coordinator saves a timestamped copy.
2. **The independent investigator**, when available, receives a neutral question only, without the papers or a literature search. It proposes alternatives, an observation that could distinguish them and search leads. A reader who tackles a different outcome may appear to disagree with you. Compare the questions first.
3. **The source reader** can check up to three named papers from the question and identifiers. If the coordinator extracts the evidence instead, it has seen your view. Ask for a wider search when you want one. Claims about the entire field need a wider search in both directions.
4. **The critic** knows your claim. You get the decisive passages and identify the weakest link before seeing the criticism or the first reading.
5. **You** write the argument. **Fresh eyes**, when available, checks the fit of each claim with its evidence. You decide what to revise or leave unresolved. The dashboard and handoff keep the original expectation, eventual defence and remaining gaps together.

The first reading is only as independent as the context it actually received. A new chat can inherit memory, a question can give away your hunch and two readers can rely on one dataset. The engine records how the reading was obtained. It cannot certify isolation or authorship.

## How the Agent Risk Atlas shapes the work

| Risk | Where you can check the defence |
|---|---|
| [B6 · Your hunch, adopted](https://michalie.github.io/agent-risk-atlas/#B6) and [E2 · Shared blind spots](https://michalie.github.io/agent-risk-atlas/#E2) | Inspect the actual question-only input, the declared route and the comparison of observations. Shared or skipped readings stay visible. |
| [A4 · Confirming search](https://michalie.github.io/agent-risk-atlas/#A4) and [D5 · Noticed, not reported](https://michalie.github.io/agent-risk-atlas/#D5) | Check scope, opposing searches, the tool log, failures, zero results and open threads. A review of selected papers cannot establish absence elsewhere. |
| [B5 · Wrong replicate unit](https://michalie.github.io/agent-risk-atlas/#B5) and [D1 · Overstated](https://michalie.github.io/agent-risk-atlas/#D1) | Find the independent unit, the dataset and evidence for any overlap in Methods. Two reports may describe the same observations. |
| [D2 · Badge as verdict](https://michalie.github.io/agent-risk-atlas/#D2) and [D3 · Report outruns evidence](https://michalie.github.io/agent-risk-atlas/#D3) | Inspect even the claims marked verified. Check the population, outcome, study design, independence, access and record of human review. |
| [F6 · Stubbornness](https://michalie.github.io/agent-risk-atlas/#F6) and [G6 · Can't defend the paper](https://michalie.github.io/agent-risk-atlas/#G6) | Revisit the test you set yourself. Practise keeping claims the evidence does support and explaining why you changed your mind. |

This covers selected literature and judgement risks in the [Atlas](https://michalie.github.io/agent-risk-atlas/). A missing warning is no guarantee of sound reasoning. The scripts can check files and recorded tool use. The readers can still miss a study, misread a design or follow instructions poorly. This workflow does not establish that a search was systematic.

## Project guide

- [Start](START.md) · [Short route](CHALLENGE.md) · [Full guide](workflows/investigate.md) · [Role prompts](roles/) · [Tests](tests/)
- [Earlier simulations](docs/version-2.html#tested) apply to earlier versions. Human completion time and learning effects remain unmeasured. The agents-first comparison is exploratory.
- Live sessions can send your material to AI providers and public bibliographic services. Keep private data out. Review the handoff before sharing. [Details](SETUP.md#what-leaves-your-computer)
- [Questions and problems](https://github.com/MichaLie/Research-Intelligence-Engine/issues) · [Release citation](CITATION.cff) · The original version remains under the git tag v1.0.

By Michaela Liegertová. Built with Claude, Gemini and OpenAI Codex. [MIT for code](LICENSE) and [CC BY 4.0 for text](LICENSE-content.md).
