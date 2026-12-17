"""Read completed synthetic study results, separate from recorded meter data."""
from pathlib import Path
import json
from .recorded_analysis import event_runs
ROOT=Path(__file__).resolve().parents[3]/'simulation_v2'

def catalog():
    manifest=json.loads((ROOT/'study/manifest.json').read_text())
    status=json.loads((ROOT/'results/status.json').read_text())
    return {'mode':'simulation','graph':json.loads((ROOT/'study/graph.json').read_text()),'summary':json.loads((ROOT/'results/summary.json').read_text()),'status':status,'scenarios':[s['id'] for s in manifest['scenarios'] if s['split']=='test'],'methods':['baseline','gnn'] if status.get('gnn')=='complete' else ['baseline'],'threshold':json.loads((ROOT/'results/calibration.json').read_text())['shared_threshold'],'counts':{split:sum(s['split']==split for s in manifest['scenarios']) for split in ['train','calibration','test']}}

def scenario(scenario_id,method):
    if method not in catalog()['methods']:raise KeyError('Unknown or unavailable method')
    data=json.loads((ROOT/'results/replays.json').read_text())
    found=next((r for r in data if r['scenario_id']==scenario_id and r['method']==method),None)
    if found is None:raise KeyError('Unknown held-out scenario')
    return found

def controls():
    # Generated rates and hand-declared threshold demonstrate rule behavior only.
    specs=[('isolated','Isolated transient',[0,60,120],[10,60,10],[]),('sustained','Sustained change',[0,60,120,180,240],[10,60,65,70,10],[]),('gap','Long gap breaks persistence',[0,60,240,300],[10,60,60,10],[]),('quality','Invalid sample breaks persistence',[0,60,120,180],[10,60,65,70],[2])]
    result=[]
    from datetime import datetime,timedelta
    for key,title,minutes,rates,invalid in specs:
        records=[{'timestamp':(datetime(2030,1,1)+timedelta(minutes=m)).isoformat(),'record_id':f'CONTROL_{key}_{i}','rate_lph':rate,'quality':'generated_invalid' if i in invalid else 'valid','split':'test','is_anomaly':rate>50} for i,(m,rate) in enumerate(zip(minutes,rates))]
        result.append({'id':key,'title':title,'records':records,'prefixes':[{'runs':event_runs(records[:i+1]),'persistent_count':sum(r['persistent'] for r in event_runs(records[:i+1]))} for i in range(len(records))]})
    return {'label':'CONTROLLED GENERATED EXPERIMENTS — not campus measurements or confirmed leaks','threshold_lph':50,'rule':'Same recorded-data event_runs rule: 2 consecutive valid flags spanning >=60 minutes; gap >120 minutes or invalid/unflagged sample resets. Flags here are manually controlled via rate >50 L/h, not Isolation Forest output.','experiments':result}
