# Light · a two-message evidence check

**[Open the worksheet](https://michalie.github.io/Research-Intelligence-Engine/light.html)** in your browser. To give it to a class, [download RIE-Light.html](https://github.com/MichaLie/Research-Intelligence-Engine/releases/download/v3.0.0-beta.1/RIE-Light.html) and share that one file. It is under 100 KB. You need JavaScript in the browser and a chat that accepts pasted text.

The question is small. **Which parts of my sentence can I defend from these passages?** For a full paper check, an independent investigator or a search beyond the source, start [Challenge](CHALLENGE.md) or [Investigate](workflows/investigate.md).

## Try it

1. Write one sentence, how sure you are and one observation that would change your mind. **Try a sample** supplies a fictional case if you have no paper handy.
2. Select up to four excerpts. Include the sample or assignment, methods, measurement and result with uncertainty. Look for an awkward qualification. Give each a location. Record what you think the evidence shows and the weakest assumption in your reading.
3. Copy **message 1** into a fresh chat away from other work. It contains the source, locations and passages. It leaves out your position, confidence, change test and judgement. Check the reply against the original. Which words did the agent add from memory?
4. Write one or two statements in your own words, one per line. Include the evidence IDs, your updated confidence and a remaining uncertainty. Send **message 2 to the same chat**. It distinguishes the statements to audit from the notes about how you reached them. Check the reply against each statement. Read your original reason for reconsidering once more. Did it happen? You can record your answer and final wording on the page. That last decision stays out of both messages.

The page prepares messages and makes no AI calls. Pasting replies back into the page is optional. It can flag missing labels, unknown evidence IDs, unmatched double-quoted phrases and some omissions. Where both sides of one ellipsis match uniquely within a passage, it can show the skipped words. It cannot judge meaning or verify a claim. A quote may match the wrong excerpt. The vocabulary list shows some words and numbers absent from the source text. A sound paraphrase can appear there too.

**Comparing two rates?** Open **Check two groups’ counts**. For each fixed group, enter the initial number, the number with a known outcome and the number of events. It recomputes missing counts, the observed gap and the possible difference if every missing outcome went either way. Those counts stay out of both messages. This works only for one binary outcome per original member. It cannot handle replacement or repeated observations, identify a causal effect or calculate sampling uncertainty.

## Privacy and source limits

- Pasted passages work offline. The page has no accounts, analytics, automatic uploads or model downloads. It keeps the draft in this tab. Choose **Save draft** to reopen a JSON file later, or **Save my review** to keep a text record. Reloading can lose your work. A restored draft does not regain a verified source match. Files and clipboard contents can include your answers. Keep them private.
- **Find open text** is optional. The lookup sends the public DOI to Europe PMC. A matching article ID goes to PubMed Central, with Europe PMC as a fallback. Only some open articles can be read. Each response is limited to 8 MiB. The checker requires a matching DOI and PMCID, an accepted open licence and a readable body. Check the version and notices at the publisher. A clean lookup cannot rule out corrections.
- Extracted paragraphs and sentence splits can omit or distort figures, formulas, references and qualifiers. Paragraph numbers refer to the extraction. Read adjacent text and any relevant tables or supplements. The tool does not check the whole paper.
- Use only public material you are allowed to share. Your chat service sees what you paste and may include other context. A fresh chat can inherit memory. The same model reads the passages and checks the claims. It cannot be counted as an independent reader. The choice of excerpts can bias both readings.
- Stop and go to the original source if the answer changes the endpoint, the unit, direction, time window or denominator. If the conclusion depends on missing evidence or conflicting sources, inspect those sources separately. Never let a label or a quote match settle the question for you.

## How much did it take?

We compared the older chat-only passage starter in `9746581` with Light. The same simulated writer supplied the same four excerpts from [Vo and Hu, 2021](https://doi.org/10.1038/s41598-021-89972-0) and the same position, test and defence. The old exchange needed four messages. Light used two. The user text grew from 417 to 584 tokens in `o200k_base`, including the passages and notes. The old starter alone was 95 tokens.

| Client and model | Earlier exchange | Light | Fewer processed | Light new input | Cache reads | Output |
|---|---:|---:|---:|---:|---:|---:|
| Codex · GPT-6.2 Sol Low | 64,351 | 33,099 | 48.6% | 10,685 | 21,714 | 700 |
| Claude Code · Sonnet 5.6 Low | 367,085 | 184,704 | 49.7% | 51,500 | 130,852 | 2,352 |
| Antigravity · Gemini Helium Medium | 123,766 | 65,665 | 46.9% | 4,929 | 56,375 | 4,361 |
| OpenCode · e-infra GLM | 71,559 | 36,843 | 48.5% | 3,994 | 27,008 | 5,841 |

**Processed** adds new input, repeated cache reads and output once per model request. The client context is often much larger than the text you paste. The savings came mainly from fewer requests. Cache behaviour differed even in new chats. Sol’s new input **rose** from 3,765 to 10,685. Token totals do not predict charges, plan eligibility or consumption of a subscription.

We used one fresh chat per condition with the clients configured on one machine on 31 December 2026. Claude Code and Antigravity ran in their desktop apps. Codex and OpenCode used their bundled command-line clients. The article exchanges did not include finding the repository, choosing passages, running a search or using other tools. This is a different task from the [full pilot](FIRST-RUN.md). Ordinary chat, student completion time and learning outcomes remain unmeasured.

We checked recorded user inputs and model identities against client records and counted completed responses once. Codex includes cache reads in input. Claude reports cache creation separately, which we include in new input. For Antigravity we treated input and reported cache reads as additive, with no separate write count. OpenCode reports reasoning separately from visible output. The table includes both. Its configured provider was `metacentrum-glm/glm`. A local model description does not establish which server build answered.

## What happens if an agent finds the page for you?

**Give students the worksheet directly.** Opening the portable file needs no model calls. Each browser we tried opened the sample with a single page request. By contrast, finding the page from a repository address took more tokens than checking the passages in all four coding clients.

In a separate trial we supplied one sentence with a goal and a loopback URL for a local copy of `0f83838`. It served the README and tracked files over HTTP. GitHub’s source view, network access and permissions will differ. We supplied no evidence or claim. Counts below cover navigation only.

| Client | Model requests | Processed tokens | What the writer saw |
|---|---:|---:|---|
| Codex | 8 | 259,203 | Direct link and a reminder to start privately. |
| Claude Code | 5 | 470,171 | Worksheet in the browser pane and an explicit fresh-chat instruction. |
| Antigravity | 8 | 204,882 | Opened Light, then asked for the private claim in chat. |
| OpenCode | 4 | 92,594 | Found the file and explained the private step. Suggested reusing the launch chat for a new paper. Use a fresh chat instead. |

After a change to the page and handoff instructions, a fresh Helium trial with the same request at `2553bfb` gave the link and stopped. The repeat used 424,105 tokens over 13 requests. An automatic browser worker on a different model contributed 113,479 tokens to the first trial and 331,258 to the repeat. A single repeat cannot establish reliability. The two-message paper checks used no browser or other workers.

## Where the savings held and where they did not

The first shortened version mixed confidence notes and final wording. Three clients focused on the notes and missed a complete audit. We kept both readings, then labelled the statements **C1** and **C2** and asked for a verdict on each before discussing confidence.

- In the revised exercise all four distinguished a canopy estimate from a direct pedestrian-height air measurement, limited the absence claim to the supplied passages and flagged the unsupported platform detail. Sol and Sonnet had already assumed a satellite in their first readings. There was also disagreement about the unit of analysis. The excerpts alone do not establish independence.
- A fictional study changed the handling of failed devices. All four kept the observed difference between racks while questioning the survival of the original devices after replacements. A first control did not fully define survival. Two responses noticed the ambiguity. We retained that control and added a separate version with an explicit definition. All four then recognised 228/240 versus 192/240 original survivors, with some qualifications about assignment and the census. Several replies used “test met” to describe the evidence supporting survival, even though the writer had asked what would make them reconsider. The final screen now puts that exact condition beside the decision.
- After the wording was fixed we tested a separate fictional education trial. Among the 120 of 200 students who returned, 75% versus 50% passed. All four rejected extending that difference to everyone assigned. The regular GLM reply referred to both 100 and 80 missing students. Only 80 were missing. The optional GLM reader’s first response allowed 100% in the quiz group. Twenty students had already failed, so its maximum was 80%. The final reply gave a valid example of a reversal. Sonnet explicitly caught a quote that dropped the restriction to returners, but quoted “four-week test” as if it appeared in the follow-up passage. It did not. These observations prompted the optional local counts and ellipsis checks. They use no model calls and do not change the measured messages.
- These checks exercise specific reasoning failures. They do not establish equal quality across research fields or replace full source review.

## Optional setups for smaller contexts

**OpenCode v2 with an existing institutional account.** In Light, expand **Optional setup for OpenCode or e-infra GLM** and inspect the profile. Save it as `opencode.json` in a new, empty folder. Open that folder in OpenCode. Select `rie-light` and the correct institutional provider and model. Confirm the route before sharing text. The profile only defines a primary reader that denies tools. It contains no endpoint, keys, model selection or changes to shared settings. If you're already using the normal client, the same messages work without this step. [OpenCode agent format](https://opencode.ai/docs/agents/) · [Project configuration](https://opencode.ai/docs/config/)

With the same two messages the optional OpenCode reader used 15,770 processed tokens on the paper, including 9,649 new input. It took about 195 seconds, compared with about 120 for the regular OpenCode run. The replacement case took about 528 seconds in the optional setup. Smaller counts can still mean longer waits. The optional GLM run had more new input than the regular one. A separate Codex run with apps, plugins, web search and subagents disabled for that process used 20,126 tokens on the paper, including 1,397 new input. These settings are optional. Both clients retained the main distinction in these exercises.

## For maintainers

The worksheet is built from `docs/light.html`, the two stylesheets and the three Light scripts. Run `python3 -B scripts/build_light.py` after changing them. The generated file embeds those assets with content hashes. Use `--check` to verify freshness. Run `python3 -B -m unittest discover -s tests` for offline tests. With Playwright installed for development, run `node tests/light.cjs chromium` and `node tests/light.cjs webkit`. Those tests use fictional responses and local fixtures only.
