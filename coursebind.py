"""Local bilingual course drafts. Run python3 -B coursebind.py --help."""
from pathlib import Path
if __package__:
    from .tooling import publishing as pub, extensions as ext, authoring_tools
else:
    from tooling import publishing as pub, extensions as ext, authoring_tools
import argparse, json, re, shutil, subprocess, sys, os, tempfile, zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
VERSION = '2.0.3'
BUNDLE = ROOT / 'tooling' / 'runtime'
PM = '00_Program_Management'
MOD = '02_Training_Modules'
QA = '05_Assessment_and_Certification'
KIT = QA + '/Practical_Assessment_Kit'
RES = '06_Instructor_Resources'
KINDS = ['Knowledge / 知識理解','Scenario / 情境分析','Judgment / 工程判斷','Practice / 實作設計','Exception / 異常處理']
PENDING = '待核准 / Pending'
MODULE_TEMPLATES = (
    'Assessment_Link.md', 'Instructor_Guide.md', 'Lab_Guide.md',
    'Module_Specification.md', 'Practical_Assessment_Link.md',
    'Presentation_Outline.md', 'Student_Handbook.md', 'lab/worksheet.md',
)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read(p):
    return p.read_text(encoding='utf-8')

def load(p):
    return json.loads(read(p))

def put(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False, indent=2)
    with p.open('x', encoding='utf-8') as f:
        f.write(data.rstrip()+'\n')

def baseline():
    import hashlib
    manifest=load(ROOT/'tooling/bundle.json')
    require(manifest.get('version')==VERSION and manifest.get('files'),'本機基準清單不完整')
    for rel,expected in manifest['files'].items():
        require(rel.startswith(('tooling/runtime/', 'templates/')) and '..' not in Path(rel).parts, 'Invalid manifest path')
        path=ROOT/rel
        require(path.is_file() and path.resolve()==path and hashlib.sha256(path.read_bytes()).hexdigest()==expected,'內附檔案缺失或變更 '+rel)
    print('CourseBind', VERSION, 'OK',len(manifest['files']),'files')

def folder(m):
    return f"{MOD}/Stage_{m['stage']:02}_Training/{m['id']}"

def validate(data, partial=False):
    data=ext.normalize(data,sys.modules[__name__],partial)
    for k in ('name','goal','prefix'):
        require(isinstance(data.get(k),str) and data[k].strip(),f'缺少 {k}')
    prefix=data['prefix']
    require(re.fullmatch('[A-Z][A-Z0-9]{1,11}',prefix),'請使用新的英文大寫課程代號')
    seen=set()
    require(data['modules'],'課程至少需要一個模組')
    for m in data['modules']:
        i=m['id']
        for k in ('objective','knowledge','case','exercise','practice','selfcheck','evidence','expected','exception','source'):
            require(isinstance(m.get(k),str) and m[k].strip(),f'{i} 缺少 {k}')
        require(isinstance(m.get('topics'),list) and m['topics'] and all(isinstance(t,str) and t.strip() for t in m['topics']),f'{i} topics')
        require(type(m['stage']) is int,i+' stage')
        require(re.fullmatch(prefix+r'-[1-9](?!00)[0-9]{2}',i) and i not in seen and m['stage']==int(i[-3]),f'代號重複、格式或階段有誤 {i}')
        seen.add(i)
        for k in ('title_zh','title_en'):
            require(m[k].strip() and not re.search(r'[|\r\n<>\[\]]',m[k]),f'{i} {k}')
        require(m['hours']==PENDING or type(m['hours']) in (int,float) and 0<m['hours']<float('inf'),i+' hours')
        require(all(isinstance(pair,list) and len(pair)==2 and all(isinstance(s,str) and s.strip() for s in pair) for pair in m['qa']),i+' 題庫格式錯誤')
    return data

def register_scope(path, label):
    require(path.is_file(),f'缺少 {path.name}')
    ids=[]
    active=False
    for line in read(path).splitlines():
        row=line.strip()
        if not row.startswith('|'):
            active=False
            continue
        key=row.strip('|').split('|',1)[0].strip()
        if key.upper()=='ID':
            active=True
        elif active and key and not re.fullmatch(r':?-+:?',key):
            require(key not in ids,f'{path.name} 重複 ID {key}')
            ids.append(key)
    return quantity(len(ids),label) if ids else {'project':'專題待核准','deliverable':'交付物待核准'}[label]

