"""Exercise all four current modes without changing saved data or results."""
from pathlib import Path
import json,re,os,shutil,urllib.request,urllib.parse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'audit_evidence/branding'
OUT.mkdir(parents=True,exist_ok=True)
URL=os.environ.get('JALRAKSHAK_URL','http://127.0.0.1:8765')
TITLE='JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation'
checks=[]
def api(path):
    with urllib.request.urlopen(URL+path) as r:return json.load(r)
assert api('/openapi.json')['info']['title']==TITLE
assert api('/api/recordings')['title']==TITLE
catalog=api('/api/simulation-study')
for scenario in catalog['scenarios']:
    for method in catalog['methods']:
        data=api('/api/simulation-study/scenario?'+urllib.parse.urlencode(dict(scenario_id=scenario,method=method)))
        assert len(data['frames'])==289
checks.append('API title and all held-out baseline/GNN prediction replays load')
for scenario in api('/api/scenarios')['scenarios']:
    # Scenario inventory may contain objects in older adapters.
    sid=scenario['scenario_id'] if isinstance(scenario,dict) else scenario
    for route in ['/api/network','/api/timeseries','/api/anomaly-details']:
        assert api(route+'?'+urllib.parse.urlencode(dict(scenario_id=sid,timestep=28800)))['status']=='success'
