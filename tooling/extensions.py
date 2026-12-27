"""CourseBind 2 input normalization, document sources and edition-specific resources."""
import copy
import math
import re
import shutil
from pathlib import Path

PENDING = '待核准 / Pending'
ROLES = dict(handbook='Student_Handbook.md', instructor_guide='Instructor_Guide.md',
             lab='Lab_Guide.md', worksheet='lab/worksheet.md', slides='Presentation_Outline.md',
             specification='Module_Specification.md', assessment='Assessment_Link.md',
             practical='Practical_Assessment_Link.md')
ALIASES = dict(student_handbook='handbook', lab_guide='lab', presentation_outline='slides',
               module_specification='specification', assessment_link='assessment',
               practical_assessment_link='practical')
FLAGS = dict(worksheet='lab', practical='lab', assessment='quiz')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def bilingual(data):
    locales = data.get('locales', ['zh-TW','en'])
    return any(k.startswith('zh') for k in locales) and any(k.startswith('en') for k in locales)


def enabled(data, key):
    return data.get('features', {}).get(FLAGS.get(key, key), True)


def safe(name):
    parts = name.split('/')
    need(all(re.fullmatch(r'[\w-][\w.-]*', x) and not x.endswith('.') for x in parts), name)
    return Path(*parts)


def source(base, name):
    path = base / safe(name)
    need(path.resolve() == path and path.is_file(), 'Invalid source '+name)
    return path


def documents(module):
    result = {}
    for key, entry in module.get('documents', {}).items():
        role = ALIASES.get(key, key)
        filename = ROLES.get(role, role)
        need(filename in ROLES.values() and filename not in result, 'Invalid document '+key)
        result[filename] = {'content': entry} if isinstance(entry, str) else entry
    return result


def inputs(data):
    for item in [data, *data['modules']]:
        for doc in documents(item).values():
            if 'file' in doc:
                need(doc['file'].lower().endswith('.md'), 'Expected Markdown')
                yield doc['file']
        for asset in item.get('assets' if item is not data else 'course_assets', []):
            if asset.get('copy', True):
                yield asset['source']


