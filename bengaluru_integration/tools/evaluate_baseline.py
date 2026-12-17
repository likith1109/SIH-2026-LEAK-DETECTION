"""Chronological unsupervised baseline. Alert rates are not leak accuracy."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
ROOT=Path(__file__).resolve().parents[1]

def features(d):
    hour=d.timestamp.dt.hour+d.timestamp.dt.minute/60
    return np.column_stack([np.log1p(d.rate_lph),np.sin(2*np.pi*hour/24),np.cos(2*np.pi*hour/24)])

def evaluate():
    d=pd.read_parquet(ROOT/'data/records.parquet')
    # Split by distinct calendar dates globally; never shuffle or fit on test.
    days=sorted(d.timestamp.dt.normalize().unique())
    fit_end=pd.Timestamp(days[int(len(days)*.6)])
    cal_end=pd.Timestamp(days[int(len(days)*.8)])
    d['split']=np.where(d.timestamp<fit_end,'fit',np.where(d.timestamp<cal_end,'calibration','test'))
    d['anomaly_score']=np.nan;d['threshold']=np.nan;d['is_anomaly']=False
    stats=[];stress=[]
    for meter,g in d.groupby('meter_id'):
        usable=g.quality=='valid';train=g[usable & (g.split=='fit')];cal=g[usable & (g.split=='calibration')]
        if len(train)<48 or len(cal)<20:continue
        clf=IsolationForest(n_estimators=100,max_samples='auto',random_state=42,n_jobs=1,contamination='auto')
        clf.fit(features(train))
        cal_scores=-clf.score_samples(features(cal))
        threshold=float(np.quantile(cal_scores,.99,method='higher'))
        idx=g[usable].index;scores=-clf.score_samples(features(g.loc[idx]))
        d.loc[idx,'anomaly_score']=scores;d.loc[g.index,'threshold']=threshold
        d.loc[idx,'is_anomaly']=(scores>threshold) & (g.loc[idx,'split']!='fit')
        for split in ['fit','calibration','test']:
            sub=d.loc[g.index];sub=sub[(sub.split==split)&(sub.quality=='valid')]
            stats.append({'meter_id':meter,'split':split,'valid_records':len(sub),'flagged_records':int(sub.is_anomaly.sum()),'flag_fraction':float(sub.is_anomaly.mean()) if len(sub) else None,'threshold':threshold})
        # Separate synthetic sensitivity check on copies. Never save injections as records.
        test=g[(g.split=='test') & usable]
        if len(test):
            injected=test.copy();high=float(train.rate_lph.max()*10+100)
            injected['rate_lph']=high
            stress.append({'meter_id':meter,'kind':'synthetic high-rate injection into held-out COPIES only','trials':len(injected),'injected_rate_lph':high,'flagged':int((-clf.score_samples(features(injected))>threshold).sum())})
    d.to_parquet(ROOT/'data/scored_records.parquet',index=False)
    events=d[d.is_anomaly & (d.split=='test')].sort_values(['timestamp','meter_id'])
    # Timeline indices always refer to the same global distinct source timestamps.
    timeline={t:i for i,t in enumerate(sorted(d.timestamp.unique()))}
    events=events.copy();events['frame_index']=[timeline[t.to_datetime64()] for t in events.timestamp]
    events.to_csv(ROOT/'evidence/heldout_alerts.csv',index=False)
    result={'method':'Per-meter IsolationForest on log1p(L/h), sin/cos hour; seed 42; 100 trees. Threshold: higher 99th percentile of separate calibration score, strict >.','fit_end_exclusive':fit_end.isoformat(),'calibration_end_exclusive':cal_end.isoformat(),'invalid_records_excluded':int((d.quality!='valid').sum()),'metrics':stats,'synthetic_sensitivity_checks':stress,'ground_truth':'No independently verified leak labels. Precision, recall, F1, leak accuracy and false positive rate cannot be computed. Flag fraction is not false positive rate. Injections are generated tests, not measured events.','heldout_flagged_records':len(events)}
    (ROOT/'data/evaluation.json').write_text(json.dumps(result,indent=2))
    (ROOT/'evidence/baseline_evaluation.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result
if __name__=='__main__':evaluate()
