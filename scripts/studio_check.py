"""R2 presentation and changed-import integration checks."""
import os, tempfile
from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright, expect
from browser_support import open_app, ROOT
with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    tmp=Path(temp); df=pd.read_csv(ROOT/'data/transactions.csv');df.loc[df.id=='P01','amount']=30000
    df.to_csv(tmp/'changed.csv',index=False);df.to_excel(tmp/'changed.xlsx',index=False,sheet_name='Transactions')
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox'] if os.environ.get('CHROMIUM_PATH') else [])
    page=browser.new_page(viewport={'width':1280,'height':800},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)));open_app(page)
    expect(page.locator('#minimum')).to_have_text('€15,000');page.locator('#studio-toggle').click();expect(page.locator('#studio-toggle')).to_have_attribute('aria-pressed','true');expect(page.locator('#ledger')).to_be_hidden();expect(page.locator('#data')).to_be_hidden()
    page.locator('#stress').click();expect(page.locator('#gap')).to_have_text('€45,000');page.wait_for_timeout(450)
    for w,h,name in [(1280,800,'desktop'),(1080,1350,'portrait'),(1080,1920,'vertical'),(390,844,'mobile')]:
        page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(200)
        assert page.evaluate('document.documentElement.scrollWidth')==w,(name,'overflow')
        if name!='mobile':
            assert page.locator('#extra').bounding_box()['y']+page.locator('#extra').bounding_box()['height']<=h,(name,'controls clipped')
            assert page.locator('.insight').bounding_box()['y']+page.locator('.insight').bounding_box()['height']<=h,(name,'insight clipped')
        page.screenshot(path=ROOT/'assets'/f'R2_studio_{name}.png',full_page=name=='mobile')
    page.set_viewport_size({'width':1280,'height':800});page.locator('#extra').click();expect(page.locator('#gap')).to_have_text('€55,000');page.locator('#studio-toggle').click();expect(page.locator('#ledger')).to_be_visible();expect(page.locator('#data')).to_be_visible()
    for ext in ['csv','xlsx']:
        page.locator('#file').set_input_files(tmp/f'changed.{ext}');expect(page.locator('#import-note')).to_have_class('import-success');expect(page.locator('#gap')).to_have_text('€60,000');expect(page.locator('#closing')).to_have_text('€45,000');expect(page.locator('#import-note')).to_contain_text('Current scenario assumptions retained')
        page.locator('#file').set_input_files(ROOT/'data'/f'transactions.{ext}');expect(page.locator('#gap')).to_have_text('€55,000')
    (tmp/'bad.csv').write_text('not,a,valid,dataset\n1,2,3,4\n');page.locator('#file').set_input_files(tmp/'bad.csv');expect(page.locator('#import-note')).to_have_class('import-error');expect(page.locator('#gap')).to_have_text('€55,000')
    page.locator('#restore').click();expect(page.locator('#gap')).to_have_text('€0');expect(page.locator('#minimum')).to_have_text('€15,000');expect(page.locator('#import-note')).to_have_class('import-success');assert not errors,errors
    page.locator('#data').scroll_into_view_if_needed();page.screenshot(path=ROOT/'assets'/'R2_import_feedback.png');browser.close()
print('PASS: studio toggle, unchanged scenarios, desktop/portrait/vertical fit, mobile width, changed CSV and XLSX recalculation, invalid import retention, restore, no page errors.')
