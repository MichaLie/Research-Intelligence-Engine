#!/usr/bin/env python3
"""List the session's open threads, so none is dropped before you converge.

Usage: python3 scripts/open_threads.py sessions/<slug>
Writes sessions/<slug>/open-threads.md and prints its summary line.

What it does (plain language): collects, from the files, every thread the
agents opened that someone has to close:
  T-P<n>  the Deep Analyst's "Premises to check" (analyst.md, section 6)
  T-D<n>  drift-check rows in the evidence files (a method, guideline or
          resource named in your brief that has changed), unless the Librarian's
          own "matters?" cell starts with no / n/a / little / none
  T-O<n>  unclear or shared observations across sources
  T-R<n>  papers the reference checks flagged (retracted, not found, ...)
  T-Q<n>  quotes the quote check could not confirm (not found, ellipsis, joined)
Only explicit decisions in the Decision point and Your choice columns close a
thread. Leave open, missing reasons and ambiguous replies stay visible. A
later decision may reopen it. The generated index keeps IDs attached to the
same items when quote checks change between rounds.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _md import col, is_flag, rd, refcheck_rows, tables, utf8_console, write  # noqa: E402

NOT_MATTER = re.compile(r"^\W*(no\b|n/?a\b|none\b|little\b|only as before|not relevant)", re.I)
ID_RE = re.compile(r"\bT-([PDRQO])(\d+)(?:\s*(?:-|–|to)\s*(?:T-)?(?:\1)?(\d+))?", re.I)


def short(s, n=220):
    s = re.sub(r"\s+", " ", s).strip().replace("|", "/")
    return s if len(s) <= n else s[:n].rstrip() + "…"


def section(md, start):
    m = re.search(rf"^##\s*{start}.*?\n(.*?)(?=^## |\Z)", md, re.S | re.M | re.I)
    return m.group(1) if m else ""


def list_items(text):
    """Numbered or bulleted items (continuation lines joined); skips the 'Framework applied' line."""
    items, cur = [], None
    for line in text.splitlines():
        m = re.match(r"^\s*(?:\d+[.)]|[-*•])\s+(.*)", line)
        if m:
            cur = [m.group(1)]
            items.append(cur)
        elif cur is not None and line.strip() and not line.lstrip().startswith(("|", "#")):
            cur.append(line.strip())
        elif not line.strip():
            cur = None
    return [" ".join(i) for i in items if not re.match(r"\**framework applied", " ".join(i), re.I)]


def evidence_files(s):
    def key(n):
        m = re.match(r"evidence-(for|against)(?:-r(\d+))?\.md$", n)
        return (int(m.group(2) or 1), m.group(1)) if m else (99, n)
    return sorted((n for n in os.listdir(s) if n.startswith("evidence-") and n.endswith(".md")), key=key)


def threads(s, save=False):
    """[(id, kind, text, source)] in a stable order."""
    out = []
    prem = section(rd(os.path.join(s, "analyst.md")), r"6\s*·")
    items = list_items(prem)
    if not items:  # a table instead of a list
        items = [" · ".join(c for c in cells if c) for header, body in tables(prem) for cells in body]
    out += [(f"T-P{k}", "premise to check", short(t), "analyst.md §6") for k, t in enumerate(items, 1)]
    comparison = section(rd(os.path.join(s, "comparison.md")), "Open questions")
    out += [(f"T-P{k}", "unresolved comparison", short(t), "comparison.md")
            for k, t in enumerate(list_items(comparison), len(items) + 1)]
    k = 0
    for ef in evidence_files(s):
        drift = section(rd(os.path.join(s, ef)), "Drift check")
        found = False
        for header, body in tables(drift):
            found = True
            ci = col(header, "matter")
            for cells in body:
                verdict = cells[ci] if ci is not None and ci < len(cells) else ""
                if verdict and NOT_MATTER.match(verdict.replace("*", "")):
                    continue
                k += 1
                out.append((f"T-D{k}", "drift (changed since your brief)", short(cells[0] + (" → matters? " + verdict if verdict else "")), ef))
        if not found:
            for t in list_items(drift):
                k += 1
                out.append((f"T-D{k}", "drift (changed since your brief)", short(t), ef))
    k = 0
    evidence = [(ef, header, body) for ef in evidence_files(s)
                for header, body in tables(section(rd(os.path.join(s, ef)), "Evidence"))]
    ids = {row[0] for _, _, rows in evidence for row in rows
           if row and re.fullmatch(r"E-[FAS]\d+", row[0])}
    for ef, header, body in evidence:
        ci = col(header, "overlap")
        if ci is None and not os.path.exists(os.path.join(s, 'workflow.txt')):
            continue  # older evidence tables
        for cells in body:
            if not cells or not re.fullmatch(r"E-[FAS]\d+", cells[0]):
                continue
            value = cells[ci].strip("*_ ") if ci is not None and len(cells) > ci else ""
            if ((len(ids) == 1 and re.match(r"^SINGLE\b", value, re.I)) or
                    (re.match(r"^SEPARATE\b", value, re.I) and
                     re.search(r"\b(methods?|section|supplement|table|appendix)\b|§|\bp\.\s*\d", value, re.I))):
                continue
            k += 1
            out.append((f"T-O{k}", "possible shared observations", short(f"{cells[0]} · {value or 'overlap unknown'}"), ef))
    k = 0
    for fname, ident, res, flags, _ in refcheck_rows(s):
        if is_flag(flags):
            k += 1
            out.append((f"T-R{k}", "flagged reference", short(f"{flags}: {ident} ({res[:90]})"), fname))
    k = 0
    for header, body in tables(rd(os.path.join(s, "quotecheck.md"))):
        ci = col(header, "result")
        if ci is None:
            continue
        for cells in body:
            if ci < len(cells) and cells[ci].startswith(("NOT FOUND", "ELLIPSIS", "JOINED")):
                k += 1
                out.append((f"T-Q{k}", "quote to look at", short(f"{cells[0]}: {cells[ci]} ({cells[3][:80]})"), "quotecheck.md"))
    # Quote order can change after a new search or a newly supplied full text.
    path = os.path.join(s, "thread-index.json")
    index = json.loads(rd(path) or "{}")
    known = {value: key for key, value in index.items()}
    ordered = []
    repeats = {}
    for tid, kind, text, source in out:
        key = (kind, text, source)
        repeats[key] = repeats.get(key, 0) + 1
        uid = hashlib.sha256(json.dumps([key, repeats[key]]).encode()).hexdigest()
        if uid not in known:
            prefix = tid[:3]
            n = 1 + max((int(t[3:]) for t in index if t.startswith(prefix)), default=0)
            known[uid] = prefix + str(n)
            index[known[uid]] = uid
        ordered.append((known[uid], kind, text, source))
    if save:
        write(path, json.dumps(index, indent=2))
    return ordered


def decisions(s):
    """Last explicit choice per named thread. A mention in a reason has no effect."""
    got = {}
    for header, body in tables(rd(os.path.join(s, "decisions.md"))):
        point, choice, why = (col(header, x) for x in ("decision point", "your choice", "your reason"))
        if point is None or choice is None:
            continue
        for n, cells in enumerate(body, 1):
            if max(point, choice) >= len(cells):
                continue
            value = cells[choice].strip("*_ ")
            reason = cells[why].strip() if why is not None and why < len(cells) else ""
            closed = value.casefold() in ("checked", "not relevant") and reason.casefold() not in ("", "-", "—", "?", "n/a")
            if re.search(r"\b(leave open|not checked|unresolved)\b", reason, re.I):
                closed = False
            for kind, a, b in ID_RE.findall(cells[point]):
                if int(b or a) - int(a) > 10000:
                    continue
                for i in range(int(a), int(b or a) + 1):
                    got[f"T-{kind.upper()}{i}"] = (cells[0] or str(n), value, reason, closed)
    return got


def answers(s):
    return {key: (row, value) for key, (row, value, _, closed) in decisions(s).items() if closed}


def open_note(choices, tid):
    if tid not in choices:
        return "no decision recorded"
    row, value, reason, _ = choices[tid]
    return short(f"#{row} {value} · {reason or 'reason missing'}")


def main():
    utf8_console()
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print(__doc__)
        if len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
            print(f"NO SUCH SESSION FOLDER: {sys.argv[1]}")
        sys.exit(2)
    s = sys.argv[1].rstrip("/")
    th, ans = threads(s, save=True), answers(s)
    choices = decisions(s)
    n_open = sum(1 for t in th if t[0] not in ans)
    summary = (f"{len(th)} thread{'s' if len(th) != 1 else ''}: {len(th) - n_open} closed in decisions.md, {n_open} open "
               f"({sum(1 for t in th if t[0].startswith('T-P'))} premises, {sum(1 for t in th if t[0].startswith('T-D'))} drift rows, "
               f"{sum(1 for t in th if t[0].startswith('T-R'))} flagged references, {sum(1 for t in th if t[0].startswith('T-O'))} overlap checks, {sum(1 for t in th if t[0].startswith('T-Q'))} quotes).")
    out = ["# Open threads", "", summary + " Made by `scripts/open_threads.py`; do not edit by hand. "
           "Put the ID in Decision point. Use checked, not relevant or leave open in Your choice and give a source or reason in Your reason.", "",
           "| ID | Kind | Thread (agent or script text, shortened) | From | Decision |", "|---|---|---|---|---|"]
    for tid, kind, text, src in th:
        a = ans.get(tid)
        out.append(f"| {tid} | {kind} | {text} | {src} | {('decisions.md #' + a[0] + ': ' + short(a[1], 60)) if a else 'open · ' + open_note(choices, tid)} |")
    if not th:
        out.append("| - | | no threads found (no analyst.md §6, drift check, flagged reference or quote problem yet) | | |")
    write(os.path.join(s, "open-threads.md"), "\n".join(out) + "\n")
    print(summary)
    print(f"WROTE {os.path.join(s, 'open-threads.md')}")


if __name__ == "__main__":
    main()
