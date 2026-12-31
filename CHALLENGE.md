# Challenge a single interpretation

Follow this after AGENTS.md §§0–2. The researcher has already supplied the brief. Keep status and dashboard current, including after a pause. The normal route has four moments for the researcher. Combine related questions and reuse answers. An unresolved identifier or a real disagreement may need more. Never draft a conclusion or infer a decision for the author.

## 1 · The claim and the two readings

Use the author's one claim from §2 verbatim in `claim.md`, omitting only a separate confidence statement. If it cannot be separated, ask for a claim without confidence. The first reading and same-paper check in §§1a–2 stay hidden until the researcher has judged the evidence. Record any early exposure. A skipped reading never counts as independent.

Choose the scope from the request. Write the scope, any limitations and the papers examined to `scope.md`. Do not silently narrow a search.

- **Named papers.** For a question about what up to three named papers support, with `evidence-sources.md` covering all of them, assess those sources. No extra Librarians by default. Record “Main review limited to supplied papers. No systematic search for other evidence.” A question-only lead from the investigator is not a verified source.
- **Wider evidence.** For claims about the field, absence, no supplied papers, more than three papers or a request for a search, use the two focused Librarians from §4. Give both the explicit claim. Require the FOR Librarian to account for all starting papers if no separate source report exists. If a separate reader was unavailable on a named-papers question, ask one Librarian to extract only those sources in the usual FOR format and mark it as a non-blind reading in `scope.md`. Say which papers could not be opened. No identifier or usable paper means no verification. Offer a search, a narrower claim or a pause.

In either case run the two evidence checks in §4 exactly once after the evidence is saved. Include the same-paper report. If the reader used an external copy, the local quote check may say NOT CHECKABLE. Report it. Do not count a saved XML file as a full Methods read.

## 2 · Judge the evidence before hearing the critique

Run `roles/challenge-critic.md` via §8 with just its listed files. Check with `check_role.py challenge-critic`. Keep the report hidden. Show the decisive Methods or Results passages side by side, with IDs and locations, leaving the agents' interpretations hidden. With no passage, say what was inaccessible. Ask for the researcher's reading and the weakest link together. On replication questions ask whether the observations are separate, partly shared, the same, or impossible to tell. Save their words in `reading-notes.md` and `weakest-point.md`. Never represent a short excerpt as a paper the researcher read.

Then show what survived, the strongest rival, the same-paper comparison or gap, and the independent reading with its declared route. State what inputs each saw. Before treating a difference as a disagreement compare the endpoints, population, dates, source overlap and access. Use labelled excerpts, never vote counts. Show the original test from `review.py show`. Carry any material untested lead into `comparison.md` under `## Open questions` as a bullet with its origin. Run `open_threads.py`. Show the open items. Offer a targeted search or a stop without steering. If more research is requested, follow §6 for that round.

## 3 · Defend a conclusion

Ask for one short response. Include the author's conclusion with evidence IDs, the strongest remaining rival or limit, their answer to the Critic’s one question, and whether the original test changed their confidence. Offer the thread choices in §6 in the same prompt if needed. Leave any unanswered thread open. Save the original words, with the author's own delineated argument in `argument.md`, defence and updated confidence in `defence.md`, and comparison in `comparison.md`. Preserve pre-existing open questions. Reuse an existing response verbatim when it answers two prompts. Ask for clarification when the boundaries are unclear. No second viva.

## 4 · Check, decide and finish

Follow §7 from the argument seal onward. Relay all claim rows, including evidence overlap on supported claims. For a disputed or unsupported claim the researcher revises or keeps it with their reason. If none are disputed, request no routine confirmation. Record the stop reason in status. Use §9 steps 2 and 4 for the handoff and dashboard. Offer a learning log, synthesis or follow-up search only as an option. No email, upload or publishing.
