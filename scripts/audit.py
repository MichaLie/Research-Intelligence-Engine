"""Shared file-based checks for the dashboard, learning log and handoff."""
from collections import Counter
import json
from pathlib import Path
import re

from _md import col, counted, ids_in, tables, verdict_counts
from _tool_log import ToolLogError, read_records
from review import digest, read

SEARCH = {'ok', 'zero_results', 'malformed', 'failed'}
FULL = {'ok', 'no_open_fulltext', 'short_body', 'malformed', 'failed'}


def source_issues(session):
    """Compare the exact requested identifiers with the source reader's identifier cells."""
    folder = Path(session)
    request = read(folder/'source-request.txt')
    expected = set(re.findall(r'^(?:DOI|PMID) \S+$', request, re.M))
    report = read(folder/'evidence-sources.md')
    if not report.strip():
        return ['Same-paper request has no report.'] if request else []
    issues = [] if expected else ['No original source request to compare with this reading.']
    covered = set()
    for header, body in tables(report):
        indexes = [col(header, name) for name in ('doi', 'read as', 'independent unit', 'overlap')]
        for row in body:
            if not row or not re.fullmatch(r'E-S\d+', row[0]):
                continue
            eid = row[0]
            if any(i is None or i >= len(row) or not row[i] for i in indexes):
                issues.append(f'{eid} lacks an identifier, access level, independent unit or overlap judgement.')
                continue
            ident, access, _, overlap = (row[i] for i in indexes)
            dois, pmids = ids_in(ident, ident)
            items = {'DOI ' + n for n in dois} | {'PMID ' + n for n in pmids}
            if not items & expected:
                issues.append(f'{eid} does not match a requested identifier.')
            if items & covered:
                issues.append(f'{eid} repeats a source identifier. Check for duplicate rows.')
            covered.update(items)
            if not re.fullmatch(r'full text|abstract only|no access', access, re.I):
                issues.append(f'{eid} has an unclear access level.')
            if (not re.match(r'^(SAME|PARTIAL|SEPARATE|UNKNOWN|SINGLE)\b', overlap, re.I) or
                    (len(expected) > 1 and re.match(r'^SINGLE\b', overlap, re.I))):
                issues.append(f'{eid} needs an overlap check against the other papers.')
    issues.extend(f'Missing source row for {ident}.' for ident in sorted(expected - covered))
    return issues


def evidence_issues(session):
    folder = Path(session)
    issues = source_issues(folder)
    seen = set()
    for path in sorted(folder.glob('evidence-*.md')):
        for header, rows in tables(read(path)):
            if col(header, 'read as') is None:
                continue
            for row in rows:
                if row and re.fullmatch(r'E-[FAS]\d+', row[0]):
                    if row[0] in seen:
                        issues.append(f'Duplicate evidence ID {row[0]}. References to it are ambiguous.')
                    seen.add(row[0])
    return issues


def reported_searches(folder):
    reported = Counter()
    for path in [*folder.glob('evidence-*.md'), folder/'identifier-lookups.md']:
        section = re.search(r'^## Query log[^\n]*\n(.*?)(?=^## |\Z)', read(path), re.M | re.S | re.I)
        if not section:
            continue
        for headings, rows in tables(section[1]):
            columns = [col(headings, name) for name in ('database', 'query', 'result')]
            if None in columns:
                continue
            for cells in rows:
                if max(columns) >= len(cells):
                    continue
                db, q, result = (cells[i].strip(' `') for i in columns)
                count = re.match(r'^(\d+)\b', result)
                status = 'failed' if 'fail' in result.lower() else int(count[1]) if count else '?'
                reported[(db.lower().replace(' ', ''), q, status)] += 1
    return reported


def tools(session):
    """Compare every occurrence, including retries. Keep raw queries out of the handoff."""
    folder = Path(session)
    try:
        records = read_records(folder)
    except (ValueError, OSError, ToolLogError) as err:
        return 'Tool log unreadable.', [str(err)]
    reported = reported_searches(folder)
    if not records:
        return 'No tool records available.', (['Librarian searches have no tool records.']
                                               if reported or any(folder.glob('evidence-for*.md')) or any(folder.glob('evidence-against*.md')) else [])
    logged = Counter()
    counts = Counter()
    issues = []
    for line, row in enumerate(records, 1):
        tool, status = row.get('tool'), row.get('status')
        if (row.get('schema') != 1 or tool not in ('search', 'fulltext') or
                not isinstance(status, str) or status not in (SEARCH if tool == 'search' else FULL)):
            issues.append(f'Unrecognised tool record on line {line}.')
            continue
        counts[tool, status] += 1
        if tool == 'search':
            n = row.get('result_count')
            if status in ('malformed', 'failed'):
                n = 'failed'
            elif type(n) != int or n < 0 or (n == 0) != (status == 'zero_results'):
                issues.append(f'Invalid result count on line {line}.')
                continue
            logged[str(row.get('db')), str(row.get('query')), n] += 1
        if tool == 'fulltext' and row.get('provider') == 'PubMed Central' and row.get('primary_error'):
            issues.append(f'Log line {line} · {row.get("pmcid")} · Europe PMC failed ({row["primary_error"]}). '
                          f'PubMed Central fallback · {status.replace("_", " ")}.')
        elif status not in ('ok', 'zero_results') or row.get('warnings'):
            what = row.get('db') if tool == 'search' else row.get('pmcid')
            issues.append(f'Log line {line} · {what} · {status.replace("_", " ")}' +
                          (' · check warning' if row.get('warnings') else ''))
    for missing, phrase in ((logged - reported, 'tool searches missing or different in the query tables'),
                            (reported - logged, 'reported searches without matching tool records')):
        if missing:
            issues.append(f'{sum(missing.values())} {phrase}. Check database, exact query and result.')
    bad = sum(counts[t, s] for t in ('search','fulltext') for s in ('malformed','failed'))
    summary = (f'{counted(sum(logged.values()), "search attempt")} · {counts["search", "zero_results"]} with zero results · '
               f'{counted(counts["fulltext","ok"], "full text")} saved without a length warning · '
               f'{counts["fulltext","short_body"]} short · {counts["fulltext","no_open_fulltext"]} unavailable · '
               f'{counted(bad, "failed or malformed call")}.')
    return summary, issues


def current_report(session):
    """Match the current argument to its actual version. Never inherit a stale verdict."""
    folder = Path(session)
    entries = json.loads(read(folder/'seals.json') or '{}').get('argument.md', [])
    if not entries:
        return '', 'No sealed argument.'
    arg = folder/'argument.md'
    if not arg.is_file() or digest(arg) != entries[-1].get('sha256'):
        return '', 'The argument is missing or changed since its last seal.'
    path = folder/f'fresh-eyes-v{len(entries)}.md'
    if not path.is_file():
        return '', f'No Fresh eyes report for argument v{len(entries)}.'
    if not sum(verdict_counts(read(path)).values()):
        return '', 'The Fresh eyes report has no readable claim verdicts.'
    if any(p.stat().st_mtime_ns > path.stat().st_mtime_ns for p in folder.glob('evidence-*.md')):
        return '', 'Evidence changed after the claim checks. Check it again.'
    return str(path), f'Fresh eyes on argument v{len(entries)}.'


def claim_table(path):
    """Show the reasoning behind each assessment, including any undocumented dimensions."""
    for header, body in tables(read(Path(path)) if path else ''):
        if col(header,'verdict') is not None:
            return header, body
    return [], []
