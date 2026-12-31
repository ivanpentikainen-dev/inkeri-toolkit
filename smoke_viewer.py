"""Optional end-to-end checks for the standalone viewer."""
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    export = Path(tmp) / 'output'
    subprocess.run([sys.executable, 'inkeri.py', 'example', '--export', export],
                   cwd=root, check=True, stdout=subprocess.DEVNULL)
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 360, 'height': 780}, offline=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto((root / 'Inkeri.html').as_uri())
    page.set_default_timeout(3000)
    for lang in ['ru', 'fi', 'en']:
        page.select_option('#lang', lang)
        assert page.evaluate('document.documentElement.lang') == lang
        assert page.evaluate('document.body.scrollWidth <= innerWidth')
    page.locator('#tree button').filter(has_text='Vilho Laine').click()
    assert 'Helmi' in page.inner_text('#tree')
    page.click('#back')
    assert 'Aino' in page.inner_text('#title')
    page.fill('#search', 'metsä')
    page.click('#results button')
    assert 'Liisa' in page.inner_text('#title')
    page.set_viewport_size({'width': 1280, 'height': 800})
    page.set_input_files('#file', export / 'tree.ged')
    page.wait_for_function("document.querySelector('h1').textContent==='Example A'")
    assert 'Example B' in page.inner_text('#tree')
    page.set_input_files('#file', root / 'README.md')
    page.wait_for_selector('#msg')
    assert 'Example A' in page.inner_text('#title')
    page.click('#demo')
    page.click('#all')
    assert page.locator('#results button').count() == 8
    assert not errors, errors
    browser.close()