def quantity(n, label):
    return f"{n} {label}" + ('' if n==1 else 's')

def course_home(course, data, curriculum):
    mods=data['modules']
    n=len(mods)
    hours=curriculum['total_hours']
    enabled_cap=ext.enabled(data,'capstone')
    cap=course/'04_Capstone_Projects'
    decks=[course/folder(m)/'Presentation.pptx' for m in mods]
    counts=[pptx(d) for d in decks if d.is_file()]
    fields=dict(NAME=data['name'],MODULES=quantity(n,'module'),COUNT=n,
                HOURS='時數待核准' if hours==PENDING else quantity(hours,'hour'),
                DECKS=len(counts),SLIDES=quantity(sum(counts),'slide'),LABS=quantity(n,'lab'),
                QUESTIONS=quantity(sum(len(m['qa']) for m in mods),'question'),KEYS=quantity(n,'key'),
                RUBRICS=quantity(n,'rubric'),GATES=quantity(len(curriculum['stages']),'gate'),
                PROJECTS=register_scope(cap/'Project_Catalog.md','project') if enabled_cap else '',
                DELIVERABLES=register_scope(cap/'Deliverable_Register.md','deliverable') if enabled_cap else '')
    template=read(course/'templates/Course.md')
    template=ext.home(template,data)
    return re.sub(r'@([A-Z]+)@',lambda m:str(fields[m[1]]),template)

def resource_section(text):
    heading='## Training resources / 教材索引'
    require(text.count(heading)==1,'教材索引標題缺漏或重複')
    return text.split(heading)[1].split('\n## ')[0].strip()

def document_title(path):
    labels = {
        'Training_Schedule':'課程排程', 'Instructor_Guide_Index':'講師指南索引',
        'Student_Handbook_Index':'學員手冊索引', 'Presentation_Index':'簡報索引',
        'Lab_Guide_Index':'實作指南索引', 'Question_Bank_Index':'題庫索引',
        'Index':'實作評量索引', 'Program_Charter':'課程章程', 'Training_RACI':'培訓權責分工',
        'Multi_Site_Operating_Model':'多據點運作模式', 'KPI':'績效指標',
        'Pre_Course_Requirements':'課前要求', 'Candidate_Assessment':'學員入學評量',
        'Individual_Development_Plan':'個人發展計畫', 'Material_Standard':'教材規範',
        'Module_Development_Template':'模組開發範本', 'Project_Catalog':'專題目錄',
        'Deliverable_Register':'交付物清單', 'Project_Templates':'專題範本'
    }
    path = Path(path)
    if path.stem == 'README':
        return {'03_Standard_Lab_Environment':'標準實驗環境 / Standard lab environment',
                '07_Reusable_Components':'可重用元件 / Reusable components',
                '08_Graduate_Development':'結訓後發展 / Graduate development'}[path.parent.name]
    return labels[path.stem]+' / '+path.stem.replace('_',' ')


