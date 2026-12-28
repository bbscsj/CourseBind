import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import coursebind as cb


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.base = cb.ROOT/'examples/reading'
        self.raw = cb.load(self.base/'course.json')
        self.module = self.raw['modules'][0]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()/'course'

    def test_hours(self):
        self.assertEqual(cb.validate(self.raw)['stages'][0]['delivery_mix']['discussion'],0.5)
        for obj,key in [(self.raw,'total_hours'),(self.module,'hours'),(self.raw['stages'][0],'hours')]:
            obj[key] = 2
            with self.assertRaises(ValueError):
                cb.validate(self.raw)
            obj[key] = 1

    def test_stage(self):
        self.raw['stages'][0]['id'] = 2
        with self.assertRaises(ValueError):
            cb.validate(self.raw)

    def test_locales(self):
        self.raw['goal'] = {'en':'Observe','zh-TW':'觀察','ja':'観察'}
        self.raw['default_locale'] = 'ja'
        self.assertEqual(cb.validate(self.raw)['goal'],'観察 / 觀察 / Observe')
        del self.raw['goal']['ja']
        with self.assertRaises(ValueError):
            cb.validate(self.raw)

    def test_editions(self):
        cb.create(self.root,self.raw,self.base)
        command = [sys.executable, '-B', 'coursebind.py', 'export', 'pptx']
        subprocess.run(command, cwd=self.root, check=True)
        deck = self.root/cb.folder(self.module)/'Presentation.pptx'
        self.assertEqual(cb.pptx(deck), 8)
        modified = deck.stat().st_mtime_ns
        subprocess.run(command, cwd=self.root, check=True)
        self.assertEqual(deck.stat().st_mtime_ns, modified)
        cb.build(self.root)
        module = cb.validate(self.raw)['modules'][0]
        index = cb.read(self.root/cb.RES/'Instructor_Guide_Index.md')
        self.assertIn(module['title_zh'], index)
        self.assertIn(module['title_en'], index)
        import html
        page = next((self.root/'site/instructor').rglob('Instructor_Guide_Index.html'))
        rendered = html.unescape(cb.read(page))
        self.assertIn(module['title_zh'], rendered)
        self.assertIn(module['title_en'], rendered)
        for edition in ['student','instructor']:
            out = self.root/'site'/edition
            self.assertTrue((out/'resources/shared/weather.csv').exists())
            self.assertEqual((out/'resources/WX-101/notes.txt').exists(),edition=='instructor')
            self.assertFalse(list(out.rglob('Lab_Guide.html')))
            self.assertIn('How would you flag',cb.read(next(out.rglob('Student_Handbook.html'))))
        self.assertEqual(len(cb.load(self.root/cb.pub.POLICY)['questions']),2)

    def test_minimal(self):
        self.raw['features'].update(handbook=False,instructor_guide=False,quiz=False,slides=False)
        for key in ('qa','documents'):
            del self.module[key]
        cb.create(self.root,self.raw,self.base)
        cb.build(self.root)
        for filename in ('Student_Handbook.md','Instructor_Guide.md','Question_Bank_Index.md','Presentation_Outline.md'):
            self.assertFalse(list((self.root/cb.MOD).rglob(filename)))

    def test_custom(self):
        self.module['documents']={'Student_Handbook.md':'# Custom\n\n## 測試 / Test\n內容 / Content'}
        cb.create(self.root,self.raw,self.base)
        cb.check(self.root)
        self.assertTrue(cb.read(self.root/cb.folder(self.module)/'Student_Handbook.md').startswith('# Custom'))

    def test_restricted_asset(self):
        self.module['assets'][0]['editions'].append('student')
        with self.assertRaises(ValueError):
            cb.create(self.root,self.raw,self.base)
        self.assertFalse(self.root.exists())

    def test_unsafe_asset(self):
        for key in ('source','target'):
            a = self.raw['course_assets'][0]
            a[key] = '../outside'
            with self.assertRaises(ValueError):
                cb.create(self.root,self.raw,self.base)
            a[key] = 'weather.csv'

    def test_collision(self):
        self.raw['course_assets'] *= 2
        with self.assertRaises(ValueError):
            cb.create(self.root,self.raw,self.base)

    def test_more_questions(self):
        self.module['qa'] *= 4
        data = cb.validate(self.raw)
        policy = cb.pub.proposal(data)
        policy.update(status='approved',approved_by='Test',reference='Test')
        for rule in policy['questions'].values():
            rule.update(points=1,target_evidence_cl=1)
        banks = cb.pub.banks(data,policy,cb.KINDS)
        self.assertEqual(len(policy['questions']),8)
        self.assertEqual(banks[0]['modules'][0]['questions'][6]['type'],'single_choice')
