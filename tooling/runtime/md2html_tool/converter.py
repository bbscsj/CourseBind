"""Markdown -> standalone HTML with build-time Mermaid -> inline SVG.

The reviewer needs only the resulting HTML, and no network connectivity.
Playwright with Chromium is required *on the conversion machine* if the source
contains Mermaid code blocks. Conversion fails rather than emitting broken diagrams.

Supports link rewriting, home navigation and a cache for rendered diagrams.
"""
from __future__ import annotations

import argparse
import base64
import functools
import hashlib
import html
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlsplit
from xml.dom import minidom
from xml.etree import ElementTree as ET

import mistune

BRAND = '<div class="brand"><svg width="33" height="32" viewBox="0 0 36 32" aria-hidden="true"><path fill="#0f7667" d="M1 3Q11 2 17 8V31Q11 26 1 26ZM35 3Q25 2 19 8V31Q25 26 35 26Z"/><path fill="#ef8849" d="M7 0L17 5V12L7 7Z"/></svg>CourseBind</div>'
ART = '<svg class="art" viewBox="0 0 400 360" aria-hidden="true">\n<circle cx="200" cy="180" r="158" fill="#194b56"/><circle cx="200" cy="180" r="175" fill="none" stroke="#66aeaa" stroke-dasharray="2 8"/>\n<g transform="rotate(10 210 180)"><rect x="122" y="59" width="218" height="260" rx="15" fill="#ef9163"/><rect x="105" y="48" width="218" height="259" rx="15" fill="#93e1c2"/></g>\n<g transform="rotate(-9 175 173)"><rect x="62" y="46" width="218" height="260" rx="14" fill="#fef8e9"/><path d="M92 46V306" stroke="#e0d7c2" stroke-width="2"/>\n<path d="M118 88H217M118 105H186" stroke="#17515a" stroke-width="9" stroke-linecap="round"/>\n<path d="M119 147H231M119 166H217M119 185H225" stroke="#b1c7bf" stroke-width="6" stroke-linecap="round"/>\n<path d="M131 268V243M163 268V216M195 268V230M227 268V204" stroke="#198273" stroke-width="18"/></g>\n<circle cx="297" cy="113" r="54" fill="#f6ac78"/><path d="M270 113L288 130L323 94" stroke="#123d47" stroke-width="10" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CSS = r'''
:root{--ink:#142f38;--muted:#49646a;--line:#ccd6d2;--teal:#146958;--navy:#103945;--mint:#a5f0d2;--paper:#f7f6f1;--orange:#f6ac78}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.78 system-ui,"PingFang TC","Microsoft JhengHei",sans-serif}
a{color:var(--teal);text-underline-offset:4px}a:hover{color:var(--navy)}:focus-visible{outline:3px solid #ed8852;outline-offset:3px}
.bar,.hero,.shell{width:min(1120px,92%);margin:auto}
.bar,.brand,.tools{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.bar{padding:20px 0;justify-content:space-between}
.brand{font-size:23px;letter-spacing:-1px;font-weight:780;line-height:1.6}
.tools a,.tools button{font:550 14px/1.5 system-ui;color:var(--ink);background:#fff;border:1px solid #c5d2ce;border-radius:8px;padding:7px 13px;text-decoration:none;cursor:pointer}
.tools a{background:var(--mint);border-color:var(--mint)}.tools :hover{background:#def2e9}
.hero{background:var(--navy);color:white;padding:32px 5%;border-radius:22px;min-height:206px;display:flex;flex-flow:column;justify-content:center;position:relative;overflow:hidden}
.hero .art{position:absolute;right:4%;top:5%;height:90%;width:23%}.hero h1{margin:6px 0 0;font-size:clamp(27px,3.1vw,42px);line-height:1.32;letter-spacing:-.035em;max-width:77%;overflow-wrap:anywhere}
.hero h1 span{display:block;font-size:clamp(16px,1.6vw,21px);color:#bfdbde;line-height:1.4;margin-top:6px;font-weight:450;letter-spacing:0}
.hero h1 a{color:inherit}.eyebrow,.sidebar h2{font:700 12px/1.6 ui-monospace,monospace;letter-spacing:1.5px;color:var(--teal)}.eyebrow{color:var(--mint);max-width:75%}.eyebrow b{color:var(--orange);margin-right:14px}
.shell{display:grid;grid-template-columns:250px minmax(0,1fr);gap:clamp(26px,4vw,56px);padding:34px 0 48px}
.sidebar{position:sticky;top:18px;max-height:calc(100vh - 36px);align-self:start;overflow:auto}
.sidebar h2{margin:4px 0 13px}.nav-link{display:block;color:var(--muted);font-size:14px;line-height:1.55;text-decoration:none;padding:11px 4px;border-top:1px solid var(--line);overflow-wrap:anywhere}
.nav-link:hover,.nav-link[aria-current]{background:#e1eee9;color:var(--teal)}.nav-link.level-1{font-weight:680;color:var(--navy)}.level-3,.level-4{padding-left:18px;font-size:13px}
.shell.nav-hidden{grid-template-columns:minmax(0,1fr);max-width:880px}
.document{min-width:0;overflow-wrap:anywhere}.document :is(h1,h2,h3,h4){scroll-margin-top:20px;margin:30px 0 12px;line-height:1.4;color:var(--navy)}
.document h2{font-size:23px;padding-top:24px;border-top:1px solid var(--line)}.document h2:first-child{padding-top:0;border:0;margin-top:0}
.document h2 span{font-size:16px;color:var(--teal);font-weight:550;display:inline-block;margin-left:12px}
.document h3{color:var(--teal);font-size:19px}.document p{margin:10px 0 18px}.document p[lang=en],.english{display:block;color:var(--muted);font-size:15px;line-height:1.6;margin-top:5px}
.document strong{color:var(--teal)}.document blockquote{margin:16px 0;background:#e1eee9;border-left:4px solid var(--orange);padding:4px 20px;border-radius:0 10px 10px 0}
.document hr{border:0;border-top:1px solid var(--line)}.link-restricted{color:var(--muted)}.link-restricted small{font-size:12px}
.document .status{display:inline-block;background:#e1eee9;color:var(--teal);padding:4px 12px;font-size:13px;border-radius:6px;margin:0}.document .status+h2{margin-top:18px}.document li{margin:9px 0}.document li::marker{color:var(--teal);font-weight:700}
.document h2:target{color:var(--teal)}.document a:hover{text-decoration-thickness:2px}
.table-scroll{max-width:100%;overflow-x:auto;margin:16px 0 26px;border:1px solid var(--line);border-radius:10px}.document table{min-width:100%;border-collapse:collapse;font-size:13px}.document th{background:#103945;color:white;text-align:left;padding:10px 12px;white-space:nowrap}.document td{padding:10px 12px;border-bottom:1px solid #d3dfdb;vertical-align:top}.document tr:nth-child(even) td{background:#eef6f1}.document tr:hover td{background:#def2e9}.document pre{background:#103945;color:#e1fff4;overflow:auto;border-radius:9px;padding:16px}.document code{overflow-wrap:anywhere}.diagram-frame{margin:20px 0 27px;padding:22px 12px;border:1px solid #c5d2ce;border-radius:12px;background:linear-gradient(180deg,#ffffff,#e1eee9);overflow:auto;text-align:center}.diagram-frame svg{display:block;max-width:100%;height:auto;margin:auto}.diagram-frame details{font-size:12px;text-align:left;margin-top:10px}.diagram-frame details pre{white-space:pre-wrap}.footer{text-align:center;font-size:12px;color:#49646a;padding:0 12px 30px}.hidden{display:none!important}

@media(max-width:840px){.shell{display:block;padding-top:20px}.sidebar{position:static;max-height:175px;margin:0 0 26px;border-bottom:1px solid var(--line)}.hero{min-height:170px;padding:25px 5%}.document h2{font-size:21px}}
@media(max-width:600px){.bar{padding:14px 0}.brand{font-size:19px;gap:5px}.brand svg{width:26px}.tools{gap:4px}.tools a,.tools button{padding:6px 8px;font-size:12px}.hero .art{display:none}.hero h1,.eyebrow{max-width:100%}.hero{border-radius:15px}.document h2 span{display:block;margin:4px 0}.sidebar{max-height:140px}.eyebrow{letter-spacing:.6px}}
@media print{body,.hero{background:white;color:black}.hero{min-height:0;padding:0}.hero h1 span,.eyebrow,.eyebrow b{color:#146958}.art,.tools,.sidebar,.footer{display:none!important}.shell{display:block;padding:0}.diagram-frame{break-inside:avoid}.document h1,.document h2{break-after:avoid}}
'''

JS = r'''
document.getElementById('toggle-nav').addEventListener('click',()=>{const sidebar=document.getElementById('sidebar');sidebar.classList.toggle('hidden');document.querySelector('.shell').classList.toggle('nav-hidden',sidebar.classList.contains('hidden'));});
'''

class SafeHTMLParser(HTMLParser):
    """Keep a small formatting-only HTML subset and escape everything else."""

    allowed_attributes = {
        'a': {'id'},
        'td': {'valign', 'rowspan', 'colspan'},
        'th': {'valign', 'rowspan', 'colspan'},
    }
    allowed_tags = {'a', 'br', 'code', 'pre', 'table', 'tbody', 'td', 'tfoot', 'th', 'thead', 'tr'}
    void_tags = {'br'}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.output: list[str] = []
        self.stack: list[str] = []
        self.safe = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in self.allowed_tags:
            self.safe = False
            return
        allowed = self.allowed_attributes.get(tag, set())
        rendered_attrs = []
        for key, value in attrs:
            if key not in allowed or value is None:
                self.safe = False
                return
            if key == 'id' and not re.fullmatch(r'[A-Za-z][\w:.-]*', value):
                self.safe = False
                return
            if key == 'valign' and value.lower() not in {'top', 'middle', 'bottom', 'baseline'}:
                self.safe = False
                return
            if key in {'rowspan', 'colspan'} and not value.isdecimal():
                self.safe = False
                return
            rendered_attrs.append(f' {key}="{html.escape(value, quote=True)}"')
        self.output.append(f'<{tag}{"".join(rendered_attrs)}>')
        if tag not in self.void_tags:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in self.void_tags or not self.stack or self.stack[-1] != tag:
            self.safe = False
            return
        self.stack.pop()
        self.output.append(f'</{tag}>')

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.void_tags:
            self.handle_starttag(tag, attrs)
        else:
            self.safe = False

    def handle_data(self, data: str) -> None:
        self.output.append(html.escape(data, quote=False))

    def handle_comment(self, data: str) -> None:
        self.safe = False

    def handle_decl(self, decl: str) -> None:
        self.safe = False

    def handle_pi(self, data: str) -> None:
        self.safe = False


def render_raw_html(source: str) -> str:
    parser = SafeHTMLParser()
    parser.feed(source)
    parser.close()
    if not parser.safe or parser.stack:
        return html.escape(source)
    return ''.join(parser.output)


def render_inline_html(source: str) -> str:
    if re.fullmatch(r'<br\s*/?>', source, flags=re.I):
        return '<br />'
    anchor = re.fullmatch(r'<a\s+id=(["\'])([A-Za-z][\w:.-]*)\1\s*>', source, flags=re.I)
    if anchor:
        return f'<a id="{html.escape(anchor.group(2), quote=True)}">'
    if re.fullmatch(r'</a\s*>', source, flags=re.I):
        return '</a>'
    return html.escape(source)


class MermaidError(RuntimeError):
    """Missing conversion tool, invalid diagram, or nonportable SVG."""


class ImageError(RuntimeError):
    """Missing or nonlocal image dependency."""


def _find_mmdc(mmdc: str) -> str:
    executable = shutil.which(mmdc) if not Path(mmdc).is_file() else mmdc
    if not executable:
        raise MermaidError(
            '找不到 Mermaid CLI (mmdc)。請在轉換端先執行 npm install -g @mermaid-js/mermaid-cli，'
            '或使用 --mmdc 指定程式路徑。輸出的 HTML 不需要安裝此工具。'
        )
    return str(executable)


@functools.lru_cache(maxsize=None)
def mermaid_cli_version(executable: str) -> str:
    try:
        finished = subprocess.run([executable, '--version'], capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MermaidError(f'無法取得 Mermaid CLI 版本：{exc}') from exc
    version = (finished.stdout or '').strip()
    if finished.returncode != 0 or not version:
        raise MermaidError(f'無法取得 Mermaid CLI 版本（exit={finished.returncode}）')
    return version


def render_mermaid_svg(source: str, index: int, *, mmdc: str = 'bundled', puppeteer_config: Path | None = None,
                       cache_dir: Path | None = None) -> str:
    """Use pinned Mermaid by default. Explicit CLI is for legacy single-file conversions."""
    from .renderer import ENGINE, verify_bundle, render
    executable = None
    if mmdc == 'bundled':
        if puppeteer_config:
            raise MermaidError('Use CHROMIUM_PATH with bundled Mermaid, not Puppeteer config.')
        try:
            verify_bundle()
        except (OSError, ValueError) as exc:
            raise MermaidError(str(exc)) from exc
        engine = repr(ENGINE)
    else:
        executable = _find_mmdc(mmdc)
        engine = 'legacy:' + mermaid_cli_version(executable) if cache_dir is not None else 'legacy'
    cache_file = None
    if cache_dir is not None:
        key = hashlib.sha256(f'{engine}\n{index}\n{source}'.encode('utf-8')).hexdigest()
        cache_file = cache_dir / f'{key}.svg'
        if cache_file.is_file():
            return validate_svg(cache_file.read_text(encoding='utf-8'), index)
    if executable:
        svg = _run_mermaid_cli(executable, source, index, puppeteer_config)
    else:
        prefix = f'md2html-diagram-{index}'
        try:
            svg = namespace_svg_ids(validate_svg(render(source, prefix), index), prefix)
        except Exception as exc:
            raise MermaidError(f'Mermaid 12.4.0 diagram {index}: {exc}') from exc
    if cache_file is not None:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(svg, encoding='utf-8')
    return svg


def _run_mermaid_cli(executable: str, source: str, index: int, puppeteer_config: Path | None) -> str:
    with tempfile.TemporaryDirectory(prefix='md2html-mermaid-') as dirname:
        workdir = Path(dirname)
        input_path = workdir / f'chart-{index}.mmd'
        output_path = workdir / f'chart-{index}.svg'
        input_path.write_text(source, encoding='utf-8')
        svg_id = f'md2html-diagram-{index}'
        cmd = [str(executable), '-i', str(input_path), '-o', str(output_path), '-b', 'transparent', '-t', 'default', '-I', svg_id]
        if puppeteer_config:
            cmd += ['-p', str(puppeteer_config.resolve())]
        try:
            finished = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise MermaidError(f'Mermaid 圖表 {index} 轉換失敗：{exc}') from exc
        if finished.returncode != 0 or not output_path.exists():
            detail = (finished.stderr or finished.stdout or 'unknown error').strip()[-2000:]
            raise MermaidError(f'Mermaid 圖表 {index} 轉換失敗（mmdc exit={finished.returncode}）：\n{detail}')
        svg = output_path.read_text(encoding='utf-8-sig').strip()
    return namespace_svg_ids(validate_svg(svg, index), svg_id)


def namespace_svg_ids(svg: str, prefix: str) -> str:
    document = minidom.parseString(svg)
    elements = document.getElementsByTagName('*')
    ids = {
        element.getAttribute('id'): f'{prefix}-{element.getAttribute("id")}'
        for element in elements
        if element.hasAttribute('id') and not element.getAttribute('id').startswith(prefix + '-')
        and element.getAttribute('id') != prefix
    }
    if not ids:
        return svg

    fragments = re.compile(
        r'#(' + '|'.join(re.escape(key) for key in sorted(ids, key=len, reverse=True)) + r')(?![\w-])'
    )

    def replace_fragments(value: str) -> str:
        return fragments.sub(lambda match: '#' + ids[match.group(1)], value)

    for element in elements:
        for attr in element.attributes.values():
            if attr.name == 'id' and attr.value in ids:
                attr.value = ids[attr.value]
            elif attr.name in {'aria-labelledby', 'aria-describedby'}:
                attr.value = ' '.join(ids.get(part, part) for part in attr.value.split())
            else:
                attr.value = replace_fragments(attr.value)
        if element.localName == 'style':
            for child in element.childNodes:
                if isinstance(child, minidom.Text):
                    child.data = replace_fragments(child.data)
    root = document.documentElement
    if root is None:
        raise MermaidError('Mermaid SVG 缺少根元素')
    return root.toxml()


def validate_svg(svg: str, index: int) -> str:
    # Reject remote dependencies and active content; SVG is embedded inline, not as a link.
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        raise MermaidError(f'Mermaid 圖表 {index} 產生的 SVG 格式錯誤：{exc}') from exc
    if root.tag.split('}')[-1] != 'svg':
        raise MermaidError(f'Mermaid 圖表 {index} 輸出並非 SVG')
    css_attributes = {'style', 'fill', 'stroke', 'filter', 'clip-path', 'mask', 'marker', 'marker-start', 'marker-mid', 'marker-end', 'cursor'}

    def check_css(value: str) -> None:
        for match in re.finditer(r'url\(\s*([^)]*?)\s*\)', value, flags=re.I):
            reference = match.group(1).strip().strip('"\'').strip()
            if not reference.startswith('#'):
                raise MermaidError(f'Mermaid 圖表 {index} SVG 包含非內嵌 CSS 資源參照')
        if re.search(r'(?:https?:)?//|@import\b', value, flags=re.I):
            raise MermaidError(f'Mermaid 圖表 {index} SVG 仍含外部網址，無法保證離線')

    for el in root.iter():
        tag = el.tag.split('}')[-1].lower()
        if tag in {'script', 'image', 'iframe', 'object'}:
            raise MermaidError(f'Mermaid 圖表 {index} SVG 包含不允許的外部／執行元素')
        if tag == 'style':
            check_css(''.join(el.itertext()))
        for k, v in el.attrib.items():
            key = k.split('}')[-1].lower()
            if key.startswith('on') or (key == 'href' and not v.startswith('#')) or key in {'src', 'srcset', 'poster'}:
                raise MermaidError(f'Mermaid 圖表 {index} SVG 包含不安全或外部連結屬性')
            if key in css_attributes:
                check_css(v)
    return re.sub(r'^<\?xml[^>]*\?>\s*', '', svg).strip()


LinkResolver = Callable[[str], str | None]
RESTRICTED_LABEL = '（僅講師版 / Instructor only）'


class DocumentRenderer(mistune.HTMLRenderer):
    def __init__(self, *, base_dir: Path | None = None, mmdc: str = 'bundled', puppeteer_config: Path | None = None,
                 link_resolver: LinkResolver | None = None, mermaid_cache_dir: Path | None = None,
                 restricted_label: str = RESTRICTED_LABEL):
        super().__init__(escape=True)
        self.headings: list[tuple[int, str, str]] = []
        self.heading_slugs: dict[str, str] = {}
        self.diagrams = 0
        self.base_dir = (base_dir or Path.cwd()).resolve()
        self.mmdc = mmdc
        self.puppeteer_config = puppeteer_config
        self.link_resolver = link_resolver
        self.mermaid_cache_dir = mermaid_cache_dir
        self.restricted_label = restricted_label

    def link(self, text: str, url: str, title: str | None = None) -> str:
        # The resolver returns a replacement URL, or None to render the label without a link.
        if self.link_resolver is not None:
            resolved = self.link_resolver(url)
            if resolved is None:
                return (f'<span class="link-restricted">{text}'
                        f'<small>{html.escape(self.restricted_label)}</small></span>')
            url = resolved
        return super().link(text, url, title)

    def block_html(self, html_source: str) -> str:
        return render_raw_html(html_source)

    def inline_html(self, html_source: str) -> str:
        return render_inline_html(html_source)

    def heading(self, text: str, level: int, **attrs) -> str:
        title = html.unescape(re.sub(r'<[^>]*>', '', text)).strip()
        anchor = f'section-{len(self.headings) + 1}'
        self.headings.append((level, title, anchor))
        slug = re.sub(r'[^\w\s-]', '', title.lower()).replace(' ', '-')
        slug = re.sub(r'\s', '-', slug)
        if slug:
            unique_slug = slug
            suffix = 1
            while unique_slug in self.heading_slugs:
                unique_slug = f'{slug}-{suffix}'
                suffix += 1
            self.heading_slugs[unique_slug] = anchor
        return f'<h{level} id="{anchor}">{text}</h{level}>\n'

    def block_code(self, code: str, info: str | None = None) -> str:
        language = (info or '').strip().split(None, 1)
        if language and language[0].lower() == 'mermaid':
            self.diagrams += 1
            svg = render_mermaid_svg(code, self.diagrams, mmdc=self.mmdc, puppeteer_config=self.puppeteer_config,
                                     cache_dir=self.mermaid_cache_dir)
            return ('<figure class="diagram-frame" aria-label="Mermaid diagram">' + svg +
                    '<details><summary>查看 Mermaid 原始碼 / View Mermaid source</summary><pre><code>' + html.escape(code) +
                    '</code></pre></details></figure>\n')
        return super().block_code(code, info)


    def image(self, text: str, url: str, title: str | None = None) -> str:
        parsed = urlsplit(url)
        if parsed.scheme == 'data':
            raise ImageError(f'圖片必須是 Markdown 同目錄中的本機檔案，不支援 data URI：{url[:80]}')
        if parsed.scheme or parsed.netloc:
            raise ImageError(f'圖片必須是 Markdown 同目錄中的本機檔案，無法內嵌外部網址：{url}')

        image_path = Path(unquote(parsed.path))
        if image_path.is_absolute():
            raise ImageError(f'圖片路徑必須相對於 Markdown 檔案目錄：{url}')
        image_path = (self.base_dir / image_path).resolve()
        try:
            image_path.relative_to(self.base_dir)
        except ValueError as exc:
            raise ImageError(f'圖片必須位於 Markdown 檔案目錄內：{url}') from exc
        if not image_path.is_file():
            raise ImageError(f'找不到圖片檔案：{image_path}')

        media_type = mimetypes.guess_type(image_path.name)[0] or 'application/octet-stream'
        encoded = base64.b64encode(image_path.read_bytes()).decode('ascii')
        data_url = f'data:{media_type};base64,{encoded}'
        return super().image(text, data_url, title)


def make_html(source: str, *, title: str, name: str, base_dir: Path | None = None, mmdc: str = 'bundled',
              puppeteer_config: Path | None = None, link_resolver: LinkResolver | None = None,
              home_href: str | None = None, mermaid_cache_dir: Path | None = None,
              restricted_label: str = RESTRICTED_LABEL) -> tuple[str, int]:
    renderer = DocumentRenderer(base_dir=base_dir, mmdc=mmdc, puppeteer_config=puppeteer_config,
                                link_resolver=link_resolver, mermaid_cache_dir=mermaid_cache_dir,
                                restricted_label=restricted_label)
    markdown = mistune.create_markdown(renderer=renderer, plugins=['table', 'strikethrough', 'url', 'task_lists'])
    body = markdown(source)
    if not isinstance(body, str):
        raise TypeError('Markdown HTML renderer did not return a string')
    body = re.sub(r'<table>(.*?)</table>', r'<div class="table-scroll"><table>\1</table></div>', body, flags=re.S)
    explicit_ids = set(re.findall(r'<a\s+id="([^"]+)"', body))
    section_ids = {anchor for _, _, anchor in renderer.headings}

    def resolve_heading_link(match: re.Match[str]) -> str:
        fragment = html.unescape(unquote(match.group(2)))
        if fragment in explicit_ids or fragment in section_ids:
            return match.group(0)
        anchor = renderer.heading_slugs.get(fragment)
        return match.group(1) + anchor + match.group(3) if anchor else match.group(0)

    body = re.sub(r'(<a\s+href="#)([^"]+)(")', resolve_heading_link, body)
    nav = '\n'.join(f'<a class="nav-link level-{min(level,4)}" href="#{anchor}" title="{html.escape(label, quote=True)}">{html.escape(label)}</a>' for level, label, anchor in renderer.headings)
    safe_title, safe_name = html.escape(title), html.escape(name)
    home = f'<a class="home-link" href="{html.escape(home_href, quote=True)}">首頁 / Home</a>' if home_href else ''
    roles = {
        'Student_Handbook.md': '學員手冊 / STUDENT HANDBOOK',
        'Lab_Guide.md': '實作 / LAB GUIDE',
        'worksheet.md': '工作表 / WORKSHEET',
        'Instructor_Guide.md': '講師指南 / INSTRUCTOR GUIDE',
        'Module_Specification.md': '課程規格 / MODULE',
        'Presentation_Outline.md': '簡報大綱 / SLIDES',
        'curriculum.json': '學員版 / STUDENT EDITION',
        'README.md': '講師版 / INSTRUCTOR EDITION',
    }
    role = roles.get(name, '教材 / COURSE MATERIAL')
    hero = ''
    first = re.match(r'<h1 id="(section-1)">(.*?)</h1>', body, re.S)
    if first and (home_href or name in roles):
        heading = first[2]
        for suffix, label in [('Question_Bank','測驗 / QUIZ'), ('Answer_Keys','講師解答 / ANSWERS')]:
            if heading.endswith(' · '+suffix):
                heading = heading.removesuffix(' · '+suffix)
                role = label
                nav = nav.replace(' · '+suffix, '')
                safe_title = safe_title.removesuffix(' · '+suffix)+' · '+role
        heading = heading.removesuffix(' · 學員草案 / Student draft')
        code = re.match(r'^([A-Z][A-Z0-9]+-\d{3})(?: · |｜)', heading)
        tag = f'<b>{code[1]}</b>' if code else ''
        if code:
            heading = heading[code.end():]
        if '<' not in heading and ' / ' in heading:
            zh, en = heading.split(' / ',1)
            heading = f'{zh}<span lang="en">{en}</span>'
        hero = (f'<section class="hero" id="{first[1]}"><div class="eyebrow">{tag}{role}</div>'
                f'<h1>{heading}</h1>{ART}</section>')
        body = body[first.end():].lstrip()
        body = body.replace('<p>待核准 / Pending</p>', '<p class="status">待核准 / Pending</p>', 1)
        body = re.sub(r'(<h2 id="section-\d+">)(\d+\. )([A-Za-z][^<>\n]*?) \| ([^<>\n]+)</h2>',
                      r'\1\2\4 / \3</h2>', body)
        body = re.sub(r'(<h2 id="section-\d+">)[A-Z0-9]+-\d{3}-(Q\d+) — ([^<>\n]+?) / ([^<>\n]+)</h2>',
                      r'\1\2　\4 / \3</h2>', body)
        body = re.sub(r'(<h2 id="section-\d+">)([^<>\n]+?) / ([^<>\n]+?)</h2>',
                      r'\1\2 <span>\3</span></h2>', body)
        body = re.sub(r'<(p|li)>([^<>\n]*[一-鿿][^<>\n]*?) / ([A-Za-z0-9][^<>\n]*)</\1>',
                      r'<\1>\2 <span class="english" lang="en">\3</span></\1>', body)
    document = f'''<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{safe_title}</title><style>{CSS}</style></head><body>
<header class="bar">{BRAND}
<div class="tools">{home}<button id="toggle-nav">目錄 / Contents</button></div></header>{hero}
<div class="shell"><aside id="sidebar" class="sidebar"><h2>CONTENTS · 目錄</h2>{nav}</aside><main class="document">{body}</main></div>
<div class="footer">CourseBind　/　{safe_name}</div>
<script>{JS}</script></body></html>'''
    return document, renderer.diagrams


def extract_title(source: str, fallback: str) -> str:
    tokens = mistune.create_markdown(
        renderer='ast',
        plugins=['table', 'strikethrough', 'url', 'task_lists'],
    )(source)
    if not isinstance(tokens, list):
        raise TypeError('Markdown AST renderer did not return a token list')
    heading = next(
        (
            token for token in tokens
            if token['type'] == 'heading' and token.get('attrs', {}).get('level') == 1
        ),
        None,
    )
    if heading is None:
        return fallback

    def plain_text(children: list[dict[str, Any]]) -> str:
        parts = []
        for token in children:
            token_type = token['type']
            if token_type in {'text', 'codespan'}:
                parts.append(str(token.get('raw', '')))
            elif token_type in {'softbreak', 'linebreak'}:
                parts.append(' ')
            elif token_type == 'inline_html':
                parts.append(str(token.get('raw', '')))
            else:
                parts.append(plain_text(token.get('children', [])))
        return ''.join(parts)

    title = html.unescape(plain_text(heading.get('children', []))).strip()
    return title or fallback


def convert_file(path: Path, *, title: str | None = None, **options: Any) -> tuple[str, int]:
    """Convert one Markdown file; ``options`` are passed to :func:`make_html`."""
    source = path.read_text(encoding='utf-8-sig')
    return make_html(source, title=title or extract_title(source, path.stem), name=path.name,
                     base_dir=path.parent, **options)


def main() -> None:
    parser = argparse.ArgumentParser(description='Convert Markdown into one offline HTML with embedded images and Mermaid diagrams')
    parser.add_argument('markdown_file', type=Path, help='Input .md file')
    parser.add_argument('-o', '--output', type=Path, help='Output HTML filename; default: same name as Markdown')
    parser.add_argument('--title', help='Override page title')
    parser.add_argument('--mmdc', default='bundled', help='Pinned Mermaid 12.4.0 (bundled)')
    parser.add_argument('--puppeteer-config', type=Path, help='Optional Puppeteer JSON config for mmdc')
    args = parser.parse_args()
    path = args.markdown_file
    if not path.is_file():
        parser.error(f'File not found: {path}')
    if path.suffix.lower() not in {'.md', '.markdown'}:
        parser.error('Input must have .md or .markdown extension')
    target = args.output or path.with_suffix('.html')
    if path.resolve() == target.resolve():
        parser.error('Output cannot overwrite Markdown source')
    try:
        content, count = convert_file(path, title=args.title, mmdc=args.mmdc, puppeteer_config=args.puppeteer_config)
    except MermaidError as exc:
        parser.exit(2, f'ERROR: {exc}\n')
    except ImageError as exc:
        parser.exit(2, f'ERROR: {exc}\n')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding='utf-8')
    print(f'Created: {target} | Mermaid SVG: {count} | {len(content):,} characters | offline ready')


if __name__ == '__main__':
    main()
