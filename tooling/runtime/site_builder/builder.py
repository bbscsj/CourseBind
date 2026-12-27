"""Build generated HTML editions of the training material from Markdown.

Markdown is the only source of truth. Output folders are disposable: every build
renders all pages into a fresh staging folder, then replaces the previous build.
``build_manifest.json`` records source and output hashes so ``check`` can tell
whether a build is stale or was edited by hand.
"""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PROFILE_DIR = Path(__file__).resolve().parent / 'profiles'
CACHE_DIR = ROOT / '.cache' / 'mermaid'
MANIFEST_NAME = 'build_manifest.json'
HOME_PAGE = 'index.html'
GENERATED_HOME = '<generated-home>'
SKIP_DIRS = {'.git', '.venv', '.cache', '.vscode', 'site', '__pycache__', 'node_modules'}
# Never published in any edition, whatever a profile says.
ALWAYS_EXCLUDE = (
    'AGENTS.md',
    'course.json', 'assessment_policy.json', 'course_request.json',
)
TOOL_FILES = ('md2html_tool/renderer.py','md2html_tool/vendor/mermaid.min.js','md2html_tool/converter.py', 'site_builder/builder.py')
MODULE_PAGES = (
    ('Student_Handbook.md', '學員教材 / Handbook'),
    ('Lab_Guide.md', '實驗指南 / Lab guide'),
    ('lab/worksheet.md', '實作紀錄 / Worksheet'),
    ('Module_Specification.md', '課程規格 / Specification'),
    ('Instructor_Guide.md', '講師講義 / Instructor guide'),
    ('lab/starter.py', '起始程式 / Starter code'),
)
QUESTION_PAGE = '05_Assessment_and_Certification/Question_Bank/{}.md'


class BuildError(RuntimeError):
    """Invalid profile, unsafe output folder or broken source links."""


def glob_regex(pattern: str) -> re.Pattern[str]:
    """``**/`` spans folders; ``*`` and ``?`` stay inside one path segment."""
    out, i = '', 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out, i = out + '(?:.*/)?', i + 3
        elif pattern.startswith('**', i):
            out, i = out + '.*', i + 2
        elif pattern[i] == '*':
            out, i = out + '[^/]*', i + 1
        elif pattern[i] == '?':
            out, i = out + '[^/]', i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r'\Z')


def sha256(data: bytes | str) -> str:
    return hashlib.sha256(data.encode('utf-8') if isinstance(data, str) else data).hexdigest()


@dataclass(frozen=True)
class Profile:
    name: str
    title: str
    home: str | None
    pages: tuple[str, ...]
    attachments: tuple[str, ...]
    exclude: tuple[str, ...] = ()
    copy: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict) -> 'Profile':
        try:
            return cls(name=data['name'], title=data['title'], home=data.get('home'),
                       pages=tuple(data['pages']), attachments=tuple(data.get('attachments', ())),
                       exclude=tuple(data.get('exclude', ())), copy=tuple(data.get('copy', ())))
        except (KeyError, TypeError) as exc:
            raise BuildError(f'Invalid profile definition: {exc}') from exc

    @classmethod
    def load(cls, name: str) -> 'Profile':
        path = PROFILE_DIR / f'{name}.json'
        if not path.is_file():
            raise BuildError(f'Unknown profile: {name}')
        return cls.from_dict(json.loads(path.read_text(encoding='utf-8')))

    def as_dict(self) -> dict:
        return {'name': self.name, 'title': self.title, 'home': self.home, 'pages': list(self.pages),
                'attachments': list(self.attachments), 'exclude': list(self.exclude), 'copy': list(self.copy)}

    @staticmethod
    def _matches(rel: str, patterns: tuple[str, ...]) -> bool:
        return any(glob_regex(p).match(rel) for p in patterns)

    def excluded(self, rel: str) -> bool:
        return rel in ALWAYS_EXCLUDE or self._matches(rel, self.exclude)

    def allows_page(self, rel: str) -> bool:
        return not self.excluded(rel) and self._matches(rel, self.pages)

    def allows_attachment(self, rel: str) -> bool:
        return not self.excluded(rel) and self._matches(rel, self.attachments)


