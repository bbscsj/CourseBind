import unittest, tempfile, shutil, subprocess, sys
from pathlib import Path
import coursebind as t

class DraftTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r=Path(tmp.name).resolve()/'course'
        self.data=t.load(t.ROOT/'examples/OPS.json')
        t.create(self.r,self.data)
        self.mod=self.r/t.folder(self.data['modules'][0])
        self.hand=self.mod/'Student_Handbook.md'

    def cli(self,*args,ok=True):
        p=subprocess.run([sys.executable,'-B','coursebind.py',*args],cwd=self.r,capture_output=True,text=True)
        self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
        return p.stdout+p.stderr

    def test_missing_handbook(self):
        self.hand.unlink()
        self.assertIn('Student_Handbook',self.cli('check',ok=False))
    def test_wrong_profile(self):
        p=self.r/'site_builder/profiles/student.json'
        p.write_text(t.read(p).replace('OPS-101','OTHER-101'))
        self.assertIn('student.json',self.cli('build',ok=False))
    def test_wrong_question(self):
        p=self.r/t.QA/'Answer_Keys/OPS-101.md'
        p.write_text(t.read(p).replace('Q01','Q02'))
        self.assertIn('Answer_Keys',self.cli('check',ok=False))
    def test_missing_section(self):
        self.hand.write_text(t.read(self.hand).replace('## 2.','### 2.'))
        self.cli('check',ok=False)
    def test_duplicate(self):
        self.data['modules']*=2
        with self.assertRaises(ValueError):
            t.validate(self.data)
    def test_sync_conflict(self):
        self.hand.write_text('custom')
        self.data['modules'][0]['knowledge']='new'
        with self.assertRaises(ValueError):
            t.sync(self.r,self.data)
        self.assertEqual(t.read(self.hand),'custom')
    def test_add_module(self):
        self.hand.write_text(t.read(self.hand)+'\ncustom')
        m=dict(self.data['modules'][1],id='OPS-201',stage=2,exercise='換用 X1 與 X2，比較兩次核對。 / Compare two counts using X1 and X2.')
        self.data['modules'].append(m)
        (self.r/'course.json').write_text(t.json.dumps(self.data))
        self.cli('sync')
        self.assertTrue(t.read(self.hand).endswith('custom'))
        self.cli('build')
        self.assertIn('OPS-201',t.read(self.r/'site/student/index.html'))
    def test_preview_paths(self):
        for m in self.data['modules']:
            self.cli('preview',t.folder(m)+'/Student_Handbook.md')
        self.assertEqual(len(list((self.r/'site/preview').rglob('Student_Handbook.html'))),2)
    def test_edited_output(self):
        self.cli('build')
        p=self.r/'site/student/index.html'
        p.write_text('manual')
        self.cli('build',ok=False)
        self.assertEqual(t.read(p),'manual')
    def test_extra(self):
        self.cli('build')
        t.put(self.r/'site/student/key.html','private')
        self.cli('verify',ok=False)
    def test_answer_leak(self):
        self.hand.write_text(t.read(self.hand)+'\n'+self.data['modules'][0]['qa'][0][1])
        self.assertIn('答案外洩',self.cli('build',ok=False))
    def test_slides(self):
        p=self.r/t.RES/'Presentation_Index.md'
        p.write_text(t.read(p).replace('待製作','55'))
        self.cli('check',ok=False)
    def test_no_overwrite(self):
        with self.assertRaises(ValueError):
            t.create(self.r,self.data)

    def policy(self):
        p=self.r/'assessment_policy.json'
        obj=t.load(p)
        obj.update(status='approved',approved_by='UNIT TEST',reference='SYNTHETIC TEST ONLY')
        for v in obj['questions'].values():
            v.update(points=3,target_evidence_cl=1)
        p.write_text(t.json.dumps(obj))
        return p

    def test_pending(self):
        self.cli('banks',ok=False)
        self.assertFalse((self.r/t.QA/'question_bank.json').exists())

    def test_export(self):
        self.policy()
        self.cli('banks')
        teacher,student=[t.load(self.r/t.QA/path) for path in t.pub.BANKS]
        for m in teacher['modules']:
            for item in m['questions']:
                self.assertTrue(item.pop('answer'))
        self.assertEqual(teacher,student)
        self.cli('build')
        self.assertFalse(list((self.r/'site/student').rglob('*questions.json')))

    def test_missing_points(self):
        p=self.policy()
        p.write_text(t.read(p).replace('"points": 3','"points": false'))
        self.cli('banks',ok=False)

    def test_policy_drift(self):
        self.policy()
        self.data['name']='更新 / Revised'
        (self.r/'course.json').write_text(t.json.dumps(self.data))
        self.cli('sync')
        self.assertIn('重審',self.cli('banks',ok=False))

    def test_language(self):
        self.hand.write_text(t.read(self.hand).replace(self.data['modules'][0]['knowledge'],'只有中文'))
        self.assertIn('雙語',self.cli('check',ok=False))

    def test_preflight(self):
        self.cli('build')
        self.assertIn('時數待核准',self.cli('preflight',ok=False))

    def test_anchor(self):
        t.put(self.r/'test.html','<a href="#absent">link</a>')
        with self.assertRaises(ValueError):
            t.pub.links(self.r)

    def test_tampered_student_json(self):
        self.policy()
        self.cli('banks')
        shutil.copyfile(self.r/t.QA/'question_bank.json',self.r/t.QA/'student_questions.json')
        self.cli('verify',ok=False)

    def test_total_hours(self):
        for m in self.data['modules']:
            m['hours']=2
        (self.r/'course.json').write_text(t.json.dumps(self.data))
        self.cli('sync')
        self.assertEqual(t.load(self.r/t.PM/'curriculum.json')['total_hours'],4)

    def test_standalone(self):
        import os,tomllib
        workspace=self.r.parent/'new course'
        env=dict(os.environ,PATH='')
        subprocess.run([sys.executable,'-B','coursebind.py','create','examples/OPS.json',str(workspace)],env=env,check=True)
        self.assertEqual(tomllib.loads(t.read(workspace/'pyproject.toml'))['project']['dependencies'],tomllib.loads(t.read(t.ROOT/'pyproject.toml'))['project']['dependencies'])
        for cmd in ['slides','build','verify']:
            subprocess.run([sys.executable,'-B','coursebind.py',cmd],cwd=workspace,env=env,check=True)
        self.assertEqual(len(list((workspace/t.MOD).rglob('Presentation.pptx'))),2)
        self.assertFalse(list((workspace/'site/student').rglob('*.pptx')))

    def test_resource_table(self):
        section=t.resource_section(t.read(self.r/'README.md'))
        self.assertEqual(len(section.splitlines()),10)
        self.assertIn('2 modules / 時數待核准',section)
        self.assertIn('0 PPTX / 0 slides',section)
        self.assertIn('10 questions / 2 keys',section)
        self.cli('slides')
        self.assertIn('2 PPTX / 12 slides',t.read(self.r/'README.md'))
        cap=self.r/'04_Capstone_Projects'
        for name in ['Project_Catalog','Deliverable_Register']:
            (cap/(name+'.md')).write_text('| ID | Item |\n|---|---|\n| A | One |\n| B | Two |\n')
        self.cli('check',ok=False)
        self.cli('sync')
        self.assertIn('2 projects / [2 deliverables]',t.read(self.r/'README.md'))
        self.cli('check')
