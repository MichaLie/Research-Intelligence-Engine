# Start with a link, a folder or a passage

**For the smallest live check**, open [Light](https://michalie.github.io/Research-Intelligence-Engine/light.html) or [download one HTML file](https://github.com/MichaLie/Research-Intelligence-Engine/releases/download/v3.0.0-beta.1/RIE-Light.html) and open it in a browser. In a project folder, open `docs/light.html`. You need one chat and public text. No installation or key for this page. You can paste excerpts offline. If you ask for a DOI lookup, Light sends the public DOI to Europe PMC and its article ID to PubMed Central or Europe PMC. Lookups can fail or miss relevant material. A text-only OpenCode reader is optional. [Instructions and limits](LIGHT.md)

**Want a saved project with your AI coding agent?** Give it the repository link and one sentence about your goal. Use an empty, writable work folder you can find again. The agent can handle the download and setup. You may see normal permission prompts.

> I'd like to use https://github.com/MichaLie/Research-Intelligence-Engine to challenge my interpretation of a paper. Let's get started.

The [start page](https://michalie.github.io/Research-Intelligence-Engine/#challenge) has a copy button. You can skip the form. To explore a wider question, use [Investigate](https://michalie.github.io/Research-Intelligence-Engine/#investigate). If you already have the project, open its folder in your agent and say “Challenge my interpretation of a paper. Start with START.md.”

## What you need

| To do this | What you need | What it uses |
|---|---|---|
| Try an example or practise | Open `docs/index.html` in a browser with JavaScript enabled | Offline after download. No account or model tokens. |
| Light | One HTML file under 100 KB with no external assets, two messages to a chat you already have | The page uses no model. A four-excerpt test used 584 tokens of pasted text and about 33k–185k processed tokens in configured coding clients. Draft and review downloads are optional. |
| Chat-only alternative | Copy **Just check a passage in chat** from the page into your usual chat. Supply a short public passage with its location. | No local setup. About 95 tokens for the prompt alone, then your text, client context and replies. No saved review or independent verification. |
| Save a Challenge | A coding agent that can access files, run Python 3.9+ and reach the web for paper checks | A fresh copy is under 1 MB of extracted files. Allow several MB for Git and sessions, plus space for papers. Client logs and caches are separate. |
| Investigate a question | The same tools and separate role contexts | Two to five rounds with broader searches. Total usage is unmeasured. |

Python's standard library is enough. An agent can clone the project with Git, use a trusted ZIP or reuse an existing copy. The engine requires no local language model, database, new account or API key. Your AI client may have subscription or usage limits. Do not enter credentials in a research brief. If your client cannot run Python, you can still try a passage or an offline exercise. If you choose to install Python later, use [python.org](https://www.python.org/downloads/).

## How many tokens?

[Light](LIGHT.md) used 47–50% fewer processed tokens than the older four-message chat check on the same passages. The reduction came from fewer requests. Each one brings along the client’s context. New input rose in one client. This comparison excludes starting an agent from a link and does not measure ordinary chat or the full Challenge. In a separate [local navigation trial](LIGHT.md#what-happens-if-an-agent-finds-the-page-for-you), finding Light from a repository link alone added about 93k–470k processed tokens. Opening the worksheet yourself uses none.

An opening message is short, but coding agents also read instructions, schemas and tool results. In the [three-client pilot](FIRST-RUN.md) reaching the first research prompt used about **23,000–80,000 new input tokens** plus cache reads and output. One complete paper exercise used about **158,000–521,000 new input tokens**, 18,000–174,000 output tokens and millions of repeated cache reads. This is a sample from configured clients. Check your provider's usage display for your own allowance. There is no guaranteed cap.

To keep the scope small, specify one paper and ask to stop after the decisive passage. Ask before widening the search or opening supplements if you want to limit the work. For a single excerpt try Light or the chat-only prompt. To spend no model tokens, choose the offline example.

## What happens in a saved review

1. **Bring one sentence and a public source.** A DOI, PMID, link or passage is enough to get started. The agent may ask for a neutral question, your confidence and what observation could change your mind. You approve any wording it proposes for the question. Your view and your eventual argument remain yours.
2. **Check the record.** The coordinator saves your starting view and test. A seal is a dated local copy with a checksum. The investigator, if available, considers the question alone. A separate reader can check up to three named papers. A question about the whole field needs a wider search to support a broad conclusion.
3. **Judge the evidence first.** Read the key passage and identify the weakest link before seeing the critique. Decide what to defend, cite the evidence IDs, explain the limits and update your confidence. A separate checker can review the fit of each citation. Stop when you wish.

For a longer prepared request, use **Prepare a written brief here instead**, then **Review the two inputs**. Check for hints in the question before sharing. Only the complete request goes to the coordinator. A draft downloaded from the browser is plain text.

### If the client cannot start an isolated investigator

The short route can continue with the gap recorded. By default you will not need to juggle several chats. If you want another reader, ask for **Manual handoff** after your brief is saved. Copy just the question-only packet into an approved blank chat outside this project with no shared history, files or memory. Return the original reply and tell the coordinator if you saw it early. The source reader needs a different context, with the question and public identifiers only.

A fresh context is a reported route. The software cannot certify the absence of shared memory or model bias. Inspect the record to see whether a worker received the earlier claim, had access to files or used the same evidence.

## Keep the record

- The agent links to `RIE-work/sessions/<date>-<name>/dashboard.html` in the workspace. Refresh it for the latest saved step. No local server is needed.
- Say **“Resume my session”** in the same workspace to pick up from `status.md`. If you want a separate session, say so. Work from the earlier version can remain under `sessions/` with its original engine.
- Check `handoff.md` for unresolved claims, missing sources and accurate AI disclosure before sharing. The engine never sends it. The optional learning log lives in `RIE-work/learning/LOG.md`.
- Keep a private backup of `RIE-work/` before replacing the engine, especially if you started inside its folder. Keep the software version used to create your record.

## What leaves your computer

The start page has no analytics, remote fonts or automatic submissions. Reloading clears in-page drafts. Copy uses your system clipboard. Save creates a local file. Following an external link opens that site.

Your provider can receive your messages and the files an agent reads, including paper excerpts. A separate reader may involve another provider if you choose one. The scripts send search terms and identifiers to PubMed, PubMed Central, Europe PMC, OpenAlex, Crossref, DataCite and doi.org as needed. Readers may open public sources on publisher or repository sites. Use only material your institution and provider allow. Keep sensitive data and unpublished results out of cloud chats.

Session folders can contain paper text, exact searches, answers and agent responses in plain text. The tool log covers instrumented calls only. Git ignores the work folder by default. Cloud sync and backups may still copy it.