def render(root,data,course):
    data=validate(data)
    def write(name,value):
        put(root/name,value)
    mods=data['modules']
    stages={s['id']:s for s in data['stages']}
    profile=default_profile('student',course)
    profile.update(title=data['name']+' · 學員草案 / Student draft',pages=[PM+'/Curriculum_Overview.md',PM+'/Training_Schedule.md','01_Admission_Assessment/Pre_Course_Requirements.md'],attachments=[],copy=[])
    curriculum={'name':data['name'],'version':'draft','stages':data['stages'],'total_hours':data['total_hours'],
                'modules':[{k:m[k] for k in ('id','stage','title_zh','title_en','hours','topics','practice','evidence')} for m in mods]}
    for key in ('metadata','delivery_mode','features','locales','default_locale','profile'):
        if key in data:
            curriculum[key]=data[key]
    for row, module in zip(curriculum['modules'],mods):
        for key in ('delivery_mix','title'):
            if key in module:
                row[key]=module[key]
    write(PM+'/curriculum.json',curriculum)
    indexes={
      RES+'/Instructor_Guide_Index.md':'模組 / Module|課程名稱 / Module title|時數配置 / Delivery mix|合計 / Total',
      RES+'/Student_Handbook_Index.md':'ID|Course / 課程|時數 / Hours|手冊 / Handbook',
      RES+'/Presentation_Index.md':'模組 / Module|中文 / Chinese|英文 / English|時數 / Hours|頁數 / Slides|簡報 / Presentation',
      RES+'/Lab_Guide_Index.md':'模組 / Module|方式 / Mode|指南 / Guide',
      QA+'/Question_Bank_Index.md':'Module / 模組|Questions / 題目|Key / 答案',
      KIT+'/Index.md':'模組 / Module|評分規準 / Rubric',
      PM+'/Training_Schedule.md':'模組 / Module|Course / 課程|時數 / Hours'}
    tables={p:'# '+document_title(p)+'\n' for p in indexes}
    overview='# '+data['name']+'\n\n## 1. Program design / 課程設計\n'+data['goal']+'\n\n## 2. Delivery mix / 時數配置\n理論、實驗、現場、評量與總時數 / Theory, lab, field, assessment and total hours — '+PENDING+'\n\n## 3. Detailed curriculum / 詳細課綱\n'
    overview=overview.replace('理論、實驗、現場、評量與總時數 / Theory, lab, field, assessment and total hours — '+PENDING,
        '總時數 / Total hours — '+str(data['total_hours'])+' '+data.get('delivery_mode','')+'\n\n'+
        '\n'.join('- '+k+' — '+str(v) for k,v in data.get('metadata',{}).items()))
    for s, stage in stages.items():
        label=stage['title_zh']+' / '+stage['title_en']
        overview+=f'\n### Stage {s:02} — {label} ({stage["hours"]})\n\n{ext.mix(stage)}\n\n階段檢核 / Gate — {PENDING}\n'
        write(f'{QA}/Stage_Gate_Checklists/Stage_{s:02}.md',f'# 第 {s:02} 階段檢核 / Stage {s:02} Gate\n\n{PENDING}。核對交付、補訓與複評紀錄。 / Check evidence and reassessment records.')
        for p,h in indexes.items():
            tables[p]+=f'\n## Stage {s:02} · {label}\n\n|{h}|\n|'+'---|'*(h.count('|')+1)+'\n'
        for m in (x for x in mods if x['stage']==s):
            i=m['id']; d=folder(m); h=m['hours']
            name=m['title_zh']+' / '+m['title_en']
            activity=m['practice']+'\n\n'+m['evidence'] if ext.enabled(data,'lab') else m['selfcheck']
            overview+=f"\n#### {i}｜{name} ({h})\n\n"+' · '.join(m['topics'])+'\n\n'+activity+'\n\n'+ext.mix(m)+'\n'
            for role, rel in ext.ROLES.items():
                if not ext.enabled(data,role):
                    continue
                t=course/'templates/module'/rel
                text=read(t).format(**m,name=name,topic=' / '.join(m['topics']))
                text=ext.adjust(text,role,data,m)
                write(d+'/'+rel,ext.document(course,m,rel,text))
                if role in ('handbook','lab','worksheet','specification'):
                    profile['pages'].append(d+'/'+rel)
            if ext.enabled(data,'lab'):
                profile['copy'].append(d+'/lab/fixture.json')
                write(d+'/lab/fixture.json',dict(mode='tabletop',synthetic=True,input=m['exercise']))
            if m['qa']:
                profile['pages'].append(f'{QA}/Question_Bank/{i}.md')
            for n,sub in enumerate(('Question_Bank','Answer_Keys')):
                if m['qa']:
                    write(f'{QA}/{sub}/{i}.md',f'# {i} · {name} · {sub}\n\n'+PENDING+'\n'+''.join(f'\n## {i}-Q{j:02} — {kind}\n\n{pair[n]}\n' for j,(kind,pair) in enumerate(zip(m['kinds'],m['qa']),1)))
            if ext.enabled(data,'lab'):
                write(f'{KIT}/Module_Rubrics/{i}.md',f"# {i} · Rubric / 評鑑提案\n\n{m['evidence']}\n\n{m['expected']}\n\n缺證據時請補交再複評。 / Resubmit incomplete evidence for review.\n\n{PENDING}")
            b='../'+d
            rows=[f'[{i}]({b}/Instructor_Guide.md)|{name}|'+ext.mix(m)+'|'+str(h),f'{i}|{name}|{h}|[閱讀 / Read]({b}/Student_Handbook.md)',
                f"{i}|{m['title_zh']}|{m['title_en']}|{h}|待製作 / Not built|[大綱 / Outline]({b}/Presentation_Outline.md)",
                f'{i}|桌面推演 / Tabletop|[指南 / Guide]({b}/Lab_Guide.md)',f'{i}|[題目 / Questions](Question_Bank/{i}.md)|[答案 / Key](Answer_Keys/{i}.md)',f'{i}|[評分規準 / Rubric](Module_Rubrics/{i}.md)',f'{i}|{name}|{h}']
            for p,row in zip(indexes,rows):
                tables[p]+='|'+row+'|\n'
    for flag,(p,content) in zip(('instructor_guide','handbook','slides','lab','quiz','lab','schedule'),tables.items()):
        if ext.enabled(data,flag):
            write(p,content)
    for j,title in enumerate(['Capstone / 專題','Technology / 技術','Schedule / 排程','Assessment / 評量','CL / 能力等級','Multi-site / 多據點','Materials / 教材','KPI / 績效指標'],4):
        if j==4 and not ext.enabled(data,'capstone'):
            continue
        overview+=f'\n## {j}. {title}\n\n{PENDING}\n'
    write(PM+'/Curriculum_Overview.md',overview)
    instructor=dict(default_profile('instructor',course),copy=[],pages=['README.md']+[f'{n:02}_*/**/*.md' for n in range(9)],title=data['name']+' · 講師草案 / Instructor draft')
    instructor['attachments']=['02_Training_Modules/**/*.pptx','02_Training_Modules/**/fixture.json']
    profiles={'student':profile,'instructor':instructor}
    ext.resources(root,course,data,profiles)
    for edition,config in profiles.items():
        write('site_builder/profiles/'+edition+'.json',config)
    write('README.md',course_home(course,data,curriculum))

