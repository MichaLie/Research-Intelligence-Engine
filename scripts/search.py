#!/usr/bin/env python3
"""Search the literature: PubMed, Europe PMC (incl. preprints) or OpenAlex.

Usage:
  python3 scripts/search.py pubmed    "PPARA knockout liver steatosis" --max 20 [--session sessions/<slug>]
  python3 scripts/search.py europepmc "hepatic lipid metabolism review" --max 20 [--preprints] [--session sessions/<slug>]
  python3 scripts/search.py openalex  "fatty acid oxidation mouse liver" --max 20 [--session sessions/<slug>]

What it prints: one block per result with title, first author, year, journal,
DOI, PMID, PMCID, open access yes/no, and RETRACTED when the database marks it.
OpenAlex also prints a legal open-access link (oa link) when it knows one, for
papers that are open but not in PubMed Central (publisher site, repository, preprint).
Identifiers come from the database, so the Librarian never needs to recall one.

When --session PATH is given, every attempted call appends one JSON record to
PATH/tool-log.jsonl (distinguishing ok, zero_results, malformed, and failed).
If logging fails, the script prints TOOL LOG FAILED on stderr and exits 4.

If the search fails it prints "SEARCH FAILED: <reason>" and exits with code 2.
"Found 0 results" means the search worked and found nothing. The two are
different and must be logged differently.
"""
import argparse
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _http import FetchError, fetch_json  # noqa: E402
from _md import clean_doi, utf8_console  # noqa: E402
from _tool_log import SCHEMA_VERSION, ToolLogError, append_record, fail_log, resolve_session, utc_now  # noqa: E402


class MalformedResponseError(FetchError):
    """Raised when a remote API returns syntactically or structurally malformed data."""


def _is_malformed_fetch(err):
    if isinstance(err, MalformedResponseError):
        return True
    msg = str(err).lower()
    return "valid json" in msg or "jsondecodeerror" in msg


def _str(val):
    if val is None:
        return ""
    if isinstance(val, (dict, list)):
        raise MalformedResponseError(f"expected scalar string, got {type(val).__name__}")
    return str(val)


def _norm_pmcid(val):
    s = _str(val).strip()
    if not s:
        return ""
    if "/" in s:
        s = s.rsplit("/", 1)[-1]
    return s.upper() if s.upper().startswith("PMC") else ("PMC" + s if s.isdigit() else s)


