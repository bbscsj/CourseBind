"""Pinned build-time renderer. No browser dependency for readers or --check."""
import hashlib
import os
from pathlib import Path

VERSION = '12.4.0'
SHA256 = 'c0891e4c0413d0710ad193b431d8cbbe9d031636e51c467d11daa4721ba22094'
SCRIPT = Path(__file__).with_name('vendor') / 'mermaid.min.js'
ENGINE = {'version': VERSION, 'sha256': SHA256, 'renderer': 'bundled-chromium-v1'}


def verify_bundle():
    data = SCRIPT.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f'Mermaid {VERSION} checksum mismatch: {SCRIPT}')
    return data


def render(source, svg_id):
    from playwright.sync_api import sync_playwright

    script = verify_bundle().decode('utf-8')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        try:
            page = browser.new_page(offline=True, viewport={'width': 1280, 'height': 960})
            page.route('**/*', lambda route: route.abort())
            page.set_content('<!DOCTYPE html><html><body></body></html>')
            page.add_script_tag(content=script)
            return page.evaluate("""async ([source,id]) => {
                mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'default',
                                    deterministicIds:true,deterministicIDSeed:id});
                await mermaid.parse(source);
                const {svg}=await mermaid.render(id,source);
                const doc=new DOMParser().parseFromString(svg,'image/svg+xml');
                if(doc.documentElement.localName!=='svg')throw Error('Invalid SVG');
                doc.documentElement.setAttribute('data-mermaid-version',mermaid.version || '12.4.0');
                return new XMLSerializer().serializeToString(doc.documentElement);
            }""", [source,svg_id])
        finally:
            browser.close()
