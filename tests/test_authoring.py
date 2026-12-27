import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import coursebind as t


class AuthoringTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name).resolve() / 'OPS draft'
        self.example = t.load(t.ROOT / 'examples/OPS.json')
        self.plan = t.load(t.ROOT / 'docs/ai_authoring/plan.example.json')
        self.request = t.load(t.ROOT / 'examples/starter/course_request.json')
        t.put(self.d / 'course_request.json', self.request)
        t.put(self.d / 'curriculum_plan.json', self.plan)

    def command(self, name, *args, ok=True):
        proc = subprocess.run([sys.executable, '-B', 'coursebind.py', name, self.d, *args],
                              cwd=t.ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        return proc

    def module(self, index):
        module = self.example['modules'][index]
        t.put(self.d / 'modules' / (module['id']+'.json'), module)

    def test_handoff(self):
        self.command('progress')
        status = self.d / 'generation_status.json'
        self.assertEqual(t.load(status)['next_module'], 'OPS-101')
        self.module(0)
        self.command('assemble', ok=False)
        self.assertFalse((self.d / 'course.json').exists())
        self.assertEqual(t.load(status)['next_module'], 'OPS-102')
        status.write_text('{}')
        self.module(1)
        self.command('assemble')
        self.assertEqual(t.load(self.d / 'course.json'), self.example)
        self.assertIsNone(t.load(status)['next_module'])
        self.command('assemble')
        self.assertEqual(len(t.load(status)['pending_hours']), 2)

    def test_extended_handoff(self):
        self.request.update(metadata={'license':'MIT'},features={'quiz':False},
                            stage_details=[dict(id=1,title_zh='觀察',title_en='Observe')])
        (self.d/'course_request.json').write_text(json.dumps(self.request))
        for i in range(2):
            self.module(i)
        self.command('assemble')
        result=t.load(self.d/'course.json')
        self.assertEqual(result['metadata']['license'],'MIT')
        self.assertEqual(result['stages'],self.request['stage_details'])
        self.assertFalse(result['features']['quiz'])

    def test_preserve_changes(self):
        self.module(0)
        self.module(1)
        t.put(self.d / 'course.json', {'manual': True})
        self.command('assemble', ok=False)
        self.command('assemble', '--output', self.d / 'new.json')
        self.assertEqual(t.load(self.d / 'course.json'), {'manual': True})
        self.assertEqual(t.load(self.d / 'new.json'), self.example)

    def test_mismatch(self):
        self.example['modules'][0]['objective'] = '修改 / Changed'
        self.module(0)
        self.command('progress', ok=False)

    def test_hours(self):
        self.request['duration_hours'] = 10
        for row in self.plan['modules']:
            row['hours'] = 4
        for name, data in [('course_request', self.request), ('curriculum_plan', self.plan)]:
            (self.d / (name+'.json')).write_text(json.dumps(data))
        self.command('progress', ok=False)

    def test_extra_module(self):
        t.put(self.d / 'modules/OPS-103.json', {})
        self.command('progress', ok=False)

    def test_bilingual(self):
        self.example['modules'][1]['knowledge'] = 'English only'
        self.module(1)
        self.command('progress', ok=False)

    def test_standalone(self):
        course = self.d / 'standalone'
        t.create(course, self.example)
        entries = [(course / p / 'skills/coursebind/SKILL.md') for p in ('.agents', '.github')]
        self.assertEqual(t.read(entries[0]), t.read(entries[1]))
        for entry in entries:
            self.assertTrue((entry.parent / '../../../docs/ai_authoring/WORKFLOW.md').is_file())
        for mode in ('plan', 'generate', 'review'):
            self.assertTrue((course / f'.github/prompts/coursebind-{mode}.prompt.md').is_file())
