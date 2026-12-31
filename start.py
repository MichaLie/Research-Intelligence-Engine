#!/usr/bin/env python3
"""Start or resume in the current workspace. No packages, accounts or network at startup."""
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import sys

if sys.version_info < (3, 9):
    sys.exit("Saved sessions need Python 3.9+. Use the chat-only option in START.md.")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import new_session
import review
from _md import rd, utf8_console, verdict_counts, write, ids_in
from audit import current_report

WORK = Path.cwd() / "RIE-work"
SESSIONS = WORK / "sessions"
ACTIVE = SESSIONS / "ACTIVE"
STARTS = {"challenge": "review", "investigate": "investigation"}
STEPS = ("brief", "reading", "evidence", "compare", "argument", "finish")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(script, *args, quiet=False):
    """Reuse the individual CLI checks. Never interpret research text as a command."""
    proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / (script + ".py")), *map(str, args)],
                          stdout=subprocess.PIPE if quiet else None)
    if proc.returncode:
        if quiet:
            print(proc.stdout.decode("utf-8", "replace"))
        raise ValueError(f"{script}.py could not complete. Keep the files and report the gap.")


def status(s, step, last, action, waiting, stop=None):
    run("status", s, "--step", step, "--round", "0" if step.startswith("0 ") else "1",
        "--last", last, "--next", action, "--waiting", waiting,
        *(["--stop", stop] if stop else []), quiet=True)
    run("dashboard", s, quiet=True)
    print(f"DASHBOARD {s / 'dashboard.html'}\nNEXT {action}\nWAITING {waiting}")


def check_workspace():
    for path in (WORK, SESSIONS, ACTIVE):
        require(not path.is_symlink(), f"Choose a workspace without a link at {path}.")
    if WORK.is_dir() and any(WORK.iterdir()):
        require((WORK / ".gitignore").is_file() and not (WORK / ".gitignore").is_symlink()
                and rd(WORK / ".gitignore").strip() == "*",
                "RIE-work already contains other files. Leave it intact and use an empty workspace.")


def selected(name):
    require(name and Path(name).name == name and name not in (".", ".."), "Use a name from list.")
    s = SESSIONS / name
    require(s.is_dir() and not s.is_symlink() and (s / "status.md").is_file(), "No such session. Use list.")
    require(not any(p.is_symlink() for p in s.rglob("*")), "Remove session links before continuing.")
    return s


def open_session(a):
    if a.action == "list":
        for s in sorted(SESSIONS.glob("*"), reverse=True):
            if s.is_dir() and not s.is_symlink():
                print(s.name)
        return
    if a.action == "resume":
        name = a.name or rd(ACTIVE).strip()
        if not name and (ROOT / "sessions/ACTIVE").is_file():
            print("Earlier workspace found. Use scripts/new_session.py --resume with the name in sessions/ACTIVE.")
            return
        s = selected(name)
        run("dashboard", s, quiet=True)
        write(ACTIVE, s.name + "\n")
        print(f"RESUMED {s}\nDASHBOARD {s / 'dashboard.html'}\n{rd(s / 'status.md')}")
        print("Follow", "CHALLENGE.md" if rd(s / "workflow.txt").strip() == "challenge"
              else "workflows/investigate.md", "from the recorded step. Reuse earlier answers.")
        return
    if ACTIVE.exists() and not a.new:
        s = selected(rd(ACTIVE).strip())
        print(f"Session already active in {s}. Use resume to continue or {a.action} --new for another.")
        return
    WORK.mkdir(mode=0o700, exist_ok=True)
    if not (WORK / ".gitignore").exists():
        (WORK / ".gitignore").write_text("*\n", encoding="utf-8")
    stem = f"{dt.date.today().isoformat()}-{STARTS[a.action]}"
    name, i = stem, 1
    while (SESSIONS / name).exists() or (SESSIONS / name).is_symlink():
        i += 1
        name = f"{stem}-{i}"
    short = a.action == "challenge"
    new_session.create(SESSIONS, name, short)
    s = SESSIONS / name
    print(f"CREATED {s}")
    ask = ("What sentence would you like to defend, and which DOI, PMID, link or passage supports it?"
           if short else "What question are you trying to answer, and what decision depends on it?")
    status(s, "0 · start", "Created a local session", "Put your starting point on record", ask)
    print("Reply now in under 60 words. Link the dashboard. Use public material only. Your AI provider can see "
          "what you share. Research services receive identifiers or search terms. Ask only the question above. "
          "No reviewer or setup questions. If already answered, continue in",
          "CHALLENGE.md." if short else "workflows/investigate.md.")


