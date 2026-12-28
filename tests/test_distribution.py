"""Exercise packaging boundaries and per-course isolation."""
from hashlib import sha256
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import coursebind as t


class DistributionTests(unittest.TestCase):
    def test_workspace_paths(self):
        for task in t.load(t.ROOT / '.vscode/tasks.json')['tasks']:
            args = task['args']
            if 'create' in args:
                source = args[args.index('create') + 1]
                self.assertTrue((t.ROOT / source).is_file(), source)
        self.check_schemas(t.ROOT)

    def check_schemas(self, root):
        for schema in t.load(root / '.vscode/settings.json')['json.schemas']:
            self.assertTrue((root / schema['url']).is_file(), schema['url'])

    def test_local_files_not_carried_into_course(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            original = t.ROOT
            for rel in t.load(original / 'tooling/bundle.json')['files']:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((original / rel).read_bytes())
            for name in ('tooling/bundle.json', 'AGENTS.md', 'docs/CourseBind_Standard.md', 'docs/Start_Here.html',
                         'NOTICE.md', 'LICENSE', 'tooling/schemas/course.schema.json', 'pyproject.toml', 'coursebind.py', 'templates/training.py',
                         'tooling/extensions.py', 'tooling/publishing.py', 'tooling/authoring_tools.py', 'tooling/schemas/course_request.schema.json',
                         'tooling/README.md', 'docs/Authoring.md', 'docs/Authoring.html'):
                t.put(root / name, t.read(original / name))
            import shutil
            for name in ('.agents', '.github', '.vscode', 'docs/ai_authoring'):
                shutil.copytree(original / name, root / name)
            for folder in ('templates/module', 'tooling/runtime/site_builder', '.github/prompts'):
                t.put(root / folder / 'unlisted.md', 'Not for distribution')
            course = root / 'course'
            with patch.object(t, 'ROOT', root), patch.object(t, 'BUNDLE', root/'tooling/runtime'):
                t.create(course, t.load(original/'examples/OPS.json'))
            self.check_schemas(course)
            self.assertFalse(list(course.rglob('unlisted.md')))
            self.assertFalse((course / '.git').exists())
            for name in ('LICENSE', 'NOTICE.md'):
                self.assertEqual((course / name).read_bytes(), (original / name).read_bytes())
            self.assertTrue((course / 'md2html_tool/vendor/LICENSE').is_file())
            self.assertTrue((course / 'md2html_tool/vendor/THIRD_PARTY_NOTICES').is_file())
            self.assertEqual(t.read(course / 'Authoring.html'), t.read(original / 'docs/Authoring.html'))
            self.assertEqual(t.read(course / 'AUTHORING.md'), t.read(original / 'docs/Authoring.md'))
            start_here = t.read(course / 'Start_Here.html')
            self.assertIn('href="Authoring.html#maintenance"', start_here)
            self.assertIn('href="docs/CourseBind_Standard.md"', start_here)
            self.assertTrue((course / 'docs/CourseBind_Standard.md').is_file())

    def test_offline_authoring_guide_matches_source(self):
        source = t.read(t.ROOT / 'docs/Authoring.md')
        guide = t.read(t.ROOT / 'docs/Authoring.html')
        generator = t.read(t.ROOT / 'tooling/build_authoring.py')
        script = t.read(t.ROOT / 'tooling/authoring_tree.js')
        regenerate = 'Run python tooling/build_authoring.py'
        for name, content in (('Authoring.md', source), ('build_authoring.py', generator)):
            digest = sha256(content.encode('utf-8')).hexdigest()
            self.assertIn(f'{name} SHA-256: {digest}', guide, regenerate)
        self.assertIn(f'<script>{script}</script>', guide, regenerate)
        self.assertIn('href="Start_Here.html"', guide)
        for section in ('quick-start', 'maintenance', 'documents', 'assets', 'course-fields'):
            with self.subTest(section=section):
                self.assertIn(f'href="#{section}"', guide)
                self.assertIn(f'id="{section}"', guide)
        self.assertIn('<details class="guide-branch"><summary><h3', guide)
        self.assertIn('<details class="guide-branch"><summary><h4', guide)
        self.assertIn('</details>\n<p><a id="documents"></a></p>', guide)
        example = source.split('```json\n', 1)[1].split('\n```', 1)[0]
        tree_data = guide.split('<script type="application/json" id="json-example">', 1)[1].split('</script>', 1)[0]
        example_data = json.loads(example)
        self.assertEqual(json.loads(tree_data), example_data)
        self.assertIn('documents', example_data['modules'][0])
        for attachments in (example_data['course_assets'], example_data['modules'][0]['assets']):
            for asset in attachments:
                self.assertTrue((t.ROOT / asset['source']).is_file(), asset['source'])

    def test_presentation_has_no_external_relationships(self):
        with ZipFile(t.ROOT / 'templates/Presentation.pptx') as deck:
            for name in deck.namelist():
                self.assertFalse(name.startswith(('ppt/embeddings/', 'ppt/externalLinks/')))
                if name.endswith('.rels'):
                    self.assertNotIn(b'TargetMode="External"', deck.read(name))

    def test_unrelated_course_prefix(self):
        data = t.load(t.ROOT / 'examples/OPS.json')
        data['prefix'] = 'ART'
        for row in data['modules']:
            row['id'] = row['id'].replace('OPS-', 'ART-')
        with tempfile.TemporaryDirectory() as tmp:
            course = Path(tmp).resolve()/'art'
            t.create(course, data)
            profile = t.read(course/'site_builder/profiles/student.json')
            self.assertIn('ART-101', profile)
            self.assertNotIn('OPS-', profile)
            self.assertNotIn('Answer_Keys', profile)
            self.assertNotIn('Instructor_Guide', profile)
