"""Local course tools. No scoring, external publishing or automatic approval."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
from html.parser import HTMLParser

QA='05_Assessment_and_Certification'
INDEX='06_Instructor_Resources/Presentation_Index.md'
POLICY='assessment_policy.json'
BANKS=('question_bank.json','student_questions.json')

def need(condition,message):
    if not condition:
        raise ValueError(message)

def read(p):
    return p.read_text(encoding='utf-8')

def dump(data):
    return json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'

def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def bilingual(s):
    return bool(re.search('[一-鿿]',s) and re.search('[a-zA-Z]{2,}',s))

def quality(data):
    from tooling.extensions import bilingual as requires_both
    dual=requires_both(data)
    seen=set()
    for m in data['modules']:
        i=m['id']
        need(not dual or re.search('[一-鿿]',m['title_zh']) and re.search('[A-Za-z]',m['title_en']),i+' 中英文標題錯誤')
        for key in ('knowledge','objective','case','practice','exercise','selfcheck','expected','exception','evidence','source'):
            if not data.get('features',{}).get('lab',True) and key in ('exercise','expected','practice','evidence','exception'):
                continue
            s=m[key]
            need((not dual or bilingual(s)) and not re.search(r'\b(?:TODO|TBD)\b|待填',s,re.I),i+' 缺少中英內容 '+key)
            if key in ('knowledge','case','exercise'):
                norm=re.sub(r'\s+','',s).casefold()
                need(not dual or len(norm)>=24,i+' 內容過短 '+key)
        signature=tuple(re.sub(r'\s+','',m[k]).casefold() for k in ('knowledge','case','exercise'))
        need(signature not in seen,i+' 核心知識、案例與練習全部重複')
        seen.add(signature)
        for j,pair in enumerate(m['qa'],1):
            need((not dual or all(map(bilingual,pair))) and pair[0]!=pair[1],f'{i}-Q{j:02} 請核對雙語問答')

def proposal(data):
    return dict(status='pending',approved_by='',reference='',course_sha256=fingerprint(data),
                questions={f"{m['id']}-Q{j:02}":dict(points=None,target_evidence_cl=None)
                           for m in data['modules'] for j in range(1,len(m.get('qa',[]))+1)})

def banks(data,policy,kinds):
    sample=proposal(data)
    need(policy.get('status')=='approved' and all(isinstance(policy.get(k),str) and policy[k].strip() for k in ('approved_by','reference')),'評量政策待核准，須記錄核准人與核准依據 / Assessment policy pending. Record the reviewer and approval reference.')
    need(policy.get('course_sha256')==sample['course_sha256'],'課程已異動，請重審評量政策')
    rules=policy['questions']
    need(set(rules)==set(sample['questions']),'政策題號有誤')
    outputs=[]
    for instructor in (True,False):
        result=dict(version='1.0',modules=[])
        for m in data['modules']:
            items=[]
            for n,(question,answer) in enumerate(m['qa'],1):
                qid=f"{m['id']}-Q{n:02}"
                rule=rules[qid]
                for key in ('points','target_evidence_cl'):
                    need(type(rule[key]) is int and rule[key]>0,qid+' '+key+' 須填正整數')
                item=dict(id=qid,type=m.get('kinds',kinds)[n-1],target_evidence_cl=rule['target_evidence_cl'],points=rule['points'],question=question)
                if instructor:
                    item['answer']=answer
                items.append(item)
            result['modules'].append(dict(module=m['id'],stage=m['stage'],questions=items))
        outputs.append(result)
    return outputs

def bank_action(root,data,kinds,mode):
    if not data.get('features',{}).get('quiz',True):
        return
    p=root/POLICY
    paths=[root/QA/k for k in BANKS]
    if mode=='optional' and not any(x.exists() for x in paths):
        return
    objects=banks(data,json.loads(read(p)),kinds)
    for path,obj in zip(paths,objects):
        if path.exists():
            need(json.loads(read(path))==obj,'題庫不同步，請先備份並移出兩份舊 JSON '+str(path))
        else:
            need(mode=='write','缺少 '+path.name)
    if mode=='write':
        for path,obj in zip(paths,objects):
            if not path.exists():
                with path.open('x',encoding='utf-8') as f:
                    f.write(dump(obj))
        print('已核對雙版題庫。未發行、未評分。')

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.links=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag=='a' and attrs.get('href'):
            self.links.append(attrs['href'])

def links(out):
    pages={}
    for p in out.rglob('*.html'):
        parser=Links()
        parser.feed(read(p))
        pages[p.resolve()]=parser
    count=0
    for p,doc in pages.items():
        for href in doc.links:
            u=urlsplit(href)
            if u.scheme in ('http','https','mailto','tel'):
                continue
            dest=(p.parent/unquote(u.path)).resolve() if u.path else p
            need(not u.scheme and not u.netloc and dest.is_relative_to(out.resolve()) and dest.is_file(),f'{p.name} 失效連結 {href}')
            if u.fragment and dest in pages:
                need(unquote(u.fragment) in pages[dest].ids,f'{p.name} 錨點不存在 {href}')
            count+=1
    print(out.name,count,'internal links')

def split_text(text, limit):
    """Prefer sentence boundaries near the end of each available text area."""
    from unicodedata import east_asian_width
    while text:
        width = 0
        stop = 0
        for i, char in enumerate(text):
            width += 2 if east_asian_width(char) in ('W','F') else 1
            if width > limit:
                break
            if char in '。！？' or (char in '.!?' and text[i+1:i+2].isspace()):
                stop = i+1
        else:
            yield text
            return
        if stop < i//2:
            stop = max(text.rfind(c,0,i)+1 for c in ' ，、；,')
        cut = stop if stop >= i//2 else i
        yield text[:cut].strip()
        text = text[cut:].lstrip()


def plan(m,outline):
    from itertools import zip_longest
    parts = []
    cues = [m['objective']]
    def add(title, left, right, cue):
        pages = list(zip_longest(split_text(left,196),split_text(right,290),fillvalue=''))
        need(title and pages,m['id']+' 空白章節 / Empty slide section')
        for n,(first,second) in enumerate(pages,1):
            suffix = f' ({n}/{len(pages)})' if len(pages)>1 else ''
            parts.append([title+suffix,first,second])
            cues.append(cue)

    for block in re.split(r'^## +',outline,flags=re.M)[1:]:
        heading,_,body = block.partition('\n')
        title = re.sub(r'^\d+\. +','',heading).strip()
        left, right, notes = [], [], []
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith('>'):
                notes.append(line[1:].strip())
                continue
            first,_,second = line.partition(' / ')
            left.append(first.strip())
            if second.strip():
                right.append(second.strip())
        prompts = {
            '本節任務 / Task':'請學員用自己的話說明任務。 / Ask learners to restate the task.',
            '判斷依據 / Reasoning':'哪個條件改變時，結論也會改變？ / Which assumption would change the conclusion?',
            '案例示範 / Demonstration':'先請學員預測結果，再核對案例。 / Ask for a prediction before discussing the outcome.',
            '核對與回饋 / Debrief':m.get('exception',m['selfcheck'])
        }
        cue = ' '.join(notes).strip() or prompts.get(title,m['selfcheck'])
        add(title,' '.join(left).strip(),' '.join(right).strip(),cue)
    need(parts,m['id']+' 需至少一節 / Add a ## heading')
    if m.get('slide_questions'):
        for n,(prompt,answer) in enumerate(m['qa'],1):
            pairs = []
            option = 0
            for line in prompt.splitlines():
                if not line.strip():
                    continue
                prefix = ''
                if line.startswith('- '):
                    option += 1
                    prefix = f'  ({option}) '
                    line = line[2:]
                left, sep, right = line.partition(' / ')
                pairs.append((prefix+left,sep,prefix+right if right else ''))
            add(f'課堂提問 / Question {n}', ' '.join(x for x,_,_ in pairs),
                ' '.join(y for _,_,y in pairs),answer)
    return dict(id=m['id'],title_zh=m['title_zh'],title_en=m['title_en'],
                source=m['source'],parts=parts,cues=cues)


def slides(root,data,folder,pptx):
    template=root/'templates/Presentation.pptx'
    need(template.is_file(),'缺少內附簡報版型')
    idx=root/INDEX
    text=read(idx)
    specs=[]; targets=[]
    for m in data['modules']:
        d=root/folder(m)
        dest=d/'Presentation.pptx'
        if dest.exists():
            print('保留現有簡報',m['id'])
            continue
        specs.append(plan(m,read(d/'Presentation_Outline.md')))
        targets.append((m,dest))
    if not specs:
        return
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        for spec in specs:
            dest=t/spec['id']/'result/Presentation.pptx'
            dest.parent.mkdir(parents=True)
            populate(template,dest,spec)
        for (m,_),spec in zip(targets,specs):
            src=t/m['id']/'result/Presentation.pptx'
            count=pptx(src)
            need(count==1+len(spec["parts"]),'簡報頁數不符')
            row=next(l for l in text.splitlines() if l.startswith('|'+m['id']+'|'))
            need('|待製作 / Not built|' in row,'請先核對索引 '+m['id'])
            text=text.replace(row,row.replace('|待製作 / Not built|',f'|{count}|')[:-1]+f' [PPTX](../{folder(m)}/Presentation.pptx)|')
        for m,dest in targets:
            with dest.open('xb') as f:
                f.write((t/m['id']/'result/Presentation.pptx').read_bytes())
        idx.write_text(text,encoding='utf-8')
        print('已新增',len(specs),'份簡報，請逐頁審查。')

def preflight(root,data,folder,kinds):
    problems=[]
    try:
        bank_action(root,data,kinds,'verify')
    except (OSError,ValueError,KeyError,TypeError) as e:
        problems.append(str(e))
    for m in data['modules']:
        if isinstance(m['hours'],str):
            problems.append(m['id']+' 時數待核准 / Hours pending')
        if data.get('features',{}).get('slides',True) and not (root/folder(m)/'Presentation.pptx').exists():
            problems.append(m['id']+' 缺少簡報 / Missing slides')
    for p in sorted(root.glob('0[0-8]_*/*.*')):
        if p.suffix=='.md' and '負責人、來源、適用範圍與審查日期待填' in read(p):
            problems.append(str(p.relative_to(root))+' 尚未填寫 / Incomplete')
    if 'Pending' in read(root/'00_Program_Management/curriculum.json'):
        problems.append('課綱含待核准時數，請完成階段與總時數審查 / Review pending stage and total hours.')
    print('發布前檢查 / Preflight')
    for item in problems:
        print(' -',item)
    print('另需確認學員允許清單、逐頁審稿、實驗安全與正式授權。此命令不會發布。 / Confirm student access, page review, lab safety and authorization. This check does not publish.')
    need(not problems,f'尚有 {len(problems)} 項阻塞 / {len(problems)} blockers')


def populate(template,dest,spec):
    """Reuse the cover and lesson placeholders, including their native notes."""
    from zipfile import ZipFile, ZIP_DEFLATED
    from uuid import uuid5, NAMESPACE_URL
    from xml.sax.saxutils import escape
    import xml.etree.ElementTree as ET

    values = [[spec['title_zh'],spec['title_en'],spec['id']], *spec['parts']]
    count = len(values)
    need(len(spec['cues'])==count,'Missing speaker notes')
    rel_ns = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    pres = 'ppt/presentation.xml'
    rels = 'ppt/_rels/presentation.xml.rels'
    types = '[Content_Types].xml'
    files = ('ppt/slides/slide{}.xml','ppt/notesSlides/notesSlide{}.xml',
             'ppt/slides/_rels/slide{}.xml.rels','ppt/notesSlides/_rels/notesSlide{}.xml.rels')

    def fill(raw,strings):
        pattern = r'(<a:t>)(.*?)(</a:t>)'
        need(len(re.findall(pattern,raw,re.S))==len(strings),'Unexpected template fields')
        runs = iter(strings)
        result = re.sub(pattern,lambda m:m[1]+escape(next(runs))+m[3],raw,flags=re.S)
        need([x.text or '' for x in ET.fromstring(result).iterfind('.//{*}t')]==strings,
             'Slide text mismatch')
        return result

    with ZipFile(template) as source, ZipFile(dest,'x',ZIP_DEFLATED) as output:
        presentation, relations, content = [ET.fromstring(source.read(p)) for p in (pres,rels,types)]
        ids = presentation.find('{*}sldIdLst')
        slide_tag = ids[0].tag
        ids.clear()
        for rel in list(relations):
            if rel.get('Type')==rel_ns+'/slide':
                relations.remove(rel)
        overrides = {}
        for item in list(content):
            path = item.get('PartName','').lstrip('/')
            if path.startswith(('ppt/slides/','ppt/notesSlides/')):
                overrides[path]=item.get('ContentType')
                content.remove(item)
        for name in source.namelist():
            if name in (pres,rels,types) or name.startswith(('ppt/slides/','ppt/notesSlides/')):
                continue
            raw = source.read(name)
            if name=='docProps/app.xml':
                raw = re.sub(rb'(<ap:(?:Slides|Notes)>)\d+',lambda m:m[1]+str(count).encode(),raw)
            output.writestr(name,raw)
        for page,strings in enumerate(values,1):
            rid = f'CourseBindSlide{page}'
            ET.SubElement(ids,slide_tag,{'id':str(255+page),f'{{{rel_ns}}}id':rid})
            ET.SubElement(relations,relations[0].tag,Id=rid,Type=rel_ns+'/slide',
                          Target='/'+files[0].format(page))
            original = 1 if page==1 else 2
            for index,pattern in enumerate(files):
                src, path = pattern.format(original), pattern.format(page)
                text = source.read(src).decode('utf-8-sig')
                if index<2:
                    ET.SubElement(content,content[0].tag.split('}')[0]+'}Override',
                                  PartName='/'+path,ContentType=overrides[src])
                    text = re.sub(r'(<p14:creationId val=")\d+',lambda m:m[1]+str(10000+page),text)
                    text = re.sub(r'(<a16:creationId id="){[^}]+}',
                                  lambda m:m[1]+'{'+str(uuid5(NAMESPACE_URL,path+m[0])).upper()+'}',text)
                    text = fill(text, strings if index==0 else
                                ['Notes',spec['cues'][page-1],'Sources',spec['id']+' '+spec['source']])
                else:
                    text = text.replace('/'+files[3-index].format(original),'/'+files[3-index].format(page))
                output.writestr(path,text)
        for name,tree in ((pres,presentation),(rels,relations),(types,content)):
            ET.register_namespace('r',rel_ns)
            ET.register_namespace('p' if name==pres else '',tree.tag[1:].split('}')[0])
            output.writestr(name,ET.tostring(tree,encoding='utf-8',xml_declaration=True))
