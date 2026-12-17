"""Causal, descriptive analysis of recorded meter intervals; no leak labels."""
from functools import lru_cache
import pandas as pd
from openpyxl import load_workbook
from . import meter_adapter as a

@lru_cache(maxsize=1)
def assets():
    workbook=load_workbook(a.ROOT/'third_party/iiitb/mapping/IIIT B - Installed Sensors Mapping.xlsx',read_only=True,data_only=True)
    available={m['meter_id'] for m in a.dataset()[1]['meters']}
    rows=[]
    for sheet in workbook:
        for rowno,row in enumerate(sheet.values,1):
            if rowno==1 or not row[2]:continue
            place=str(row[1]); floor='Terrace' if 'Terrace' in place else 'Second floor' if '2nd' in place else 'First floor' if '1st' in place else 'Ground floor'
            rows.append(dict(meter_id=str(row[2]),installed_place=place,hardware_id=str(row[3]),gateway=str(row[4]),building=sheet.title.replace('BLOCK','Block'),floor=floor,has_history=str(row[2]) in available,source_sheet=sheet.title,source_row=rowno))
    workbook.close()
    return {'assets':rows,'connections':[], 'connection_note':'No verified hydraulic connections supplied. Workbook Connected To means DCU association; diagram dashed lines are wireless links.', 'layout':'Illustrative building/floor geometry, not surveyed coordinates.', 'source':'IIIT B - Installed Sensors Mapping.xlsx; deployment_diagram.png'}

def event_runs(records):
    """Consecutive held-out flags only; invalid/normal records and >120m gaps break a run."""
    runs=[]; run=[]
    for r in records:
        flagged=r['quality']=='valid' and r['split']=='test' and r['is_anomaly']
        if run and (not flagged or (pd.Timestamp(r['timestamp'])-pd.Timestamp(run[-1]['timestamp'])).total_seconds()>7200):
            runs.append(run);run=[]
        if flagged:run.append(r)
    if run:runs.append(run)
    return [{'start':g[0]['timestamp'],'last':g[-1]['timestamp'],'count':len(g),'span_minutes':(pd.Timestamp(g[-1]['timestamp'])-pd.Timestamp(g[0]['timestamp'])).total_seconds()/60,'persistent':len(g)>=2 and (pd.Timestamp(g[-1]['timestamp'])-pd.Timestamp(g[0]['timestamp'])).total_seconds()>=3600,'record_ids':[r['record_id'] for r in g]} for g in runs]

def analysis(meter_id,index):
    d,p,e,_=a.dataset(); at=a.cutoff(index)
    if meter_id not in {m['meter_id'] for m in p['meters']}:raise KeyError('Unknown meter ID')
    history=d[(d.meter_id==meter_id)&(d.timestamp<=at)].sort_values('timestamp')
    records=[a.clean(r) for _,r in history.iterrows()]
    runs=event_runs(records)
    current=None if history.empty else history.iloc[-1]
    expected=None
    if current is not None:
        # Earlier fit dates only; fixed four-hour clock bins. No calibration/test fitting.
        ref=d[(d.meter_id==meter_id)&(d.quality=='valid')&(d.split=='fit')&(d.timestamp<current.timestamp.normalize())]
        ref=ref[ref.timestamp.dt.hour//4==current.timestamp.hour//4]
        if len(ref)>=20:
            expected={'median_lph':float(ref.rate_lph.median()),'p10_lph':float(ref.rate_lph.quantile(.1)),'p90_lph':float(ref.rate_lph.quantile(.9)),'support':len(ref),'reference_through':ref.timestamp.max().isoformat()}
    fresh=bool(current is not None and (at-current.timestamp).total_seconds()<=7200 and current.quality=='valid')
    observed=float(current.rate_lph) if fresh else None
    active=runs[-1] if runs and current is not None and runs[-1]['last']==current.timestamp.isoformat(timespec='milliseconds') and fresh else None
    return {'meter_id':meter_id,'through_timestamp':at.isoformat(),'expected':expected,'observed_lph':observed,'deviation_lph':None if expected is None or observed is None else observed-expected['median_lph'],'current_run':active,'runs':runs,'persistent_count':sum(r['persistent'] for r in runs),'rule':'At least 2 consecutive flagged valid test readings spanning at least 60 min; gaps >120 min, invalid intervals and unflagged readings break the run. Span is between sample ends, not confirmed leak duration.','baseline_method':'Median and descriptive p10–p90 of earlier fit-date valid rates in the same 4-hour clock bin; minimum 20 reference intervals. Not a forecast or confidence interval.'}
