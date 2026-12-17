import pandas as pd
from bengaluru_integration.dashboard.backend import recorded_analysis as r
from bengaluru_integration.dashboard.backend import meter_adapter as a

def test_documented_assets_and_no_invented_pipes():
    inventory=r.assets()
    assert len(inventory['assets'])==24
    assert inventory['connections']==[]
    available=[x for x in inventory['assets'] if x['has_history']]
    assert {x['meter_id'] for x in available}=={'A1FD','A1FF','A1MD','A2MFF','BTTF'}
    assert next(x for x in available if x['meter_id']=='BTTF')['floor']=='Terrace'
    assert all(x['gateway'] and x['source_row']>=2 for x in available)

def sample(minute,flag=True,quality='valid',split='test'):
    return dict(timestamp=(pd.Timestamp('2025-05-01')+pd.Timedelta(minutes=minute)).isoformat(),quality=quality,split=split,is_anomaly=flag,record_id=str(minute))

def test_persistence_requires_consecutive_evidence_and_breaks_on_gap_quality_normal():
    assert not r.event_runs([sample(0)])[0]['persistent']
    assert r.event_runs([sample(0),sample(60)])[0]['persistent']
    for middle in [sample(30,False),sample(30,True,'gap_over_120min'),sample(30,True,split='fit')]:
        assert not any(x['persistent'] for x in r.event_runs([sample(0),middle,sample(60)]))
    assert not any(x['persistent'] for x in r.event_runs([sample(0),sample(180)]))

def test_reference_and_runs_cannot_see_future_or_test_fit():
    c=a.catalog(); event=c['heldout_events'][0]; result=r.analysis(event['meter_id'],event['index'])
    at=pd.Timestamp(result['through_timestamp'])
    assert all(pd.Timestamp(run['last'])<=at for run in result['runs'])
    assert result['expected']['reference_through']<c['evaluation']['fit_end_exclusive']
    assert result['observed_lph']==event['rate_lph']
    assert result['current_run']['count']==1
    assert not result['current_run']['persistent']
    first=r.analysis('A1FD',0)
    assert first['observed_lph'] is None and first['expected'] is None