def _dedupe(items):
    seen, out = set(), []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def pubmed(q, n, warnings=None):
    if warnings is None:
        warnings = []
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    r = fetch_json(base + "esearch.fcgi?db=pubmed&retmode=json&sort=relevance&retmax=%d&term=%s" % (n, urllib.parse.quote(q)))
    if not isinstance(r, dict):
        raise MalformedResponseError(f"PubMed esearch returned {type(r).__name__}, expected object")
    if "esearchresult" not in r:
        if r.get("error"):
            raise FetchError(f"PubMed error: {_str(r.get('error'))}")
        raise MalformedResponseError("PubMed esearch response missing esearchresult")
    es = r["esearchresult"]
    if not isinstance(es, dict):
        raise MalformedResponseError("PubMed esearchresult is not an object")
    api_err = es.get("ERROR") or es.get("error")
    if api_err:
        raise FetchError(f"PubMed esearch error: {_str(api_err)}")
    ids = es.get("idlist")
    if not isinstance(ids, list):
        raise MalformedResponseError("PubMed esearchresult missing idlist")
    clean_ids = []
    for item in ids:
        if not isinstance(item, (str, int)) or not str(item).strip():
            raise MalformedResponseError("PubMed idlist contains a non-ID entry")
        clean_ids.append(str(item).strip())
    if not clean_ids:
        return []
    raw_sum = fetch_json(base + "esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(clean_ids))
    if not isinstance(raw_sum, dict):
        raise MalformedResponseError(f"PubMed esummary returned {type(raw_sum).__name__}, expected object")
    if "result" not in raw_sum:
        if raw_sum.get("error"):
            raise FetchError(f"PubMed esummary error: {_str(raw_sum.get('error'))}")
        raise MalformedResponseError("PubMed esummary response missing result")
    s = raw_sum["result"]
    if not isinstance(s, dict):
        raise MalformedResponseError("PubMed esummary result is not an object")
    out, omitted = [], []
    for i in clean_ids:
        if i not in s:
            omitted.append(i)
            continue
        d = s[i]
        if not isinstance(d, dict):
            raise MalformedResponseError(f"PubMed summary entry for PMID {i} is not an object")
        if d.get("error") and not d.get("title"):
            omitted.append(i)
            continue
        raw_aids = d.get("articleids")
        if raw_aids is not None and not isinstance(raw_aids, list):
            raise MalformedResponseError(f"PubMed articleids for PMID {i} is not a list")
        aid = {}
        for a in raw_aids or []:
            if not isinstance(a, dict):
                raise MalformedResponseError(f"PubMed articleid entry for PMID {i} is not an object")
            aid[a.get("idtype")] = _str(a.get("value"))
        raw_authors = d.get("authors")
        if raw_authors is not None and not isinstance(raw_authors, list):
            raise MalformedResponseError(f"PubMed authors for PMID {i} is not a list")
        first_author = ""
        if raw_authors:
            if not isinstance(raw_authors[0], dict):
                raise MalformedResponseError(f"PubMed author entry for PMID {i} is not an object")
            first_author = _str(raw_authors[0].get("name"))
        raw_types = d.get("pubtype")
        if raw_types is not None and not isinstance(raw_types, list):
            raise MalformedResponseError(f"PubMed pubtype for PMID {i} is not a list")
        pubtypes = [_str(t) for t in (raw_types or [])]
        out.append(dict(title=_str(d.get("title")), first=first_author,
                        year=_str(d.get("pubdate"))[:4], journal=_str(d.get("source")), doi=aid.get("doi", ""),
                        pmid=i, pmcid=aid.get("pmc", ""), oa="yes" if aid.get("pmc") else "unknown",
                        retracted="Retracted Publication" in pubtypes,
                        types=", ".join(pubtypes)))
    if not out:
        raise MalformedResponseError(f"PubMed esummary returned no valid records for {len(clean_ids)} requested PMID(s)")
    if omitted:
        warnings.append(f"PubMed esummary omitted or errored on {len(omitted)} of {len(clean_ids)} requested PMID(s)")
    return out


def europepmc(q, n, preprints=False, warnings=None):
    query = q + (" AND SRC:PPR" if preprints else "")
    r = fetch_json("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&pageSize=%d&query=%s" % (n, urllib.parse.quote(query)))
    if not isinstance(r, dict):
        raise MalformedResponseError(f"Europe PMC returned {type(r).__name__}, expected object")
    rl = r.get("resultList")
    if not isinstance(rl, dict):
        if r.get("errMsg") or r.get("error"):
            raise FetchError(f"Europe PMC error: {_str(r.get('errMsg') or r.get('error'))}")
        raise MalformedResponseError("Europe PMC response missing resultList")
    if "result" not in rl:
        if r.get("hitCount") == 0:
            return []
        raise MalformedResponseError("Europe PMC resultList missing result")
    items = rl["result"]
    if not isinstance(items, list):
        raise MalformedResponseError("Europe PMC resultList.result is not a list")
    out = []
    for d in items:
        if not isinstance(d, dict):
            raise MalformedResponseError("Europe PMC result entry is not an object")
        ptl = d.get("pubTypeList")
        if ptl is not None and not isinstance(ptl, dict):
            raise MalformedResponseError("Europe PMC pubTypeList is not an object")
        raw_types = (ptl or {}).get("pubType")
        if raw_types is None:
            types = []
        elif isinstance(raw_types, list):
            types = [_str(t) for t in raw_types]
        else:
            raise MalformedResponseError("Europe PMC pubType is not a list")
        jinfo = d.get("journalInfo")
        if jinfo is not None and not isinstance(jinfo, dict):
            raise MalformedResponseError("Europe PMC journalInfo is not an object")
        jobj = (jinfo or {}).get("journal")
        if jobj is not None and not isinstance(jobj, dict):
            raise MalformedResponseError("Europe PMC journalInfo.journal is not an object")
        book = d.get("bookOrReportDetails")
        if book is not None and not isinstance(book, dict):
            raise MalformedResponseError("Europe PMC bookOrReportDetails is not an object")
        journal = (_str((jobj or {}).get("title"))
                   or _str((book or {}).get("publisher"))
                   or ("preprint" if d.get("source") == "PPR" else ""))
        out.append(dict(title=_str(d.get("title")), first=_str(d.get("authorString")).split(",")[0],
                        year=_str(d.get("pubYear")), journal=journal,
                        doi=_str(d.get("doi")), pmid=_str(d.get("pmid")), pmcid=_str(d.get("pmcid")),
                        oa="yes" if d.get("isOpenAccess") == "Y" else "no",
                        retracted=any("retracted" in t.lower() for t in types), types=", ".join(types)))
    return out


def openalex(q, n, warnings=None):
    r = fetch_json("https://api.openalex.org/works?per-page=%d&search=%s" % (min(n, 50), urllib.parse.quote(q)))
    if not isinstance(r, dict):
        raise MalformedResponseError(f"OpenAlex returned {type(r).__name__}, expected object")
    if "results" not in r:
        if r.get("error") or r.get("message"):
            raise FetchError(f"OpenAlex error: {_str(r.get('message') or r.get('error'))}")
        raise MalformedResponseError("OpenAlex response missing results")
    items = r["results"]
    if not isinstance(items, list):
        raise MalformedResponseError("OpenAlex results is not a list")
    out = []
    for d in items:
        if not isinstance(d, dict):
            raise MalformedResponseError("OpenAlex result entry is not an object")
        ids = d.get("ids")
        if ids is not None and not isinstance(ids, dict):
            raise MalformedResponseError("OpenAlex ids is not an object")
        ids = ids or {}
        auths = d.get("authorships")
        if auths is not None and not isinstance(auths, list):
            raise MalformedResponseError("OpenAlex authorships is not a list")
        auth = ""
        if auths:
            if not isinstance(auths[0], dict):
                raise MalformedResponseError("OpenAlex authorship entry is not an object")
            aobj = auths[0].get("author")
            if aobj is not None and not isinstance(aobj, dict):
                raise MalformedResponseError("OpenAlex author is not an object")
            auth = _str((aobj or {}).get("display_name"))
        ploc = d.get("primary_location")
        if ploc is not None and not isinstance(ploc, dict):
            raise MalformedResponseError("OpenAlex primary_location is not an object")
        sobj = (ploc or {}).get("source")
        if sobj is not None and not isinstance(sobj, dict):
            raise MalformedResponseError("OpenAlex primary_location.source is not an object")
        src = _str((sobj or {}).get("display_name"))
        oa_obj = d.get("open_access")
        if oa_obj is not None and not isinstance(oa_obj, dict):
            raise MalformedResponseError("OpenAlex open_access is not an object")
        oa_obj = oa_obj or {}
        best_oa = d.get("best_oa_location")
        if best_oa is not None and not isinstance(best_oa, dict):
            raise MalformedResponseError("OpenAlex best_oa_location is not an object")
        best_oa = best_oa or {}
        out.append(dict(title=_str(d.get("display_name")), first=auth, year=_str(d.get("publication_year")), journal=src,
                        doi=_str(d.get("doi")).replace("https://doi.org/", ""),
                        pmid=_str(ids.get("pmid")).rsplit("/", 1)[-1],
                        pmcid=_str(ids.get("pmcid")).rsplit("/", 1)[-1],
                        oa="yes" if oa_obj.get("is_oa") else "no",
                        retracted=bool(d.get("is_retracted")), types=_str(d.get("type")),
                        oa_url=(_str(best_oa.get("pdf_url")) or _str(best_oa.get("landing_page_url"))
                                or _str(oa_obj.get("oa_url"))),
                        version=_str(best_oa.get("version"))))
    return out


def main(argv=None):
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("db", choices=["pubmed", "europepmc", "openalex"])
    ap.add_argument("query")
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("--preprints", action="store_true")
    ap.add_argument("--session", help="session folder where tool-log.jsonl will be appended")
    a = ap.parse_args(argv)

    session_dir, session_source = None, None
    try:
        session_dir, session_source = resolve_session(session_arg=a.session)
    except ToolLogError as e:
        fail_log(e)

    warnings = []
    if a.preprints and a.db != "europepmc":
        warnings.append("--preprints only filters europepmc searches")
    if a.db == "openalex" and a.max > 50:
        warnings.append(f"OpenAlex caps per-page at 50 (requested --max {a.max})")

    started = time.monotonic()
    res, err, status, exit_code = None, None, "failed", 2
    try:
        res = {"pubmed": lambda: pubmed(a.query, a.max, warnings),
               "openalex": lambda: openalex(a.query, a.max, warnings),
               "europepmc": lambda: europepmc(a.query, a.max, a.preprints, warnings)}[a.db]()
        status = "ok" if res else "zero_results"
        exit_code = 0
    except json.JSONDecodeError as e:
        err = f"server did not return valid JSON ({e})"
        status = "malformed"
        exit_code = 2
    except FetchError as e:
        err = str(e)
        status = "malformed" if _is_malformed_fetch(e) else "failed"
        exit_code = 2

    duration_ms = int(round((time.monotonic() - started) * 1000))

    if exit_code != 0:
        print(f"SEARCH FAILED: {a.db}: {err}")
    else:
        print(f"Found {len(res)} results ({a.db}; query: {a.query})")
        for k, d in enumerate(res, 1):
            flag = "  ** RETRACTED **" if d["retracted"] else ""
            print(f"\n[{k}] {d['title']}{flag}\n    {d['first']} · {d['year']} · {d['journal']}\n"
                  f"    DOI: {d['doi'] or '-'} · PMID: {d['pmid'] or '-'} · PMCID: {d['pmcid'] or '-'} · open access: {d['oa']}"
                  + (f"\n    oa link: {d['oa_url']}" + (f" ({d['version']}; may differ from the published version)" if d.get('version') and d['version'] != 'publishedVersion' else "") if d.get("oa_url") else "")
                  + (f"\n    type: {d['types']}" if d["types"] else ""))

    if session_dir is not None:
        record = {
            "schema": SCHEMA_VERSION,
            "ts": utc_now(),
            "tool": "search",
            "status": status,
            "exit_code": exit_code,
            "duration_ms": duration_ms,
            "session_source": session_source,
            "db": a.db,
            "query": a.query,
            "max": a.max,
            "preprints": bool(a.preprints),
            "result_count": len(res) if res is not None else None,
            "retracted_count": sum(1 for d in res if d["retracted"]) if res is not None else None,
            "oa_count": sum(1 for d in res if d["oa"] == "yes") if res is not None else None,
            "returned_dois": _dedupe(clean_doi(d["doi"]) for d in (res or []) if d.get("doi")),
            "returned_pmids": _dedupe(d["pmid"].strip() for d in (res or []) if d.get("pmid")),
            "returned_pmcids": _dedupe(_norm_pmcid(d["pmcid"]) for d in (res or []) if d.get("pmcid")),
            "warnings": warnings,
            "error": err,
        }
        try:
            append_record(session_dir, record)
        except ToolLogError as e:
            fail_log(e)

    if exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
