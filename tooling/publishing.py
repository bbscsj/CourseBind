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

def plan(m,outline):
    parts=[]
    for block in re.split(r'^## ',outline,flags=re.M)[1:]:
        title,body=block.split('\n',1)
        title=re.sub(r'^\d+\. +','',title)
        zh=[]; en=[]
        for line in body.splitlines():
            if not line.strip():
                continue
            left,sep,right=line.partition(' / ')
            need(sep and re.search('[一-鿿]',left) and re.search('[A-Za-z]',right),m['id']+' 請以「中文 / English」排列大綱各段')
            zh.append(left);en.append(right)
        need(zh and len(''.join(zh))<=105 and len(' '.join(en))<=320,m['id']+' 請精簡大綱 '+title)
        # Give slide readers that only wrap on spaces a break between CJK sentences.
        body_zh = re.sub(r'(?<=。)(?=[一-鿿])', ' ', ' '.join(zh))
        parts.append([title,body_zh,' '.join(en)])
    need(len(parts)==5,'需要五節大綱')
    cues=['請學員先分享一次核對紀錄的經驗。 / Ask learners about a record they checked.',
          '請學員說明課後要交付什麼。 / Ask learners what evidence they will submit.',
          '請用一個反例討論適用範圍。 / Explore the limits with a counterexample.',
          '先遮住結果，請同伴說明判斷步驟。 / Hide the result and ask a partner to explain the reasoning.',
          m['selfcheck'],m['exception']]
    return {**{k:m[k] for k in ('id','title_zh','title_en','source')},'parts':parts,'cues':cues}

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
        for m,dest in targets:
            src=t/m['id']/'result/Presentation.pptx'
            count=pptx(src)
            need(count==6,'簡報頁數不符')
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
    # Only substitute text in the existing six-slide teaching template.
    from zipfile import ZipFile, ZIP_DEFLATED
    from xml.sax.saxutils import escape
    import xml.etree.ElementTree as ET
    values=[[spec['title_zh'],spec['title_en'],spec['id']],*spec['parts']]
    with ZipFile(template) as source, ZipFile(dest,'x',ZIP_DEFLATED) as output:
        for name in source.namelist():
            raw=source.read(name)
            match=re.fullmatch(r'ppt/(slides/slide|notesSlides/notesSlide)([1-6])\.xml',name)
            if match:
                n=int(match[2])-1
                runs=values[n] if match[1]=='slides/slide' else ['Notes',spec['cues'][n],'Sources',spec['id']+' '+spec['source']]
                pattern=r'(<(?:[A-Za-z0-9_]+:)?t(?: [^>]*)?>)(.*?)(</(?:[A-Za-z0-9_]+:)?t>)'
                text=raw.decode()
                need(len(re.findall(pattern,text,re.S))==len(runs),'版型欄位數不符 '+name)
                items=iter(runs)
                raw=re.sub(pattern,lambda m:m[1]+escape(next(items))+m[3],text,flags=re.S).encode()
                need([x.text for x in ET.fromstring(raw).iterfind('.//{*}t')]==runs,'簡報文字不符 '+name)
            output.writestr(name,raw)