def package(data, base, dest):
    for name in set(inputs(data)):
        src = source(base, name)
        target = dest/'inputs'/safe(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out, src.open('rb') as stream:
            shutil.copyfileobj(stream, out)


def question(entry, default):
    if isinstance(entry, list):
        return entry, default
    kind = entry['type']
    options = entry.get('options', [])
    if kind in ('single_choice', 'multiple_choice'):
        need(len(options) >= 2, 'Missing choices')
    prompt = entry['question'] + ''.join('\n\n- '+x for x in options)
    return [prompt, entry['answer']], kind


def hours(value):
    if value in ('pending', PENDING):
        return PENDING
    need(math.isfinite(value), 'Non-finite hours')
    return value


def total(values, declared=None):
    values = list(values)
    if declared is not None:
        declared = hours(declared)
    if PENDING in values:
        if declared not in (None,PENDING):
            need(sum(v for v in values if v!=PENDING) <= declared, 'Known hours exceed total')
        return hours(declared) if declared is not None else PENDING
    result = sum(values)
    if declared is not None and hours(declared) != PENDING:
        need(math.isclose(result, declared), '時數不符 / Hours mismatch')
    return result


def mix(item):
    values = item.get('delivery_mix', {})
    if values:
        total(map(hours, values.values()), item.get('hours'))
    return ' · '.join(f'{k} {hours(v)}' for k, v in values.items()) or PENDING


def normalize(raw, cb, partial=False):
    if isinstance(raw, Course):
        return raw
    data = Course(copy.deepcopy(raw))
    try:
        from jsonschema import Draft7Validator
    except ImportError:
        raise ValueError('Install dependencies with python -m pip install .') from None
    schema = cb.load(cb.ROOT/'tooling/schemas/course.schema.json')
    error = next(Draft7Validator(schema).iter_errors(data), None)
    if error:
        raise ValueError(error.json_path+' '+error.message[:160])
    locales = data.get('locales', ['zh-TW', 'en'])
    default = data.get('default_locale', locales[0])
    need(default in locales, 'default_locale')
    def translate(value):
        if not isinstance(value, dict):
            return value
        need(all(lang in value for lang in locales), 'Missing translation')
        return ' / '.join(value[lang] for lang in [default]+[k for k in locales if k!=default])

    mods = data['modules']
    for item in [data,*mods]:
        for field in ('name','goal','objective','knowledge','case','selfcheck','source','practice','exercise','expected','exception','evidence'):
            if field in item:
                item[field] = translate(item[field])
        if 'topics' in item:
            item['topics'] = list(map(translate, item['topics']))
    ids = sorted({m['stage'] for m in mods})
    stages = data.get('stages', [dict(id=i,title_zh=f'階段 {i}',title_en=f'Stage {i}') for i in ids])
    if not partial:
        need(sorted(s['id'] for s in stages) == ids, 'Stage mismatch')
    for item in [*mods, *stages]:
        if 'title' in item:
            titles = item['title']
            need(all(k in titles for k in locales), 'Missing title translation')
            item['title_zh'] = titles[default]
            item['title_en'] = ' / '.join(titles[k] for k in locales if k != default) or titles[default]
        for k in ('title_zh','title_en'):
            need(not re.search(r'[|\r\n<>\[\]]',item[k]), 'Invalid title')
    for m in mods:
        m['hours'] = hours(m['hours'])
        need(m['hours']==PENDING or m['hours']>0,'Invalid hours')
        mix(m)
        for entry in m.get('qa',[]):
            if isinstance(entry,dict):
                for key in ('answer','question'):
                    entry[key] = translate(entry[key])
                if 'options' in entry:
                    entry['options'] = list(map(translate,entry['options']))
        pairs = [question(q, cb.KINDS[i] if i < len(cb.KINDS) else 'short_answer')
                 for i, q in enumerate(m.get('qa', []))] if enabled(data,'quiz') else []
        m['qa'] = [p for p, _ in pairs]
        if not enabled(data,'lab'):
            for key in ('exercise','practice','expected','exception','evidence'):
                m[key] = m['selfcheck']
        m['kinds'] = [k for _, k in pairs]
        for name in documents(m):
            need(enabled(data, next(k for k,v in ROLES.items() if v == name)), 'Disabled document '+name)
    if not partial:
        for stage in stages:
            group = [m for m in mods if m['stage']==stage['id']]
            stage['hours'] = total((m['hours'] for m in group), stage.get('hours'))
            if all('delivery_mix' in m for m in group):
                keys = sorted(set().union(*(m['delivery_mix'] for m in group)))
                sums = {k:total(hours(m['delivery_mix'].get(k,0)) for m in group) for k in keys}
                if 'delivery_mix' in stage:
                    for k in set(sums)|set(stage['delivery_mix']):
                        total([sums.get(k,0)], stage['delivery_mix'].get(k,0))
                else:
                    stage['delivery_mix'] = sums
            mix(stage)
        data['total_hours'] = total((s['hours'] for s in stages), data.get('total_hours'))
    data['stages'] = stages
    return data


class Course(dict):
    """Normalized working copy. Never written over the original specification."""


def document(course, module, filename, generated):
    spec = documents(module).get(filename, {})
    if not spec or spec.get('mode') == 'generated':
        return generated
    text = source(course/'inputs', spec['file']).read_text(encoding='utf-8') if 'file' in spec else spec['content']
    need(text.strip(), 'Empty document '+filename)
    if spec.get('mode') == 'extended':
        return generated.rstrip()+'\n\n'+text
    need(text.startswith('# '), 'Custom document needs a title')
    return text


def resources(root, course, data, profiles):
    seen = set()
    links = {key:[] for key in profiles}
    for scope, items in [('shared', data.get('course_assets', [])), *((m['id'],m.get('assets',[])) for m in data['modules'])]:
        for a in items:
            target = safe(a['target'])
            name = f'resources/{scope}/{target.as_posix()}'
            need(name.casefold() not in seen, 'Duplicate target '+name)
            seen.add(name.casefold())
            need(target.suffix.lower() not in ('.md','.markdown','.html','.htm','.js','.svg'), 'Unsupported asset '+name)
            if a.get('type') == 'solution':
                need('student' not in a['editions'], 'Instructor only')
            if not a.get('copy',True):
                safe(a['source'])
                continue
            src = source(course/'inputs',a['source'])
            dest = root/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dest)
            for edition in a['editions']:
                profiles[edition].setdefault('copy',[]).append(name)
                profiles[edition]['attachments'].append(name)
                label = ' / '.join(a[k] for k in ('title_zh','title_en') if k in a) or target.name
                links[edition].append(f"- [{scope} · {label}]({name}) "+a.get('license',''))
    for edition, rows in links.items():
        if rows:
            name = edition+'-resources.md'
            (root/name).write_text('# 教學資源 / Resources\n\n'+'\n'.join(rows)+'\n',encoding='utf-8')
            profiles[edition]['pages'].append(name)
    return links


