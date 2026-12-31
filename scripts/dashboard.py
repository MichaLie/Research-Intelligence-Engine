#!/usr/bin/env python3
"""Build the session dashboard from the files, with a gap check ("Needs a look").

Usage: python3 scripts/dashboard.py sessions/<slug>

What it does: reads the session's files (never the conversation) and writes
dashboard.html. The agent does not write the dashboard; this script does, so
the page shows what is on disk, including what is missing. The gap check
looks for: agent output that appeared before the researcher's brief was sealed;
the researcher's files changed after sealing; evidence without a reference check;
retracted or unresolved sources cited; an argument without a Fresh-eyes
report; decisions without a reason; fewer than two rounds before converging;
quotes the quote check could not confirm; open threads with no recorded answer.
Gaps are red (something went wrong) or amber (worth a look). Silence is never
shown as fine: a check that could not run says so.

Limits: file times come from the file system. "Before the seal" uses a file's
creation time where the system records one (macOS, Windows) and its last change
elsewhere, so on Linux a file created before the seal and edited after it looks "after". The gap check is a flag for a person
to look at, not proof.
"""
import datetime as dt
import glob
from pathlib import Path
import html
import json
import os
import re
import sys
from string import Template

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _md import col, counted, evidence_rows, is_flag, rd, read_as_counts, refcheck_rows, tables, utf8_console, verdict_counts, write  # noqa: E402
from review import reading, original, digest, extraction, fields as brief_fields
from audit import tools, current_report, claim_table, evidence_issues
from open_threads import answers, threads, decisions, open_note  # noqa: E402

MODE_GLOSS = {"you-first": "you-first (you write before any agent shows you anything)",
              "agents-first": "agents-first (comparison mode: the agents went first)"}
YOURS = ["brief.md", "reading-notes.md", "argument.md", "reflection.md"]
AGENT_GLOBS = ["independent.md", "source-reading.md", "analyst.md", "evidence-*.md", "critic-round-*.md", "fresh-eyes*.md", "agents-synthesis.md"]
WHO = {"brief.md": "you", "reading-notes.md": "you", "argument.md": "you", "reflection.md": "you",
       "analyst.md": "Deep Analyst", "evidence-for.md": "Librarian (for)", "evidence-against.md": "Librarian (against)",
       "fresh-eyes.md": "Fresh eyes", "weakest-point.md": "you", "versions": "script", "agents-synthesis.md": "Deep Analyst (synthesis)",
       "refcheck-mine.md": "script", "quotecheck.md": "script", "open-threads.md": "script", "second-reader.md": "you", "second-reader-questions.md": "you", "supervisor-questions.md": "you (older sessions)", "fresh-eyes-synthesis.md": "Fresh eyes (on the agents' synthesis)", "handoff.md": "script + you",
       "status.md": "colleague", "decisions.md": "you (choices and reasons)", "colleague-views.md": "colleague (after your choice)", "my-papers.txt": "colleague (from your brief)"}


WHO.update({"independent.md": "investigator", "investigator.txt": "script", "case.md": "script",
            "source-request.txt": "script", "evidence-sources.md": "same-paper evidence", "scope.md": "colleague", "source-gap.md": "colleague",
            "claim.md": "you", "defence.md": "you", "comparison.md": "you", "workflow.txt": "script",
            "thread-notes.md": "you", "tools.md": "colleague"})


def risk(message):
    for pattern, key, title in (
            ('retract', 'A5', 'Retracted, still cited'), ('quote|full text|PubMed Central', 'A1', 'Abstracts only'),
            ('missing source|requested identifier', 'D5', 'Noticed, not reported'),
            ('overlap|shared observations', 'B5', 'Wrong replicate unit'),
            ('thread|search|[Ll]og line|tool record', 'D5', 'Noticed, not reported'),
            ('independent|reading|shared', 'E2', 'Shared blind spots'), ('confidence|defence', 'G6', "Can't defend the paper"),
            ('contradict|evidence|reference|cites', 'D3', 'Report outruns evidence'),
            ('before|recommend', 'F1', 'Deference'), ('repeat agent', 'G7', 'Reasoning outsourced')):
        if re.search(pattern, message, re.I):
            return key, title
    return 'E4', 'A rule is not proof'


