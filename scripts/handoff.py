#!/usr/bin/env python3
"""Assemble a handoff for the researcher's second reader or a team meeting.

Usage: python3 scripts/handoff.py sessions/<slug>

What it does: copies, without rewording, the researcher's question and expectation
(from brief.md), their argument (argument.md), the sources the argument cites
(rows copied from the evidence files), the Fresh-eyes counts, the quote check,
each flagged reference once (grouped by flag), the open threads nobody closed,
what the Librarians did not search, and the Critic's last open questions into
handoff.md, and adds the researcher's own two questions for their second reader
(second-reader-questions.md). The second reader is whoever checks the work: a
supervisor, a team expert, a senior researcher or a co-author, as the researcher
named them in second-reader.md at the start. Last comes a list of facts about
how AI was used in the session (dates, roles, searches, checks), for a methods
section, a thesis declaration or a funder's AI-use statement;
the researcher edits it before using it.
Nothing in it is written by an agent except what is quoted and labelled.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _md import col, is_flag, rd, refcheck_rows, tables, utf8_console, verdict_counts, write  # noqa: E402
from audit import current_report, tools, evidence_issues
from review import reading, original
from open_threads import answers, decisions, open_note, threads  # noqa: E402

QUESTION_FILES = ("second-reader-questions.md", "supervisor-questions.md")  # AGENTS.md §9 step 0; the second name is read only for sessions made before the rename
READER_FILE = "second-reader.md"  # AGENTS.md §0 step 4, the researcher's own words
NOBODY = re.compile(r"^\s*\(?\s*(nobody|no one|none|no|skip|skipped|not named|n/a|-)\s*\)?\s*\.?\s*$", re.I)


def section(md, number):
    m = re.search(rf"^## {number} ·.*?\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    return (m.group(1).strip() if m else "").strip() or "(not written)"


def named_section(md, name):
    m = re.search(rf"^## {name}.*?\n(.*?)(?=^## |\Z)", md, re.S | re.M | re.I)
    return m.group(1).strip() if m else ""


def drop_heading(text):
    return re.sub(r"^\s*#[^\n]*\n", "", text, count=1).strip()


def cut(text, n, where):
    return text if len(text) <= n else text[:n].rstrip() + f" … (cut here; the rest is in {where})"


def main():
    utf8_console()
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print(__doc__)
        sys.exit(2)
    s = sys.argv[1].rstrip("/")
    P = lambda n: os.path.join(s, n)
    brief, arg = rd(P("brief.md")), rd(P("argument.md"))
    fe_path, report = current_report(s)
    logged, issues = tools(s)
    issues.extend(evidence_issues(s))
    counts = verdict_counts(rd(fe_path))
    seals = json.loads(rd(P("seals.json")) or "{}")
    ev_files = sorted(glob.glob(P("evidence-*.md")))

    # sources the argument cites, rows copied from the evidence tables
    tl = set(rd(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "argument.md")).splitlines())
    cited = set(re.findall(r"\bE-[FAS]\d+\b", "\n".join(l for l in arg.splitlines() if l not in tl)))
    src, units = {}, {}
    for ef in ev_files:
        for header, body in tables(rd(ef)):
            ci_c, ci_i, ci_r = col(header, "citation"), col(header, "doi", "pmid", "identifier"), col(header, "read as")
            if ci_r is None:
                continue
            for cells in body:
                m = re.search(r"\bE-[FAS]\d+\b", cells[0] if cells else "")
                if m and m.group(0) in cited and m.group(0) not in src:
                    get = lambda i: cells[i] if i is not None and i < len(cells) else ""
                    src[m.group(0)] = f"| {m.group(0)} | {get(ci_c)} | {get(ci_i)} | {get(ci_r)} | {os.path.basename(ef)} |"
                    units[m.group(0)] = [get(col(header, h)) or 'Unknown' for h in ('independent unit', 'cohort', 'overlap')]
    key = lambda e: (e[2], int(re.sub(r"\D", "", e)))
    src_rows = [src[e] for e in sorted(src, key=key)] + [f"| {e} | (not found in any evidence file) | | | |" for e in sorted(cited - set(src), key=key)]
    src_md = ("| ID | Citation | DOI / PMID | Read as | From |\n|---|---|---|---|---|\n" + "\n".join(src_rows)) if src_rows else "(the argument cites no evidence IDs)"
    if units:
        src_md += "\n\n| ID | Independent unit and n | Cohort or dataset | Overlap and location |\n|---|---|---|---|\n"
        src_md += "\n".join("| " + " | ".join([eid] + units[eid]) + " |" for eid in sorted(units, key=key))

    # reference flags: each paper once, grouped by flag
    groups = {}
    for fname, ident, res, flags, _ in refcheck_rows(s):
        if is_flag(flags):
            groups.setdefault(flags, []).append(f"  - {ident} ({res[:90]}) [{fname}]")
    flags_md = "\n".join(f"- **{k}** ({len(v)}):\n" + "\n".join(v) for k, v in sorted(groups.items())) if groups else (
        "- none found by the checks that ran" if glob.glob(P("refcheck-*.md")) else "- no reference check has run")
    qc = rd(P("quotecheck.md"))
    qc_line = next((l for l in qc.splitlines() if l.startswith("Checked ")), "") or "no quote check has run"

    # open threads not answered
    th, ans = threads(s), answers(s)
    choices = decisions(s)
    open_th = [t for t in th if t[0] not in ans]
    threads_md = (f"{len(th)} thread{'s' if len(th) != 1 else ''}, {len(th) - len(open_th)} closed in decisions.md. Not followed up:\n"
                  + ("\n".join(f"- {t[0]} ({t[1]}, {t[3]}): {t[2]} · {open_note(choices, t[0])}" for t in open_th) or "- none")) if th else "(no open-thread list: open_threads.py found nothing)"

    # what the Librarians did not search in each round
    not_searched = []
    for stance in ("for", "against"):
        fs = sorted((f for f in ev_files if re.match(rf"evidence-{stance}(-r\d+)?\.md$", os.path.basename(f))),
                    key=lambda f: int((re.search(r"-r(\d+)\.md$", f) or [0, 1])[1]))
        for source_file in fs:
            txt = named_section(rd(source_file), "What I did not search")
            not_searched.append(f"*{os.path.basename(source_file)} (Librarian, agent text):*\n{cut(txt, 1200, os.path.basename(source_file)) or '(section empty)'}")

    critics = sorted(glob.glob(P("critic-round-*.md")), key=lambda f: int(re.sub(r"\D", "", os.path.basename(f)) or 0))
    qs = "(no Critic report)"
    if critics:
        last = rd(critics[-1])
        m = re.search(r"(?ims)^## 7 ·.*?\n(.*?)(?=^## |\Z)", last) or re.search(r"(?is)(?:three )?questions for (?:the researcher|the student|you).*?\n(.*)$", last)
        qs = (m.group(1).strip() if m else "(section not found)")[:1500]
    arg_body = (drop_heading(arg) if any(line.strip() and line not in tl for line in arg.splitlines()) else "") or "(not written)"
    reader = re.sub(r"\s+", " ", drop_heading(rd(P(READER_FILE))))[:200]
    named = bool(reader) and not NOBODY.match(reader)
    reader_line = (f"For your second reader, named in your words as: {reader}. It works for a team meeting too." if named
                   else "For whoever checks your work (a supervisor, a team expert, a senior researcher or a co-author) or a team meeting.")
    mine = next((drop_heading(rd(P(n))) for n in QUESTION_FILES if drop_heading(rd(P(n)))), "") or "(none recorded)"
    n_arg = len(seals.get("argument.md", []))

    # how AI was used: facts from the files only
    def dates(name):
        e = seals.get(name) or []
        return e[0]["sealed_at"][:10] if e else ""
    dbs = {}
    for ef in ev_files:
        for header, body in tables(named_section(rd(ef), "Query log")):
            ci = col(header, "database")
            for cells in body:
                db = (cells[ci].strip().lower() if ci is not None and ci < len(cells) else "") or "database not recorded"
                dbs[db] = dbs.get(db, 0) + 1
    n_searches = sum(dbs.values())
    ran = [label for label, pat in (("Investigator", "independent.md"), ("Source reader", "evidence-sources.md"), ("Deep Analyst", "analyst.md"), ("Librarian for", "evidence-for*.md"), ("Librarian against", "evidence-against*.md"), ("Critic", "critic-round-*.md"),
                                    ("Fresh eyes", "fresh-eyes*.md"), ("Deep Analyst synthesis", "agents-synthesis.md")) if glob.glob(P(pat))]
    rc_lines = [next((l for l in rd(f).splitlines() if l.startswith("Checked ")), "") for f in glob.glob(P("refcheck-*.md"))]
    ai_md = "\n".join([
        f"- Session folder: {os.path.basename(s)}; brief sealed {dates('brief.md') or '(not sealed)'}; argument sealed {n_arg} time(s)"
        + (f", last {seals['argument.md'][-1]['sealed_at'][:10]}" if n_arg else "") + ".",
        f"- Roles with output files on record — {', '.join(ran) or 'none'}.",
        f"- Literature searches logged by the Librarians: {n_searches}" + (f" ({', '.join(f'{k}: {v}' for k, v in sorted(dbs.items()))}; from the evidence files' query logs)." if dbs else "."),
        f"- Reference checks (scripts/check_refs.py; Crossref, PubMed, DataCite, doi.org): {len(rc_lines)} run(s). Quote check: {qc_line.split(' Made by')[0]}",
        f"- Current Fresh eyes report — {os.path.basename(fe_path) or 'none matched'}.",
        "- Authorship needs human confirmation. The dashboard screens for repeated phrases.",
        "- Tool and model as reported during this session: " + (rd(P("tools.md")).strip() or "not recorded"),
    ])

    checks = rd(fe_path)
    checks = named_section(checks, "Verdicts")
    if n_arg and os.path.basename(fe_path) != f"fresh-eyes-v{n_arg}.md":
        checks = "**The current sealed argument has no matching report.**"
    summary = (f"{report} {counts['VERIFIED']} verified for fit · {counts['UNVERIFIED']} unverified · {counts['CONTRADICTED']} contradicted" if fe_path else report)
    out = f"""# Handoff: {os.path.basename(s)}

