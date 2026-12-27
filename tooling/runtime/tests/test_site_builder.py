import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HAS_MISTUNE = importlib.util.find_spec('mistune') is not None
FAKE_SVG = '<svg xmlns="http://www.w3.org/2000/svg"><text>diagram</text></svg>'

if HAS_MISTUNE:
    from site_builder.builder import MANIFEST_NAME, BuildError, Profile, build, check

FULL = {'name': 'full', 'title': 'Full', 'home': 'README.md', 'pages': ['**/*.md'],
        'attachments': ['**/*.pptx', '**/*.json'], 'exclude': []}
LIMITED = {'name': 'limited', 'title': 'Limited', 'home': None, 'pages': ['docs/Guide.md'],
           'attachments': ['docs/data.json'], 'exclude': []}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def page_text(path: Path) -> str:
    return path.read_text(encoding='utf-8')


@unittest.skipUnless(HAS_MISTUNE, 'requires the docs extra: python -m pip install "mistune>=3,<4"')
class SiteBuilderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'repo'
        self.out = Path(self.tmp.name) / 'out'
        write(self.root / 'README.md', '# Home\n\n[Guide](docs/Guide.md) · [Deck](docs/deck.pptx)\n')
        write(self.root / 'docs' / 'Guide.md',
              '# Guide\n\n[Home](../README.md) [Key](secret/Key.md#q1) [Data](data.json) [Deck](deck.pptx) [Web](https://example.com)\n')
        write(self.root / 'docs' / 'secret' / 'Key.md', '# Key\n\nThe answer is 42.\n')
        write(self.root / 'docs' / 'data.json', '{"value": 1}\n')
        (self.root / 'docs' / 'deck.pptx').write_bytes(b'pptx bytes')
        write(self.root / 'AGENTS.md', '# Agent notes\n')

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, profile=FULL):
        return build(Profile.from_dict(profile), self.out, root=self.root, cache_dir=None)

    def test_renderer_pin_and_stale_manifest(self):
        manifest = self.build()
        self.assertEqual(manifest['mermaid_engine']['version'], '12.4.0')
        manifest['mermaid_engine']['version'] = '11.17.1'
        (self.out / 'build_manifest.json').write_text(json.dumps(manifest), encoding='utf8')
        self.assertTrue(any('Mermaid engine' in item for item in check(Profile.from_dict(FULL), self.out, root=self.root)))
        with self.assertRaises(BuildError):
            build(Profile.from_dict(FULL), self.out, root=self.root, mmdc='mmdc')

    def test_full_profile_rewrites_links_and_copies_linked_attachments(self):
        manifest = self.build()
        self.assertEqual(set(manifest['pages']), {'index.html', 'docs/Guide.html', 'docs/secret/Key.html'})
        self.assertEqual(set(manifest['assets']), {'docs/data.json', 'docs/deck.pptx'})
        guide = page_text(self.out / 'docs' / 'Guide.html')
        self.assertIn('<a href="../index.html">Home</a>', guide)
        self.assertIn('<a href="secret/Key.html#q1">Key</a>', guide)
        self.assertIn('<a href="data.json">Data</a>', guide)
        self.assertIn('<a href="https://example.com">Web</a>', guide)
        self.assertIn('<a class="home-link" href="../index.html">', guide)
        self.assertFalse((self.out / 'AGENTS.html').exists())
        self.assertEqual(check(Profile.from_dict(FULL), self.out, root=self.root), [])

    def test_limited_profile_publishes_only_allowlisted_files(self):
        manifest = self.build(LIMITED)
        files = {p.relative_to(self.out).as_posix() for p in self.out.rglob('*') if p.is_file()}
        self.assertEqual(files, {'index.html', 'docs/Guide.html', 'docs/data.json', MANIFEST_NAME})
        self.assertEqual(manifest['restricted_links'], 3)
        guide = page_text(self.out / 'docs' / 'Guide.html')
        self.assertIn('<span class="link-restricted">Key<small>', guide)
        self.assertNotIn('Key.md', guide)
        self.assertNotIn('answer is 42', guide)
        self.assertIn('docs/Guide.html', page_text(self.out / 'index.html'))

    def test_broken_link_fails_and_keeps_previous_build(self):
        self.build()
        before = page_text(self.out / 'index.html')
        write(self.root / 'README.md', '# Home\n\n[Missing](docs/Missing.md)\n')
        with self.assertRaisesRegex(BuildError, 'broken link: docs/Missing.md'):
            self.build()
        self.assertEqual(page_text(self.out / 'index.html'), before)
        self.assertFalse(any(p.name.endswith('.building') for p in self.out.parent.iterdir()))

    def test_check_reports_stale_sources_hand_edits_and_stray_files(self):
        self.build()
        profile = Profile.from_dict(FULL)
        write(self.root / 'docs' / 'Guide.md', '# Guide changed\n')
        write(self.root / 'docs' / 'New.md', '# New\n')
        (self.out / 'docs' / 'secret' / 'Key.html').write_text('hand edited', encoding='utf-8')
        (self.out / 'notes.txt').write_text('stray', encoding='utf-8')
        problems = '\n'.join(check(profile, self.out, root=self.root))
        self.assertIn('docs/Guide.md changed since the build', problems)
        self.assertIn('missing page docs/New.html', problems)
        self.assertIn('docs/secret/Key.html was edited or deleted', problems)
        self.assertIn('unexpected file notes.txt', problems)
        self.build()
        self.assertEqual(check(profile, self.out, root=self.root), [])

    def test_copy_publishes_unlinked_files_and_check_detects_new_ones(self):
        write(self.root / 'docs' / 'lab' / 'starter.py', 'def run(data):\n    raise NotImplementedError\n')
        write(self.root / 'docs' / 'lab' / 'reference.py', 'ANSWER = 42\n')
        profile = {**LIMITED, 'copy': ['docs/*/starter.py']}
        manifest = self.build(profile)
        self.assertIn('docs/lab/starter.py', manifest['assets'])
        self.assertFalse((self.out / 'docs' / 'lab' / 'reference.py').exists())
        write(self.root / 'more' / 'starter.py', '')
        profile['copy'] = ['**/starter.py']
        self.build(profile)
        write(self.root / 'extra' / 'starter.py', '')
        problems = check(Profile.from_dict(profile), self.out, root=self.root)
        self.assertIn('missing file extra/starter.py (new file listed in profile copy)', problems)

    def test_check_without_build_and_refusal_to_replace_unrelated_folder(self):
        self.assertIn('no build found', check(Profile.from_dict(FULL), self.out, root=self.root)[0])
        write(self.out / 'personal.txt', 'keep me')
        with self.assertRaisesRegex(BuildError, 'Refusing to replace'):
            self.build()
        self.assertEqual(page_text(self.out / 'personal.txt'), 'keep me')