def available_profiles() -> list[str]:
    return sorted(p.stem for p in PROFILE_DIR.glob('*.json'))


def fingerprint(profile: Profile) -> str:
    """Changes whenever the converter, the builder or the profile changes."""
    from md2html_tool import __version__
    digest = hashlib.sha256(__version__.encode('utf-8'))
    for rel in TOOL_FILES:
        digest.update(rel.encode('utf-8'))
        digest.update((ROOT / rel).read_bytes())
    digest.update(json.dumps(profile.as_dict(), sort_keys=True).encode('utf-8'))
    return digest.hexdigest()


def discover_markdown(root: Path, skip: Path | None = None) -> list[str]:
    return [f for f in discover_files(root, skip) if f.lower().endswith(('.md', '.markdown'))]


def discover_files(root: Path, skip: Path | None = None) -> list[str]:
    found = []
    for folder, dirs, files in os.walk(root):
        current = Path(folder)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and (skip is None or current / d != skip))
        found += [(current / name).relative_to(root).as_posix() for name in files]
    return sorted(found)


@dataclass
class SitePlan:
    pages: dict[str, str]
    home_markdown: str | None = None
    copies: tuple[str, ...] = ()


def output_name(source: str) -> str:
    return posixpath.splitext(source)[0] + '.html'


def plan_site(profile: Profile, root: Path = ROOT, skip: Path | None = None) -> SitePlan:
    files = discover_files(root, skip)
    sources = [s for s in files if s.lower().endswith(('.md', '.markdown')) and profile.allows_page(s)]
    copies = tuple(f for f in files if not profile.excluded(f) and not f.lower().endswith(('.md', '.markdown'))
                   and Profile._matches(f, profile.copy))
    pages: dict[str, str] = {}
    if profile.home:
        if profile.home not in sources:
            raise BuildError(f'Profile {profile.name}: home page {profile.home} is missing or not included')
        pages[profile.home] = HOME_PAGE
    for source in sources:
        pages.setdefault(source, output_name(source))
    plan = SitePlan(pages, copies=copies)
    if not profile.home:
        pages[GENERATED_HOME] = HOME_PAGE
        plan.home_markdown = generated_home(profile, sources, root, copies)
    outputs = list(pages.values())
    duplicates = sorted({o for o in outputs if outputs.count(o) > 1})
    if duplicates:
        raise BuildError(f'Profile {profile.name}: several sources map to {", ".join(duplicates)}')
    return plan


def _cell(text: str) -> str:
    return text.replace('|', '/').strip()


def generated_home(profile: Profile, sources: list[str], root: Path, copies: tuple[str, ...] = ()) -> str:
    """Landing page for profiles that do not publish README.md."""
    from md2html_tool import extract_title
    included = set(sources) | set(copies)
    lines = [f'# {profile.title}', '',
             '本網站由 Markdown 原始檔自動產生；如需修改內容，請修改原始檔後重新建置。 / '
             'Generated from the Markdown sources; edit the sources and rebuild instead of editing HTML.', '']
    general = [s for s in sources if not s.startswith(('02_Training_Modules/', '05_Assessment_and_Certification/Question_Bank/'))]
    if general:
        lines += ['## 課程文件 / Programme documents', '']
        for source in general:
            title = extract_title((root / source).read_text(encoding='utf-8-sig'), posixpath.basename(source))
            lines.append(f'- [{title}]({quote(source)})')
        lines.append('')
    curriculum_path = root / '00_Program_Management' / 'curriculum.json'
    if not curriculum_path.is_file():
        return '\n'.join(lines)
    curriculum = json.loads(curriculum_path.read_text(encoding='utf-8'))
    folders = {}
    for source in sources:
        parts = source.split('/')
        if parts[0] == '02_Training_Modules' and len(parts) > 3:
            folders.setdefault(parts[2], '/'.join(parts[:3]))
    for stage in curriculum.get('stages', []):
        rows = []
        for module in (m for m in curriculum.get('modules', []) if m.get('stage') == stage['id']):
            links = []
            folder = folders.get(module['id'])
            for page, label in MODULE_PAGES:
                if folder and f'{folder}/{page}' in included:
                    links.append(f'[{label}]({quote(f"{folder}/{page}")})')
            question = QUESTION_PAGE.format(module['id'])
            if question in included:
                links.append(f'[題目 / Questions]({quote(question)})')
            if links:
                rows.append(f"| {module['id']} | {_cell(module['title_zh'])} / {_cell(module['title_en'])} | "
                            f"{module['hours']} | {' · '.join(links)} |")
        if rows:
            lines += [f"## Stage {stage['id']:02} · {_cell(stage['title_zh'])} / {_cell(stage['title_en'])}", '',
                      '| 模組 / Module | 名稱 / Title | 時數 / Hours | 教材 / Materials |', '|---|---|---:|---|',
                      *rows, '']
    return '\n'.join(lines)


