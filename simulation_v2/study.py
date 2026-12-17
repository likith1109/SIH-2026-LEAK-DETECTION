"""Reproducible synthetic study. Ground-truth exports never enter observation packets."""
from pathlib import Path
import json,hashlib,sys,platform
import numpy as np
import pandas as pd
import wntr
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'simulation_v2/study'
SENSORS=['J2','J5','J7','J9','J12','J14']
SEED=20261216
PIPES={'train':['P2','P3','P5','P6','P8','P9','P10','P12','P13','P15','P17','P23'],'calibration':['P4','P11','P20'],'test':['P7','P14','P18','P19','P21','P22']}

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def generate():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'observations').mkdir(exist_ok=True);(OUT/'truth').mkdir(exist_ok=True)
    base=wntr.network.WaterNetworkModel(str(ROOT/'simulation/data/network.inp'))
    ids=list(base.node_name_list)
    graph=dict(node_ids=ids,sensors=SENSORS,candidates=list(base.junction_name_list),nodes=[dict(id=n,x=float(base.get_node(n).coordinates[0]),y=float(base.get_node(n).coordinates[1]),elevation=float(getattr(base.get_node(n),'elevation',getattr(base.get_node(n),'base_head',0))),type=0 if n in base.junction_name_list else 1 if n in base.tank_name_list else 2) for n in ids],edges=[dict(id=p,src=base.get_link(p).start_node_name,dst=base.get_link(p).end_node_name,length=float(base.get_link(p).length)) for p in base.link_name_list])
    (OUT/'graph.json').write_text(json.dumps(graph,indent=2))
    rng=np.random.default_rng(SEED);specs=[]
    for split,pipes in PIPES.items():
        for k in range(4 if split=='train' else 2):
            specs.append(dict(id=f'{split}_normal_{k}',split=split,pipe=None,area=0,start=0,end=0,seed=int(rng.integers(0,2**31)),demand_scale=float(rng.uniform(.9,1.1))))
        for pipe in pipes:
            for k in range(2 if split=='train' else 1):
                start=int(rng.choice([4,6,8]))*3600;end=start+int(rng.choice([6,8,10]))*3600
                specs.append(dict(id=f'{split}_{pipe}_{k}',split=split,pipe=pipe,area=float(rng.uniform(.0015,.0045)),start=start,end=end,seed=int(rng.integers(0,2**31)),demand_scale=float(rng.uniform(.9,1.1))))
    manifest=dict(seed=SEED,solver='WNTRSimulator',wntr=wntr.__version__,python=platform.python_version(),source_network_sha256=digest(ROOT/'simulation/data/network.inp'),measurement_noise_std_m=.15,sensors=SENSORS,split_policy='Whole scenarios; leak pipe identities disjoint across train/calibration/test; no shuffled timesteps. Calibration selects epoch and shared detection threshold; test untouched until final evaluation.',scenarios=specs)
    for i,s in enumerate(specs):
        path=OUT/'observations'/f"{s['id']}.parquet";truthpath=OUT/'truth'/f"{s['id']}.json"
        # Cache only exact matching specs; makes interrupted generation resumable.
        signature=hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()
        if path.exists() and truthpath.exists() and json.loads(truthpath.read_text()).get('spec_hash')==signature:
            s['observation_sha256']=digest(path);print('Cached',s['id'],flush=True);continue
        wn=wntr.network.WaterNetworkModel(str(ROOT/'simulation/data/network.inp'))
        for n in wn.junction_name_list:
            for ts in wn.get_node(n).demand_timeseries_list:ts.base_value*=s['demand_scale']
        endpoints=[]
        if s['pipe']:
            p=wn.get_link(s['pipe']);endpoints=[p.start_node_name,p.end_node_name]
            wn=wntr.morph.split_pipe(wn,s['pipe'],s['pipe']+'_B','injected_orifice')
            wn.get_node('injected_orifice').add_leak(wn,area=s['area'],discharge_coeff=.75,start_time=s['start'],end_time=s['end'])
        print(f"Simulating {i+1}/{len(specs)} {s['id']}",flush=True)
        result=wntr.sim.WNTRSimulator(wn).run_sim()
        assert len(result.node['pressure'])==289
        validation={}
        if s['pipe']:
            discharge=result.node['leak_demand']['injected_orifice'];active=(discharge.index>=s['start'])&(discharge.index<s['end'])
            assert np.allclose(discharge[~active],0,atol=1e-12)
            assert (discharge[active]>0).all()
            validation=dict(outside_max_abs_m3s=float(discharge[~active].abs().max()),active_min_m3s=float(discharge[active].min()))
        measured=result.node['pressure'].loc[:,SENSORS].copy()
        measured+=np.random.default_rng(s['seed']).normal(0,.15,measured.shape)
        measured.index.name='timestep';obs=measured.reset_index().melt(id_vars='timestep',var_name='sensor_id',value_name='pressure_m')
        assert set(obs.columns)=={'timestep','sensor_id','pressure_m'}
        obs.to_parquet(path,index=False)
        # Evaluation-only labels in a separate directory. No full hidden telemetry exported to model inputs.
        truthpath.write_text(json.dumps(dict(spec_hash=signature,pipe=s['pipe'],endpoints=[n for n in endpoints if n in graph['candidates']],start=s['start'],end=s['end'],validation=validation),indent=2))
        s['observation_sha256']=digest(path)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return manifest

if __name__=='__main__':generate()
