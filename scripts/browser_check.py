from pathlib import Path
import os, sys
from playwright.sync_api import sync_playwright, expect
from browser_support import open_app
ROOT=Path(__file__).resolve().parents[1]
URL=os.environ.get('APP_URL','http://127.0.0.1:8765')
EXE=os.environ.get('CHROMIUM_PATH')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=EXE or None,args=['--no-sandbox'] if EXE else [])
    page=browser.new_page(viewport={'width':1080,'height':1350},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    open_app(page);expect(page.locator('body')).to_have_attribute('data-ready','true');expect(page.locator('#minimum')).to_have_text('€15,000');expect(page.locator('#gap')).to_have_text('€0');page.wait_for_timeout(500)
    page.evaluate("document.body.classList.add('capture')");page.screenshot(path=ROOT/'assets'/'01_baseline.png')
    page.locator('#stress').click();expect(page.locator('#gap')).to_have_text('€45,000');expect(page.locator('#minimum')).to_have_text('-€45,000');expect(page.locator('#negative')).to_have_text('10');page.wait_for_timeout(500)
    page.screenshot(path=ROOT/'assets'/'02_stress.png');page.evaluate("document.body.classList.remove('capture')");page.screenshot(path=ROOT/'assets'/'03_full_dashboard.png',full_page=True);page.evaluate("document.body.classList.add('capture')")
    page.locator('#extra').click();expect(page.locator('#gap')).to_have_text('€55,000');expect(page.locator('#closing')).to_have_text('€50,000');page.wait_for_timeout(500);page.screenshot(path=ROOT/'assets'/'04_expense.png')
    page.locator('#expense').fill('-1');expect(page.locator('#status')).to_have_text('INPUT ERROR · STALE');expect(page.locator('#gap')).to_have_text('€55,000');page.locator('#reset').click();expect(page.locator('#gap')).to_have_text('€0')
    page.evaluate("document.body.classList.remove('capture')")
    for ext in ['csv','xlsx']:
        page.locator('#file').set_input_files(ROOT/'data'/f'transactions.{ext}');expect(page.locator('#import-note')).to_contain_text('Imported 9 transactions');page.locator('#stress').click();expect(page.locator('#gap')).to_have_text('€45,000');page.locator('#restore').click();expect(page.locator('#gap')).to_have_text('€0')
    page.evaluate("document.body.classList.remove('capture')");page.set_viewport_size({'width':390,'height':844});page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(350);assert page.evaluate('document.documentElement.scrollWidth')==390;page.screenshot(path=ROOT/'assets'/'05_mobile.png',full_page=True)
    assert not errors,errors
    browser.close()
print('PASS: baseline, stress, expense, invalid input retention, reset, CSV/XLSX import, restore, mobile width, no page errors; screenshots generated.')
