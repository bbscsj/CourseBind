"""File-based handoff between authoring assistants. No provider SDK required."""
import json
import math
import os
import re
import tempfile
from pathlib import Path

PLAN_FIELDS = ('id', 'stage', 'title_zh', 'title_en', 'objective', 'hours')


def inspect_draft(root, t):
    """Read actual files, never trust a previous progress report."""
    require = t.require
    request = t.load(root / 'course_request.json')
    schema = t.load(t.ROOT / 'tooling/schemas/course_request.schema.json')
    require(isinstance(request, dict), 'course_request.json 應為物件')
    require(not request.keys() - schema['properties'].keys(), '需求含未定義欄位')
    from jsonschema import Draft7Validator
    error = next(Draft7Validator(schema).iter_errors(request),None)
    require(not error, 'Invalid request '+(error.json_path if error else ''))
    dual = t.ext.bilingual(request)
    for field in schema['required']:
        require(field in request, f'需求缺少 {field}')
    for key in ('name', 'goal', 'audience', 'prefix', 'industry'):
        if key in request:
            require(isinstance(request[key], str) and request[key].strip(), key)
    for key in ('name', 'goal'):
        require(not dual or t.pub.bilingual(request[key]), f'{key} 需雙語')
    prefix = request['prefix']
    require(re.fullmatch('[A-Z][A-Z0-9]{1,11}', prefix), 'prefix')
    stages, count = request['stages'], request['modules']
    require(type(stages) is int and 1 <= stages <= 9, 'stages')
    require(type(count) is int and stages <= count <= stages * 99, 'modules')
    weeks = request.get('weeks', 1)
    require(type(weeks) is int and weeks > 0, 'weeks')
    constraints = request.get('constraints', [])
    require(isinstance(constraints, list) and all(isinstance(x, str) for x in constraints), 'constraints')
    duration = request.get('duration_hours')
    if 'duration_hours' in request:
        require(type(duration) in (int, float) and 0 < duration < math.inf, 'duration_hours')

    plan = t.load(root / 'curriculum_plan.json')['modules']
    require(isinstance(plan, list) and len(plan) == count, '課綱模組數不符')
    data = {k: request[k] for k in ('name', 'goal', 'prefix')}
    for key in ('metadata','features','delivery_mode','course_assets','locales','default_locale','profile','total_hours','schema_version'):
        if key in request:
            data[key]=request[key]
    if 'stage_details' in request:
        data['stages']=request['stage_details']
    data['modules'] = []
    ids, pending, missing = [], [], []
    hours = 0
    directory = root / 'modules'
    require(not directory.is_symlink(), 'modules 不可為符號連結')
    for row in plan:
        stage, mid = row['stage'], row['id']
        require(type(stage) is int and 1 <= stage <= stages, 'stage')
        require(isinstance(mid, str) and re.fullmatch(f'{prefix}-{stage}(?!00)[0-9]{{2}}', mid), '課綱 ID 或階段錯誤')
        require(not ids or mid > ids[-1], f'{mid} 重複或順序有誤')
        ids.append(mid)
        for key in (('title','objective') if 'title' in row else ('title_zh','title_en','objective')):
            if key=='title':
                require(isinstance(row[key],dict),key)
                continue
            require(isinstance(row[key], str) and row[key].strip(), f'{mid} {key}')
        require(not dual or t.pub.bilingual(row['objective']), f'{mid} objective 需雙語')
        if row['hours'] in (t.PENDING,'pending'):
            pending.append(mid)
        else:
            value = row['hours']
            require(type(value) in (int, float) and 0 < value < math.inf, f'{mid} hours')
            hours += value
        path = directory / f'{mid}.json'
        require(not path.is_symlink(), f'{mid} 不可為符號連結')
        if not path.exists():
            missing.append(mid)
            continue
        module = t.load(path)
        for key in (('id','stage','title','objective','hours') if 'title' in row else PLAN_FIELDS):
            require(module[key] == row[key], f'{mid} {key} 與課綱不符')
        data['modules'].append(module)

    require(len({m['stage'] for m in plan}) == stages, '課綱缺少階段')
    extras = {p.stem for p in directory.glob('*.json')} - set(ids)
    require(not extras, f'課綱外模組 {sorted(extras)}')
    if duration is not None:
        require(hours < duration if pending else math.isclose(hours, duration), '時數與需求不符')
    if data['modules']:
        checked = t.validate(data, partial=bool(missing))
        for m in checked['modules']:
            require(not dual or all(map(t.pub.bilingual,m['topics'])),m['id']+' topics 需雙語')
        t.pub.quality(checked)
    status = dict(completed=[m['id'] for m in data['modules']], missing=missing,
                  next_module=next(iter(missing), None), pending_hours=pending)
    return data, status


def run(args, t):
    root = args.draft
    data, status = inspect_draft(root, t)
    report = root / 'generation_status.json'
    t.require(not report.is_symlink(), '進度檔不可為符號連結')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp) / report.name
        t.put(path, status)
        os.replace(path, report)
    print(json.dumps(status, ensure_ascii=False))
    if args.cmd == 'assemble':
        t.require(not status['missing'], '尚缺模組，無法合併')
        output = args.output or root / 'course.json'
        if list(t.ext.inputs(data)):
            t.require(output.resolve().parent==root.resolve(),'External sources require output in draft folder')
            for name in t.ext.inputs(data):
                t.ext.source(root.resolve(),name)
        t.require(not output.is_symlink(), '輸出不可為符號連結')
        if output.exists():
            t.require(t.load(output) == data, '既有檔案內容不同，請用 --output 指定新檔')
        else:
            t.put(output, data)
        print(output)
