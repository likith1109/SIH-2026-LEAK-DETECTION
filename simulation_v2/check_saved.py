"""Independent checks of saved v2 tables; no training/inference."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'data/manifest.json').read_text());reports=[]
normal=pd.read_parquet(ROOT/'data/train/node_timeseries_normal.parquet')
for spec in manifest['scenarios']:
 sid=spec['scenario'];split='test' if sid=='leak_4' else 'train'
 nodes=pd.read_parquet(ROOT/f'data/{split}/node_timeseries_{sid}.parquet')
 links=pd.read_parquet(ROOT/f'data/{split}/link_timeseries_{sid}.parquet')
 graph=pd.read_parquet(ROOT/f'data/{split}/graph_structure_{sid}.parquet').iloc[0]
 assert nodes.node_id.nunique()==len(graph.node_ids)
 # Net pipe inflow equals delivered demand plus leak at every non-storage junction.
 flow=links.pivot(index='timestep',columns='link_id',values='flowrate').reindex(columns=graph.link_ids).to_numpy()
 demand=nodes.pivot(index='timestep',columns='node_id',values='demand').reindex(columns=graph.node_ids).to_numpy()
 leak=nodes.pivot(index='timestep',columns='node_id',values='leak_demand').reindex(columns=graph.node_ids).to_numpy()
 balance=np.zeros_like(demand)
 for j,(u,v) in enumerate(zip(graph.edge_index_src,graph.edge_index_dst)):
  balance[:,u]-=flow[:,j];balance[:,v]+=flow[:,j]
 mask=np.array(graph.node_type)==0
 error=float(np.max(np.abs((balance-demand-leak)[:,mask])))
 assert error<1e-6,(sid,error)
 report=dict(scenario=sid,max_junction_continuity_error_m3s=error,minimum_pressure_m=float(nodes.pressure.min()))
 if spec['leaks']:
  cfg=spec['leaks'][0];g=nodes[nodes.node_id==cfg['leak_node']]
  assert (g[g.timestep<cfg['start']].leak_demand==0).all()
  assert (g[g.timestep>=cfg['end']].leak_demand==0).all()
  assert (g[(g.timestep>=cfg['start'])&(g.timestep<cfg['end'])].leak_demand>0).all()
  common=nodes.merge(normal,on=['timestep','node_id'],suffixes=('_leak','_normal'))
  pre=common[common.timestep<cfg['start']]
  report['pre_start_max_pressure_difference_m']=float((pre.pressure_normal-pre.pressure_leak).abs().max())
  active=common[(common.timestep>=cfg['start'])&(common.timestep<cfg['end'])]
  report['active_mean_pressure_drop_all_base_nodes_m']=float((active.pressure_normal-active.pressure_leak).mean())
 reports.append(report)
(ROOT/'saved_validation.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=2))