*{reader_line} Assembled by `scripts/handoff.py` from your files; nothing reworded.*

## The question (your words)
{section(brief, 1)}

## Recorded expectation and test\n{original(s)}

## Your argument now
{arg_body}

## Sources your argument cites (copied from the evidence files)
{src_md}

## Scope
{rd(P("scope.md")).strip() or "(see searches and limits below)"}

## How the question was challenged
{reading(s)[0]}

{rd(P("comparison.md")).strip() or "(no comparison with an independent reading recorded)"}

### Reading of the same papers (agent text if available)
{rd(P("source-gap.md")).strip()}
{named_section(rd(P("evidence-sources.md")), "Observations") or "(no separate observations recorded)"}
{named_section(rd(P("evidence-sources.md")), "Limits")}

## Your closing defence and change of view
{rd(P("defence.md")).strip() or "(not recorded)"}

## Checks
- {summary}
- {logged}
{chr(10).join("- " + i for i in issues)}
- Quote check: {qc_line.split(' Made by')[0]}
- Reference flags, each paper once:
{flags_md}

### Claim checks by Fresh eyes
These are agent assessments. Check the original before relying on them.

{checks or "(no claim table)"}

## Not followed up (open threads)
{threads_md}

## What the Librarians did not search
{chr(10).join(not_searched) or '(no Librarian search report, see scope above)'}

## Open questions the Critic left (agent text, last round)
{qs}

## Your questions for your second reader (your words)
{mine}

## How AI was used in this session (facts from your files; edit before using)
{ai_md}
"""
    write(P("handoff.md"), out)
    print(f"WROTE {P('handoff.md')}")


if __name__ == "__main__":
    main()