checks.append('Preserved synthetic API: all scenarios, graphs, telemetry and alerts')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or shutil.which('google-chrome') or shutil.which('chromium'),headless=True)
    page=b.new_page(viewport={'width':1536,'height':1100})
    errors=[];bad=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('response',lambda r:bad.append(f'{r.status} {r.url}') if r.status>=400 else None)
    def clean():
        assert not re.search(r'digital[ _-]+twin|jal[ _-]+twin|campus asset twin',page.locator('body').inner_text(),re.I)
        assert page.title()==TITLE
    page.goto(URL,wait_until='networkidle')
    page.get_by_role('heading',name=TITLE,exact=True).wait_for()
    page.get_by_role('heading',name='Campus meter-location view',exact=True).wait_for()
    page.locator('[data-asset-id="A1FF"]').wait_for()
    initial=page.get_by_test_id('cursor-time').inner_text()
    page.get_by_role('button',name='Play recording',exact=True).click();page.wait_for_timeout(2200)
    page.get_by_role('button',name='Pause',exact=True).click()
    assert initial!=page.get_by_test_id('cursor-time').inner_text()
    page.get_by_role('button',name='Next held-out alert',exact=True).click()
    page.locator('[data-asset-id="A1FD"][data-status="anomaly"]').wait_for()
    page.get_by_test_id('trace-record').filter(has_text='A1FD').wait_for()
    page.get_by_label('Sensor meter',exact=True).select_option('A1FF')
    page.get_by_role('img',name='Derived interval-average meter rate over recorded time').wait_for()
    page.get_by_role('button',name='Inspect selected source record',exact=True).click()
    page.get_by_test_id('trace-record').filter(has_text='A1FF').wait_for()
    page.get_by_test_id('event-analysis').wait_for()
    clean();page.screenshot(path=str(OUT/'recorded.png'),full_page=True)
    page.get_by_role('button',name='Reset',exact=True).click()
    page.wait_for_function("document.querySelector('[data-testid=cursor-time]').textContent.includes('2025-02-17')")
    checks.append('Recorded playback/pause/reset, anomaly highlight, graph, persistence review and exact source tracing')
    page.get_by_role('button',name='Simulated-network evaluation',exact=True).click()
    page.get_by_test_id('injected-truth').filter(has_text='P18').wait_for()
    for method in catalog['methods']:
        page.get_by_label('Simulation method',exact=True).select_option(method)
        page.get_by_test_id('simulation-time').filter(has_text='0.00 h').wait_for()
        page.get_by_role('button',name='First flagged sample',exact=True).click()
        page.wait_for_function("!document.querySelector('[data-testid=current-candidates]').textContent.includes('None')")
        page.get_by_role('img',name='Simulated network with separate prediction and injected-truth overlays').wait_for()
        clean();page.screenshot(path=str(OUT/f'simulation_{method}.png'),full_page=True)
    before=page.get_by_test_id('simulation-time').inner_text()
    page.get_by_role('button',name='Play simulation',exact=True).click();page.wait_for_timeout(650)
    page.get_by_role('button',name='Pause simulation',exact=True).click()
    assert before!=page.get_by_test_id('simulation-time').inner_text()
    page.get_by_role('button',name='Reset simulation',exact=True).click()
    page.get_by_test_id('simulation-time').filter(has_text='0.00 h').wait_for()
    page.get_by_label('Simulated scenario',exact=True).select_option('test_P19_0')
    page.get_by_test_id('injected-truth').filter(has_text='P19').wait_for()
    checks.append('Simulation baseline/GNN candidates, truth overlay, scenario selection, playback and reset')
    page.get_by_role('button',name='Controlled persistence',exact=True).click()
    page.get_by_test_id('controlled-persistence').filter(has_text='0 qualifying').wait_for()
    page.get_by_role('button',name='Next controlled sample',exact=True).click();page.get_by_role('button',name='Next controlled sample',exact=True).click()
    page.get_by_test_id('controlled-persistence').filter(has_text='1 qualifying').wait_for()
    clean();page.screenshot(path=str(OUT/'controlled.png'),full_page=True)
    for choice in ['isolated','gap','quality']:
        page.get_by_label('Controlled experiment',exact=True).select_option(choice)
        while page.get_by_role('button',name='Next controlled sample',exact=True).is_enabled():page.get_by_role('button',name='Next controlled sample',exact=True).click()
        assert '0 qualifying' in page.get_by_test_id('controlled-persistence').inner_text()
    checks.append('Generated persistence qualifies sustained changes and rejects isolated/gap/invalid cases')
    page.get_by_role('button',name='Open preserved synthetic demo',exact=True).click()
    page.get_by_role('heading',name='Pipeline Monitoring and Leak Localisation',exact=True).wait_for()
    page.get_by_text('Simulated pipeline network',exact=False).wait_for()
    page.locator('.graph-canvas-area svg').wait_for()
    page.get_by_role('button',name=re.compile('Play 24h')).click();page.wait_for_timeout(1200)
    page.get_by_role('button',name=re.compile('Pause')).click()
    assert int(page.locator('.timeline-scrubber').input_value())>28800
    page.get_by_role('button',name=re.compile('Reset')).click()
    assert page.locator('.timeline-scrubber').input_value()=='0'
    page.locator('.dashboard-header select').select_option('normal')
    page.wait_for_timeout(400)
    page.locator('.dashboard-header select').select_option('leak_4')
    page.wait_for_timeout(400)
    page.locator('.timeline-scrubber').fill('28800')
    page.wait_for_timeout(500)
    assert page.locator('.right-panel').inner_text().strip()
    clean();page.screenshot(path=str(OUT/'preserved_synthetic.png'),full_page=True)
    checks.append('Preserved synthetic demo branding, graph, scenario switching, playback, reset, telemetry and alerts')
    page.get_by_role('button',name='Return to recorded Bengaluru data',exact=True).click()
    page.get_by_role('heading',name='Campus meter-location view',exact=True).wait_for()
    page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(300)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),'Recorded mobile overflow'
    clean();page.screenshot(path=str(OUT/'mobile.png'),full_page=True)
    checks.append('Navigation returns to recorded data; mobile width 390px without overflow; all current views free of old branding')
    assert not errors,errors
    assert not bad,bad
    (OUT/'browser_checks.json').write_text(json.dumps(dict(url=URL,checks=checks,page_errors=errors,http_errors=bad),indent=2)+'\n')
    b.close()
print(json.dumps(checks,indent=2))