def require_text(s, *names):
    for name in names:
        require(rd(s / name).strip(), f"Missing {name}. Keep the gap visible. Never supply the author's words.")


def seal(s, name):
    logs = json.loads(rd(s / "seals.json") or "{}").get(name, [])
    if not logs or review.digest(s / name) != logs[-1]["sha256"]:
        run("seal", s, name)
    return len(json.loads(rd(s / "seals.json"))[name])


def matched_text(s, pmcid):
    """Match the article header, never an incidental citation in the body."""
    text = rd(s / "papers" / "mine" / (pmcid + ".txt"))
    header = "\n".join(line for line in text.splitlines()[:6] if line.startswith(("DOI: ", "PMID: ")))
    identifiers = rd(s / "my-papers.txt")
    wanted_doi, wanted_pmid = ids_in(identifiers, identifiers)
    got_doi, got_pmid = ids_in(header, header)
    return bool(f"PMCID: {pmcid}" in text.splitlines()[:6] and
                (wanted_doi & got_doi or wanted_pmid & got_pmid))


def challenge(s, a):
    require(rd(s / "workflow.txt").strip() == "challenge", "Follow workflows/investigate.md for Full.")
    step = a.action
    require(not (s / "handoff.md").exists() or step == "finish",
            "This round already has a handoff. Resume to inspect it or start a new round.")
    if step == "brief":
        require(not (s / "investigator.json").exists(), "Already recorded. Use resume.")
        values = review.fields(rd(s / "brief.md"))
        review.check_question(values[0])
        require(all(values[:4]), "Fill the first four fields in brief.md with the author's answers.")
        require_text(s, "claim.md")
        require(rd(s / "claim.md").strip() in values[1], "Keep the exact claim in section 2.")
        seal(s, "brief.md")
        review.prepare(s)
        status(s, "1 · brief", "Saved your starting view and test", "Obtain the question-only reading", "Nothing")
        print("Review and pass only this packet to the investigator.\n" + rd(s / "investigator.txt"))
        return
    if step == "reading":
        require(a.route and a.source, "Specify --route and --source.")
        require(all(re.fullmatch(r"PMC\d+", n) for n in a.pmcid), "Use a public PMCID, e.g. PMC1234567.")
        require(not any(s.glob("evidence-*.md")), "Evidence exists. Use resume to inspect this reading.")
        ids = rd(s / "my-papers.txt").strip().splitlines()
        require(len(ids) <= 3 and all(re.fullmatch(r"(?:10\.\d{4,9}/\S+|(?:PMID[: ]+)?\d{1,9})", x.strip(), re.I)
                                      for x in ids), "Use one DOI or PMID per line. See CHALLENGE.md for wider searches.")
        require(not a.pmcid or ids, "Add the corresponding DOI or PMID before requesting full text.")
        if not (s / "investigator.json").exists():
            review.record(s, a.route, a.source)
        else:
            meta = json.loads(rd(s / "investigator.json"))
            require((a.route, a.source.strip()) == (meta["route"], meta["source"]),
                    "Keep the original investigator receipt.")
    description, route = review.reading(s)
    require(route in review.ROUTES, description)
    print(description, flush=True)
    if step == "reading":
        status(s, "2 · source", "Recorded the investigator route", "Check the supplied material", "Nothing")
        if ids:
            request = review.source_packet(s)
            run("check_refs", s / "my-papers.txt", "--out", s / "refcheck-mine.md")
            for number in a.pmcid:
                run("fulltext", number, "--out", s / "papers/mine", "--session", s)
                require(matched_text(s, number), f"Could not match {number} to the original DOI or PMID. "
                        "Leave the source unverified until resolved.")
            print("Check identifiers and flags before dispatch.\n" + request)
        else:
            print("No public IDs. Record the access limit in source-gap.md. No source was checked.")
        run("dashboard", s, quiet=True)
    elif step == "evidence":
        require_text(s, "scope.md")
        if (s / "evidence-sources.md").exists():
            run("check_role", "source-reader", s / "evidence-sources.md")
            if a.by:
                review.record_extraction(s, a.by)
            print(review.extraction(s))
        else:
            require_text(s, "source-gap.md")
        if any(s.glob("evidence-*.md")):
            run("check_refs", "--from-evidence", s, "--out", s / "refcheck-evidence-r1.md")
            run("check_quotes", s)
        run("open_threads", s)
        status(s, "3 · evidence", "Recorded the available evidence and gaps", "Read the decisive passage",
               "What was measured? Which link in your interpretation is weakest?")
    elif step == "compare":
        require_text(s, "scope.md", "reading-notes.md", "weakest-point.md", "comparison.md")
        if (s / "critic-round-1.md").exists():
            run("check_role", "challenge-critic", s / "critic-round-1.md")
        print(review.original(s))
        run("open_threads", s)
        status(s, "4 · compare", "Recorded your reading", "Compare the readings and revisit your test",
               "Your conclusion with evidence IDs, its main limit and how your confidence changed")
    elif step == "argument":
        require_text(s, "reading-notes.md", "weakest-point.md", "comparison.md", "defence.md", "argument.md")
        k = seal(s, "argument.md")
        status(s, "5 · argument", f"Saved argument v{k}", f"Check claims in fresh-eyes-v{k}.md", "Nothing")
    else:
        require_text(s, "defence.md", "scope.md", "reading-notes.md", "weakest-point.md", "comparison.md")
        path, report = current_report(s)
        if path:
            run("check_role", "fresh-eyes", path)
            run("verdicts", s)
            counts = verdict_counts(rd(path))
            if (counts["UNVERIFIED"] or counts["CONTRADICTED"]) and not a.stop:
                status(s, "5 · claims", report, "Resolve the disputed claims", "Revise or explain why you keep them")
                return
        else:
            require(a.stop and report.startswith("No Fresh eyes report"), report + " Supply --stop for an unchecked handoff.")
            print(report)
        run("open_threads", s)
        run("handoff", s)
        status(s, "6 · closed", report, "Review the handoff and any open questions", "Nothing",
               a.stop or "One focused round complete")


def main():
    utf8_console()
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="action", required=True)
    for name in STARTS:
        commands.add_parser(name).add_argument("--new", action="store_true")
    commands.add_parser("practice")
    commands.add_parser("list")
    commands.add_parser("resume").add_argument("name", nargs="?")
    for step in STEPS:
        cmd = commands.add_parser(step)
        if step == "reading":
            cmd.add_argument("--route", choices=review.ROUTES, required=True)
            cmd.add_argument("--source", required=True)
            cmd.add_argument("--pmcid", action="append", default=[])
        if step == "finish":
            cmd.add_argument("--stop", help="Reason for stopping with unresolved claims or no final reader")
        if step == "evidence":
            cmd.add_argument("--by", choices=review.EXTRACTIONS, help="Who extracted the evidence?")
    a = p.parse_args()
    if a.action == "practice":
        print((ROOT / "docs/index.html").as_uri() + "#practice")
        return
    check_workspace()
    if a.action in STEPS:
        challenge(selected(rd(ACTIVE).strip()), a)
    else:
        open_session(a)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"Paused. {e}")
