"""Check saved artifacts and the running dashboard from a teammate checkout."""
from pathlib import Path
import hashlib,json,os,urllib.request,urllib.parse
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'ARTIFACTS_SHA256.json').read_text())
for name,expected in manifest.items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
url=os.environ.get('JALRAKSHAK_URL','http://127.0.0.1:8765')
def get(path):
    with urllib.request.urlopen(url+path,timeout=60) as response:return json.load(response)
assert get('/api/health')['status']=='ok'
assert get('/openapi.json')['info']['title']=='JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation'
catalog=get('/api/recordings');assert len(catalog['provenance']['meters'])==5
for event in catalog['heldout_events']:
    assert get('/api/recordings/frame?index='+str(event['index']))['active_alert_count']>=1
    get('/api/recordings/trace?'+urllib.parse.urlencode({'record_id':event['record_id']}))
get('/api/recordings/assets')
study=get('/api/simulation-study')
for scenario in study['scenarios']:
    for method in study['methods']:
        result=get('/api/simulation-study/scenario?'+urllib.parse.urlencode(dict(scenario_id=scenario,method=method)))
        assert len(result['frames'])==289
assert len(get('/api/controlled-experiments')['experiments'])==4
for scenario in get('/api/scenarios')['scenarios']:
    for route in ['/api/network','/api/timeseries','/api/anomaly-details']:
        assert get(route+'?'+urllib.parse.urlencode(dict(scenario_id=scenario['scenario_id'],timestep=28800)))['status']=='success'
print(f'Passed: {len(manifest)} artifact hashes; recorded alerts/traces; both simulation methods/all held-out cases; controlled examples; preserved synthetic APIs.')
