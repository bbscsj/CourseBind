"""Build and check the public sample from fixed, synthetic inputs only."""
import argparse
import os
from html import escape
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import coursebind as cb
from tooling import publishing

SPEC = ROOT / 'examples/GAI/course.json'
QA = '05_Assessment_and_Certification'


def pack(dest, pairs):
    with ZipFile(dest, 'x', ZIP_DEFLATED) as z:
        for src, name in pairs:
            z.write(src, name)


def files(folder):
    return [(p, p.relative_to(folder.parent).as_posix()) for p in sorted(folder.rglob('*'))
            if p.is_file() and not {'.cache', '__pycache__', '.DS_Store'}.intersection(p.parts)]


def build(output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f'Choose a new output directory: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    data = cb.load(SPEC)
    req = cb.load(SPEC.with_name('course_request.json'))
    modules = data['modules']
    cb.require([m['id'] for m in modules] == [f'GAI-{s}0{i}' for s in (1,2) for i in (1,2,3)], 'Unexpected demo modules')
    cb.require(req['modules'] == len(modules) and req['duration_hours'] == sum(m['hours'] for m in modules) == 12, 'Check demo scope')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        course, out = Path(tmp)/'GAI', Path(tmp)/'preview'
        def run(cwd, *args):
            subprocess.run([sys.executable, '-B', 'coursebind.py', *args], cwd=cwd, check=True)
        run(ROOT, 'create', SPEC, str(course))
        for op in ('sync','check','slides','build','verify'):
            run(course, op)
        # A demonstration has no approved scoring policy. Keep that boundary explicit.
        report = subprocess.run([sys.executable, '-B', 'coursebind.py', 'preflight'],
                                cwd=course, capture_output=True, text=True, encoding='utf-8',
                                env={**os.environ, 'PYTHONIOENCODING':'utf-8'})
        cb.require(report.returncode != 0 and '評量政策待核准' in report.stdout and
                   '項阻塞' in report.stderr, 'Unexpected preflight result')
        (course/'VALIDATION.md').write_text(
            '# GAI · 示範課程驗證 / Demo validation\n\n'
            'sync, check, slides, build, verify 通過。示範教材未核准評分或授證。\n\n'
            'Sync, check, slides, build and verify passed. This demo is not approved for grading or certification.\n\n'
            '~~~text\n' + (report.stdout + report.stderr).replace(str(course.resolve()), '.') + '~~~\n', encoding='utf-8')
        for edition in ('student','instructor'):
            shutil.copytree(course/'site'/edition, out/edition)
        student = out/'student'
        student_files = files(student)
        for path, name in student_files:
            cb.require(not any(k in name for k in ('Instructor_Guide','Answer_Keys','.pptx','course.json')), name)
        cb.require(len(list(student.rglob('Student_Handbook.html'))) == 6, 'Missing student handbooks')
        cb.require(len(list(student.rglob('worksheet.html'))) == 6, 'Missing worksheets')
        cb.require(sum(len(m['qa']) for m in modules) == 30, 'Check question count')
        rows, decks = [], []
        for m in modules:
            mid, rel = m['id'], cb.folder(m)
            if mid.endswith('01'):
                rows.append('<h3>'+{1:'01　理解生成與提示設計 · Foundations',2:'02　工作流程與責任 · Applied review'}[m['stage']]+'</h3>')
            deck = out/'instructor'/rel/'Presentation.pptx'
            cb.require(cb.pptx(deck) == 6, mid)
            decks.append((deck, mid+'.pptx'))
            links = [(f'student/{rel}/Student_Handbook.html','手冊','Handbook'),
                     (f'student/{rel}/Lab_Guide.html','實作','Lab'),
                     (f'student/{QA}/Question_Bank/{mid}.html','測驗','Quiz'),
                     (f'instructor/{rel}/Instructor_Guide.html','講師指南','Instructor'),
                     (f'instructor/{rel}/Presentation.pptx','簡報','PPTX ↓')]
            buttons = ''.join(f'<a href="{href}" aria-label="{mid} {title} {en}">{title}<span lang="en">{en}</span></a>' for href,title,en in links)
            rows.append(f'<article class="row"><div class="num">{mid}</div><div><b>{escape(m["title_zh"])}</b><span lang="en">{escape(m["title_en"])}</span></div><div class="links">{buttons}</div></article>')
        downloads = out/'downloads'
        downloads.mkdir()
        pack(downloads/'CourseBind-GAI-Student.zip', student_files)
        pack(downloads/'CourseBind-GAI-Slides.zip', decks)
        pack(downloads/'CourseBind-GAI-Course.zip', files(course))
        template = Path(__file__).with_name('index.template.html').read_text(encoding='utf-8')
        (out/'index.html').write_text(template.replace('@ROWS@','\n'.join(rows)), encoding='utf-8')
        publishing.links(out)
        out.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'dist/demo')
    build(parser.parse_args().out.absolute())
