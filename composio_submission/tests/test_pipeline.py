import hashlib
import tempfile
import unittest
from pathlib import Path
from agent.research import extract,verify,decide
from agent.sources import public,ROOT,roster,read
from agent.pipeline import run
from agent.publish import publish

def page(text):
    return {'url':'https://example.org/docs','text':text,'retrieved_at':'2026-11-29','text_sha256':hashlib.sha256(text.encode()).hexdigest()}

class ResearchTests(unittest.TestCase):
    def test_self_signup_does_not_establish_production(self):
        p=page('Start a free trial now. Use API keys to authenticate requests.')
        fields=extract([p]); decide(fields)
        self.assertEqual(fields['auth_methods']['value'],['api_key'])
        self.assertIsNone(fields['production_access']['value'])
        self.assertIsNone(fields['buildability']['value'])

    def test_quote_check_abstains(self):
        fields=extract([page('Use API keys to authenticate your requests.')])
        verify(fields,[page('This page has changed.')])
        self.assertIsNone(fields['auth_methods']['value'])

    def test_mcp_possessive(self):
        self.assertIsNone(extract([page('Set the base URL of your MCP server here.')])['existing_mcp']['value'])

    def test_partial_access_is_scoped(self):
        fields=extract([page('The Sandbox is a free environment for testing.')])
        self.assertEqual(fields['sandbox_access']['value'],'free_sandbox')
        self.assertIsNone(fields['production_access']['value'])

    def test_private_urls(self):
        for url in ['file:///tmp/a','https://127.0.0.1','https://[::1]','https://me:password@example.org']:
            with self.assertRaises(ValueError): public(url)

    def test_roster_and_sample(self):
        self.assertEqual([int(r['id']) for r in roster()],list(range(1,101)))
        s=read(ROOT/'eval/sample.json')
        self.assertEqual(len(set(s['held_out']+s['tuning'])),30)
        self.assertEqual(len({r['category'] for r in roster()}),10)

    def test_unknown_app(self):
        with self.assertRaisesRegex(ValueError,'App not found'):
            run('made up name')

if __name__=='__main__':
    unittest.main()
