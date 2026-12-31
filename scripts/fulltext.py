#!/usr/bin/env python3
"""Save an open-access full text from Europe PMC as plain text.

On server errors only, try the same PMCID at NCBI PubMed Central. Require
one matching article and an explicit Creative Commons licence reference.
Record the original failure even if the second source succeeds.

Usage: python3 scripts/fulltext.py PMC1234567 --out sessions/<slug>/papers/<for|against>/ [--session sessions/<slug>]

What it does: asks Europe PMC for the article's open-access full text (XML),
keeps every paragraph in the body in document order (inside sections or not,
including figure and table captions) with section headings, and writes
papers/<PMCID>.txt with the title and DOI on top. Legal open access only;
nothing behind a paywall. If there is no open full text it says so, and the
Librarian records the paper as "abstract only" or "no access". If the body
holds fewer than about 100 words (some notices and letters), it warns: treat
the paper as read from its abstract only.

When --session PATH is given (or safely inferred from a usual
<session>/papers[/<stance>] output path inside a real session folder), every
attempted call appends one JSON record to SESSION/tool-log.jsonl. If logging
fails, the script prints TOOL LOG FAILED on stderr and exits 4.
"""
import argparse
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _http import FetchError, fetch  # noqa: E402
from _md import clean_doi, utf8_console, write  # noqa: E402
from _tool_log import (  # noqa: E402
    SCHEMA_VERSION,
    ToolLogError,
    append_record,
    fail_log,
    resolve_session,
    session_rel_path,
    utc_now,
)

MIN_BODY_WORDS = 100


