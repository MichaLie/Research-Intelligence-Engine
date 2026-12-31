"""Offline search and full-text tests. Run with unittest discover -s tests."""
import contextlib
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
PRIMARY_DIR = os.path.abspath(os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, PRIMARY_DIR)

import _http  # noqa: E402
import _tool_log  # noqa: E402
import fulltext  # noqa: E402
import search  # noqa: E402


def _make_session(root, name="2026-12-31-demo", markers=("status.md",)):
    sess = os.path.join(root, name)
    for sub in ("for", "against", "mine"):
        os.makedirs(os.path.join(sess, "papers", sub), exist_ok=True)
    for m in markers:
        with open(os.path.join(sess, m), "w", encoding="utf-8") as f:
            f.write("# Marker\n")
    return sess


def _run_main(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            fn(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
    return code, out.getvalue(), err.getvalue()


def _long_body_xml(pmcid="PMC1234567", doi="10.1000/Example.1", n_words=130):
    words = " ".join(f"word{i}" for i in range(n_words))
    return (
        f"<article><front><article-meta>"
        f"<article-id pub-id-type='doi'>{doi}</article-id>"
        f"<title-group><article-title>Sample Paper Title</article-title></title-group>"
        f"<abstract><p>Short abstract sentence.</p></abstract>"
        f"</article-meta></front>"
        f"<body><sec><title>Results</title><p>Main finding{''}<sup><xref ref-type='bibr'>12</xref></sup>: {words}.</p></sec></body>"
        f"</article>"
    )


def _short_body_xml(doi="10.1000/Short.2", include_body=True):
    body_xml = "<body><p>Only ten words in this short correction notice body.</p></body>" if include_body else ""
    return (
        f"<article><front><article-meta>"
        f"<article-id pub-id-type='doi'>{doi}</article-id>"
        f"<title-group><article-title>Short Notice</article-title></title-group>"
        f"<abstract><p>Abstract text here.</p></abstract>"
        f"</article-meta></front>{body_xml}</article>"
    )


class SearchLoggingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sess = _make_session(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pubmed_ok_preserves_output_and_logs_one_record(self):
        esearch = {"esearchresult": {"idlist": ["111111", "222222"]}}
        esummary = {
            "result": {
                "uids": ["111111", "222222"],
                "111111": {
                    "title": "First study on IFN-β.",
                    "authors": [{"name": "Novak J"}],
                    "pubdate": "2025 Jan",
                    "source": "J Biol",
                    "articleids": [{"idtype": "doi", "value": "10.1000/First"}, {"idtype": "pmc", "value": "PMC9001"}],
                    "pubtype": ["Journal Article"],
                },
                "222222": {
                    "title": "Retracted claim.",
                    "authors": [{"name": "Smith A"}],
                    "pubdate": "2024 Mar",
                    "source": "Bad J",
                    "articleids": [{"idtype": "doi", "value": "10.1000/Retr"}],
                    "pubtype": ["Journal Article", "Retracted Publication"],
                },
            }
        }
        with mock.patch.object(search, "fetch_json", side_effect=[esearch, esummary]):
            code, out, err = _run_main(search.main, ["pubmed", "IFN beta", "--max", "10", "--session", self.sess])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("Found 2 results (pubmed; query: IFN beta)", out)
        self.assertIn("[1] First study on IFN-β.", out)
        self.assertIn("[2] Retracted claim.  ** RETRACTED **", out)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["schema"], 1)
        self.assertEqual(r["tool"], "search")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["session_source"], "arg")
        self.assertEqual(r["db"], "pubmed")
        self.assertEqual(r["query"], "IFN beta")
        self.assertEqual(r["max"], 10)
        self.assertFalse(r["preprints"])
        self.assertEqual(r["result_count"], 2)
        self.assertEqual(r["retracted_count"], 1)
        self.assertEqual(r["oa_count"], 1)
        self.assertEqual(r["returned_dois"], ["10.1000/first", "10.1000/retr"])
        self.assertEqual(r["returned_pmids"], ["111111", "222222"])
        self.assertEqual(r["returned_pmcids"], ["PMC9001"])
        self.assertEqual(r["warnings"], [])
        self.assertIsNone(r["error"])

    def test_europepmc_and_openalex_ok_and_preprints(self):
        epmc_payload = {
            "hitCount": 1,
            "resultList": {
                "result": [
                    {
                        "title": "Preprint result",
                        "authorString": "Doe J, Roe M",
                        "pubYear": "2026",
                        "source": "PPR",
                        "doi": "10.1101/2026.01.01.000001",
                        "pmid": "",
                        "pmcid": "PMC777",
                        "isOpenAccess": "Y",
                        "pubTypeList": {"pubType": ["Preprint"]},
                    }
                ]
            },
        }
        oa_payload = {
            "results": [
                {
                    "display_name": "OpenAlex work",
                    "publication_year": 2025,
                    "doi": "https://doi.org/10.5555/OA.1",
                    "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/333333", "pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC888"},
                    "authorships": [{"author": None}],  # verifies null-safe parsing
                    "primary_location": {"source": None},
                    "open_access": {"is_oa": True, "oa_url": "https://example.org/paper.pdf"},
                    "best_oa_location": {"pdf_url": "https://example.org/paper.pdf", "version": "acceptedVersion"},
                    "is_retracted": False,
                    "type": "article",
                }
            ]
        }
        with mock.patch.object(search, "fetch_json", return_value=epmc_payload):
            code1, out1, _ = _run_main(search.main, ["europepmc", "sperm RNA", "--preprints", "--session", self.sess])
        with mock.patch.object(search, "fetch_json", return_value=oa_payload):
            code2, out2, _ = _run_main(search.main, ["openalex", "sperm RNA", "--session", self.sess])
        self.assertEqual((code1, code2), (0, 0))
        self.assertIn("Found 1 results (europepmc; query: sperm RNA)", out1)
        self.assertIn("acceptedVersion; may differ from the published version", out2)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 2)
        self.assertEqual(recs[0]["status"], "ok")
        self.assertTrue(recs[0]["preprints"])
        self.assertEqual(recs[0]["returned_pmcids"], ["PMC777"])
        self.assertEqual(recs[1]["status"], "ok")
        self.assertEqual(recs[1]["returned_dois"], ["10.5555/oa.1"])
        self.assertEqual(recs[1]["returned_pmids"], ["333333"])
        self.assertEqual(recs[1]["returned_pmcids"], ["PMC888"])

    def test_zero_results_vs_failed_search(self):
        with mock.patch.object(search, "fetch_json", return_value={"esearchresult": {"idlist": []}}):
            c_pm, out_pm, _ = _run_main(search.main, ["pubmed", "nothing_matches", "--session", self.sess])
        with mock.patch.object(search, "fetch_json", return_value={"hitCount": 0, "resultList": {"result": []}}):
            c_ep, out_ep, _ = _run_main(search.main, ["europepmc", "nothing_matches", "--session", self.sess])
        with mock.patch.object(search, "fetch_json", return_value={"results": []}):
            c_oa, out_oa, _ = _run_main(search.main, ["openalex", "nothing_matches", "--session", self.sess])
        with mock.patch.object(search, "fetch_json", side_effect=_http.FetchError("HTTP 503")):
            c_fail, out_fail, _ = _run_main(search.main, ["openalex", "rate_limited", "--session", self.sess])

        self.assertEqual((c_pm, c_ep, c_oa, c_fail), (0, 0, 0, 2))
        self.assertIn("Found 0 results (pubmed;", out_pm)
        self.assertIn("Found 0 results (europepmc;", out_ep)
        self.assertIn("Found 0 results (openalex;", out_oa)
        self.assertIn("SEARCH FAILED: openalex: HTTP 503", out_fail)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual([r["status"] for r in recs], ["zero_results", "zero_results", "zero_results", "failed"])
        self.assertEqual([r["result_count"] for r in recs], [0, 0, 0, None])
        self.assertIsNone(recs[0]["error"])
        self.assertEqual(recs[3]["error"], "HTTP 503")

    def test_malformed_responses_logged_as_malformed_not_zero(self):
        cases = [
            ("pubmed", _http.FetchError("server did not return valid JSON (Expecting value)")),
            ("pubmed", ["not", "a", "dict"]),
            ("pubmed", {"unexpected": 1}),
            ("europepmc", {"hitCount": 5, "resultList": {}}),
            ("europepmc", {"resultList": {"result": ["not-an-object"]}}),
            ("openalex", {"meta": {"count": 1}}),
            ("openalex", {"results": "not-a-list"}),
        ]
        for db, payload in cases:
            eff = payload if isinstance(payload, Exception) else None
            kwargs = {"side_effect": eff} if eff else {"return_value": payload}
            with mock.patch.object(search, "fetch_json", **kwargs):
                code, out, _ = _run_main(search.main, [db, "q", "--session", self.sess])
            self.assertEqual(code, 2, msg=f"case {db} {payload!r}")
            self.assertIn(f"SEARCH FAILED: {db}:", out)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), len(cases))
        for r in recs:
            self.assertEqual(r["status"], "malformed")
            self.assertEqual(r["exit_code"], 2)
            self.assertIsNone(r["result_count"])
            self.assertTrue(r["error"])

    def test_warnings_for_partial_esummary_and_unused_preprints_flag(self):
        esearch = {"esearchresult": {"idlist": ["111", "222"]}}
        esummary = {
            "result": {
                "111": {
                    "title": "Only one returned",
                    "authors": [{"name": "Kim B"}],
                    "pubdate": "2026",
                    "source": "J Test",
                    "articleids": [],
                    "pubtype": ["Journal Article"],
                }
            }
        }
        with mock.patch.object(search, "fetch_json", side_effect=[esearch, esummary]):
            code, out, _ = _run_main(search.main, ["pubmed", "q", "--preprints", "--session", self.sess])
        self.assertEqual(code, 0)
        self.assertIn("Found 1 results (pubmed; query: q)", out)
        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["status"], "ok")
        self.assertEqual(len(recs[0]["warnings"]), 2)
        self.assertTrue(any("omitted" in w for w in recs[0]["warnings"]))
        self.assertTrue(any("--preprints" in w for w in recs[0]["warnings"]))

    def test_unicode_and_embedded_newline_query_stays_single_jsonl_line(self):
        q = "IFN-β\nsperm RNA řád"
        with mock.patch.object(search, "fetch_json", return_value={"results": []}):
            code, _, _ = _run_main(search.main, ["openalex", q, "--session", self.sess])
        self.assertEqual(code, 0)
        log_path = os.path.join(self.sess, _tool_log.LOG_FILENAME)
        with open(log_path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 1)
        obj = json.loads(lines[0])
        self.assertEqual(obj["query"], q)
        self.assertEqual(obj["status"], "zero_results")

    def test_pubmed_all_esummary_entries_error_is_malformed(self):
        esearch = {"esearchresult": {"idlist": ["111"]}}
        esummary = {"result": {"111": {"error": "cannot get document summary"}}}
        with mock.patch.object(search, "fetch_json", side_effect=[esearch, esummary]):
            code, out, _ = _run_main(search.main, ["pubmed", "q", "--session", self.sess])
        self.assertEqual(code, 2)
        self.assertIn("SEARCH FAILED: pubmed:", out)
        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["status"], "malformed")
        self.assertIsNone(recs[0]["result_count"])

    def test_no_session_flag_never_writes_global_or_active_log(self):
        # Put an ACTIVE file pointing to self.sess to confirm search.py never reads it.
        with open(os.path.join(self.tmp.name, "ACTIVE"), "w", encoding="utf-8") as f:
            f.write(os.path.basename(self.sess) + "\n")
        with mock.patch.object(search, "fetch_json", return_value={"results": []}):
            code, out, err = _run_main(search.main, ["openalex", "no session"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("Found 0 results", out)
        self.assertFalse(os.path.exists(os.path.join(self.sess, _tool_log.LOG_FILENAME)))
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, _tool_log.LOG_FILENAME)))


class FulltextLoggingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sess = _make_session(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pmc_fallback_retains_origin_and_checks_access(self):
        out_dir = os.path.join(self.sess, "papers", "for")
        licence = "https://creativecommons.org/licenses/by/4.0/"
        meta = ("<article-meta><article-id pub-id-type='pmcid'>PMC71</article-id>"
                "<permissions><license><license_ref xmlns='urn:ali'>" + licence +
                "</license_ref></license></permissions>")
        xml = '<pmc-articleset>' + _long_body_xml().replace('<article-meta>', meta) + '</pmc-articleset>'
        for reply in [xml.replace("PMC71", "PMC72"), xml.replace(licence, ""), "<error/>", ""]:
            with mock.patch.object(fulltext, "fetch", side_effect=[_http.FetchError("HTTP 500"),reply]):
                code, _, _ = _run_main(fulltext.main, ["PMC71", "--out", out_dir])
            self.assertEqual(code,3)
            self.assertFalse(os.path.exists(os.path.join(out_dir,'PMC71.txt')))
        with mock.patch.object(fulltext, "fetch", side_effect=[_http.FetchError("HTTP 500"),xml]):
            code, out, _ = _run_main(fulltext.main, ["PMC71", "--out", out_dir])
        self.assertEqual(code,0)
        self.assertIn('Europe PMC HTTP 500',out)
        last = _tool_log.read_records(self.sess)[-1]
        self.assertEqual(last["provider"], "PubMed Central")
        self.assertEqual(last["primary_error"], "HTTP 500")
        self.assertEqual(last["licence"], licence)
        self.assertEqual(last["status"], "ok")
        from audit import tools
        self.assertIn("PubMed Central fallback · ok", tools(self.sess)[1][-1])

    def test_fulltext_ok_infers_session_from_papers_stance(self):
        out_dir = os.path.join(self.sess, "papers", "independent")
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code, out, err = _run_main(fulltext.main, ["1234567", "--out", out_dir])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("SAVED ", out)
        self.assertNotIn("WARNING:", out)
        saved_txt = os.path.join(out_dir, "PMC1234567.txt")
        self.assertTrue(os.path.isfile(saved_txt))
        with open(saved_txt, encoding="utf-8") as f:
            txt = f.read()
        self.assertIn("Main finding 12:", txt)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["tool"], "fulltext")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual(r["session_source"], "inferred")
        self.assertEqual(r["pmcid"], "PMC1234567")
        self.assertEqual(r["out_dir"], "papers/independent")
        self.assertEqual(r["saved_path"], "papers/independent/PMC1234567.txt")
        self.assertEqual(r["doi"], "10.1000/example.1")
        self.assertTrue(r["has_body"])
        self.assertGreaterEqual(r["body_words"], 130)
        self.assertEqual(r["warnings"], [])
        self.assertIsNone(r["error"])

    def test_short_body_and_missing_body_warnings(self):
        out_dir = os.path.join(self.sess, "papers", "for")
        with mock.patch.object(fulltext, "fetch", return_value=_short_body_xml(include_body=True)):
            c1, o1, _ = _run_main(fulltext.main, ["PMC111", "--out", out_dir, "--session", self.sess])
        with mock.patch.object(fulltext, "fetch", return_value=_short_body_xml(include_body=False)):
            c2, o2, _ = _run_main(fulltext.main, ["PMC222", "--out", out_dir, "--session", self.sess])
        self.assertEqual((c1, c2), (0, 0))
        self.assertIn("WARNING: only ", o1)
        self.assertIn("no body in the open XML", o2)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual([r["status"] for r in recs], ["short_body", "short_body"])
        self.assertEqual(recs[0]["session_source"], "arg")
        self.assertTrue(recs[0]["has_body"])
        self.assertFalse(recs[1]["has_body"])
        self.assertEqual(recs[1]["body_words"], 0)
        self.assertTrue(recs[0]["warnings"])
        self.assertTrue(any("no body in open XML" in w for w in recs[1]["warnings"]))

    def test_404_vs_server_failure_vs_malformed_xml(self):
        out_dir = os.path.join(self.sess, "papers", "against")
        with mock.patch.object(fulltext, "fetch", side_effect=_http.FetchError("not found (HTTP 404)")):
            c404, o404, _ = _run_main(fulltext.main, ["PMC404", "--out", out_dir])
        with mock.patch.object(fulltext, "fetch", side_effect=_http.FetchError("HTTP 503")):
            c503, o503, _ = _run_main(fulltext.main, ["PMC503", "--out", out_dir])
        with mock.patch.object(fulltext, "fetch", return_value="<article><unclosed>"):
            cbad, obad, _ = _run_main(fulltext.main, ["PMC901", "--out", out_dir])
        with mock.patch.object(fulltext, "fetch", return_value="<html><body>502 Bad Gateway</body></html>"):
            chtml, ohtml, _ = _run_main(fulltext.main, ["PMC902", "--out", out_dir])
        with mock.patch.object(fulltext, "fetch", return_value="<error>bad request</error>"):
            cerr, oerr, _ = _run_main(fulltext.main, ["PMC904", "--out", out_dir])
        with mock.patch.object(fulltext, "fetch", return_value="   "):
            cemp, oemp, _ = _run_main(fulltext.main, ["PMC903", "--out", out_dir])

        self.assertEqual((c404, c503, cbad, chtml, cerr, cemp), (3, 3, 3, 3, 3, 3))
        self.assertIn("NO OPEN FULL TEXT: PMC404", o404)
        self.assertIn("embargoed or outside the open-access subset", o404)
        self.assertIn("server problem", o503)
        self.assertIn("FULL TEXT UNREADABLE: PMC901", obad)
        self.assertIn("FULL TEXT UNREADABLE: PMC902", ohtml)
        self.assertIn("FULL TEXT UNREADABLE: PMC904", oerr)
        self.assertIn("FULL TEXT UNREADABLE: PMC903", oemp)

        recs = _tool_log.read_records(self.sess)
        self.assertEqual([r["status"] for r in recs],
                         ["no_open_fulltext", "failed", "malformed", "malformed", "malformed", "malformed"])
        for r in recs:
            self.assertEqual(r["exit_code"], 3)
            self.assertIsNone(r["saved_path"])
            self.assertIsNone(r["words"])
            self.assertTrue(r["error"])

    def test_safe_inference_boundaries_and_symlink_protection(self):
        # 1. Plain directory without session markers: must NOT infer or create a log.
        plain_out = os.path.join(self.tmp.name, "not-a-session", "papers", "for")
        os.makedirs(plain_out, exist_ok=True)
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code, _, _ = _run_main(fulltext.main, ["PMC1", "--out", plain_out])
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "not-a-session", _tool_log.LOG_FILENAME)))

        # 2. Nested too deep inside a real session: must NOT infer.
        deep_out = os.path.join(self.sess, "papers", "for", "nested")
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code, _, _ = _run_main(fulltext.main, ["PMC2", "--out", deep_out])
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.sess, _tool_log.LOG_FILENAME)))

        # 3. Symlink from session A's papers/link -> session B: must NOT infer into session A or B.
        sess_b = _make_session(self.tmp.name, name="2026-12-31-other")
        link_out = os.path.join(self.sess, "papers", "escape")
        os.symlink(os.path.join(sess_b, "papers", "for"), link_out)
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code, _, _ = _run_main(fulltext.main, ["PMC3", "--out", link_out])
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.sess, _tool_log.LOG_FILENAME)))
        self.assertFalse(os.path.exists(os.path.join(sess_b, _tool_log.LOG_FILENAME)))

        # 4. Bare <session>/papers/ with trailing slash safely infers session.
        bare_papers = os.path.join(self.sess, "papers") + os.sep
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code_bare, _, _ = _run_main(fulltext.main, ["PMC30", "--out", bare_papers])
        self.assertEqual(code_bare, 0)
        recs_bare = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs_bare), 1)
        self.assertEqual(recs_bare[0]["session_source"], "inferred")
        self.assertEqual(recs_bare[0]["out_dir"], "papers")
        self.assertEqual(recs_bare[0]["saved_path"], "papers/PMC30.txt")

        # 5. Explicit --session with --out outside session warns and avoids leaking host path.
        ext_out = os.path.join(self.tmp.name, "external-dir")
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code, _, _ = _run_main(fulltext.main, ["PMC4", "--out", ext_out, "--session", self.sess])
        self.assertEqual(code, 0)
        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 2)
        self.assertIsNone(recs[1]["out_dir"])
        self.assertIsNone(recs[1]["saved_path"])
        self.assertIn("output directory is outside the session folder", recs[1]["warnings"])

    def test_write_failure_on_output_file_logs_failed(self):
        # Place a regular file where --out directory should be so makedirs/write fails.
        blocker = os.path.join(self.sess, "papers", "blocked")
        with open(blocker, "w", encoding="utf-8") as f:
            f.write("not a dir")
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code, out, _ = _run_main(fulltext.main, ["PMC55", "--out", blocker, "--session", self.sess])
        self.assertEqual(code, 3)
        self.assertIn("FULL TEXT SAVE FAILED: PMC55", out)
        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["status"], "failed")
        self.assertIsNone(recs[0]["saved_path"])


class LogFailureAndIsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sess = _make_session(self.tmp.name)

    def tearDown(self):
        # Restore permissions before cleanup if a test made a directory read-only.
        for dirpath, dirnames, filenames in os.walk(self.tmp.name):
            for name in dirnames:
                p = os.path.join(dirpath, name)
                if not os.path.islink(p):
                    os.chmod(p, 0o755)
            for name in filenames:
                p = os.path.join(dirpath, name)
                if not os.path.islink(p):
                    os.chmod(p, 0o644)
        self.tmp.cleanup()

    def test_missing_or_non_dir_session_fails_visibly_without_network(self):
        missing = os.path.join(self.tmp.name, "does-not-exist")
        not_dir = os.path.join(self.sess, "status.md")
        with mock.patch.object(search, "fetch_json", side_effect=AssertionError("network must not run")):
            c1, _, e1 = _run_main(search.main, ["pubmed", "q", "--session", missing])
            c2, _, e2 = _run_main(search.main, ["pubmed", "q", "--session", not_dir])
            c_empty, _, e_empty = _run_main(search.main, ["pubmed", "q", "--session", ""])
        with mock.patch.object(fulltext, "fetch", side_effect=AssertionError("network must not run")):
            c3, _, e3 = _run_main(fulltext.main, ["PMC1", "--out", os.path.join(self.sess, "papers", "for"), "--session", missing])
        self.assertEqual((c1, c2, c_empty, c3), (4, 4, 4, 4))
        for err in (e1, e2, e_empty, e3):
            self.assertIn("TOOL LOG FAILED:", err)

    def test_unwritable_or_symlink_log_fails_visibly(self):
        # Directory in place of tool-log.jsonl
        log_path = os.path.join(self.sess, _tool_log.LOG_FILENAME)
        os.mkdir(log_path)
        with mock.patch.object(search, "fetch_json", return_value={"results": []}):
            code, _, err = _run_main(search.main, ["openalex", "q", "--session", self.sess])
        self.assertEqual(code, 4)
        self.assertIn("TOOL LOG FAILED:", err)
        os.rmdir(log_path)

        # Symlink in place of tool-log.jsonl (must refuse to follow into another session)
        sess_b = _make_session(self.tmp.name, name="2026-12-31-b")
        target_b = os.path.join(sess_b, _tool_log.LOG_FILENAME)
        os.symlink(target_b, log_path)
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            code2, _, err2 = _run_main(fulltext.main, ["PMC9", "--out", os.path.join(self.sess, "papers", "for")])
        self.assertEqual(code2, 4)
        self.assertIn("TOOL LOG FAILED:", err2)
        self.assertFalse(os.path.exists(target_b))
        os.unlink(log_path)

        # Read-only log file (skip only if running as root, where chmod 0444 stays writable)
        if os.geteuid() != 0:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("")
            os.chmod(log_path, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            with mock.patch.object(search, "fetch_json", return_value={"results": []}):
                code3, _, err3 = _run_main(search.main, ["openalex", "q", "--session", self.sess])
            self.assertEqual(code3, 4)
            self.assertIn("TOOL LOG FAILED:", err3)

    def test_sessions_stay_strictly_isolated(self):
        sess_a = _make_session(self.tmp.name, name="2026-12-31-alpha")
        sess_b = _make_session(self.tmp.name, name="2026-12-31-beta")
        with mock.patch.object(search, "fetch_json", return_value={"results": []}):
            _run_main(search.main, ["openalex", "alpha query", "--session", sess_a])
        with mock.patch.object(fulltext, "fetch", return_value=_long_body_xml()):
            _run_main(fulltext.main, ["PMC77", "--out", os.path.join(sess_b, "papers", "for")])
        recs_a = _tool_log.read_records(sess_a)
        recs_b = _tool_log.read_records(sess_b)
        self.assertEqual(len(recs_a), 1)
        self.assertEqual(recs_a[0]["query"], "alpha query")
        self.assertEqual(len(recs_b), 1)
        self.assertEqual(recs_b[0]["pmcid"], "PMC77")


class ConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sess = _make_session(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_multiprocess_concurrent_appends_stay_intact(self):
        n_workers = 8
        per_worker = 25
        # Include Unicode and a >5KB payload per line to stress pipe/buffer boundaries.
        worker_code = (
            "import sys\n"
            f"sys.path.insert(0, {PRIMARY_DIR!r})\n"
            "import _tool_log\n"
            "sess, wid, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])\n"
            "pad = 'αβγ-' * 1200\n"
            "for seq in range(count):\n"
            "    _tool_log.append_record(sess, {\n"
            "        'schema': 1, 'ts': _tool_log.utc_now(), 'tool': 'search',\n"
            "        'status': 'ok', 'exit_code': 0, 'duration_ms': 1,\n"
            "        'session_source': 'arg', 'worker': wid, 'seq': seq, 'pad': pad,\n"
            "    })\n"
        )
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        procs = [
            subprocess.Popen(
                [sys.executable, "-B", "-c", worker_code, self.sess, str(w), str(per_worker)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )
            for w in range(n_workers)
        ]
        for p in procs:
            out, err = p.communicate(timeout=30)
            self.assertEqual(p.returncode, 0, msg=f"worker failed: {out} {err}")

        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), n_workers * per_worker)
        seen = {(r["worker"], r["seq"]) for r in recs}
        expected = {(w, s) for w in range(n_workers) for s in range(per_worker)}
        self.assertEqual(seen, expected)

    def test_concurrent_cli_search_and_fulltext_subprocesses_offline(self):
        # Run search.py and fulltext.py in parallel OS processes with offline mocked fetchers.
        runner = (
            "import sys\n"
            "from unittest import mock\n"
            f"sys.path.insert(0, {PRIMARY_DIR!r})\n"
            "mode, sess, idx = sys.argv[1], sys.argv[2], sys.argv[3]\n"
            "if mode == 'search':\n"
            "    import search\n"
            "    with mock.patch.object(search, 'fetch_json', return_value={'results': []}):\n"
            "        search.main(['openalex', f'q-{idx}', '--session', sess])\n"
            "else:\n"
            "    import fulltext, os\n"
            "    xml = '<article><front><article-meta><article-id pub-id-type=\"doi\">10.1/x</article-id>"
            "<title-group><article-title>T</article-title></title-group></article-meta></front>"
            "<body><p>' + ' '.join(f'w{i}' for i in range(120)) + '</p></body></article>'\n"
            "    with mock.patch.object(fulltext, 'fetch', return_value=xml):\n"
            "        fulltext.main([f'PMC{idx}', '--out', os.path.join(sess, 'papers', 'for')])\n"
        )
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        jobs = [("search", str(i)) for i in range(6)] + [("fulltext", str(100 + i)) for i in range(6)]
        procs = [
            subprocess.Popen(
                [sys.executable, "-B", "-c", runner, mode, self.sess, idx],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )
            for mode, idx in jobs
        ]
        for p in procs:
            out, err = p.communicate(timeout=30)
            self.assertEqual(p.returncode, 0, msg=f"cli worker failed: {out} {err}")

        recs = _tool_log.read_records(self.sess)
        self.assertEqual(len(recs), 12)
        self.assertEqual(sorted(r["query"] for r in recs if r["tool"] == "search"), [f"q-{i}" for i in range(6)])
        self.assertEqual(sorted(r["pmcid"] for r in recs if r["tool"] == "fulltext"), [f"PMC{100 + i}" for i in range(6)])


if __name__ == "__main__":
    unittest.main()
