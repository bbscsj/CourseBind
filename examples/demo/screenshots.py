"""Capture actual demo pages and check navigation at desktop and mobile sizes."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
demo = root / 'dist/demo'
images = root / 'docs/screenshots'
images.mkdir(parents=True, exist_ok=True)
module = '02_Training_Modules/Stage_01_Training/GAI-101'
pages = {'demo':'index.html', 'student':f'student/{module}/Student_Handbook.html',
         'lab':f'student/{module}/Lab_Guide.html',
         'quiz':'student/05_Assessment_and_Certification/Question_Bank/GAI-101.html',
         'instructor':f'instructor/{module}/Instructor_Guide.html'}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(offline=True, device_scale_factor=1)
    for width in (390,1280):
        page.set_viewport_size({'width':width,'height':870})
        for label, path in pages.items():
            page.goto((demo/path).as_uri())
            page.evaluate('document.fonts.ready')
            if not page.locator('h1').is_visible():
                raise ValueError(f'{label}: no heading')
            if page.evaluate('document.documentElement.scrollWidth > innerWidth'):
                raise ValueError(f'{label}: horizontal overflow at {width}')
            if label == 'demo' and page.locator('article.row').count() != 6:
                raise ValueError('Missing module links')
            if label != 'demo':
                if not page.locator('.hero .art').count() or not page.locator('.brand').is_visible():
                    raise ValueError(f'{label}: missing course theme')
                page.locator('#toggle-nav').click()
                assert not page.locator('#sidebar').is_visible()
                page.locator('#toggle-nav').click()
                assert page.locator('#sidebar').is_visible()
            if width == 1280:
                page.screenshot(path=images/f'{label}.png')
    browser.close()
