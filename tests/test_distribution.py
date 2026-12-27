"""Exercise packaging boundaries and per-course isolation."""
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
                         'tooling/README.md', 'docs/Authoring.md'):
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
