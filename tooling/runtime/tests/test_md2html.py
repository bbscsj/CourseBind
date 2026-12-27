import base64
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
HAS_MISTUNE = importlib.util.find_spec('mistune') is not None

if HAS_MISTUNE:
    from md2html_tool.converter import ImageError, MermaidError, convert_file, make_html, namespace_svg_ids, render_mermaid_svg, validate_svg

FAKE_SVG = '<svg xmlns="http://www.w3.org/2000/svg"><text>diagram</text></svg>'


def write_fake_mmdc(folder: Path) -> Path:
    if os.name == 'nt':
        fake = folder / 'fake-mmdc.cmd'
        fake.write_text(
            '@echo off\r\n'
            'echo ^<svg xmlns="http://www.w3.org/2000/svg"^>'
            '^<text^>offline diagram^</text^>^</svg^> > "%~4"\r\n',
            encoding='utf-8',
        )
    else:
        fake = folder / 'fake-mmdc'
        fake.write_text('''#!/usr/bin/env python3
import sys
from pathlib import Path
out = Path(sys.argv[sys.argv.index('-o') + 1])
out.write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>offline diagram</text></svg>', encoding='utf-8')
''', encoding='utf-8')
        fake.chmod(0o755)
    return fake


@unittest.skipUnless(HAS_MISTUNE, 'requires the docs extra: python -m pip install "mistune>=3,<4"')
class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_local_images_are_embedded_in_html(self):
        image_bytes = b'local image bytes'
        image_path = self.dir / 'image' / 'diagram.png'
        image_path.parent.mkdir()
        image_path.write_bytes(image_bytes)
        page, _ = make_html('![diagram](image/diagram.png)', title='Title', name='x.md', base_dir=self.dir)
        self.assertIn(f'data:image/png;base64,{base64.b64encode(image_bytes).decode("ascii")}', page)
        self.assertNotIn('src="image/diagram.png"', page)

    def test_nonlocal_images_are_rejected(self):
        with self.assertRaisesRegex(ImageError, '無法內嵌外部網址'):
            make_html('![d](https://example.com/diagram.png)', title='T', name='x.md')
        with self.assertRaisesRegex(ImageError, '不支援 data URI'):
            make_html('![d](data:image/png;base64,AA==)', title='T', name='x.md')
        source_dir = self.dir / 'docs'
        source_dir.mkdir()
        (self.dir / 'outside.png').write_bytes(b'outside')
        with self.assertRaisesRegex(ImageError, '必須位於 Markdown 檔案目錄內'):
            make_html('![d](../outside.png)', title='T', name='x.md', base_dir=source_dir)

    def test_inline_svg_and_no_external_dependency(self):
        source = '# 標題\n\n| Role | A |\n|---|---|\n| OPS | R |\n\n```mermaid\nflowchart LR\nA-->B\n```\n'
        with mock.patch('md2html_tool.converter.render_mermaid_svg', return_value=FAKE_SVG):
            page, count = make_html(source, title='文件', name='demo.md')
        self.assertEqual(count, 1)
        self.assertIn('<svg ', page)
        for absent in ('<pre class="mermaid">', 'mermaid.min.js', 'https://cdn.'):
            self.assertNotIn(absent, page)
        self.assertIn('class="table-scroll"', page)
        self.assertIn('href="#section-1"', page)

    def test_unlabelled_code_blocks_are_rendered(self):
        for source in ('```\nhello\n```', '    hello\n'):
            with self.subTest(source=source):
                page, _ = make_html(source, title='Title', name='x.md')
                self.assertIn('<pre><code>hello', page)

    def test_heading_fragment_links_resolve_to_section_anchors(self):
        source = '[First](#hello-world) [Second](#hello-world-1) [中文](#中文-標題)\n\n# Hello, **world**!\n\n# Hello, world!\n\n# 中文 標題\n\n<a id="hello-world"></a>\n'
        page, _ = make_html(source, title='Title', name='x.md')
        self.assertIn('<a href="#hello-world">First</a>', page)
        self.assertIn('<a href="#section-2">Second</a>', page)
        self.assertIn('<a href="#section-3">中文</a>', page)
        self.assertIn('href="#section-1" title="Hello, world!"', page)

    def test_safe_raw_html_is_rendered_and_unsafe_html_escaped(self):
        page, _ = make_html('<table><tr><td valign="top">First<br/>Second</td></tr></table>', title='T', name='x.md')
        self.assertIn('<div class="table-scroll"><table><tr><td valign="top">First<br>Second</td></tr></table></div>', page)
        page, _ = make_html('Cell<br>line\n\n<script>alert(1)</script>', title='A & B', name='x.md')
        self.assertIn('Cell<br />line', page)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertIn('<title>A &amp; B</title>', page)

    def test_default_toolbar_has_only_navigation_toggle(self):
        page, _ = make_html('# Title', title='Title', name='x.md')
        self.assertIn('<div class="tools"><button id="toggle-nav">目錄 / Contents</button></div>', page)
        self.assertIn('<main class="document"><h1 id="section-1">Title</h1>', page)
        self.assertIn("classList.toggle('nav-hidden',sidebar.classList.contains('hidden'))", page)

    def test_home_link_is_added_when_requested(self):
        page, _ = make_html('# Title', title='Title', name='x.md', home_href='../index.html')
        self.assertIn('<a class="home-link" href="../index.html">首頁 / Home</a><button id="toggle-nav">', page)

    def test_link_resolver_rewrites_or_restricts_links(self):
        seen = []

        def resolver(url):
            seen.append(url)
            return None if 'Answer' in url else url.replace('.md', '.html')

        page, _ = make_html('[Guide](Guide.md) [Key](Answer.md) <https://example.com>', title='T', name='x.md', link_resolver=resolver)
        self.assertIn('<a href="Guide.html">Guide</a>', page)
        self.assertIn('<span class="link-restricted">Key<small>（僅講師版 / Instructor only）</small></span>', page)
        self.assertNotIn('Answer.md', page)
        self.assertEqual(seen, ['Guide.md', 'Answer.md', 'https://example.com'])

    def test_convert_file_uses_first_heading_as_title(self):
        md = self.dir / 'sample.md'
        md.write_text('# **Bold title** and [API](https://example.com)\n', encoding='utf-8')
        page, count = convert_file(md)
        self.assertEqual(count, 0)
        self.assertIn('<title>Bold title and API</title>', page)


