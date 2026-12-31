"""Offline checks for a reproducible, self-contained Light download."""
import base64
import hashlib
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_light


class Portable(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / 'docs/RIE-Light.html').read_text(encoding='utf-8')

    def test_build_matches_and_fits(self):
        self.assertEqual(self.html.encode('utf-8'), build_light.render())
        self.assertLess(len(self.html.encode('utf-8')), 100_000)
        self.assertNotRegex(self.html, r'<script\s+src|<link\s+rel="stylesheet"|href="index\.html')
        self.assertIn('MIT License', self.html)
        self.assertIn('CC BY 4.0', self.html)

    def test_hashes_and_network_boundaries(self):
        for tag in ('style', 'script'):
            contents = re.findall(f'<{tag}>(.*?)</{tag}>', self.html, re.S)
            self.assertEqual(1, len(contents))
            sha = base64.b64encode(hashlib.sha256(contents[0].encode('utf-8')).digest()).decode('ascii')
            self.assertIn(f"{tag}-src 'sha256-{sha}'", self.html)
        self.assertNotIn("'unsafe-inline'", self.html)
        self.assertIn("connect-src https://www.ebi.ac.uk/europepmc/webservices/rest/ https://eutils.ncbi.nlm.nih.gov/entrez/eutils/;", self.html)
        self.assertIn("form-action 'none'", self.html)
        self.assertIn("connect-src 'none'", (ROOT / 'docs/index.html').read_text(encoding='utf-8'))

    def test_route_is_visible_to_people_and_agents(self):
        for name in ('AGENTS.md', 'START.md', 'README.md', 'SETUP.md'):
            body = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('docs/light.html', body)
        for name in ('START.md', 'README.md', 'SETUP.md', 'LIGHT.md'):
            body = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn('https://michalie.github.io/Research-Intelligence-Engine/light.html', body)
            self.assertNotIn('](docs/light.html)', body)
            if name != 'START.md':
                self.assertIn('https://michalie.github.io/Research-Intelligence-Engine/#download', body)
        self.assertIn('href="light.html"', (ROOT / 'docs/index.html').read_text(encoding='utf-8'))

    def test_student_entry_and_agent_instructions(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        base = 'https://michalie.github.io/Research-Intelligence-Engine/'
        for label, page in [('Try a guided example', '#example'),
                            ('Check my sentence (Light)', 'light.html'),
                            ('Start an investigation', '#investigate')]:
            self.assertIn(f'[{label}]({base}{page})', readme)
        agent_rule = 'Never ask for the claim in chat.'
        self.assertIn(agent_rule, (ROOT / 'AGENTS.md').read_text(encoding='utf-8'))
        self.assertIn(agent_rule, readme.split('## For agents')[1])
        self.assertNotIn(agent_rule, self.html)


if __name__ == '__main__':
    unittest.main()
