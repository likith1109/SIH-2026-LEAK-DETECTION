"""Inspect upstream CSVs and derive traceable intervals without inventing readings."""
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'third_party/iiitb'

def build():
    inventory=[]
    for p in sorted((SOURCE/'data').glob('*.csv')):
        d=pd.read_csv(p)
        col=next((c for c in ['Date/Time','packet_sent_at','Date'] if c in d),None)
        t=pd.to_datetime(d[col],errors='coerce',format='mixed') if col else pd.Series(dtype='datetime64[ns]')
        inventory.append({'file':str(p.relative_to(SOURCE)),'rows':len(d),'columns':list(d.columns),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'invalid_timestamp_count':int(t.isna().sum()),'start':str(t.min()),'end':str(t.max()),'year_counts':{str(k):int(v) for k,v in t.dt.year.value_counts().items()}})
    mapping=[]
    workbook=load_workbook(SOURCE/'mapping/IIIT B - Installed Sensors Mapping.xlsx',read_only=True,data_only=True)
    for sheet in workbook:
        for row in list(sheet.values)[1:]:
            if row[2]: mapping.append({'meter_id':str(row[2]),'installed_place':row[1],'hardware_id':row[3],'connected_to':row[4],'source_sheet':sheet.title})
    meters={r['meter_id']:r for r in mapping}
    parts=[]
    for p in sorted((SOURCE/'data').glob('Water_History_*.csv')):
        d=pd.read_csv(p);d['source_file']=p.name;d['source_row']=np.arange(len(d))+2
        d['meter_id']=p.name.split('_')[2]
        d['timestamp']=pd.to_datetime(d['Date/Time'],format='%Y-%m-%d %H:%M',errors='raise')
        d['totalizer_l']=pd.to_numeric(d['Totalizer (Liters)'],errors='coerce')
        d['reported_consumption_l']=pd.to_numeric(d['Consumption (Liters)'],errors='coerce')
        parts.append(d)
    all_rows=pd.concat(parts,ignore_index=True)
    records=[]
    for (meter,timestamp),g in all_rows.groupby(['meter_id','timestamp'],sort=True):
        first=g.iloc[0]
        records.append({'meter_id':meter,'timestamp':timestamp,'totalizer_l':first.totalizer_l,'reported_consumption_l':first.reported_consumption_l,'source_file':first.source_file,'source_row':int(first.source_row),'source_refs':json.dumps([{'file':r.source_file,'row':int(r.source_row)} for r in g.itertuples()]),'conflicting_duplicate':g.totalizer_l.nunique(dropna=False)>1})
    d=pd.DataFrame(records).sort_values(['meter_id','timestamp']).reset_index(drop=True)
    d['previous_timestamp']=d.groupby('meter_id').timestamp.shift()
    d['interval_minutes']=(d.timestamp-d.previous_timestamp).dt.total_seconds()/60
    d['interval_l']=d.groupby('meter_id').totalizer_l.diff()
    previous_conflict=d.groupby('meter_id').conflicting_duplicate.shift().fillna(False).astype(bool)
    d['quality']='valid'
    d.loc[d.interval_minutes>120,'quality']='gap_over_120min'
    d.loc[d.interval_minutes<=0,'quality']='nonpositive_interval'
    d.loc[d.interval_l<0,'quality']='counter_decrease'
    d.loc[d.totalizer_l.isna() | d.interval_l.isna(),'quality']='missing_or_first_reading'
    d.loc[d.conflicting_duplicate | previous_conflict,'quality']='conflicting_duplicate'
    d['rate_lph']=(d.interval_l/(d.interval_minutes/60)).where(d.quality=='valid')
    d['record_id']=d.apply(lambda r:f'{r.meter_id}:{r.timestamp.isoformat()}',axis=1)
    summary=[]
    for meter,g in d.groupby('meter_id'):
        spec=meters[meter]
        summary.append({**spec,'rows':len(g),'start':g.timestamp.min().isoformat(),'end':g.timestamp.max().isoformat(),'quality_counts':g.quality.value_counts().to_dict(),'median_interval_minutes':float(g.interval_minutes.median()),'maximum_interval_minutes':float(g.interval_minutes.max())})
    duplicated_ids={k:v for k,v in pd.DataFrame(mapping).groupby('hardware_id').meter_id.agg(list).items() if len(v)>1}
    meta={'source_url':'https://github.com/mukund01001/Water-Management-System-IIITB','source_commit':'cbc4b650dd343a06b25460386be2633f65994720','measurement_status':'Publisher-described IIIT Bangalore campus meter history; physical collection not independently authenticated. No verified leak labels.','units':'Totalizer and supplied consumption labelled Liters in original CSV headers. Derived rate: totalizer difference / elapsed hours (L/h). Hardware calibration and raw packet r unit not independently verified.','timezone':'Naive source timestamps: campus-local display assumed; no UTC conversion; timezone not supplied.','layout':'Schematic meter/zone inventory from supplied workbook; no verified hydraulic topology or coordinates.','history_rows_before_dedup':len(all_rows),'history_rows_after_dedup':len(d),'deduplicated_rows':len(all_rows)-len(d),'meters':summary,'mapping_duplicate_hardware_ids':duplicated_ids,'csv_inventory':inventory,'excluded_from_detector':['Packet CSV: mixed/invalid dates and unit/ID uncertainty','combined_water_data.csv: duplicate/processed history and packet mixture','spike/night_leak alerts: model-inferred labels, not ground truth','demand_forecast.csv: generated forecasts']}
    (ROOT/'data').mkdir(exist_ok=True)
    d.to_parquet(ROOT/'data/records.parquet',index=False)
    (ROOT/'data/provenance.json').write_text(json.dumps(meta,indent=2,default=str))
    (ROOT/'evidence/data_audit.json').write_text(json.dumps(meta,indent=2,default=str))
    print(json.dumps({'records':len(d),'meters':[r['meter_id'] for r in summary],'deduplicated_rows':meta['deduplicated_rows'],'quality_counts':d.quality.value_counts().to_dict()},indent=2))
    return d,meta

if __name__=='__main__':build()