def relative_url(target: str, page: str) -> str:
    return quote(posixpath.relpath(target, posixpath.dirname(page) or '.'), safe='/')


@dataclass
class LinkResolver:
    """Maps one page's relative links into the profile's output tree."""
    source: str
    page: str
    plan: SitePlan
    profile: Profile
    root: Path
    errors: list[str]
    assets: set[str] = field(default_factory=set)
    restricted: int = 0

    def __call__(self, url: str) -> str | None:
        parts = urlsplit(url)
        if parts.scheme or parts.netloc or not parts.path:
            return url
        fragment = f'#{parts.fragment}' if parts.fragment else ''
        base = '' if self.source == GENERATED_HOME else posixpath.dirname(self.source)
        target = posixpath.normpath(posixpath.join(base, unquote(parts.path)))
        if target == '..' or target.startswith('../') or posixpath.isabs(target):
            self.errors.append(f'{self.source}: link leaves the project folder: {url}')
            return url
        if not (self.root / target).is_file():
            self.errors.append(f'{self.source}: broken link: {url}')
            return url
        if target in self.plan.pages:
            return relative_url(self.plan.pages[target], self.page) + fragment
        if not target.lower().endswith(('.md', '.markdown')) and (
                target in self.plan.copies or self.profile.allows_attachment(target)):
            self.assets.add(target)
            return relative_url(target, self.page) + fragment
        self.restricted += 1
        return None


def _prepare_output(out: Path, root: Path) -> Path:
    if out == root or out in root.parents:
        raise BuildError(f'Refusing to write the site over the project folder: {out}')
    if out.exists() and (not out.is_dir() or (any(out.iterdir()) and not (out / MANIFEST_NAME).is_file())):
        raise BuildError(f'Refusing to replace {out}: it is not empty and has no {MANIFEST_NAME}')
    staging = out.parent / f'.{out.name}.building'
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    return staging


