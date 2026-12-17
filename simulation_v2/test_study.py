from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from sensor_inference import pressure_packet,sensor_features,baseline_predict
ROOT=Path(__file__).resolve().parent

def fixtures():
 graph=json.loads((ROOT/'study/graph.json').read_text());ref=json.loads((ROOT/'results/reference.json').read_text())
 packet=pd.read_parquet(ROOT/'study/observations/test_P18_0.parquet')
 return graph,ref,packet

def test_sensor_boundary_rejects_injected_truth_and_unlisted_sensors():
 graph,ref,packet=fixtures()
 for field in ['leak_demand','true_pipe','is_leak_node','hidden_pressure','scenario_id','start']:
  with pytest.raises(ValueError):pressure_packet(packet.assign(**{field:1}),graph)
 corrupted=packet.copy();corrupted.loc[0,'sensor_id']='injected_orifice'
 with pytest.raises(ValueError):pressure_packet(corrupted,graph)

def test_hidden_nodes_have_no_dynamic_inputs_and_no_split_node_in_graph():
 graph,ref,packet=fixtures();times,x,edges,residual=sensor_features(packet,graph,ref)
 assert len(graph['node_ids'])==17 and 'injected_orifice' not in graph['node_ids']
 hidden=[i for i,n in enumerate(graph['node_ids']) if n not in graph['sensors']]
 assert (x[:,hidden,6:]==0).all()
 assert x.shape==(289,17,10)
 assert set(edges.flatten())==set(range(17))

def test_inference_order_independent_and_no_evaluation_labels_required():
 graph,ref,packet=fixtures()
 expected=baseline_predict(packet,graph,ref)
 actual=baseline_predict(packet.sample(frac=1,random_state=5),graph,ref)
 for a,b in zip(actual,expected):np.testing.assert_allclose(a,b)

def test_complete_scenario_and_location_splits_and_validated_leak_timing():
 manifest=json.loads((ROOT/'study/manifest.json').read_text());specs=manifest['scenarios']
 assert {s:sum(x['split']==s for x in specs) for s in ['train','calibration','test']}=={'train':28,'calibration':5,'test':8}
 pipes={s:{x['pipe'] for x in specs if x['split']==s and x['pipe']} for s in ['train','calibration','test']}
 assert not pipes['train']&pipes['test'] and not pipes['calibration']&pipes['test'] and not pipes['train']&pipes['calibration']
 for s in specs:
  d=pd.read_parquet(ROOT/'study/observations'/f"{s['id']}.parquet")
  assert set(d.columns)=={'timestep','sensor_id','pressure_m'}
  assert len(d)==289*6
  if s['pipe']:
   t=json.loads((ROOT/'study/truth'/f"{s['id']}.json").read_text())
   assert t['validation']['outside_max_abs_m3s']==0 and t['validation']['active_min_m3s']>0
 calibration=json.loads((ROOT/'results/calibration.json').read_text())
 assert all(x.startswith('train_normal') for x in calibration['reference_training_normal_scenarios'])
 assert all(x.startswith('calibration_normal') for x in calibration['calibration_normal_scenarios'])

def test_same_heldout_scenarios_and_gate_for_both_methods():
 rows=pd.read_csv(ROOT/'results/scenario_results.csv')
 if 'gnn' not in set(rows.method):pytest.skip('GNN unavailable; baseline retained')
 left=rows[rows.method=='baseline'].set_index('scenario_id');right=rows[rows.method=='gnn'].set_index('scenario_id')
 assert set(left.index)==set(right.index)
 for key in ['flagged_frames','active_frames','total_frames','flagged_active_frames','flagged_outside_frames']:
  assert left[key].equals(right[key])