def sync(root,data):
    import hashlib
    record=root/'.generated.json'
    require(not record.is_symlink(),'拒絕符號連結')
    old=load(record) if record.exists() else {}
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        render(stage,data,root)
        index=stage/pub.INDEX
        lines=read(index) if ext.enabled(data,'slides') else ''
        for m in data['modules']:
            deck=root/folder(m)/'Presentation.pptx'
            if deck.exists() and lines:
                row=next(l for l in lines.splitlines() if l.startswith('|'+m['id']+'|'))
                lines=lines.replace(row,row.replace('|待製作 / Not built|',f'|{pptx(deck)}|')[:-1]+f' [PPTX](../{folder(m)}/Presentation.pptx)|')
        if lines:
            index.write_text(lines,encoding='utf-8')
        files={p.relative_to(stage).as_posix():digest(p) for p in stage.rglob('*') if p.is_file()}
        require(not old.keys()-files.keys(),'不自動移除或更名既有教材')
        changed=[]
        for rel,new in files.items():
            p=root/rel
            require(p.resolve()==p,'拒絕符號連結 '+rel)
            if rel in old and new==old[rel]:
                require(p.is_file(),'缺檔 '+rel)
                continue
            require(not p.exists() or digest(p) in (old.get(rel),new),'手工修改衝突，請先比對 '+rel)
            changed.append(rel)
        for rel in changed:
            p=root/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(stage/rel,p)
        record.write_text(json.dumps(files,indent=2),encoding='utf-8')
        print('已更新',len(changed),'個檔案')

