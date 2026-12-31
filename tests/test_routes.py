"""Offline release checks. Everything, including individual sessions, lives in a temporary copy."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))

from audit import tools, current_report, evidence_issues
from _md import refcheck_rows
from check_refs import parse_lines
from build_start import asset
from open_threads import threads, answers
from review import reading, source_packet, inputs, fields, original, prepare, record

QUESTION = 'How do urban trees relate to temperatures on residential streets?'
BRIEF = [QUESTION, 'My private opinion <script>bad()</script>. Confidence 92%.',
         'Two studies using the same measurements would change my mind.',
         'Anchor paper ABC, which I think independently replicates the first.', 'A planning meeting', 'Thermometry']
READING = """## Framing
Specify temperature and location.
## Alternatives
Air and roads might differ.
## Discriminator
Measure both at once.
## Search
No literature access. Search for urban thermometry."""
EVIDENCE = """## Evidence
| ID | Citation | DOI / PMID | Read as | System | Evidence type | What it shows | Quote, with location | Independent unit and n | Cohort or dataset | Overlap and location |
|---|---|---|---|---|---|---|---|---|---|---|
| E-S1 | Toy A | DOI 10.9999/example | full text | city | observation | Same rows | “streets had been surveyed twice” (Methods) | 42 pairs | X | PARTIAL · Methods |
| E-S2 | Toy B | DOI 10.9999/second | abstract only | city | observation | Reuse | no quote | 42 pairs | X | UNKNOWN |
## Observations
Possible reuse.
## Limits
One abstract only.
"""
REPORT = """## Verdicts
| # | Claim | Evidence cited | Check performed | Verdict | Where | Context fit | Design and causal limits | Independent evidence | Human review |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Observational | E-S1 | citation | VERIFIED | Methods | city | association | Same stations | Unknown |
## Summary
One verified for fit.
"""
QUERY = """## Query log
| # | query as typed | database | why these terms | result |
|---|---|---|---|---|
| 1 | urban trees | Europe PMC | field | 0 |
| 2 | urban trees | PubMed | field | FAILED |
## Evidence
"""


def write(path, value):
    path.write_text(value, encoding='utf-8')


class Session(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for directory in ['roles', 'scripts', 'templates']:
            shutil.copytree(ROOT/directory, self.root/directory)
        self.new('challenge')

    def cmd(self, name, *args, fail=False):
        result = subprocess.run([sys.executable, '-B', 'scripts/'+name+'.py', *args], cwd=self.root,
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(bool(result.returncode), fail, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def new(self, route):
        self.cmd('new_session', route, *(['--challenge'] if route=='challenge' else []))
        self.s = self.root/'sessions'/(self.root/'sessions/ACTIVE').read_text().strip()

    def brief(self, values=BRIEF, question_only=False):
        parts=(self.s/'brief.md').read_text().splitlines()
        for i,line in enumerate(parts):
            if line.startswith('## '):
                parts[i] += '\n\n'+values[int(line[3])-1]+'\n'
        write(self.s/'brief.md','\n'.join(parts))
        self.cmd('seal', self.s, 'brief.md', *(['--question-only'] if question_only else []))

    def ready(self):
        self.brief()
        self.cmd('review', 'prepare', self.s)
        write(self.s/'independent.md', READING)
        self.cmd('review','record',self.s,'--route','fresh','--source','Offline fixture')

    def test_browser_inputs_are_current(self):
        self.assertEqual(asset(),(ROOT/'docs/inputs.js').read_text(encoding='utf-8'))

    def test_scope_and_hunch_separated(self):
        for route in ['challenge','full']:
            if route=='full':
                self.new('full')
            self.brief()
            packet=inputs(self.s)
            self.assertEqual(packet['investigator.txt'],(ROOT/'roles/investigator.md').read_text().strip()+'\n'+QUESTION+'\n')
            for secret in BRIEF[1:]:
                self.assertNotIn(secret,packet['investigator.txt'])
            self.assertNotIn('private opinion',packet['case.md'])
            self.assertNotIn('92%',packet['case.md'])
            if route=='challenge':
                self.assertNotIn('Your hypotheses',packet['case.md'])
                self.assertIn('reconsider',packet['case.md'])
            self.assertIn('92%', original(self.s))

    def test_missing_and_changed_seal(self):
        with self.assertRaises(ValueError): prepare(self.s)
        self.brief()
        write(self.s/'brief.md', 'changed')
        with self.assertRaises(ValueError): prepare(self.s)

    def test_question_guard(self):
        self.brief(['I think my hypothesis is correct. Why?']+BRIEF[1:])
        with self.assertRaises(ValueError): prepare(self.s)
        with self.assertRaises(ValueError): fields('## 1 · Question\nSecret\n## 3 · Test\n')

    def test_missing_or_changed_first_reading(self):
        self.ready()
        self.assertEqual(reading(self.s)[1], 'fresh')
        with self.assertRaises(FileExistsError): record(self.s,'fresh','second')
        write(self.s/'independent.md','edited')
        self.assertEqual(reading(self.s)[1],'invalid')
        self.assertIn('record changed', self.cmd('dashboard',self.s))

    def test_incomplete_or_late(self):
        self.brief()
        prepare(self.s)
        write(self.s/'independent.md',READING.replace('Specify temperature and location.', ''))
        with self.assertRaises(ValueError): record(self.s,'fresh','demo')
        write(self.s/'independent.md',READING)
        write(self.s/'analyst.md','earlier')
        with self.assertRaises(ValueError): record(self.s,'fresh','demo')
        record(self.s,'shared','already exposed')
        self.assertEqual(reading(self.s)[1],'shared')

    def test_sources_no_stance_or_notes(self):
        self.ready()
        write(self.s/'my-papers.txt', '10.9999/EXAMPLE\nPMID 12345678\n10.9999/second my note\n')
        text=source_packet(self.s)
        self.assertIn('10.9999/example',text)
        self.assertIn('12345678',text)
        self.assertNotIn('10.9999/second',text)
        self.assertNotIn('my note',text)
        self.assertNotIn('92%',text)
        self.assertNotIn('Anchor paper ABC',text)
        self.assertIn(QUESTION,text)

    def test_full_and_comparison(self):
        self.new('full')
        self.cmd('status',self.s,'--step','1','--round','0','--last','question','--next','find',
                 '--waiting','none','--mode','agents-first')
        self.brief([QUESTION]+['']*5,question_only=True)
        prepare(self.s)
        record(self.s,'skipped','No separate context')
        shutil.copyfile(ROOT/'templates/brief.md',self.s/'brief.md')
        self.brief()
        self.assertEqual(reading(self.s)[1],'skipped')
        self.assertIn('brief v2',original(self.s))
        self.assertIn('No independent reading',self.cmd('review','show',self.s))
        shutil.copyfile(ROOT/'templates/brief.md',self.s/'brief.md')
        self.brief(['How does shade change the colour of the sky?']+BRIEF[1:])
        self.assertEqual(reading(self.s)[1], 'invalid')

    def test_source_rows_must_match_requested_ids(self):
        self.ready()
        write(self.s/'my-papers.txt', '10.9999/example\n10.9999/second\n')
        source_packet(self.s)
        path=self.s/'evidence-sources.md'
        write(path,EVIDENCE)
        self.assertFalse(evidence_issues(self.s))
        write(path, EVIDENCE.replace('10.9999/second','10.9999/other').replace('UNKNOWN','SINGLE')+
              'The missing paper 10.9999/second is mentioned here.')
        for result in [self.cmd('check_role','source-reader',path,fail=True),self.cmd('dashboard',self.s)]:
            self.assertIn('Missing source row for DOI 10.9999/second',result)
            self.assertIn('overlap check',result)
        self.cmd('handoff',self.s)
        self.assertIn('Missing source row',(self.s/'handoff.md').read_text())
        write(path,EVIDENCE.replace('E-S2','E-S1'))
        self.assertIn('Duplicate evidence ID',str(evidence_issues(self.s)))

    def test_later_flag_reaches_handoff(self):
        table='| Identifier | Resolves to | Flags |\n|---|---|---|\n| 10.9999/example | City streets | ok |\n'
        write(self.s/'refcheck-mine.md',table)
        write(self.s/'refcheck-evidence-r1.md',table.replace('ok','RETRACTED'))
        write(self.s/'refcheck-evidence-r2.md',table)
        self.assertEqual(len(refcheck_rows(self.s)),1)
        self.assertIn('RETRACTED',refcheck_rows(self.s)[0][3])
        self.cmd('handoff',self.s)
        self.assertIn('RETRACTED',(self.s/'handoff.md').read_text())

    def test_open_reopen_missing_reason_and_ranges(self):
        write(self.s/'analyst.md','## 6 · Premises to check\n- One\n- Two\n- Three\n')
        p=self.s/'decisions.md'
        head=p.read_text()
        write(p,head+'| 1 | now | T-P1 to T-P3 | checked | E-F1 | — |\n')
        self.assertEqual(len(answers(self.s)),3)
        write(p,p.read_text()+'| 2 | now | T-P2 | leave open | check T-P1 later | — |\n'
              +'| 3 | now | T-P3 | not relevant | | — |\n')
        self.assertEqual(list(answers(self.s)),['T-P1'])
        self.assertIn('2 open',self.cmd('open_threads',self.s))
        self.cmd('handoff',self.s)
        self.assertIn('leave open',(self.s/'handoff.md').read_text())

    def test_unrelated_mentions_do_not_close(self):
        write(self.s/'decisions.md',(self.s/'decisions.md').read_text()+
              '| 1 | now | converge | checked | T-P2 is still open | no |\n')
        self.assertFalse(answers(self.s))

    def test_quote_retains_identity_after_removal(self):
        headers='| Evidence | From | Saved | Quote | Result |\n|---|---|---|---|---|\n'
        row1='| E-F1 | a | - | water | NOT FOUND |\n'
        row2='| E-F2 | b | - | ice | JOINED |\n'
        write(self.s/'quotecheck.md',headers+row1+row2)
        self.cmd('open_threads',self.s)
        write(self.s/'quotecheck.md',headers+row2)
        self.assertEqual(threads(str(self.s))[0][0],'T-Q2')

    def test_paper_identifiers_are_scoped(self):
        self.assertEqual(parse_lines(['12345678', '10.9999/pmid12345678']),
                         [('', '12345678', ''), ('10.9999/pmid12345678', '', '')])
        write(self.s/'evidence-sources.md', EVIDENCE.replace('Same rows','Differs from 10.9999/another'))
        write(self.s/'papers/mine/another.txt','DOI: 10.9999/another\nThe streets had been surveyed twice.')
        self.assertIn('1 not checkable', self.cmd('check_quotes', self.s))
        self.assertIn('No unique saved text to check quotes', self.cmd('dashboard', self.s))

    def test_pmid_and_mismatched_citations(self):
        write(self.s/'papers/mine/abc.txt','PMID: 12345678\n\nThe streets had been surveyed twice.')
        write(self.s/'papers/mine/def.txt','DOI: 10.9999/example\n\nOther paper.')
        path = self.s/'evidence-sources.md'
        write(path,EVIDENCE.replace('DOI 10.9999/example','PMID 12345678'))
        self.assertIn('1 found as quoted',self.cmd('check_quotes',self.s))
        write(path,EVIDENCE.replace('DOI 10.9999/example','DOI 10.9999/example · PMID 12345678'))
        self.assertIn('1 not checkable',self.cmd('check_quotes',self.s))
        self.assertIn('different saved papers',(self.s/'quotecheck.md').read_text())

    def test_confidence_interval_in_question_is_not_a_hunch(self):
        self.brief(['How wide are the confidence intervals in these studies?']+BRIEF[1:])
        prepare(self.s)
        self.assertIn('confidence intervals', (self.s/'investigator.txt').read_text())

    def test_overlap_needs_a_location(self):
        write(self.s/'evidence-sources.md', EVIDENCE.replace('PARTIAL · Methods','SINGLE').replace('UNKNOWN','SEPARATE maybe'))
        self.assertIn('2 overlap checks',self.cmd('open_threads',self.s))
        write(self.s/'evidence-sources.md', EVIDENCE.replace('PARTIAL · Methods','SEPARATE · Methods §1').replace('UNKNOWN','SEPARATE Table 2'))
        self.assertIn('0 overlap checks',self.cmd('open_threads',self.s))

    def test_overlapping_evidence_reaches_second_reader(self):
        self.ready()
        write(self.s/'my-papers.txt','10.9999/example\n10.9999/second\n')
        source_packet(self.s)
        write(self.s/'evidence-sources.md', EVIDENCE)
        self.cmd('check_role','source-reader',self.s/'evidence-sources.md')
        write(self.s/'papers/mine/example.txt','DOI: 10.9999/example\nThe streets had been surveyed twice already.')
        self.assertIn('1 found as quoted',self.cmd('check_quotes',self.s))
        self.assertIn('2 overlap checks',self.cmd('open_threads',self.s))
        write(self.s/'decisions.md',(self.s/'decisions.md').read_text()+
              '| 1 | now | T-O1 | checked | E-S1 | — |\n| 2 | now | T-O2 | leave open | Methods missing | — |\n')
        write(self.s/'scope.md','Supplied papers only.')
        write(self.s/'comparison.md','Do not count twice.\n## Open questions\n- Were there other data?\n')
        write(self.s/'defence.md','I would reduce confidence.')
        write(self.s/'argument.md','The records are observational in this city [E-S1].')
        self.cmd('seal',self.s,'argument.md')
        write(self.s/'fresh-eyes-v1.md',REPORT)
        self.assertIn('Same stations', self.cmd('verdicts',self.s))
        self.cmd('status',self.s,'--step','close','--stop','converged','--last','one round',
                 '--next','read','--waiting','review','--round','1')
        write(self.s/'critic-round-1.md','## 7 · One question for you\nWhat was reused?')
        self.cmd('handoff',self.s)
        msg=self.cmd('dashboard',self.s)
        self.cmd('learning_log',self.s)
        self.assertNotIn('minimum is 2',msg)
        self.assertNotIn('synthesis (agents-synthesis.md) is missing',msg)
        for file in ('dashboard.html','handoff.md'):
            result = (self.s/file).read_text()
            for item in ('Same stations','T-O2','Methods missing','reduce confidence','other data'):
                self.assertIn(item,result)
        self.assertIn('Toy A',(self.s/'handoff.md').read_text())
        self.assertIn('42 pairs',(self.s/'handoff.md').read_text())
        self.assertIn('Inspect the evidence',(self.s/'dashboard.html').read_text())
        self.assertIn('2 left open',(self.root/'learning/LOG.md').read_text())
        self.assertNotIn('<script>bad()', (self.s/'dashboard.html').read_text())

    def test_prevent_stale_checks(self):
        self.ready()
        write(self.s/'argument.md','This sentence is long enough to seal as an argument.')
        self.cmd('seal',self.s,'argument.md')
        write(self.s/'fresh-eyes-v1.md',REPORT)
        self.assertTrue(current_report(self.s)[0])
        write(self.s/'argument.md','This is a new revision.')
        self.assertFalse(current_report(self.s)[0])
        self.assertIn('NO CURRENT REPORT', self.cmd('verdicts',self.s,fail=True))
        self.cmd('seal',self.s,'argument.md')
        self.cmd('handoff',self.s)
        self.assertNotIn('Same stations',(self.s/'handoff.md').read_text())
        self.assertIn('No Fresh eyes report',(self.s/'handoff.md').read_text())

    def test_full_workflow(self):
        self.new('full')
        self.ready()
        self.cmd('status',self.s,'--step','closed','--stop','converged','--last','done',
                 '--next','one more','--waiting','review','--round','1')
        write(self.s/'critic-round-1.md','review')
        self.cmd('handoff',self.s)
        msg=self.cmd('dashboard',self.s)
        self.assertIn('minimum is 2',msg)
        self.assertIn('synthesis (agents-synthesis.md) is missing',msg)

    def test_search_discrepancies(self):
        write(self.s/'evidence-for.md',QUERY)
        path=self.s/'tool-log.jsonl'
        rows=[dict(schema=1,tool='search',db='europepmc',query='urban trees',status='zero_results',result_count=0),
              dict(schema=1,tool='search',db='pubmed',query='urban trees',status='failed',result_count=None),
              dict(schema=1,tool='fulltext',pmcid='PMC17',status='short_body')]
        write(path,''.join(json.dumps(r)+'\n' for r in rows))
        summary, issues=tools(self.s)
        self.assertIn('1 with zero results',summary)
        self.assertIn('1 failed', summary)
        self.assertEqual(len(issues),2)
        self.assertIn('short body',issues[1])
        write(self.s/'evidence-for.md',QUERY.replace('FAILED','0'))
        self.assertIn('different',str(tools(self.s)[1]))
        self.cmd('handoff',self.s)
        self.assertIn('without matching tool records',(self.s/'handoff.md').read_text())
        write(path,'{')
        self.assertIn('unreadable',tools(self.s)[0])


if __name__=='__main__':
    unittest.main()
