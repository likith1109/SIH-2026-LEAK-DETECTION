"""Mode separation and controlled rule behavior, without touching recordings."""
from bengaluru_integration.dashboard.backend import simulation_study as s

def test_controls_demonstrate_persistence_and_evidence_breaks():
 controls=s.controls();cases={e['id']:e for e in controls['experiments']}
 assert cases['sustained']['prefixes'][1]['persistent_count']==0
 assert cases['sustained']['prefixes'][2]['persistent_count']==1
 for key in ['isolated','gap','quality']:
  assert all(x['persistent_count']==0 for x in cases[key]['prefixes'])
 assert all(r['record_id'].startswith('CONTROL_') for e in cases.values() for r in e['records'])

def test_simulation_is_only_heldout_and_rejects_recorded_identifiers():
 import pytest
 c=s.catalog()
 assert c['mode']=='simulation' and c['counts']=={'train':28,'calibration':5,'test':8}
 assert len(c['graph']['node_ids'])==17
 for invalid in ['A1FD','train_P2_0','../../secret']:
  with pytest.raises(KeyError):s.scenario(invalid,'baseline')
 with pytest.raises(KeyError):s.scenario('test_P18_0','invented_method')