def create(dest,data,base=None):
    prepared=validate(data)
    require(not dest.exists(),'目標已存在，請換名稱或使用 sync')
    require(not dest.is_symlink(),'拒絕符號連結')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        r=Path(tmp)/'course'
        # Copy only packaged files. Local notes and caches stay in the workspace.
        for rel in load(ROOT/'tooling/bundle.json')['files']:
            source=ROOT/rel
            if source.is_relative_to(BUNDLE):
                target=source.relative_to(BUNDLE)
                if target.parts[0] not in ('site_builder','md2html_tool') or 'profiles' in target.parts:
                    continue
            elif source.is_relative_to(ROOT/'templates'):
                target=source.relative_to(ROOT)
            else:
                continue
            require(source.resolve()==source and not target.is_absolute() and '..' not in target.parts, 'Invalid asset path')
            (r/target).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,r/target)
        shutil.copyfile(BUNDLE/'.gitignore',r/'.gitignore')
        # Standalone courses install dependencies without registering a second CLI.
        project = read(ROOT/'pyproject.toml').split('[project.scripts]', 1)[0]
        project += '[build-system]\nrequires = ["setuptools>=77"]\nbuild-backend = "setuptools.build_meta"\n\n[tool.setuptools]\npy-modules = []\n'
        put(r/'pyproject.toml',project.replace('name = "coursebind"',f'name = "{data["prefix"].lower()}-training"'))
        for name in ['AGENTS.md','.github/copilot-instructions.md','.vscode/extensions.json','.vscode/settings.json','docs/CourseBind_Standard.md']:
            put(r/name,read(ROOT/name).replace('./tooling/README.md','./TOOLING.md'))
        put(r/'.vscode/launch.json',launch())
        for directory, names in (
            ('docs/ai_authoring', ('WORKFLOW.md', 'CONTENT.md', 'REVIEW.md', 'plan.example.json')),
            ('.github/prompts', ('coursebind-plan.prompt.md', 'coursebind-generate.prompt.md', 'coursebind-review.prompt.md')),
            ('.agents/skills/coursebind', ('SKILL.md',)),
            ('.github/skills/coursebind', ('SKILL.md',)),
        ):
            for name in names:
                put(r/directory/name, read(ROOT/directory/name))
        for filename in ('tooling/extensions.py','tooling/publishing.py','tooling/authoring_tools.py','tooling/schemas/course_request.schema.json','NOTICE.md','LICENSE'):
            put(r/filename,read(ROOT/filename))
        put(r/'Start_Here.html',read(ROOT/'docs/Start_Here.html').replace('href="CourseBind_Standard.md"', 'href="docs/CourseBind_Standard.md"'))
        put(r/'Authoring.html',read(ROOT/'docs/Authoring.html'))
        put(r/'training.py',read(ROOT/'templates/training.py'))
        ext.package(data,base or ROOT,r)
        put(r/pub.POLICY,pub.proposal(prepared))
        put(r/'course.json',data)
        put(r/'TOOLING.md',read(ROOT/'tooling/README.md'))
        put(r/'tooling/schemas/course.schema.json',read(ROOT/'tooling/schemas/course.schema.json'))
        put(r/'AUTHORING.md',read(ROOT/'docs/Authoring.md'))
        put(r/'RELEASE_NOTES.md','# Draft / 初稿\n\n'+'由 CourseBind 產生 / Generated by CourseBind '+VERSION)
        put(r/'VALIDATION.md','# Validation / 驗證\n\n待記錄日期、指令、結果、例外及審查人。 / Record the date, commands, results, exceptions and reviewer.')
        for group,names in [(PM,'Program_Charter Training_RACI Multi_Site_Operating_Model KPI'),('01_Admission_Assessment','Pre_Course_Requirements Candidate_Assessment Individual_Development_Plan'),(RES,'Material_Standard Module_Development_Template'),('04_Capstone_Projects','Project_Catalog Deliverable_Register Project_Templates'),('03_Standard_Lab_Environment','README'),('07_Reusable_Components','README'),('08_Graduate_Development','README')]:
            if group.startswith('04_') and not ext.enabled(data,'capstone'):
                continue
            for name in names.split():
                put(r/group/(name+'.md'),'# '+document_title(Path(group)/(name+'.md'))+'\n\n'+PENDING+'\n\n負責人、來源、適用範圍與審查日期待填。 / Specify owner, source, scope and review date.')
        put(r/'.vscode/tasks.json',tasks(True))

        put(r/'coursebind.py',read(ROOT/'coursebind.py'))
        for edition in ['student','instructor']:
            put(r/'defaults'/(edition+'.json'),load(BUNDLE/'site_builder/profiles'/(edition+'.json')))
        sync(r,data)
        r.rename(dest)
    print(dest)

