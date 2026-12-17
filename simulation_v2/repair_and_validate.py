"""Isolated corrected synthetic export. Never overwrites legacy scenario data.
WNTRSimulator supports the WNTR timed leak controls; this is a solver change
from the original EPANET path, explicitly recorded in the manifest.
"""
from pathlib import Path
import sys,copy,json,hashlib,platform
import numpy as np
import pandas as pd
import wntr
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'simulation'))
from simulate import LEAK_SCENARIOS
from export import build_graph_structure
OUT=ROOT/'simulation_v2/data'

def export(sid,config):
    wn=wntr.network.WaterNetworkModel(str(ROOT/'simulation/data/network.inp'))
    info=copy.deepcopy(config['leaks'])
    for leak in info:
        wn=wntr.morph.split_pipe(wn,leak['pipe'],leak['pipe']+'_B',leak['leak_node'])
        # No constant EPANET emitter. WNTR leak status controls govern this orifice.
        wn.get_node(leak['leak_node']).add_leak(wn,area=leak['area'],discharge_coeff=.75,start_time=leak['start'],end_time=leak['end'])
    results=wntr.sim.WNTRSimulator(wn).run_sim()
    graph=build_graph_structure(wn); names=graph['node_names']; links=graph['link_names']
    node_rows=[];link_rows=[]
    for t in results.node['pressure'].index:
        for i,name in enumerate(names):
            leak=next((x for x in info if x['leak_node']==name),None)
            node_rows.append(dict(scenario_id=sid,timestep=int(t),node_idx=i,node_id=name,pressure=float(results.node['pressure'].loc[t,name]),head=float(results.node['head'].loc[t,name]),demand=float(results.node['demand'].loc[t,name]),quality=0.,leak_demand=float(results.node['leak_demand'].loc[t,name]),is_leak_node=bool(leak and leak['start']<=t<leak['end'])))
        for i,name in enumerate(links):
            row=dict(scenario_id=sid,timestep=int(t),link_idx=i,link_id=name,is_leak_pipe=any(name in [x['pipe'],x['pipe']+'_B'] for x in info))
            for key in ['flowrate','velocity','headloss','status']:
                row[key]=float(results.link[key].loc[t,name]) if key in results.link else None
            link_rows.append(row)
    nodes=pd.DataFrame(node_rows);edges=pd.DataFrame(link_rows)
    assert nodes.timestep.nunique()==289
    validations=[]
    for leak in info:
        g=nodes[nodes.node_id==leak['leak_node']]; outside=g[(g.timestep<leak['start'])|(g.timestep>=leak['end'])];active=g[(g.timestep>=leak['start'])&(g.timestep<leak['end'])]
        assert np.allclose(outside.leak_demand,0,atol=1e-12)
        assert (active.leak_demand>0).all()
        assert edges[edges.is_leak_pipe].link_id.nunique()==2
        validations.append(dict(node=leak['leak_node'],outside_max_abs=float(outside.leak_demand.abs().max()),active_min=float(active.leak_demand.min()),active_max=float(active.leak_demand.max())))
    # Named round trip must preserve every pressure/head/demand sample including sources.
    for key in ['pressure','head','demand','leak_demand']:
        roundtrip=nodes.pivot(index='timestep',columns='node_id',values=key).reindex(columns=names)
        np.testing.assert_allclose(roundtrip,results.node[key].reindex(columns=names))
    folder=OUT/('test' if sid=='leak_4' else 'train');folder.mkdir(parents=True,exist_ok=True)
    nodes.to_parquet(folder/f'node_timeseries_{sid}.parquet',index=False);edges.to_parquet(folder/f'link_timeseries_{sid}.parquet',index=False)
    static={ 'edge_index_src':graph['edge_index'][0].tolist(),'edge_index_dst':graph['edge_index'][1].tolist(),'node_ids':names,'link_ids':links,'node_type':graph['node_type'].tolist(),'elevation':graph['elevation'].tolist(),'node_coords_x':graph['node_coords'][:,0].tolist(),'node_coords_y':graph['node_coords'][:,1].tolist()}
    for i,key in enumerate(['diameter','length','roughness','is_valve']):static['edge_attr_'+key]=graph['edge_attr'][:,i].tolist()
    pd.DataFrame([static]).to_parquet(folder/f'graph_structure_{sid}.parquet',index=False)
    metadata=[dict(scenario_id=sid,leak_pipe_name=x['pipe'],leak_node_name=x['leak_node'],leak_area_m2=x['area'],leak_start_s=x['start'],leak_end_s=x['end'],split='test' if sid=='leak_4' else 'train') for x in info] or [dict(scenario_id=sid,leak_pipe_name='',leak_node_name='',leak_area_m2=0.,leak_start_s=0,leak_end_s=0,split='train')]
    pd.DataFrame(metadata).to_csv(folder/f'scenario_metadata_{sid}.csv',index=False)
    return dict(scenario=sid,nodes=len(names),links=len(links),timesteps=289,leaks=info,validation=validations)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    manifest=dict(version='isolated-v2',solver='WNTRSimulator (not EPANET)',wntr=wntr.__version__,python=platform.python_version(),seed=42,randomization='None: deterministic bundled network and declared scenario parameters; NumPy seed fixed for future reproducibility.',interval='start inclusive, end exclusive',input_sha256=hashlib.sha256((ROOT/'simulation/data/network.inp').read_bytes()).hexdigest(),scenarios=[])
    np.random.seed(42)
    for sid,config in LEAK_SCENARIOS.items():
        print('Running',sid,flush=True); result=export(sid,config);manifest['scenarios'].append(result); print(result,flush=True)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