def build(profile: Profile, out: Path, *, root: Path = ROOT, mmdc: str = 'bundled',
          puppeteer_config: Path | None = None, cache_dir: Path | None = CACHE_DIR) -> dict:
    from md2html_tool import __version__, convert_file, make_html
    from md2html_tool.renderer import ENGINE, verify_bundle
    if mmdc != 'bundled' or puppeteer_config:
        raise BuildError('Course sites require bundled Mermaid 12.4.0. Set CHROMIUM_PATH to select Chromium.')
    try:
        verify_bundle()
    except ValueError as exc:
        raise BuildError(str(exc)) from exc
    root, out = root.resolve(), out.resolve()
    plan = plan_site(profile, root, skip=out)
    staging = _prepare_output(out, root)
    try:
        errors: list[str] = []
        assets: set[str] = set(plan.copies)
        pages, diagrams, restricted = {}, 0, 0
        for source, page in sorted(plan.pages.items()):
            resolver = LinkResolver(source, page, plan, profile, root, errors)
            options = {'link_resolver': resolver, 'mmdc': mmdc, 'puppeteer_config': puppeteer_config,
                       'mermaid_cache_dir': cache_dir,
                       'home_href': None if page == HOME_PAGE else relative_url(HOME_PAGE, page)}
            if source == GENERATED_HOME:
                text, count = make_html(plan.home_markdown, title=profile.title, name='curriculum.json',
                                        base_dir=root, **options)
                source_hash = sha256(plan.home_markdown)
            else:
                text, count = convert_file(root / source, **options)
                source_hash = sha256((root / source).read_bytes())
            data = text.encode('utf-8')
            target = staging / page
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            pages[page] = {'source': source, 'source_sha256': source_hash, 'output_sha256': sha256(data)}
            diagrams += count
            restricted += resolver.restricted
            assets |= resolver.assets
        if errors:
            raise BuildError('Broken source links:\n' + '\n'.join(f'  - {e}' for e in errors))
        asset_entries = {}
        for asset in sorted(assets):
            target = staging / asset
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / asset, target)
            digest = sha256(target.read_bytes())
            asset_entries[asset] = {'source_sha256': digest, 'output_sha256': digest}
        manifest = {'mermaid_engine': dict(ENGINE), 'generator': 'site_builder', 'profile': profile.name, 'md2html_version': __version__,
                    'fingerprint': fingerprint(profile), 'mermaid_diagrams': diagrams,
                    'restricted_links': restricted, 'pages': pages, 'assets': asset_entries}
        (staging / MANIFEST_NAME).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        if out.exists():
            shutil.rmtree(out)
        staging.rename(out)
        return manifest
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def check(profile: Profile, out: Path, *, root: Path = ROOT) -> list[str]:
    """Return reasons why ``out`` does not match the current sources (empty = current)."""
    root, out = root.resolve(), out.resolve()
    manifest_path = out / MANIFEST_NAME
    if not manifest_path.is_file():
        return [f'no build found at {out}; run python -B -m site_builder --profile {profile.name}']
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    problems = []
    from md2html_tool.renderer import ENGINE, verify_bundle
    try:
        verify_bundle()
    except (ValueError, OSError) as exc:
        problems.append(str(exc))
    if manifest.get('mermaid_engine') != ENGINE:
        problems.append('Mermaid engine changed since the build')
    if manifest.get('profile') != profile.name:
        problems.append(f'build is for profile {manifest.get("profile")!r}, not {profile.name!r}')
    if manifest.get('fingerprint') != fingerprint(profile):
        problems.append('md2html_tool, site_builder or the profile changed since the build')
    plan = plan_site(profile, root, skip=out)
    recorded = manifest.get('pages', {})
    expected = {page: source for source, page in plan.pages.items()}
    for page in sorted(expected.keys() - recorded.keys()):
        problems.append(f'missing page {page} (new source {expected[page]})')
    for page in sorted(recorded.keys() - expected.keys()):
        problems.append(f'obsolete page {page} (source {recorded[page]["source"]} removed or excluded)')
    for page in sorted(expected.keys() & recorded.keys()):
        source = expected[page]
        current = sha256(plan.home_markdown) if source == GENERATED_HOME else sha256((root / source).read_bytes())
        if current != recorded[page]['source_sha256']:
            problems.append(f'{source} changed since the build')
        if not (out / page).is_file() or sha256((out / page).read_bytes()) != recorded[page]['output_sha256']:
            problems.append(f'{page} was edited or deleted after the build')
    for asset in sorted(set(plan.copies) - set(manifest.get('assets', {}))):
        problems.append(f'missing file {asset} (new file listed in profile copy)')
    for asset, entry in sorted(manifest.get('assets', {}).items()):
        if not (root / asset).is_file() or sha256((root / asset).read_bytes()) != entry['source_sha256']:
            problems.append(f'{asset} changed since the build')
        if not (out / asset).is_file() or sha256((out / asset).read_bytes()) != entry['output_sha256']:
            problems.append(f'{asset} was edited or deleted after the build')
    known = set(recorded) | set(manifest.get('assets', {})) | {MANIFEST_NAME}
    for path in sorted(p for p in out.rglob('*') if p.is_file()):
        rel = path.relative_to(out).as_posix()
        if rel not in known:
            problems.append(f'unexpected file {rel} in the build folder')
    return problems