def text_of(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def walk(el, lines):
    """Paragraphs anywhere under el, in order; a <sec> adds its heading first."""
    for child in el:
        tag = child.tag if isinstance(child.tag, str) else ""
        if tag == "sec":
            t = child.find("title")
            if t is not None and text_of(t):
                lines.append("")
                lines.append("## " + text_of(t))
            walk(child, lines)
        elif tag == "p":
            if text_of(child):
                lines.append(text_of(child))
        elif tag in ("title", "label"):
            continue  # a section's title is written above; labels ("Figure 1") come with the caption text
        else:
            walk(child, lines)


def _local_tag(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _is_article_xml(root):
    tag = _local_tag(root.tag)
    if tag in ("html", "error", "response"):
        return False
    if tag in ("article", "pmc-articleset"):
        return True
    return root.find(".//article-title") is not None or root.find(".//article-meta") is not None


def pmc_copy(pmcid):
    """Return one article only. Do not infer open access from a PMCID or free abstract."""
    data = fetch('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id='
                 + pmcid[3:] + '&retmode=xml', timeout=60, tries=2)
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, TypeError) as e:
        raise FetchError('unreadable PubMed Central XML') from e
    articles = root.findall('article')
    if root.tag != 'pmc-articleset' or len(articles) != 1:
        raise FetchError('expected one PubMed Central article')
    article = articles[0]
    meta = article.find('front/article-meta')
    if meta is None or {text_of(x) for x in meta.findall("article-id[@pub-id-type='pmcid']")} != {pmcid}:
        raise FetchError('missing or mismatched PubMed Central identifier')
    licences = [text_of(x) for x in meta.findall('permissions/license/{*}license_ref')]
    cc = next((url for url in licences if re.fullmatch(
        r'https?://creativecommons\.org/(?:licenses/by(?:-nc)?(?:-sa|-nd)?|publicdomain/zero)/\d+\.\d+/?', url)), None)
    if not cc or article.find('body') is None:
        raise FetchError('no recognised open licence or article body')
    return ET.tostring(article, encoding='unicode'), cc


def main(argv=None):
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("pmcid")
    ap.add_argument("--out", required=True)
    ap.add_argument("--session", help="session folder where tool-log.jsonl will be appended (inferred from --out when safe)")
    a = ap.parse_args(argv)

    session_dir, session_source = None, None
    try:
        session_dir, session_source = resolve_session(session_arg=a.session, out_dir=a.out)
    except ToolLogError as e:
        fail_log(e)

    raw_pmcid = a.pmcid.strip()
    pmcid = raw_pmcid.upper() if raw_pmcid.upper().startswith("PMC") else "PMC" + raw_pmcid

    warnings = []
    out_rel = session_rel_path(session_dir, a.out) if session_dir else None
    if session_dir is not None and out_rel is None:
        warnings.append("output directory is outside the session folder")

    started = time.monotonic()
    status = "failed"
    exit_code = 3
    err = None
    saved_path = None
    doi = None
    words = None
    body_words = None
    has_body = None
    provider = 'Europe PMC'
    licence = None
    primary_error = None

    if not re.fullmatch(r'PMC[0-9]+', pmcid):
        err = f"invalid PMCID: {a.pmcid!r}"
        status = "failed"
        exit_code = 3
        print(f"NO OPEN FULL TEXT: {pmcid} ({err}). Check the identifier and try again.")
    else:
        xml = None
        try:
            xml = fetch(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", timeout=60, tries=2)
        except FetchError as e:
            err = str(e)
            if re.fullmatch('HTTP 5[0-9][0-9]', err):
                primary_error = err
                provider = 'PubMed Central'
                warnings.append(f'Europe PMC {err}. Tried PubMed Central.')
                print('WARNING: ' + warnings[-1])
                try:
                    xml, licence = pmc_copy(pmcid)
                    err = None
                except FetchError as second:
                    err += f'. PubMed Central fallback failed ({second})'
        if err:
            is_404 = primary_error is None and "404" in err
            status = "no_open_fulltext" if is_404 else "failed"
            exit_code = 3
            why = ("Europe PMC had a server problem or could not be reached, so try once more later"
                   if not is_404 else "It may be embargoed or outside the open-access subset")
            print(f"NO OPEN FULL TEXT: {pmcid} ({err}). {why}. Report abstract only if you read the abstract. Otherwise report no access.")

        if xml is not None:
            root = None
            if not isinstance(xml, str) or not xml.strip():
                err = "empty full-text response"
                status = "malformed"
                exit_code = 3
                print(f"FULL TEXT UNREADABLE: {pmcid} ({err})")
            else:
                try:
                    root = ET.fromstring(xml)
                except ET.ParseError as e:
                    err = str(e)
                    status = "malformed"
                    exit_code = 3
                    print(f"FULL TEXT UNREADABLE: {pmcid} ({e})")
                else:
                    if not _is_article_xml(root):
                        err = f"unexpected XML root <{_local_tag(root.tag)}> (not an article)"
                        status = "malformed"
                        exit_code = 3
                        print(f"FULL TEXT UNREADABLE: {pmcid} ({err})")
                        root = None

            if root is not None:
                for parent in root.iter():  # "diverged<sup><xref>17</xref></sup>" -> "diverged 17": keep words and reference numbers apart
                    for i, child in enumerate(list(parent)):
                        cite = (child.tag == "xref" and child.get("ref-type") == "bibr") or (child.tag == "sup" and child.find(".//xref") is not None)
                        before = (parent[i - 1].tail if i else parent.text) or ""
                        if cite and before[-1:].isalnum():
                            child.text = " " + (child.text or "")
                title = text_of(root.find(".//article-title")) if root.find(".//article-title") is not None else ""
                raw_doi = next((text_of(x) for x in root.iter("article-id") if x.get("pub-id-type") == "doi"), "")
                doi = clean_doi(raw_doi) if raw_doi else None
                lines = [f"TITLE: {title}", f"PMCID: {pmcid}", f"DOI: {raw_doi}", f"SOURCE: {provider} open-access full text"]
                pmid = root.find(".//article-meta/article-id[@pub-id-type='pmid']")
                if pmid is not None and text_of(pmid).isdigit():
                    lines.append("PMID: " + text_of(pmid))
                if licence:
                    lines.append("LICENCE: " + licence)
                lines.append("")
                abstract = root.find(".//abstract")
                if abstract is not None:
                    abs_lines = []
                    walk(abstract, abs_lines)  # paragraphs only, so the heading "Abstract" is not glued to the first word
                    lines += ["## Abstract"] + ([l for l in abs_lines if l] or [text_of(abstract)]) + [""]
                body = root.find(".//body")
                has_body = body is not None
                body_lines = []
                if body is not None:
                    walk(body, body_lines)
                lines += body_lines
                path = os.path.join(a.out, pmcid + ".txt")
                try:
                    os.makedirs(a.out, exist_ok=True)
                    write(path, "\n".join(lines) + "\n")
                except OSError as e:
                    err = f"could not write full text ({type(e).__name__}: {e.strerror or e})"
                    status = "failed"
                    exit_code = 3
                    print(f"FULL TEXT SAVE FAILED: {pmcid} ({err})")
                else:
                    words = sum(len(x.split()) for x in lines)
                    body_words = sum(len(x.split()) for x in body_lines if not x.startswith("## "))
                    saved_path = session_rel_path(session_dir, path) if session_dir else None
                    print(f"SAVED {path} ({words} words; body {body_words} words)")
                    if body_words < MIN_BODY_WORDS:
                        status = "short_body"
                        warnings.append(
                            f"only {body_words} words of body text"
                            + (" (no body in open XML)" if body is None else "")
                            + f"; below minimum {MIN_BODY_WORDS}"
                        )
                        print(f"WARNING: only {body_words} words of body text came back"
                              f"{' (no body in the open XML)' if body is None else ''}; treat this paper as read from its abstract only "
                              "(\"abstract only\" in the Read as column), unless it is a short notice whose full text this is.")
                    else:
                        status = "ok"
                    exit_code = 0

    duration_ms = int(round((time.monotonic() - started) * 1000))

    if session_dir is not None:
        record = {
            "schema": SCHEMA_VERSION,
            "ts": utc_now(),
            "tool": "fulltext",
            "status": status,
            "exit_code": exit_code,
            "duration_ms": duration_ms,
            "session_source": session_source,
            "pmcid": pmcid,
            "provider": provider,
            "primary_error": primary_error,
            "licence": licence,
            "out_dir": out_rel,
            "saved_path": saved_path,
            "doi": doi,
            "words": words,
            "body_words": body_words,
            "has_body": has_body,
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
