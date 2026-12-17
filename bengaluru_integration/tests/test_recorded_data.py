"""Checks on recorded data provenance, temporal isolation and alert identity."""
from pathlib import Path
import csv,json
import numpy as np
import pandas as pd
import pytest
from bengaluru_integration.dashboard.backend import meter_adapter as a
ROOT=Path(__file__).resolve().parents[1]

def test_unique_source_identity_and_meter_mapping():
    d,p,e,t=a.dataset()
    assert len(d)==8448 and not d.duplicated(['meter_id','timestamp']).any()
    assert set(d.meter_id)=={m['meter_id'] for m in p['meters']}
    assert set(d.meter_id)=={'A1FD','A1FF','A1MD','A2MFF','BTTF'}

def test_rates_use_cumulative_totalizer_and_elapsed_time():
    d,*_=a.dataset();valid=d[d.quality=='valid']
    assert np.allclose(valid.rate_lph,valid.interval_l/(valid.interval_minutes/60))
    assert (valid.interval_minutes>0).all() and (valid.interval_minutes<=120).all()
    assert d.loc[d.quality!='valid','anomaly_score'].isna().all()

def test_chronological_splits_without_future_fit():
    d,p,e,t=a.dataset()
    fit=pd.Timestamp(e['fit_end_exclusive']);cal=pd.Timestamp(e['calibration_end_exclusive'])
    assert d[d.split=='fit'].timestamp.max()<fit
    assert d[d.split=='calibration'].timestamp.min()>=fit
    assert d[d.split=='calibration'].timestamp.max()<cal
    assert d[d.split=='test'].timestamp.min()>=cal
    assert not d[d.split=='fit'].is_anomaly.any()

def test_series_and_frame_never_return_future_samples():
    c=a.catalog();idx=c['heldout_events'][0]['index'];at=pd.Timestamp(c['timeline'][idx])
    for m in a.frame(idx)['meters']:
        if m['reading']:assert pd.Timestamp(m['reading']['timestamp'])<=at
    s=a.series('A1FF',idx)
    assert all(pd.Timestamp(r['timestamp'])<=at for r in s['records'])

def test_recorded_alert_highlights_its_actual_meter_only():
    c=a.catalog()
    assert len(c['heldout_events'])==8
    for event in c['heldout_events']:
        f=a.frame(event['index']);m=next(m for m in f['meters'] if m['meter_id']==event['meter_id'])
        assert m['active_alert'] and m['status']=='anomaly'
        assert m['reading']['record_id']==event['record_id']
        assert 'not a confirmed leak' in m['alert_text']
        assert m['meter_id'] in m['alert_text']

def test_trace_resolves_original_csv_rows_and_previous_anchor():
    event=a.catalog()['heldout_events'][0];tr=a.trace(event['record_id'])
    for record in [tr,tr['previous_record']]:
        for ref in record['source_refs']:
            with (ROOT/'third_party/iiitb/data'/ref['file']).open() as f:rows=list(csv.reader(f))
            original=rows[ref['row']-1]
            assert float(original[1])==record['totalizer_l']
            assert pd.Timestamp(original[0])==pd.Timestamp(record['timestamp'])
    assert tr['interval_l']==pytest.approx(tr['totalizer_l']-tr['previous_record']['totalizer_l'])

def test_missing_stale_or_invalid_readings_do_not_trigger_alerts():
    c=a.catalog()
    for index in [0,c['default_index'],c['heldout_events'][0]['index'],c['frames']-1]:
        for m in a.frame(index)['meters']:
            if m['status'] in ['stale','data_quality','no_sample']:assert not m['active_alert']
            if m['reading'] and m['reading']['split']!='test':assert not m['active_alert']

def test_invalid_meter_frame_and_trace_are_rejected():
    with pytest.raises(KeyError):a.series('J1',0)
    with pytest.raises(ValueError):a.frame(-1)
    with pytest.raises(ValueError):a.frame(a.catalog()['frames'])
    with pytest.raises(KeyError):a.trace('made-up-leak')

def test_original_source_snapshot_unchanged():
    import hashlib
    manifest=json.loads((ROOT/'docs/original_project_hashes.json').read_text())
    # Current display wording was explicitly rebranded; retain the historical
    # manifest and continue checking every other source/data/checkpoint byte.
    branding=json.loads((ROOT/'docs/branding_source_hashes.json').read_text())['files_sha256']
    transient={'simulation/temp.bin','simulation/temp.inp','simulation/temp.rpt','simulation/test.inp','simulation/__pycache__/simulate.cpython-311.pyc','simulation/__pycache__/simulate.cpython-314.pyc'}
    # Archived generated alerts and transients are excluded from teammate distributions.
    manifest={f:h for f,h in manifest.items() if f not in transient and not f.startswith('agent/output/')}
    repo=ROOT.parent
    assert all(hashlib.sha256((repo/f).read_bytes()).hexdigest()==branding.get(f,h) for f,h in manifest.items())
    # Runnable fallback copies also have updated labels, with unchanged data.
    assert all(hashlib.sha256((ROOT/'fallback'/f).read_bytes()).hexdigest()==branding.get('bengaluru_integration/fallback/'+f,h) for f,h in manifest.items() if (ROOT/'fallback'/f).exists())

def test_upstream_pristine_files_retain_hashes():
    import hashlib
    manifest=json.loads((ROOT/'third_party/iiitb/SOURCE_MANIFEST.json').read_text())
    assert all(hashlib.sha256((ROOT/'third_party/iiitb'/f).read_bytes()).hexdigest()==h for f,h in manifest['files_sha256'].items())