def ftime(p):
    """When the file first appeared (creation time where recorded); for "before the seal"."""
    st = os.stat(p)
    t = min(getattr(st, "st_birthtime", st.st_mtime), st.st_mtime)
    return dt.datetime.fromtimestamp(t, dt.timezone.utc)


def mtime(p):
    """Last change; for "changed after"."""
    return dt.datetime.fromtimestamp(os.stat(p).st_mtime, dt.timezone.utc)


def local(t):
    return t.astimezone().strftime("%Y-%m-%d %H:%M")


def table_rows(text):
    rows = [r for r in text.splitlines() if r.strip().startswith("|")]
    out = []
    for r in rows:
        cells = [c.strip() for c in r.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        out.append(cells)
    return out


def main():
    utf8_console()
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print(__doc__)
        sys.exit(2)
    sess = sys.argv[1].rstrip("/")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    P = lambda n: os.path.join(sess, n)
    status = dict(re.findall(r"^- \*\*(.+?):\*\*\s*(.*)$", rd(P("status.md")), re.M))
    mode = status.get("Mode", "you-first").lower()
    seals = json.loads(rd(P("seals.json")) or "{}")
    gaps = []  # (level, text)

    def sealed_at(name):
        e = seals.get(name)
        return dt.datetime.strptime(e[-1]["sealed_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc) if e else None

    def first_seal(name):
        e = seals.get(name)
        return dt.datetime.strptime(e[0]["sealed_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc) if e else None

    # 1. brief sealed, unchanged, and before any agent output
    bseal = first_seal("brief.md")
    challenge = rd(P("workflow.txt")).strip() == "challenge"
    tpl = rd(os.path.join(root, "templates", "challenge.md" if challenge else "brief.md"))
    starting = (status.get("Step") == "0 · start" and not seals and os.path.isfile(P("brief.md"))
                and rd(P("brief.md")).strip() == tpl.strip()
                and not any(glob.glob(P(g)) for g in AGENT_GLOBS))
    if not os.path.exists(P("brief.md")) or rd(P("brief.md")).strip() == tpl.strip():
        if not starting:
            gaps.append(("amber", "Your brief is not written yet."))
    elif not bseal:
        gaps.append(("red" if any(glob.glob(P(g)) for g in AGENT_GLOBS) else "amber", "Your brief is not sealed."))
    agent_files = sorted({f for g in AGENT_GLOBS for f in glob.glob(P(g))})
    if bseal and "agents-first" not in mode:
        early = [os.path.basename(f) for f in agent_files if ftime(f) < bseal]
        if early:
            gaps.append(("red", "Agent output dated before your brief was sealed: " + ", ".join(early) + "."))
    for name, entries in seals.items():
        if not os.path.exists(P(name)) or digest(Path(P(name))) != entries[-1]["sha256"]:
            gaps.append(("red", f"{name} changed after it was sealed (re-seal it if you revised it)."))

    # 2. references
    ev_text = "\n".join(rd(f) for f in sorted(glob.glob(P("evidence-*.md"))))
    ev = evidence_rows(ev_text)
    ev_ids = {k: v["row"] for k, v in ev.items()}
    flagged = {}  # identifier -> flags (each paper once across refcheck files)
    ref_rows = []
    for fname, ident, res, fl, ids in refcheck_rows(sess):
        ref_rows.append((fname, [ident, res, fl]))
        if is_flag(fl):
            for i in ids:
                flagged[i] = fl
    mine_flagged = [r for f, r in ref_rows if "mine" in os.path.basename(f) and is_flag(r[2])]
    if mine_flagged:
        gaps.append(("amber", f"{len(mine_flagged)} of your own papers flagged by the reference check ("
                              + "; ".join(f"{r[0]}: {r[2]}" for r in mine_flagged[:5]) + "); see refcheck-mine.md."))
    rc_ev = sorted(glob.glob(P("refcheck-evidence*.md")), key=mtime)
    newest_ev = max((mtime(f) for f in glob.glob(P("evidence-*.md"))), default=None)
    if ev_ids and not rc_ev:
        gaps.append(("red", "Evidence files exist but their references have not been checked (no refcheck-evidence-r<N>.md yet)."))
    elif ev_ids and mtime(rc_ev[-1]) < newest_ev:
        gaps.append(("amber", "The evidence files changed after the last reference check; rerun check_refs.py."))
    qc_text = rd(P("quotecheck.md"))
    qc_bad, quote_status = {}, {}
    for header, body in tables(qc_text):
        ci = col(header, "result")
        if ci is not None:
            for c in body:
                if ci < len(c):
                    quote_status.setdefault(c[0], []).append(c[ci])
                if ci < len(c) and c[ci].startswith(("NOT FOUND", "ELLIPSIS", "JOINED")):
                    qc_bad.setdefault(c[0], c[ci])
    if ev_ids and not qc_text:
        gaps.append(("amber", "The quotes in the evidence files have not been checked against the saved full texts (run check_quotes.py)."))
    elif ev_ids and mtime(P("quotecheck.md")) < newest_ev:
        gaps.append(("amber", "The evidence files changed after the quote check; rerun check_quotes.py."))
    if qc_bad:
        gaps.append(("amber", f"{len(qc_bad)} evidence entr{'y has a quote' if len(qc_bad) == 1 else 'ies have quotes'} the quote check could not confirm as quoted ({', '.join(sorted(qc_bad))}); see quotecheck.md."))
    unavailable = sorted(k for k, checks in quote_status.items() if 'NOT CHECKABLE' in checks)
    if unavailable:
        gaps.append(("amber", f"No unique saved text to check quotes for {', '.join(unavailable)}. Compare the original manually."))
    for name in ("argument.md", "agents-synthesis.md"):
        tlines = set(rd(os.path.join(root, "templates", name)).splitlines())
        txt = "\n".join(line for line in rd(P(name)).splitlines() if line not in tlines)
        for eid in sorted(set(re.findall(r"\bE-[FAS]\d+\b", txt))):
            if eid not in ev_ids:
                gaps.append(("red", f"{name} cites {eid}, which is not in the evidence files."))
                continue
            own_dois, own_pmids = ev[eid]["ids"]
            for fl in sorted({fl for ident, fl in flagged.items() if ident in own_dois or ident in own_pmids}):
                lvl = "red" if ("RETRACTED" in fl or "NOT FOUND" in fl) else "amber"  # citing a retraction notice itself is fine
                gaps.append((lvl, f"{name} cites {eid}, whose reference is flagged: {fl}."))
    if os.path.exists(P("my-papers.txt")) and rd(P("my-papers.txt")).strip() and not os.path.exists(P("refcheck-mine.md")):
        gaps.append(("red", "Your own papers were listed but not checked (refcheck-mine.md missing)."))

    # 3. decisions, rounds, argument, fresh eyes
    for header, body in tables(rd(P("decisions.md"))):
        ci_c, ci_r = col(header, "your choice"), col(header, "your reason")
        if ci_c is None:
            continue
        for c in body:
            get = lambda i: c[i].strip() if i is not None and i < len(c) else ""
            if get(ci_c) and not get(ci_r):
                gaps.append(("amber", f"Decision {c[0]} has no reason recorded."))
    if "would have chosen" in rd(P("decisions.md")).lower():
        gaps.append(("red", "decisions.md contains the colleague's own view; it belongs in colleague-views.md, because the roles read decisions.md."))
    # checkpoints: fixed option order, both columns filled, no recommendation words
    order = ["continue", "deep dive", "converge", "redirect", "stop"]
    for cp in sorted(glob.glob(P("checkpoint-*.md"))):
        for header, body in tables(rd(cp)):
            if col(header, "buys") is None:
                continue
            labels = [c[0].lower() for c in body]
            seen = [next((o for o in order if o in l), "?") for l in labels]
            if [s for s in seen if s != "?"] != [o for o in order if o in seen]:
                gaps.append(("amber", f"{os.path.basename(cp)}: options are not in the template's fixed order."))
            for c in body:
                if len(c) < 3 or not c[1].strip() or not c[2].strip():
                    gaps.append(("amber", f"{os.path.basename(cp)}: option \u201c{c[0][:40]}\u201d lacks what it buys or what it risks."))
        if re.search(r"\b(I recommend|we recommend|best option|the right choice|I suggest)\b", rd(cp), re.I):
            gaps.append(("red", f"{os.path.basename(cp)} contains recommending language."))
    rounds = len(glob.glob(P("critic-round-*.md")))
    if "converge" in (status.get("Stop reason", "") + status.get("Step", "")).lower() and rounds < (1 if challenge else 2):
        gaps.append(("amber", f"Converged after {rounds} round(s); the minimum is {1 if challenge else 2}."))
    # rounds: which Librarian stances searched in which round (from file names)
    rounds_seen = {}
    for f in glob.glob(P("evidence-*.md")):
        m = re.match(r"evidence-(for|against)(?:-r(\d+))?\.md$", os.path.basename(f))
        if m:
            rounds_seen.setdefault(int(m.group(2) or 1), []).append(m.group(1).upper())
    round_line = " · ".join(f"round {r}: {' + '.join(sorted(s))}" for r, s in sorted(rounds_seen.items())) or "no searches yet"
    # verbatim overlap: argument sentences that match agent-written files (8+ words in a row)
    def grams(text, n=8):
        w = re.findall(r"[a-z0-9]+", text.lower())
        return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
    # each sealed version of the argument vs agent text that existed before that seal,
    # minus the researcher's own phrases (brief, notes, decisions, earlier versions), since agents quote them
    tl = set(rd(os.path.join(root, "templates", "argument.md")).splitlines())
    own = " ".join(rd(P(n)) for n in ("brief.md", "reading-notes.md", "decisions.md", "my-papers.txt"))
    copied = []
    for k, entry in enumerate(seals.get("argument.md", []), 1):
        vf = os.path.join(sess, "versions", f"argument-v{k}.md")
        if os.path.exists(vf):
            text_k = rd(vf)
        elif k == len(seals["argument.md"]):
            text_k = rd(P("argument.md"))
        else:
            continue
        t_k = dt.datetime.strptime(entry["sealed_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        before = [f for g in AGENT_GLOBS + ["checkpoint-*.md", "colleague-views.md"] for f in glob.glob(P(g)) if ftime(f) < t_k]
        ag = grams(" ".join(rd(f) for f in before)) - grams(own)
        for s in re.split(r"(?<=[.!?])\s+", " ".join(l for l in text_k.splitlines() if l not in tl)):
            if len(s.split()) >= 8 and grams(s) & ag and s not in copied:
                copied.append(s)
        own += " " + text_k
    if copied:
        gaps.append(("amber", f"{len(copied)} sentence(s) in your sealed argument repeat agent-written text word for word (8+ words), e.g. \u201c{copied[0][:80]}\u2026\u201d. Are they yours?"))
    arg_txt = rd(P("argument.md"))
    arg_written = arg_txt.strip() and arg_txt.strip() != rd(os.path.join(root, "templates", "argument.md")).strip()
    if arg_written and not sealed_at("argument.md"):
        gaps.append(("amber", "Your argument is written but not sealed."))
    fe_path, report = current_report(sess)
    if sealed_at("argument.md"):
        if not fe_path:
            gaps.append(("red", report))
    step = (status.get("Step", "") + " " + status.get("Stop reason", "")).lower()
    # the synthesis is written during the close, so its absence is a gap only once the handoff exists
    if not challenge and any(w in step for w in ("close", "closed", "complete", "9 ·")) and os.path.exists(P("handoff.md")) and not os.path.exists(P("agents-synthesis.md")):
        gaps.append(("red", "The session is closing but the agents' synthesis (agents-synthesis.md) is missing: the comparison step did not happen."))
    if os.path.exists(P("agents-synthesis.md")):
        fs = rd(P("fresh-eyes-synthesis.md"))
        if not fs.strip():
            gaps.append(("amber", "The agents' synthesis has not been checked by Fresh eyes yet (fresh-eyes-synthesis.md missing)."))
        else:
            sc = verdict_counts(fs)
            if sc["CONTRADICTED"] or sc["UNVERIFIED"]:
                gaps.append(("amber", f"In the agents' own synthesis, Fresh eyes marked {sc['CONTRADICTED']} claim(s) contradicted and {sc['UNVERIFIED']} unverified (fresh-eyes-synthesis.md)."))
    fe = rd(fe_path) if fe_path else ""
    counts = verdict_counts(fe)
    if counts["CONTRADICTED"] and "contradict" not in rd(P("decisions.md")).lower():
        gaps.append(("amber", f"Fresh eyes found {counts['CONTRADICTED']} contradicted claim(s); no resolution recorded in decisions.md yet."))
    # open threads: premises, drift rows, flagged references, quotes; only explicitly closed items leave the list
    th, ans = threads(sess), answers(sess)
    n_open = sum(1 for t in th if t[0] not in ans)
    converging = arg_written or any(w in step for w in ("converge", "7 ·", "close", "9 ·"))
    if n_open and converging:
        gaps.append(("amber", f"{counted(n_open, 'open thread')}. Review the unresolved questions below."))
    for eid in sorted(set(re.findall(r"\bE-[FAS]\d+\b", "\n".join(l for l in arg_txt.splitlines() if l not in tl)))):
        if eid in qc_bad:
            gaps.append(("amber", f"argument.md cites {eid}, whose quote the quote check marks {qc_bad[eid]}."))

    origin, route = reading(sess)
    same = rd(P("evidence-sources.md")).strip()
    same_gap = rd(P("source-gap.md")).strip()
    if route == "invalid" or (route is None and agent_files and os.path.exists(P("workflow.txt"))):
        gaps.append(("red", "Independent reading missing or its record changed."))
    elif route in ("skipped", "shared"):
        gaps.append(("amber", "Independent reading skipped." if route == "skipped"
                     else "Shared or uncertain context. Treat this as another reading of the same case."))
    if same_gap:
        gaps.append(("amber", "Same-paper reading limits. " + same_gap))
    elif converging and challenge and not same:
        gaps.append(("amber", "Same-paper reading missing. Check source access."))
    elif same and "unconfirmed" in extraction(sess):
        gaps.append(("amber", extraction(sess)))
    if converging and route in ("fresh", "shared") and not rd(P("comparison.md")).strip():
        gaps.append(("amber", "No comparison with the first reading recorded."))
    if os.path.exists(P("handoff.md")) and not rd(P("defence.md")).strip():
        gaps.append(("amber", "No closing defence recorded."))
    logged, issues = tools(sess)
    gaps.extend(("red", message) for message in evidence_issues(sess))
    gaps.extend(("amber", message) for message in issues)
    if counts["UNVERIFIED"]:
        gaps.append(("amber", f'{counted(counts["UNVERIFIED"], "unverified claim")}. Inspect the evidence and limits below.'))
    # ---- render
    def esc(s):
        return html.escape(s or "")
    gap_html = ""
    for level, note in sorted(gaps, key=lambda g: g[0] != "red"):
        key, label = risk(note)
        gap_html += (f'<li class="{level}"><strong>{"Check" if level == "red" else "Review"}</strong> · {esc(note)} '
                     f'<a href="https://michalie.github.io/agent-risk-atlas/#{key}">{key} · {label}</a></li>')
    gap_html = gap_html or '<li>No gaps found by the checks that could run.</li>'
    choices = decisions(sess)
    open_html = ''.join(f'<li><strong>{tid}</strong> · {esc(text)} · {esc(open_note(choices, tid))}</li>'
                        for tid, kind, text, source in th if tid not in ans)
    if th:
        open_html = f'<p><strong>Open threads · {n_open} of {len(th)}</strong></p><ul>{open_html}</ul>'
    headings, claims = claim_table(fe_path)
    cards = []
    for row in claims:
        fields = ''.join(f'<p><strong>{esc(h)}</strong><br>{esc(row[i]) if i < len(row) and row[i] else "Not recorded"}</p>'
                         for i,h in enumerate(headings) if h.strip() != "#")
        trace = ''
        for eid in sorted(set(re.findall(r"\bE-[FAS]\d+\b", " ".join(row)))):
            evidence_text = ''.join(f'<p><strong>{esc(label)}</strong><br>{esc(value)}</p>'
                                    for label, value in ev.get(eid, {}).get('fields', [])) or '<p>Missing evidence row</p>'
            check = ' · '.join(quote_status.get(eid, ['No recorded quote check']))
            trace += (f'<details><summary>{esc(eid)} · Inspect the evidence</summary>'
                      f'{evidence_text}<p><strong>Quote check</strong> · {esc(check)}</p></details>')
        cards.append(f'<article class="card">{fields}{trace}</article>')
    ref_html = "".join(f"<tr><td>{esc(s)}</td><td>{esc(c[0])}</td><td>{esc(c[1][:110])}</td><td class=\"{'bad' if is_flag(c[2]) else ''}\">{esc(c[2])}</td></tr>" for s, c in ref_rows) or '<tr><td colspan="4">No reference check has run yet.</td></tr>'
    files = []
    for f in sorted(glob.glob(P("*.md")) + glob.glob(P("*.txt"))):
        n = os.path.basename(f)
        if n == "dashboard.html":
            continue
        who = WHO.get(n) or ("script" if n.startswith("refcheck-") else "Critic" if n.startswith("critic-") else "colleague" if n.startswith("checkpoint-") else "Fresh eyes" if n.startswith("fresh-eyes") else "Librarian" if n.startswith("evidence-") else "unknown: not part of the engine's file list")
        tplf = os.path.join(root, "templates", n)
        if os.path.exists(tplf) and rd(f).strip() == rd(tplf).strip():
            when = "template, not written yet"
        else:
            when = mtime(f).astimezone().strftime("%H:%M:%S") + " (last change)"
        files.append(f"<tr><td>{esc(n)}</td><td>{esc(who)}</td><td>{when}</td></tr>")
    readas = read_as_counts(ev)
    brief = esc(rd(P("brief.md")))
    draft = ""
    if arg_written:
        body = "\n".join(line for line in arg_txt.splitlines() if line not in tl or not line.strip()).strip()
        draft = (f'<p class="label">Current argument</p><pre>{esc(body)}</pre>'
                 '<a href="#claims">Inspect the claim checks ↓</a>')
    now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M (your computer's time)")
    starting = starting and not gaps and not arg_written
    waiting = status.get("Waiting on you", "(not recorded)")
    action = status.get("Next", "")
    label = "Your turn"
    if starting:
        action = "Answer in your agent’s chat. Share only public material that you have permission to use."
    elif waiting.strip().lower() == "nothing":
        if os.path.isfile(P("handoff.md")):
            label, waiting, action = "Session saved", action, status.get("Stop reason", "")
            draft += '<p><a href="handoff.md">Open the handoff</a></p>'
        else:
            label, waiting, action = "In progress", action, "No response needed yet. Refresh after the next step."
    headline = "Your session is ready" if starting else os.path.basename(sess)
    if bseal:
        try:
            question = brief_fields(rd(P("brief.md")))[0]
            if question and len(question) <= 165:
                headline = question
        except ValueError:
            pass
    progress = f"Saved locally · {now}" if starting else " · ".join([
        MODE_GLOSS.get(mode, mode), status.get("Step", "?"), "Round " + status.get("Round", "?"), now])
    page = Template(rd(os.path.join(root, "templates", "dashboard.html"))).substitute(
        name=esc(os.path.basename(sess)), workflow="Challenge" if challenge else "Full investigation",
        headline=esc(headline), progress=esc(progress),
        phase="ready" if starting else "active", label=label, waiting=esc(waiting), next=esc(action),
        plan=("Read the crucial passage before seeing the critique. Then defend one conclusion."
              if challenge else "Compare your hypotheses, weigh evidence on both sides and choose which leads to follow."),
        gaps=gap_html, open=open_html, reading=esc(origin), initial=esc(original(sess)), draft=draft,
        defence=esc(rd(P('defence.md')).strip() or 'No closing response yet.'),
        comparison=esc(rd(P('comparison.md')).strip()),
        same=esc(extraction(sess) + (' ' + same_gap if same_gap else '')),
        report=esc(report), claims=''.join(cards),
        evidence=f"{counted(len(ev_ids), 'evidence item')} · {readas['full text']} full text · {readas['abstract only']} abstract only · {readas['no access']} no access",
        rounds=esc(rd(P("scope.md")).strip() or round_line), logged=esc(logged), refs=ref_html, brief=brief, files=''.join(files))
    write(P("dashboard.html"), page)
    reds = sum(1 for l, _ in gaps if l == "red")
    print(f"DASHBOARD {os.path.abspath(P('dashboard.html'))} · {reds} red gap(s), {len(gaps) - reds} amber (open it in a browser; reload after each step)")
    for l, t in gaps:
        print(f"  [{l}] {t}")


if __name__ == "__main__":
    main()
