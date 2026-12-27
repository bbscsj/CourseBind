import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import coursebind as cb


class SlideTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.module = cb.load(cb.ROOT/'examples/starter/course.json')['modules'][0]

    def deck(self, outline):
        spec = cb.pub.plan(self.module, outline)
        path = self.root/'result.pptx'
        cb.pub.populate(cb.ROOT/'templates/Presentation.pptx',path,spec)
        self.assertEqual(cb.pptx(path),1+len(spec['parts']))
        with ZipFile(path) as archive:
            names = archive.namelist()
            for group in ('slides/slide','notesSlides/notesSlide'):
                self.assertEqual(sum(bool(re.fullmatch('ppt/'+group+r'\d+\.xml',s)) for s in names),len(spec['cues']))
            for n in range(1,len(spec['cues'])+1):
                links = ET.fromstring(archive.read(f'ppt/notesSlides/_rels/notesSlide{n}.xml.rels'))
                self.assertIn(f'/ppt/slides/slide{n}.xml',[rel.get('Target') for rel in links])
        return spec

    def test_short(self):
        spec = self.deck('## One section\nShort lesson.\n> A private cue.')
        self.assertEqual(spec['parts'],[['One section','Short lesson.','']])
        self.assertEqual(spec['cues'][1],'A private cue.')

    def test_continuations(self):
        body = '課程範例與練習。'*150
        spec = self.deck('## Long section\n'+body+' / A short translation.')
        self.assertGreater(len(spec['parts']),10)
        self.assertEqual(''.join(row[1] for row in spec['parts']),body)

    def test_question_notes(self):
        self.module.update(slide_questions=True,qa=[['What is missing?', 'Private answer']])
        spec = self.deck('## Discussion\nAsk a partner.')
        self.assertEqual(spec['cues'][-1],'Private answer')
        self.assertNotIn('Private answer',str(spec['parts']))

    def test_empty(self):
        with self.assertRaises(ValueError):
            cb.pub.plan(self.module,'## Heading\n> No visible material')
