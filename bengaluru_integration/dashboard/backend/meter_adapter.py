"""Recorded IIITB meter adapter. Never maps meter records to synthetic graph nodes."""
from pathlib import Path
from functools import lru_cache
import json
import pandas as pd
from ...agent.alert_formatter import format_meter_alert
ROOT=Path(__file__).resolve().parents[2]

@lru_cache(maxsize=1)
def dataset():
    data=pd.read_parquet(ROOT/'data/scored_records.parquet').sort_values(['timestamp','meter_id'])
    provenance=json.loads((ROOT/'data/provenance.json').read_text())
    evaluation=json.loads((ROOT/'data/evaluation.json').read_text())
    timeline=sorted(pd.Timestamp(t) for t in data.timestamp.unique())
    return data,provenance,evaluation,timeline

def clean(row):
    result=json.loads(row.to_json(date_format='iso'))
    result['source_refs']=json.loads(result['source_refs'])
    return result

def catalog():
    d,p,e,t=dataset()
    indices={ts:i for i,ts in enumerate(t)}
    events=[]
    for _,row in d[(d.split=='test') & d.is_anomaly].iterrows():
        events.append({'record_id':row.record_id,'meter_id':row.meter_id,'timestamp':row.timestamp.isoformat(),'index':indices[pd.Timestamp(row.timestamp)],'rate_lph':float(row.rate_lph)})
    return {'title':'JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation','dataset_id':'iiitb-history','name':'Bengaluru campus meter history — recorded playback','provenance':p,'evaluation':e,'timeline':[v.isoformat() for v in t],'frames':len(t),'heldout_events':events,'default_index':indices[pd.Timestamp(e['calibration_end_exclusive'])] if pd.Timestamp(e['calibration_end_exclusive']) in indices else next((i for i,ts in enumerate(t) if ts>=pd.Timestamp(e['calibration_end_exclusive'])),0)}

def cutoff(index):
    timeline=dataset()[3]
    if index<0 or index>=len(timeline):raise ValueError('Frame index outside recorded timeline')
    return timeline[index]

def frame(index):
    d,p,e,t=dataset();at=cutoff(index);nodes=[]
    for m in p['meters']:
        sub=d[(d.meter_id==m['meter_id']) & (d.timestamp<=at)]
        row=None if sub.empty else sub.iloc[-1]
        r=None if row is None else clean(row)
        age=None if row is None else float((at-row.timestamp).total_seconds()/60)
        stale=age is None or age>120
        alert=bool(r and not stale and r['quality']=='valid' and r['split']=='test' and r['is_anomaly'])
        status='no_sample' if r is None else ('stale' if stale else ('data_quality' if r['quality']!='valid' else ('anomaly' if alert else 'observed')))
        nodes.append({**m,'reading':r,'age_minutes':age,'status':status,'active_alert':alert,'alert_text':format_meter_alert(r,m['installed_place']) if alert else None})
    return {'index':index,'timestamp':at.isoformat(),'meters':nodes,'active_alert_count':sum(n['active_alert'] for n in nodes),'mode':'recorded','layout':'schematic; positions do not represent surveyed geography or pipe connectivity'}

def series(meter_id,index):
    d,p,e,t=dataset();at=cutoff(index)
    if meter_id not in {m['meter_id'] for m in p['meters']}:raise KeyError('Unknown meter ID')
    sub=d[(d.meter_id==meter_id)&(d.timestamp<=at)].tail(250)
    return {'meter_id':meter_id,'through_timestamp':at.isoformat(),'records':[clean(row) for _,row in sub.iterrows()],'units':{'totalizer_l':'L (source header)','rate_lph':'L/h (derived interval average)'},'window':'Last 250 source records up to playback cursor; gaps retained'}

def trace(record_id):
    d,p,e,t=dataset();sub=d[d.record_id==record_id]
    if sub.empty:raise KeyError('Unknown source record')
    row=sub.iloc[0];result=clean(row)
    prev=d[(d.meter_id==row.meter_id)&(d.timestamp<row.timestamp)].tail(1)
    result['previous_record']=None if prev.empty else clean(prev.iloc[0])
    result['provenance']={'source_commit':p['source_commit'],'source_url':p['source_url'],'unit_note':p['units'],'timezone_note':p['timezone'],'classification':'Algorithmic anomaly only; no ground-truth leak label'}
    return result
