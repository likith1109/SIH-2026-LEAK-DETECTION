from pathlib import Path
import json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(viewport={'width':1536,'height':1100},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8765',wait_until='networkidle')
    page.get_by_role('heading',name='JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation',exact=True).wait_for()
    page.locator('[data-meter-id="A1FF"]').wait_for()
    page.screenshot(path=str(ROOT/'evidence/integrated_overview.png'),full_page=True)
    initial=page.get_by_test_id('cursor-time').inner_text()
    page.get_by_role('button',name='Play recording',exact=True).click();page.wait_for_timeout(2400)
    page.get_by_role('button',name='Pause',exact=True).click()
    after=page.get_by_test_id('cursor-time').inner_text();assert after!=initial,'Playback did not advance'
    page.get_by_role('button',name='Next held-out alert',exact=True).click()
    page.get_by_test_id('trace-record').filter(has_text='A1FD').wait_for()
    page.locator('[data-meter-id="A1FD"][data-status="anomaly"]').wait_for()
    assert 'A1FD' in page.get_by_test_id('trace-record').inner_text()
    page.screenshot(path=str(ROOT/'evidence/integrated_alert_trace.png'),full_page=True)
    page.get_by_label('Sensor meter',exact=True).select_option('A1FF')
    page.get_by_role('img',name='Derived interval-average meter rate over recorded time').wait_for()
    page.get_by_role('button',name='Inspect selected source record',exact=True).click()
    page.get_by_test_id('trace-record').filter(has_text='A1FF').wait_for()
    page.screenshot(path=str(ROOT/'evidence/integrated_sensor_graph.png'),full_page=True)
    page.get_by_role('button',name='Reset',exact=True).click()
    page.wait_for_function("document.querySelector('[data-testid=cursor-time]').textContent.includes('2025-02-17')")
    # Responsive view and no overflow.
    page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(400)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Mobile overflow'
    page.screenshot(path=str(ROOT/'evidence/integrated_mobile.png'),full_page=True)
    assert not errors,errors
    # The upstream adaptation is also exercised via a real browser.
    offline=browser.new_page(viewport={'width':1440,'height':1000})
    offline.goto('http://127.0.0.1:8503',wait_until='networkidle')
    offline.get_by_role('heading',name='IIITB Offline Water-Meter Dashboard').wait_for(timeout=30000)
    offline.get_by_role('heading',name='📈 Spike Alerts',exact=True).wait_for(timeout=30000)
    offline.locator('[data-testid=stVegaLiteChart]').wait_for(timeout=30000)
    offline.wait_for_timeout(1500)
    offline.screenshot(path=str(ROOT/'evidence/iiitb_offline_dashboard.png'),full_page=True)
    fallback=browser.new_page(viewport={'width':1440,'height':1000})
    fallback.goto('http://127.0.0.1:8766',wait_until='networkidle')
    fallback.get_by_text('Pipeline Monitoring and Leak Localisation',exact=True).wait_for()
    fallback.screenshot(path=str(ROOT/'evidence/preserved_fallback.png'),full_page=True)
    assert fallback.locator('svg').count()>0
    (ROOT/'evidence/browser_checks.json').write_text(json.dumps({'integrated_url':'http://127.0.0.1:8765','upstream_offline_url':'http://127.0.0.1:8503','playback_before':initial,'playback_after':after,'checks':['recorded UI loads','play/pause advances source time','next held-out alert seeks exact A1FD frame','correct meter highlighted','source file/row trace visible','meter selection changes graph and trace','reset returns to start','390px responsive view without overflow','IIITB offline dashboard browser renders','preserved fallback graph renders'],'page_errors':errors},indent=2))
    browser.close()
print('Browser checks passed')