def pptx(path):
    with zipfile.ZipFile(path) as z:
        pres=ET.fromstring(z.read('ppt/presentation.xml'))
        size=pres.find('{*}sldSz')
        require(abs(int(size.get('cx'))/int(size.get('cy'))-16/9)<0.002,'非 16:9')
        slides=pres.findall('{*}sldIdLst/{*}sldId')
        require(slides,'空白簡報')
        def targets(rel):
            return {e.get('Id'):e.get('Target') for e in ET.fromstring(z.read(rel)) if e.get('TargetMode')!='External'}
        import posixpath
        mapping=targets('ppt/_rels/presentation.xml.rels')
        for n,s in enumerate(slides,1):
            ref=next(v for k,v in s.attrib.items() if k.endswith('}id'))
            slide=posixpath.normpath(posixpath.join('ppt',mapping[ref])).lstrip('/')
            parent,filename=posixpath.split(slide)
            notes=[v for v in targets(parent+'/_rels/'+filename+'.rels').values() if 'notesSlides/' in v]
            require(len(notes)==1,f'第 {n} 頁缺少備註')
            xml=ET.fromstring(z.read(posixpath.normpath(posixpath.join(parent,notes[0])).lstrip('/')))
            require(any(t.text and t.text.strip() for sp in xml.findall('.//{*}sp') if sp.find('.//{*}ph[@type="body"]') is not None for t in sp.findall('.//{*}t')),f'第 {n} 頁備註空白')
        return len(slides)

def check(r,site=False):
    data=load(r/'course.json')
    data=validate(data)
    pub.quality(data)
    pub.bank_action(r,data,KINDS,'optional')
    with tempfile.TemporaryDirectory() as tmp:
        ref=Path(tmp)
        render(ref,data,r)
        import hashlib
        recorded=load(r/'.generated.json')
        for p in ref.rglob('*'):
            if not p.is_file():
                continue
            rel=p.relative_to(ref)
            actual=r/rel
            require(actual.is_file(),f'缺少 {rel}')
            if rel.parts[0]=='resources':
                require(p.read_bytes()==actual.read_bytes(), 'Asset drift '+str(rel))
            elif rel.parts[0]==MOD and p.suffix=='.md':
                require(recorded.get(rel.as_posix())==hashlib.sha256(p.read_bytes()).hexdigest(),
                        f'教材來源已變更 / Run sync: {rel}')
                if rel.name=='Presentation_Outline.md':
                    module=next(m for m in data['modules'] if m['id']==rel.parent.name)
                    pub.plan(module,read(actual))
                    continue
                headings=lambda x: re.findall(r'^#{1,2} .+',read(x),re.M)
                require(headings(p)==headings(actual),f'章節不一致 {rel}')
                for body in re.split(r'^## .+\n',read(actual),flags=re.M)[1:]:
                    require(body.strip(),f'空章節 {rel}')
                    plain=re.sub(r'\]\([^)]+\)',']',body)
                    require(not ext.bilingual(data) or pub.bilingual(plain),f'章節缺少雙語 {rel}')
            elif rel==Path('README.md'):
                require(resource_section(read(p))==resource_section(read(actual)),'README 教材索引不一致，請執行 sync')
            elif rel.name!='Presentation_Index.md':
                require(read(p)==read(actual),f'與 course.json 不符 {rel}')
        student=load(ref/'site_builder/profiles/student.json')
        lines=read(r/RES/'Presentation_Index.md').splitlines() if ext.enabled(data,'slides') else []
        for m in data['modules'] if lines else []:
            i=m['id']; d=folder(m)
            deck=r/d/'Presentation.pptx'
            row=[l for l in lines if l.startswith('|'+i+'|')]
            expected=next(l for l in read(ref/RES/'Presentation_Index.md').splitlines() if l.startswith('|'+i+'|'))
            if deck.exists():
                count=pptx(deck)
                expected=expected.replace('待製作 / Not built',str(count))[:-1]+f' [PPTX](../{d}/Presentation.pptx)|'
                print(i,count,'slides')
            require(row==[expected],f'簡報索引錯誤，應為 {expected}')
        for path in student['pages'] + [p for p in student['copy'] if Path(p).suffix.lower() in ('.txt','.csv','.json')]:

            body=read(r/path)
            for mod in data['modules']:
                if ext.enabled(data,'lab'):
                    require(len(mod['expected'])<16 or mod['expected'] not in body,'疑似實作解答外洩 '+path)
                for _,answer in mod['qa']:
                    require(len(answer)<16 or answer not in body,'疑似答案外洩 '+path)
        if site:
            run(r,'site_builder','--check')
            for edition in ('student','instructor'):
                pub.links(r/'site'/edition)
            out=r/'site/student'
            allowed={p[:-3]+'.html' for p in student['pages']}|{'index.html','build_manifest.json'}
            allowed.update(student['copy'])
            for edition in ('student','instructor'):
                expected_assets=set(load(ref/f'site_builder/profiles/{edition}.json')['copy'])
                target=r/'site'/edition
                actual_assets={p.relative_to(target).as_posix() for p in (target/'resources').rglob('*') if p.is_file()}
                require(actual_assets=={p for p in expected_assets if p.startswith('resources/')}, 'Resource edition mismatch')
            actual={p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}
            require(actual==allowed,'學員版檔案差異 '+str(actual^allowed))
            home=read(out/'index.html')
            import html
            text=html.unescape(' '.join(re.sub('<[^>]+>','',read(p)) for p in out.rglob('*.html')))
            for m in data['modules']:
                d=folder(m)
                require(not ext.enabled(data,'handbook') or f'href="{d}/Student_Handbook.html"' in home,'首頁漏發 '+d)
                for _,answer in m['qa']:
                    require(len(answer)<16 or answer not in text,'疑似答案外洩 '+d)
    print('草案檢查通過。未授權發行或評分。 / Draft checks passed. Publication and grading are not authorized.')