def adjust(text, role, data, module):
    if role == 'instructor_guide' and not enabled(data,'lab'):
        text = f"# {module['id']} · {module['title_zh']} / {module['title_en']}\n\n## 討論 / Discussion\n{module['case']}\n\n## 引導 / Facilitation\n{module['selfcheck']}\n\n{mix(module)}"
    if role == 'slides' and not enabled(data,'lab'):
        text = text.split('## 4.')[0]+f"## 4. 討論 / Discussion\n{module['selfcheck']}\n\n## 5. 回顧 / Review\n{module['objective']}"
    if role == 'instructor_guide' and module.get('delivery_mix'):
        text = re.sub(r'總時數 / Hours — .*', '時數配置 / Delivery mix — '+mix(module), text)
    if not enabled(data,'lab'):
        text = re.sub(r'(?ms)^## [346]\. (?:課堂練習|我的交付紀錄|實作 / Practice|交付證據).*?(?=^## |\Z)', '', text)
        text = re.sub(r'(?m)^.*Practical_Assessment_Link.md.*$', '', text)
        text = text.replace(' · [實驗 / Lab](Lab_Guide.md)', '')
    if not enabled(data,'quiz'):
        text = re.sub(r'(?ms)^## 5\. 評量 / Assessment.*?(?=^## |\Z)', '', text)
    if not enabled(data,'handbook'):
        text = text.replace('[學員手冊 / Handbook](Student_Handbook.md)', '課程規格 / Specification')
    sections = iter(range(1,100))
    return re.sub(r'^## [0-9]+\.',lambda _:f'## {next(sections)}.',text,flags=re.M)


def home(template,data):
    markers = {'Instructor Guide':'instructor_guide','Presentation /':'slides','Student Handbook':'handbook',
               'Lab Guide':'lab','Question Bank':'quiz','Practical Assessment':'lab','Capstone /':'capstone'}
    lines = [line for line in template.splitlines() if not any(k in line and not enabled(data,v) for k,v in markers.items())]
    if data.get('features'):
        lines = [line for line in lines if not ('coursebind.py slides' in line and not enabled(data,'slides'))]
    if any(a.get('copy',True) and 'instructor' in a['editions'] for a in data.get('course_assets',[])+[a for m in data['modules'] for a in m.get('assets',[])]):
        lines.append('\n[教學資源 / Resources](instructor-resources.md)')
    return '\n'.join(lines)


def export(root, edition, fmt):
    """Combine only verified edition pages. Do not follow links to other files."""
    from playwright.sync_api import sync_playwright
    import json
    import subprocess
    import tempfile
    site = root/'site'/edition
    manifest = json.loads((site/'build_manifest.json').read_text())
    out = root/'dist'/f'{edition}.{fmt}'
    need(out.resolve()==out and not out.exists(), 'Choose a fresh export destination: '+str(out))
    out.parent.mkdir(exist_ok=True)
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        parts = []
        for entry in sorted(manifest['pages'],key=lambda name:(name!='index.html',name)):
            path = source(site,entry)
            page.goto(path.as_uri())
            parts.append(page.locator('main.document').evaluate("""node => {
                const title = document.querySelector('.hero h1');
                if (title) node.prepend(title.cloneNode(true));
                node.querySelectorAll('span[lang]').forEach(s=>{if (!s.previousSibling?.textContent.trim().endsWith('/')) s.before(' / ')});
                node.querySelectorAll('[id]').forEach(x=>x.removeAttribute('id'));
                node.querySelectorAll('a').forEach(a=>a.replaceWith(...a.childNodes));
                node.querySelectorAll('img').forEach(i=>{
                    if (!i.src.startsWith('data:image/')) i.replaceWith(i.alt)
                });
                return node.innerHTML
            }"""))
        title = json.loads((root/'00_Program_Management/curriculum.json').read_text(encoding='utf-8')).get('name',root.name)
        import html
        book = '<!doctype html><meta charset="utf-8"><title>'+html.escape(title)+'</title>'
        book += '<style>body{font:11pt/1.6 sans-serif;color:#103945}h1{font-size:21pt;color:white;background:#103945;padding:16pt;border-bottom:5pt solid #94e6cd}img{max-width:100%}h1,h2,h3{break-after:avoid}tr{break-inside:avoid}h2{color:#087560}section+section{break-before:page}table{border-collapse:collapse}td,th{border:1px solid #abc;padding:5px}pre{white-space:pre-wrap}svg{max-width:100%}</style>'
        book += ''.join('<section>'+p+'</section>' for p in parts)
        result = Path(tmp)/out.name
        if fmt == 'pdf':
            page.set_content(book)
            page.pdf(path=result,print_background=True,format='A4',margin=dict.fromkeys(('top','bottom','left','right'),'16mm'))
        else:
            try:
                import pypandoc
            except ImportError:
                raise ValueError('Install with python -m pip install ".[export]"') from None
            subprocess.run([pypandoc.get_pandoc_path(),'--sandbox','-f','html','-t',fmt,'-o',str(result)],
                           input=book.encode(),cwd=tmp,check=True)
        browser.close()
        with out.open('xb') as target, result.open('rb') as stream:
            shutil.copyfileobj(stream,target)
    print(out)
