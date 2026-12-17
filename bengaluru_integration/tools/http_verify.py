from pathlib import Path
import json,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8765'
def get(path):
    with urllib.request.urlopen(BASE+path,timeout=15) as r:return r.status,json.load(r)
results={}
_,catalog=get('/api/recordings');ev=catalog['heldout_events'][0]
for path in ['/api/health','/api/recordings/frame?index='+str(ev['index']),'/api/recordings/series?meter_id='+ev['meter_id']+'&index='+str(ev['index']),'/api/recordings/trace?record_id='+urllib.parse.quote(ev['record_id']),'/api/network?scenario_id=normal']:
    status,body=get(path);results[path]={'status':status}
for path,expected in [('/api/recordings/frame?index=-1',422),('/api/recordings/frame?index=999999',422),('/api/recordings/series?meter_id=J1',404),('/api/recordings/trace?record_id=made-up',404),('/api/recordings/source/not-a-history.csv',404)]:
    try:get(path);raise AssertionError('Expected rejection')
    except urllib.error.HTTPError as e:assert e.code==expected;results[path]={'status':e.code}
for base in ['http://127.0.0.1:8765','http://127.0.0.1:8766','http://127.0.0.1:8503/_stcore/health']:
    with urllib.request.urlopen(base,timeout=15) as r:assert r.status==200;results[base]={'status':r.status}
(ROOT/'evidence/http_checks.json').write_text(json.dumps(results,indent=2))
print('HTTP checks passed')