def run(r,module,*args):
    subprocess.run([sys.executable,'-B','-m',module,*args],cwd=r,check=True)

def build(r):
    check(r)
    for edition in ('student','instructor'):
        out=r/'site'/edition
        require(not (out.parent/('.'+edition+'.building')).exists(),'建置暫存已存在')
        require(out.resolve()==out,'網站路徑不可使用符號連結')
        if out.exists():
            m=load(out/'build_manifest.json')
            from hashlib import sha256
            hashes={k:v['output_sha256'] for group in ('pages','assets') for k,v in m[group].items()}
            for p in out.rglob('*'):
                if p.is_file() and p!=out/'build_manifest.json':
                    require(hashes.get(p.relative_to(out).as_posix())==sha256(p.read_bytes()).hexdigest(),f'網站有人工修改或額外檔案 {p}')
    run(r,'site_builder')
    check(r,True)

def preview(r,p):
    rel=p.resolve().relative_to(r)
    require(p.suffix.lower()=='.md' and rel.parts[0]!='site','請選擇來源 Markdown')
    out=r/'site/preview'/rel.with_suffix('.html')
    require(out.resolve()==out,'預覽路徑不可使用符號連結')
    out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():
        import time
        out=out.with_name(out.stem+'-'+str(time.time_ns())+'.html')
    run(r,'md2html_tool',str(p.resolve()),'-o',str(out))
    print(out)

def default_profile(name, course):
    return load((course/'defaults' if (course/'defaults').exists() else BUNDLE/'site_builder/profiles')/(name+'.json'))

def tasks(course=False):
    entries=[('同步草案 / Sync',['sync']),('檢查草案 / Check',['check']),('建置兩版 / Build',['build']),('驗證兩版 / Verify',['verify']),('預覽目前講義 / Preview',['preview','${file}'])] if course else [('核對內附檔案 / Baseline',['baseline']),('建立課程 / Create',['create','examples/starter/course.json','courses/${input:folder}']),('建立示範 / Demo',['create','examples/OPS.json','courses/OPS']),('驗證工具 / Tests',['test'])]
    if not course:
        entries.append(('多語範例 / Multilingual demo',['create','examples/reading/course.json','courses/WX']))
    if course:
        entries.extend([('匯出簡報 / Export PPTX',['export','pptx']),('產生待審政策 / Policy',['policy']),('匯出雙版題庫 / Banks',['banks']),('發布前檢查 / Preflight',['preflight'])])
    return dict(version='2.0.0',tasks=[dict(label=label,type='process',command='${command:python.interpreterPath}',args=['-B','coursebind.py',*args],options=dict(cwd='${workspaceFolder}'),problemMatcher=[]) for label,args in entries],inputs=[] if course else [dict(id='folder',type='promptString',description='新課程資料夾名稱 / New course folder',default='NEW')])

