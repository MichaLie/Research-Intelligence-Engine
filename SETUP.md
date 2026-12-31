# Getting started with this local preview

Keep the entire engine folder together. If you have the local ZIP, extract it first. You should see `AGENTS.md` alongside `docs/`, `roles/`, `scripts/` and `templates/`. The published project may still be on an earlier version.

## Try it in a browser

Open `docs/index.html`. **Try a worked example** takes you from an initial interpretation to a conclusion you defend. **Practise** opens two fictional journal-club cases. Both run locally with JavaScript enabled, even offline.

To use your own material, fill in **Challenge** or **Investigate**, then choose **Review the two inputs**. Read the question on its own. Would a reader already know which answer you favour? Edit it if so. Save a draft before reloading the page. A saved draft or a copy on your clipboard is still just text.

## Run a live session

You need Python 3.9 or later, web access and a coding agent that can read local files and run Python. The engine's scripts use the standard library. The agent may require a separate subscription or credentials. Client capabilities and permissions vary.

1. Open **the folder containing `AGENTS.md`** in the coding agent. You can use Codex, Claude Code or another client that can follow a local instruction file. `CLAUDE.md` and `GEMINI.md` point to the same instructions. If the client does not load them, ask it to read `AGENTS.md` first.
2. Paste **Copy session request** from the browser, or type “Challenge my interpretation” for one claim or “Start a full investigation” for a wider question. Prepare one neutral question, your view and confidence, what would change your mind and any paper identifiers. For Full, include your competing explanations, decision and methods.
3. Review the coordinator's account of what will be shared. The coordinator saves your brief and seals a copy before requesting a second view. The default investigator gets only a question. Your interpretation and confidence belong in a separate field. The short route can also compare up to three supplied papers against the question. Select **Also search beyond these papers** to include a wider search.
4. Read the decisive evidence before hearing the agents’ interpretations. You decide what to pursue, defend your argument and review the claim checks. Ask to pause whenever you wish.

The agent checks Python at startup. On Windows the command may be `py -3`, and on macOS or Linux it is usually `python3`. If needed, install [Python](https://www.python.org/downloads/). Review permissions in your own client. The included `.claude/settings.json` lists commands for the engine scripts and edits under `sessions/` and `learning/`. The engine has no step that needs your email, contacts or a public upload.

### If the client cannot start an isolated investigator

After the brief is sealed, open **Manual handoff** or use the exact investigator request the coordinator supplies. Copy only that request into a new approved chat outside the project, without inherited memory or files. Return the original reply and tell the coordinator if you saw it early. If you cannot establish a fresh context, record the reading as shared or skip it. The separate source reader gets only the question and public identifiers in another context. The other roles may need a new chat **inside** the project to read their assigned files.

A recorded fresh context is a declaration. It cannot prove the absence of shared memory, provider defaults, model biases or overlapping evidence.

## Keep the record

- Open `sessions/<date>-<name>/dashboard.html` and reload it after each step. It shows what is waiting on you, the original view, the later defence, claim checks and remaining gaps. Only the files on disk are checked.
- The coordinator saves progress in `status.md`. Return to this folder and say **“Resume my session”**. A browser draft does not create a session.
- `handoff.md` is for you to review before giving it to a colleague. It includes your question, earlier position, current argument, checks and open questions. Make a separate copy for sharing. Review it for private content, unsupported claims and accurate AI disclosure. The engine never sends it.
- `learning/LOG.md` is a private record across sessions when you choose to use it. Keep a backup of `sessions/` and `learning/` before changing versions. Keep older sessions with their original engine when possible.

## What leaves your computer

The start page has no analytics, remote fonts or automatic submissions. It holds drafts during that page visit. Copy uses your system clipboard and Save creates a local file. Following an external link opens that site.

In a live session, the agent provider can receive the material you give the agent and the files it reads. An outside reader may use another provider or search service. The scripts send search terms and identifiers to PubMed, PubMed Central, Europe PMC, OpenAlex, Crossref, DataCite and doi.org as needed. Readers may also open public sources on publisher or repository sites. Use only material your institution and provider allow. Keep sensitive data and unpublished results out of cloud chats.

Session folders may contain exact searches, paper text, identifiers, answers and agent responses in plain text. The tool log is a local record of instrumented calls. It cannot see unlogged browser activity. Git ignores `sessions/` and `learning/`, but a cloud-synced folder or backup may still copy them.

## If something goes wrong

- **No results** means a query ran successfully and returned zero. **Failed** means the result is unknown. A logging failure means the record may be incomplete. Keep the error visible even when a retry works.
- If Europe PMC returns a server error, the full-text script can try PubMed Central. It saves that copy only for a matching PMCID with an explicit recognised Creative Commons licence and a body. Short text, inaccessible articles and unchecked quotes stay visible. A download does not establish that someone read the Methods.
- Missing an article? Use a copy you are permitted to share in `papers/mine/` inside the session. The quote checker uses locally saved plain text. A PDF may still need a manual comparison.
- A claim check belongs to the sealed argument version. After changing an argument or evidence, request a fresh check. Do not copy an old verdict forward as a new one.

## Development checks

From the engine folder run `python3 -B -m unittest discover -s tests` for offline tests. After editing a brief template or `roles/investigator.md`, rebuild the browser inputs with `python3 scripts/build_start.py`. The test suite checks for drift.

Optional browser checks use Node.js and Playwright with the corresponding browsers installed. Run `node tests/browser.cjs` for Chromium, `node tests/browser.cjs webkit` or `node tests/browser.cjs firefox`. No Node installation is needed to use the start page or the engine.
