"""Regenerate the offline Authoring guide from its Markdown source."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tooling/runtime'))

from md2html_tool.converter import make_html

GUIDE_CSS = '''
.document .guide-branch{margin:12px 0;padding:0 12px;border:1px solid var(--line);border-radius:8px}
.document .guide-branch>summary{cursor:pointer;padding:12px 0;font-weight:700}
.document .guide-branch>summary h3,.document .guide-branch>summary h4{display:inline;margin:0;padding:0;border:0}
.document .guide-branch .guide-branch{margin-left:8px}
.json-explorer{margin:18px 0;padding:16px;border-radius:12px;background:#103945;color:#eef8f7}
.json-explorer[hidden]{display:none}
.document .json-explorer h3{margin:0 0 8px;color:inherit}
.json-explorer .json-actions,.json-explorer .json-legend{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.json-explorer button{font:inherit;cursor:pointer}
.json-actions button{padding:4px 10px;border:1px solid #729093;border-radius:6px;background:#29444b;color:#fff}
.json-actions button:disabled{opacity:.55;cursor:default}
.json-legend span,.json-kind,.json-requirement{padding:1px 5px;border-radius:4px;border:1px solid currentColor;font-size:.8rem}
.json-requirement[data-requirement=required]{color:#fff;background:#355468}
.json-requirement[data-requirement=optional]{color:#c6d6da}
.json-requirement[data-requirement=conditional]{color:#ffdc91}
.json-requirement[data-requirement=choice]{color:#e4c9ff}
.json-explorer [data-kind=Object]{color:#86c5ff}.json-explorer [data-kind=Array]{color:#dbb4ff}
.json-explorer [data-kind=String]{color:#90e6bb}.json-explorer [data-kind=Number]{color:#ffcb78}
.json-explorer [data-kind=Boolean]{color:#f7a9cd}.json-explorer [data-kind=Null]{color:#e4e6eb}
.json-nodes{padding:8px;background:#0d171c;border-radius:8px}
.json-explorer ul{list-style:none;padding-inline-start:12px;margin:0}
.json-explorer .json-nodes>ul{padding:0}
.json-explorer li{margin:0;padding:0}
.json-row{display:inline-block;max-width:100%;padding:4px 6px;border:0;border-radius:4px;background:none;color:inherit;text-align:start;overflow-wrap:anywhere}
.json-explorer summary{cursor:pointer;overflow-wrap:anywhere}
.json-row[aria-current=true],.json-explorer summary[aria-current=true]>.json-row{outline:1px solid #86c5ff;background:#29444b}
.json-explorer :focus-visible{outline:2px solid #fff;outline-offset:2px}
.json-explorer code{background:transparent;color:inherit;overflow-wrap:anywhere}
.json-inspector{margin-top:12px;padding:10px;border:1px solid #729093;border-radius:8px}
.json-inspector dl{margin:0}.json-inspector dt{font-weight:700}.json-inspector dd{margin:0 0 6px;overflow-wrap:anywhere}
.json-reference{min-width:0;margin-top:12px;padding:12px;border-radius:8px;background:#fff;color:#172329}
.json-reference>h2{margin-top:0}
'''

EXPLORER = '''
<section class="json-explorer" id="json-explorer" aria-labelledby="json-heading" hidden>
  <h3 id="json-heading">JSON 階層互動教學 / Interactive JSON explorer</h3>
  <p>欄位旁的標籤顯示填寫規則；點節點可查明條件。 / Field badges show what to fill in. Select a node for details.</p>
  <div class="json-actions">
    <button type="button" data-action="previous">上一層 / Previous level</button>
    <button type="button" data-action="next">展開下一層 / Next level</button>
    <button type="button" data-action="expand">全部展開 / Expand all</button>
    <button type="button" data-action="reset">重置 / Reset</button>
  </div>
  <label><input type="checkbox" id="json-show-missing"> 顯示範例未填欄位 / Show fields not in the example</label>
  <p id="json-level" aria-live="polite"></p>
  <div class="json-legend" aria-label="資料型別 / Types"></div>
  <div class="json-nodes" aria-label="範例節點 / Example nodes"></div>
  <section class="json-inspector" aria-label="節點詳情 / Node details">
    <dl aria-live="polite">
      <dt>節點 / Node</dt><dd id="json-key"></dd>
      <dt>欄位說明 / Field guide</dt><dd id="json-description"></dd>
    </dl>
  </section>
</section>
'''


def fold_headings(document, start, end):
    start_index = document.index(f'<p><a id="{start}"></a></p>')
    end_index = document.index(f'<p><a id="{end}"></a></p>', start_index)
    section = document[start_index:end_index]
    parts = []
    levels = []
    offset = 0
    for heading in re.finditer(r'(<p><a id="[\w-]+"></a></p>\n)?(<h([34]) id="section-\d+">[^\n]*?</h\3>)', section):
        level = int(heading[3])
        parts.append(section[offset:heading.start()])
        while levels and levels[-1] >= level:
            parts.append('</details>\n')
            levels.pop()
        parts.append(f'{heading[1] or ""}<details class="guide-branch"><summary>{heading[2]}</summary>\n')
        levels.append(level)
        offset = heading.end()
    parts.append(section[offset:])
    parts.append('</details>\n' * len(levels))
    return document[:start_index] + ''.join(parts) + document[end_index:]


def add_explorer(document, markdown):
    example = markdown.split('<a id="full-example"></a>', 1)[1].split('<a id="course-fields"></a>', 1)[0]
    data = json.loads(example.split('```json\n', 1)[1].split('\n```', 1)[0])
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    script = (ROOT / 'tooling/authoring_tree.js').read_text(encoding='utf-8')
    anchor = '<p><a id="example-tree"></a></p>'
    position = document.index(anchor) + len(anchor)
    explorer = f'{EXPLORER}<script type="application/json" id="json-example">{payload}</script>\n'
    document = document[:position] + explorer + document[position:]
    return document.replace('</body>', f'<script>{script}</script>\n</body>', 1)


def main():
    source = ROOT / 'docs/Authoring.md'
    markdown = source.read_text(encoding='utf-8')
    document, _ = make_html(
        markdown,
        title='新增與維護教材 / Authoring',
        name=source.name,
        base_dir=source.parent,
        home_href='Start_Here.html',
    )
    document = fold_headings(document, 'full-example', 'course-fields')
    document = fold_headings(document, 'course-fields', 'documents')
    document = fold_headings(document, 'documents', 'assets')
    document = add_explorer(document, markdown)
    document = document.replace('</style>', GUIDE_CSS + '</style>', 1)
    generator = Path(__file__).read_text(encoding='utf-8')
    source_digest = sha256(markdown.encode('utf-8')).hexdigest()
    generator_digest = sha256(generator.encode('utf-8')).hexdigest()
    destination = source.with_suffix('.html')
    destination.write_text(
        f'{document}\n<!-- Generated by tooling/build_authoring.py\n'
        f'Authoring.md SHA-256: {source_digest}\n'
        f'build_authoring.py SHA-256: {generator_digest}\n-->\n',
        encoding='utf-8',
    )
    print(destination)


if __name__ == '__main__':
    main()
