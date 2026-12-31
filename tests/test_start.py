"""Launch in a blank workspace, without a network or any provider credentials."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from start import matched_text
from review import extraction, record_extraction, source_packet
from test_routes import QUESTION, READING, EVIDENCE, REPORT, write


class Start(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='first use č ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.engine = self.root / 'RIE'
        self.home = self.root / 'RIE-work'
        self.sessions = self.home / 'sessions'
        for part in ('roles', 'scripts', 'templates'):
            shutil.copytree(ROOT / part, self.engine / part)
        shutil.copy(ROOT / 'start.py', self.engine)
        # Fail immediately if an ordinary startup ever attempts online work.
        for script in ('search', 'check_refs', 'fulltext'):
            write(self.engine / 'scripts' / (script + '.py'), 'raise AssertionError("Unexpected network call")')

    def cmd(self, *args, fail=False, inside=False):
        result = subprocess.run([sys.executable, '-B', str(self.engine / 'start.py'), *args],
                                cwd=self.engine if inside else self.root,
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(bool(result.returncode), fail, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def start(self):
        msg = self.cmd('challenge')
        self.s = self.sessions / (self.sessions / 'ACTIVE').read_text().strip()
        self.assertIn(str(self.s.resolve() / 'dashboard.html'), msg)
        return msg

    def fill(self):
        self.start()
        self.claim = 'The temperature fell by four degrees.'
        values = [QUESTION, self.claim + ' I am fairly confident.', 'An air temperature record.',
                  'A short public passage only.', '', '']
        brief = self.s / 'brief.md'
        lines = brief.read_text().splitlines()
        for i, line in enumerate(lines):
            if line.startswith('## '):
                lines[i] += '\n\n' + values[int(line[3])-1] + '\n'
        write(brief, '\n'.join(lines))
        write(self.s / 'claim.md', self.claim)
        write(self.s / 'scope.md', 'Passage only.')

    def record(self):
        self.fill()
        self.cmd('brief')
        self.cmd('reading', '--route', 'skipped', '--source', 'No separate context.')

    def compare(self):
        self.record()
        write(self.s / 'source-gap.md', 'Source unavailable.')
        self.cmd('evidence')
        for file in ('reading-notes.md', 'weakest-point.md', 'comparison.md'):
            write(self.s / file, 'A real access gap.')
        self.cmd('compare')
        write(self.s / 'argument.md', 'I cannot confirm this claim from the supplied passage.')
        write(self.s / 'defence.md', 'I have lowered my confidence.')
        self.cmd('argument')

    def test_one_call_ready_in_blank_folder(self):
        msg = self.start()
        self.assertIn('What sentence', msg)
        page = (self.s / 'dashboard.html').read_text()
        self.assertIn('class="ready"', page)
        self.assertIn('What sentence', page)
        self.assertNotIn('Your brief is not written yet.', page)
        self.assertFalse((self.engine / 'sessions').exists())
        self.assertEqual((self.home / '.gitignore').read_text().strip(), '*')
        self.assertFalse((self.s / 'seals.json').exists())
        self.assertEqual((self.s / 'workflow.txt').read_text().strip(), 'challenge')

    def test_two_launch_locations_and_practice(self):
        self.assertIn('#practice', self.cmd('practice'))
        self.assertFalse(self.home.exists())
        self.assertIn('What question', self.cmd('investigate', inside=True))
        self.assertTrue((self.engine / 'RIE-work/sessions/ACTIVE').is_file())
        self.assertIn('workflows/investigate.md', self.cmd('resume', inside=True))
        self.assertIn('Full', self.cmd('brief', inside=True, fail=True))

    def test_repeat_and_resume_do_not_overwrite(self):
        self.fill()
        before = (self.s / 'brief.md').read_bytes()
        self.assertIn('already active', self.cmd('challenge'))
        self.assertIn('already active', self.cmd('investigate'))
        self.assertIn('CHALLENGE.md', self.cmd('resume'))
        self.cmd('challenge', '--new')
        self.assertIn(self.s.name + '-2', self.cmd('list'))
        self.cmd('resume', self.s.name)
        self.assertEqual((self.sessions / 'ACTIVE').read_text().strip(), self.s.name)
        self.assertEqual((self.s / 'brief.md').read_bytes(), before)
        self.cmd('resume', '../', fail=True)

    def test_foreign_folder_and_symlinks(self):
        self.home.mkdir()
        write(self.home / 'private', 'leave intact')
        self.cmd('challenge', fail=True)
        self.assertEqual((self.home / 'private').read_text(), 'leave intact')
        self.assertFalse(self.sessions.exists())
        if sys.platform != 'win32':
            self.home.rename(self.root / 'elsewhere')
            self.home.symlink_to(self.root / 'elsewhere', target_is_directory=True)
            self.cmd('challenge', fail=True)
            self.assertFalse(self.sessions.exists())

    def test_steps_respect_session_links(self):
        self.start()
        write(self.sessions / 'ACTIVE', '../RIE')
        self.cmd('resume', fail=True)
        if sys.platform != 'win32':
            (self.s / 'leak').symlink_to(self.root / 'outside')
            self.cmd('resume', self.s.name, fail=True)

    def test_seal_and_question_only_packet(self):
        self.fill()
        packet = self.cmd('brief')
        self.assertIn(QUESTION, packet)
        self.assertNotIn(self.claim, packet)
        self.assertNotIn('passage only', packet)
        self.cmd('brief')
        self.assertEqual(len(json.loads((self.s / 'seals.json').read_text())['brief.md']), 1)
        write(self.s / 'independent.md', READING)
        for _ in range(2):
            self.cmd('reading', '--route', 'shared', '--source', 'No proven isolation.')
        self.assertIn('shared', (self.s / 'investigator.json').read_text())
        self.cmd('reading', '--route', 'fresh', '--source', 'Changed', fail=True)
        self.cmd('brief', fail=True)
        self.cmd('evidence', fail=True)

    def test_incomplete_or_leading_brief_has_no_seal(self):
        self.start()
        self.cmd('brief', fail=True)
        p = self.s / 'brief.md'
        write(p, p.read_text().replace('without your answer?', 'without your answer?\nI think the claim is right.'))
        self.cmd('brief', fail=True)
        self.assertFalse((self.s / 'seals.json').exists())

    def test_leading_question_even_with_complete_brief(self):
        self.fill()
        p = self.s / 'brief.md'
        write(p, p.read_text().replace(QUESTION, 'I expect air temperature to change.'))
        self.assertIn('expectation', self.cmd('brief', fail=True))
        self.assertFalse((self.s / 'seals.json').exists())

    def test_skip_requires_argument_and_visible_reason(self):
        self.compare()
        self.cmd('finish', fail=True)
        self.assertFalse((self.s / 'handoff.md').exists())
        self.cmd('finish', '--stop', 'No separate reviewer available.')
        self.assertIn('No Fresh eyes report', (self.s / 'handoff.md').read_text())
        self.assertIn('No separate reviewer available.', (self.s / 'dashboard.html').read_text())
        self.assertIn('6 · closed', self.cmd('resume'))
        self.cmd('argument', fail=True)

    def test_unresolved_claim_waits_for_author(self):
        self.compare()
        write(self.s / 'fresh-eyes-v1.md', REPORT.replace('VERIFIED', 'UNVERIFIED'))
        self.assertIn('Revise or explain', self.cmd('finish'))
        self.assertFalse((self.s / 'handoff.md').exists())
        self.cmd('finish', '--stop', 'Author chose to leave this open.')
        self.assertIn('UNVERIFIED', (self.s / 'handoff.md').read_text().upper())

    def test_stale_report_cannot_close_even_with_stop(self):
        self.compare()
        write(self.s / 'fresh-eyes-v1.md', REPORT)
        write(self.s / 'argument.md', 'A different claim for the next version.')
        self.cmd('finish', '--stop', 'stop', fail=True)
        self.assertFalse((self.s / 'handoff.md').exists())

    def test_coordinator_extraction_is_never_an_extra_reader(self):
        self.compare()
        write(self.s / 'my-papers.txt', '10.9999/example\n10.9999/second\n')
        source_packet(self.s)
        write(self.s / 'evidence-sources.md', EVIDENCE)
        write(self.s / 'source-gap.md', 'No separate source reader was available.')
        self.assertIn('unconfirmed', extraction(self.s))
        record_extraction(self.s, 'coordinator')
        with self.assertRaises(ValueError):
            record_extraction(self.s, 'separate')
        self.cmd('finish', '--stop', 'The author stopped.')
        for name in ('handoff.md', 'dashboard.html'):
            page = (self.s / name).read_text()
            self.assertIn('Coordinator extraction, prior visible', page)
            self.assertIn('No separate source reader was available.', page)
            self.assertNotIn('Roles with output files on record — Source reader', page)
        write(self.s / 'evidence-sources.md', EVIDENCE + 'edited')
        self.assertIn('unconfirmed', extraction(self.s))

    def test_fulltext_identifiers_must_match_the_header(self):
        self.start()
        p = self.s / 'papers/mine/PMC123.txt'
        write(p, 'TITLE: Example\nPMCID: PMC123\nDOI: 10.9999/example\nPMID: 45678901\nCited 10.9999/other\n')
        for key, expected in [('10.9999/example', True), ('PMID 45678901', True), ('10.9999/other', False)]:
            write(self.s / 'my-papers.txt', key)
            self.assertEqual(matched_text(self.s, 'PMC123'), expected)
        self.assertFalse(matched_text(self.s, 'PMC124'))

    def test_bad_identifier_does_not_dispatch_or_record(self):
        self.fill()
        self.cmd('brief')
        for value in ('', '10.9999/example my private notes', 'PMID 12345\n# send everything'):
            write(self.s / 'my-papers.txt', value)
            self.cmd('reading', '--route', 'skipped', '--source', 'no reader', '--pmcid', 'PMC123', fail=True)
            self.assertFalse((self.s / 'investigator.json').exists())
            self.assertFalse((self.s / 'source-request.txt').exists())

    def test_dispatch_to_final_claim_check_with_offline_fixtures(self):
        self.fill()
        p = self.s / 'brief.md'
        write(p, p.read_text().replace('A short public passage only.', '10.9999/example and 10.9999/second'))
        write(self.s / 'my-papers.txt', '10.9999/example\n10.9999/second')
        self.cmd('brief')
        write(self.s / 'independent.md', READING)
        write(self.engine / 'scripts/check_refs.py',
              'import sys, pathlib\npathlib.Path(sys.argv[-1]).write_text("Fixture for offline test only.")')
        write(self.engine / 'scripts/fulltext.py',
              'import sys, pathlib\n(pathlib.Path(sys.argv[3])/"PMC123.txt").write_text('
              '"TITLE: Fixture\\nPMCID: PMC123\\nDOI: 10.9999/example\\n\\nstreets had been surveyed twice\\n")')
        self.cmd('reading', '--route', 'fresh', '--source', 'fixture only', '--pmcid', 'PMC123')
        self.assertIn('2 · source', self.cmd('resume'))
        packet = (self.s / 'source-request.txt').read_text()
        self.assertIn('10.9999/example', packet)
        self.assertNotIn(self.claim, packet)
        write(self.s / 'evidence-sources.md', EVIDENCE)
        self.cmd('evidence', '--by', 'shared')
        self.assertIn('shared or uncertain', extraction(self.s))
        self.assertTrue((self.s / 'quotecheck.md').is_file())
        self.assertIn('3 · evidence', self.cmd('resume'))
        for file in ('reading-notes.md', 'weakest-point.md', 'comparison.md'):
            write(self.s / file, 'The same sites were used.')
        self.cmd('compare')
        write(self.s / 'argument.md', 'These observations describe the same sites [E-S1].')
        write(self.s / 'defence.md', 'I would no longer claim replication.')
        self.cmd('argument')
        write(self.s / 'fresh-eyes-v1.md', REPORT)
        self.cmd('finish')
        self.assertIn('6 · closed', self.cmd('resume'))
        self.assertIn('Source reader with shared or uncertain context', (self.s / 'handoff.md').read_text())

    def test_learning_log_follows_work_folder(self):
        self.compare()
        subprocess.run([sys.executable, '-B', self.engine / 'scripts/learning_log.py', self.s], cwd=self.root,
                       check=True, capture_output=True)
        self.assertTrue((self.home / 'learning/LOG.md').is_file())
        self.assertFalse((self.engine / 'learning').exists())


if __name__ == '__main__':
    unittest.main()
