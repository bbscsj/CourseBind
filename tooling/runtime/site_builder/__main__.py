import argparse
import sys
from pathlib import Path

from .builder import CACHE_DIR, ROOT, BuildError, Profile, available_profiles, build, check


def main(argv=None) -> int:
    profiles = available_profiles()
    parser = argparse.ArgumentParser(prog='python -B -m site_builder',
                                     description='Build or verify the generated HTML editions from Markdown sources.')
    parser.add_argument('--profile', choices=[*profiles, 'all'], default='all', help='Edition to build (default: all)')
    parser.add_argument('--out', type=Path, help='Output folder for a single profile (default: site/<profile>)')
    parser.add_argument('--check', action='store_true', help='Only verify that the existing build matches the sources')
    parser.add_argument('--mmdc', default='bundled', help='Pinned Mermaid 12.4.0 (bundled)')
    parser.add_argument('--puppeteer-config', type=Path, help='Optional Puppeteer JSON config for mmdc')
    parser.add_argument('--no-cache', action='store_true', help='Re-render every Mermaid diagram')
    args = parser.parse_args(argv)
    names = profiles if args.profile == 'all' else [args.profile]
    if args.out and len(names) > 1:
        parser.error('--out requires a single --profile')
    try:
        from md2html_tool import ImageError, MermaidError
    except ImportError as exc:
        print(f'ERROR: {exc}. Install the docs extra: python -m pip install "mistune>=3,<4"', file=sys.stderr)
        return 2

    status = 0
    for name in names:
        out = args.out or ROOT / 'site' / name
        try:
            profile = Profile.load(name)
            if args.check:
                problems = check(profile, out)
                if problems:
                    status = 1
                    print(f'STALE {name}: {out}')
                    for problem in problems[:50]:
                        print(f'  - {problem}')
                    if len(problems) > 50:
                        print(f'  ... {len(problems) - 50} more')
                else:
                    print(f'CURRENT {name}: {out}')
                continue
            manifest = build(profile, out, mmdc=args.mmdc, puppeteer_config=args.puppeteer_config,
                             cache_dir=None if args.no_cache else CACHE_DIR)
        except (BuildError, ImageError, MermaidError, OSError) as exc:
            print(f'ERROR {name}: {exc}', file=sys.stderr)
            return 2
        print(f"Built {name}: {out} | pages {len(manifest['pages'])} | attachments {len(manifest['assets'])} | "
              f"Mermaid SVG {manifest['mermaid_diagrams']} | instructor-only links hidden {manifest['restricted_links']}")
    return status


if __name__ == '__main__':
    sys.exit(main())