@unittest.skipUnless(HAS_MISTUNE, 'requires the docs extra: python -m pip install "mistune>=3,<4"')
class MermaidTests(unittest.TestCase):
    def test_svg_rejects_external_and_relative_resources(self):
        cases = [
            '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.com/img" /></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><path style="filter:url(icons.svg#icon)" /></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><path style="filter:url(../filters.svg#blur)" /></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><style>.x { fill: url(icons.svg#icon) }</style></svg>',
        ]
        for svg in cases:
            with self.subTest(svg=svg), self.assertRaises(MermaidError):
                validate_svg(svg, 1)

    def test_svg_allows_internal_references_and_url_text(self):
        self.assertIn('url(#gradient)', validate_svg('<svg xmlns="http://www.w3.org/2000/svg"><path style="fill:url(#gradient)" /></svg>', 1))
        self.assertIn('Use url(foo)', validate_svg('<svg xmlns="http://www.w3.org/2000/svg"><text>Use url(foo)</text></svg>', 1))

    def test_svg_namespaces_unprefixed_ids_and_their_references(self):
        svg = '''<svg xmlns="http://www.w3.org/2000/svg" id="md2html-diagram-1">
<style>#actor0{filter:url(#shadow)}</style>
<defs><filter id="shadow"/></defs>
<g id="actor0" aria-labelledby="root-0"><title id="root-0">actor0</title></g>
<use href="#actor0"/>
</svg>'''
        result = namespace_svg_ids(svg, 'md2html-diagram-1')
        self.assertIn('id="md2html-diagram-1-actor0"', result)
        self.assertIn('#md2html-diagram-1-actor0{filter:url(#md2html-diagram-1-shadow)}', result)
        self.assertIn('aria-labelledby="md2html-diagram-1-root-0"', result)
        self.assertIn('href="#md2html-diagram-1-actor0"', result)

    def fake_run(self, calls):
        def run(cmd, **kwargs):
            calls.append(cmd)
            if '--version' in cmd:
                return SimpleNamespace(returncode=0, stdout='12.2.0\n', stderr='')
            index = cmd[cmd.index('-I') + 1]
            Path(cmd[cmd.index('-o') + 1]).write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" id="{index}"><g id="actor0"/></svg>', encoding='utf-8')
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        return run

    def test_mermaid_cli_gets_unique_svg_id(self):
        calls = []
        with mock.patch('md2html_tool.converter.shutil.which', return_value='fake-mmdc'), \
                mock.patch('md2html_tool.converter.subprocess.run', self.fake_run(calls)):
            svg = render_mermaid_svg('sequenceDiagram\nAlice->>Bob: Hi', 2, mmdc='mmdc')
        self.assertEqual(calls[0][calls[0].index('-I') + 1], 'md2html-diagram-2')
        self.assertIn('id="md2html-diagram-2-actor0"', svg)

    def test_mermaid_cache_reuses_svg_until_source_changes(self):
        calls = []
        with tempfile.TemporaryDirectory() as cache, \
                mock.patch('md2html_tool.converter.shutil.which', return_value='fake-mmdc-cache'), \
                mock.patch('md2html_tool.converter.subprocess.run', self.fake_run(calls)):
            first = render_mermaid_svg('flowchart LR\nA-->B', 1, mmdc='mmdc', cache_dir=Path(cache))
            second = render_mermaid_svg('flowchart LR\nA-->B', 1, mmdc='mmdc', cache_dir=Path(cache))
            render_mermaid_svg('flowchart LR\nA-->C', 1, mmdc='mmdc', cache_dir=Path(cache))
        renders = [cmd for cmd in calls if '-I' in cmd]
        self.assertEqual(first, second)
        self.assertEqual(len(renders), 2)

    def test_missing_mmdc_fails_instead_of_broken_diagram(self):
        with self.assertRaisesRegex(MermaidError, '找不到 Mermaid CLI'):
            make_html('```mermaid\nflowchart LR\nA-->B\n```', title='X', name='x.md', mmdc='unavailable-mmdc-12345')


@unittest.skipUnless(HAS_MISTUNE, 'requires the docs extra: python -m pip install "mistune>=3,<4"')
class CliTests(unittest.TestCase):
    def test_cli_embeds_generated_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            md = folder / 'sample.md'
            md.write_text('# Demo\n\n```mermaid\nflowchart LR\nA-->B\n```\n', encoding='utf-8')
            result = subprocess.run(
                [sys.executable, '-B', '-m', 'md2html_tool', str(md), '--mmdc', str(write_fake_mmdc(folder))],
                cwd=ROOT, capture_output=True, text=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
            self.assertEqual(result.returncode, 0, result.stderr)
            page = md.with_suffix('.html').read_text(encoding='utf-8')
        self.assertIn('offline diagram', page)
        self.assertNotIn('<script src=', page)

    def test_cli_refuses_to_overwrite_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / 'sample.md'
            md.write_text('# Demo\n', encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', '-m', 'md2html_tool', str(md), '-o', str(md)],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(md.read_text(encoding='utf-8'), '# Demo\n')


if __name__ == '__main__':
    unittest.main()