def launch():
    return {'version':'0.2.0','configurations':[dict(name=n,type='debugpy',request='launch',program='${workspaceFolder}/coursebind.py',cwd='${workspaceFolder}',args=a) for n,a in [('Convert current Markdown to HTML',['preview','${file}']),('Build HTML site',['build']),('Check HTML site is current',['verify'])]]}

def main():
    ap=argparse.ArgumentParser(description='CourseBind · Bilingual course authoring and publishing')
    ap.add_argument('--version', action='version', version='CourseBind '+VERSION)
    sub=ap.add_subparsers(dest='cmd',required=True)
    for name in ('baseline','create','check','sync','build','verify','preview','test','pptx','slides','policy','banks','preflight'):
        a=sub.add_parser(name)
        if name=='create':
            a.add_argument('spec', type=Path, nargs='?', default=ROOT/'examples/starter/course.json',
                           help='課程 JSON，預設使用入門範例 / Course JSON (default: starter)')
            a.add_argument('dest', type=Path)
        if name in ('preview','pptx'):
            a.add_argument('file',type=Path)
    for name in ('progress','assemble'):
        a=sub.add_parser(name,help='檢查編寫進度' if name=='progress' else '合併完整模組為課程草案')
        a.add_argument('draft',type=Path)
        if name=='assemble':
            a.add_argument('--output',type=Path)
    export=sub.add_parser('export',help='匯出缺少的簡報 / Generate missing PowerPoint decks')
    export.add_argument('format',choices=['pptx'])
    a=ap.parse_args()
    if a.cmd in ('progress','assemble'):
        return authoring_tools.run(a,sys.modules[__name__])
    workspace = Path.cwd().resolve() if __package__ else ROOT
    if a.cmd in ('sync','check','build','verify','policy','banks','preflight','slides','export','preview'):
        require((workspace/'defaults').is_dir(),'請在已建立的課程資料夾執行 / Run inside a generated course')
        require(all(not p.is_symlink() for p in workspace.rglob('*') if not {'.git','.venv','node_modules'}.intersection(p.parts)),'請先移除課程內的符號連結或改用一般檔案')
    if a.cmd in ('create','baseline'):
        baseline()
        if a.cmd=='create':
            create(a.dest.absolute(),load(a.spec),a.spec.resolve().parent)
    elif a.cmd=='test':
        require((ROOT/'tests').is_dir() and BUNDLE.exists(),'請從原始碼執行 / Run tests from the source checkout')
        run(ROOT,'unittest','discover','-s','tests','-v')
        run(ROOT/'tooling','unittest','discover','-s','tests','-v')
        subprocess.run([sys.executable,'-B','-m','unittest','test_md2html','test_site_builder'],cwd=BUNDLE,env=dict(os.environ,PYTHONPATH='tests'),check=True)
    elif a.cmd=='pptx':
        print(pptx(a.file),'slides')
    elif a.cmd=='preview':
        preview(workspace,a.file)
    else:
        data=load(workspace/'course.json')
        data=validate(data)
        if a.cmd=='policy':
            dest=workspace/'assessment_policy.proposed.json'
            put(dest,pub.proposal(data))
            print('待審草稿',dest)
        elif a.cmd=='banks':
            check(workspace)
            pub.bank_action(workspace,data,KINDS,'write')
        elif a.cmd in ('slides','export'):
            if not ext.enabled(data,'slides'):
                return
            check(workspace)
            pub.slides(workspace,data,folder,pptx)
            sync(workspace,data)
            check(workspace)
        elif a.cmd=='preflight':
            check(workspace,True)
            pub.preflight(workspace,data,folder,KINDS)
        elif a.cmd=='sync':
            sync(workspace,load(workspace/'course.json'))
        elif a.cmd=='build':
            build(workspace)
        else:
            check(workspace,a.cmd=='verify')

def cli():
    try:
        main()
    except (ImportError,ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError,zipfile.BadZipFile,ET.ParseError) as e:
        sys.exit(f'停止 / STOP — {e}')


if __name__=='__main__':
    cli()
