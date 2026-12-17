"""Fit baseline first, then adapt existing GraphSAGE architecture for localization.
Truth is read ONLY for supervised training labels/calibration loss and evaluator metrics.
"""
from pathlib import Path
import sys,json,random,time,hashlib,traceback,argparse
import numpy as np
import pandas as pd
from sensor_inference import fit_reference,baseline_predict,sensor_features,gnn_predict
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'simulation_v2/study';OUT=ROOT/'simulation_v2/results'
SEED=20261216

def obs(spec):return pd.read_parquet(DATA/'observations'/f"{spec['id']}.parquet")
def truth(spec):return json.loads((DATA/'truth'/f"{spec['id']}.json").read_text())
def write(name,value):(OUT/name).write_text(json.dumps(value,indent=2,allow_nan=False))

def summarize(specs,predict,graph,reference,threshold,method):
    rows=[];replays=[]
    for spec in specs:
        # Prediction is completed before evaluator opens labels.
        times,scores,signal=predict(obs(spec),graph,reference)
        flags=signal>threshold; candidate_ids=graph['candidates']
        normalized=scores/np.maximum(scores.sum(axis=1,keepdims=True),1e-12)
        ranking=np.argsort(-normalized[flags].mean(axis=0),kind='stable') if flags.any() else np.array([],dtype=int)
        top=[candidate_ids[i] for i in ranking[:3]]
        target=truth(spec);active=(times>=target['start'])&(times<target['end']) if target['pipe'] else np.zeros(len(times),dtype=bool)
        first=times[flags&active]
        rows.append(dict(method=method,scenario_id=spec['id'],split=spec['split'],true_pipe=target['pipe'] or '',true_endpoints='|'.join(target['endpoints']),top1=top[0] if top else '',top3='|'.join(top),top1_hit=bool(top and top[0] in target['endpoints']),top3_hit=bool(set(top)&set(target['endpoints'])),detected_active=bool(first.size),delay_minutes=float((first[0]-target['start'])/60) if first.size else None,flagged_frames=int(flags.sum()),active_frames=int(active.sum()),flagged_active_frames=int((flags&active).sum()),flagged_outside_frames=int((flags&~active).sum()),total_frames=len(times)))
        replays.append(dict(scenario_id=spec['id'],method=method,ranking=top,truth=target,frames=[dict(timestep=int(t),signal=float(s),flag=bool(flag),candidates=[candidate_ids[i] for i in np.argsort(-score,kind='stable')[:3]] if flag else []) for t,s,flag,score in zip(times,signal,flags,normalized)]))
    return rows,replays

def totals(rows):
    result=[]
    for method in sorted(set(r['method'] for r in rows)):
        r=[x for x in rows if x['method']==method];leaks=[x for x in r if x['true_pipe']];normals=[x for x in r if not x['true_pipe']]
        result.append(dict(method=method,heldout_scenarios=len(r),leak_scenarios=len(leaks),normal_scenarios=len(normals),top1_hits=sum(x['top1_hit'] for x in leaks),top3_hits=sum(x['top3_hit'] for x in leaks),detected_leak_scenarios=sum(x['detected_active'] for x in leaks),normal_scenarios_with_flags=sum(x['flagged_frames']>0 for x in normals),normal_flagged_frames=sum(x['flagged_frames'] for x in normals),normal_total_frames=sum(x['total_frames'] for x in normals),localization_denominator=len(leaks)))
    return result

def train(specs,graph,reference):
    import torch
    from torch_geometric.data import Data
    from torch_geometric.loader import DataLoader
    sys.path.insert(0,str(ROOT/'model'))
    from model import Net
    torch.manual_seed(SEED);random.seed(SEED);np.random.seed(SEED);torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
    candidates=[graph['node_ids'].index(n) for n in graph['candidates']]
    sets={}
    for split in ['train','calibration']:
        samples=[]
        for spec in specs:
            if spec['split']!=split or not spec['pipe']:continue
            times,x,edges,_=sensor_features(obs(spec),graph,reference);target=truth(spec)
            y=np.array([1/len(target['endpoints']) if n in target['endpoints'] else 0 for n in graph['candidates']],dtype=np.float32)
            for i in np.flatnonzero((times>=target['start'])&(times<target['end']))[::3]:
                samples.append(Data(x=torch.from_numpy(x[i]),edge_index=torch.tensor(edges),y=torch.from_numpy(y)[None,:]))
        sets[split]=samples
    loader=DataLoader(sets['train'],batch_size=64,shuffle=True,generator=torch.Generator().manual_seed(SEED))
    cal=DataLoader(sets['calibration'],batch_size=64,shuffle=False)
    # Same original two SAGEConv layers, new localization head and supervised objective.
    model=Net(in_dim=10,hid=64,out_dim=1);optimizer=torch.optim.Adam(model.parameters(),lr=.003,weight_decay=1e-4)
    best=float('inf');wait=0;history=[];best_epoch=0
    for epoch in range(1,121):
        model.train();loss_sum=0
        for batch in loader:
            optimizer.zero_grad();logits=model(batch.x,batch.edge_index).reshape(-1,len(graph['node_ids']))[:,candidates]
            loss=-(batch.y*torch.log_softmax(logits,dim=1)).sum(1).mean();loss.backward();optimizer.step();loss_sum+=loss.item()*batch.num_graphs
        model.eval();cal_sum=0
        with torch.no_grad():
            for batch in cal:
                logits=model(batch.x,batch.edge_index).reshape(-1,len(graph['node_ids']))[:,candidates]
                loss=-(batch.y*torch.log_softmax(logits,dim=1)).sum(1).sum();cal_sum+=loss.item()
        val=cal_sum/len(sets['calibration']);history.append(dict(epoch=epoch,train_loss=loss_sum/len(sets['train']),calibration_loss=val))
        if val<best-1e-5:
            best=val;best_epoch=epoch;wait=0;torch.save(model.state_dict(),OUT/'gnn_localizer.pt')
        else:wait+=1
        if epoch==1 or epoch%10==0:print('Epoch',epoch,'train',history[-1]['train_loss'],'calibration',val,flush=True)
        if wait>=18:break
    model.load_state_dict(torch.load(OUT/'gnn_localizer.pt',map_location='cpu',weights_only=True))
    write('training.json',dict(seed=SEED,architecture='Existing model.model.Net: SAGEConv(10,64), ReLU, SAGEConv(64,1); new localization head, not original reconstruction weights.',objective='Soft-target cross entropy over 15 base junctions, uniform on true pipe junction endpoints; targets only during supervised training/calibration.',best_epoch=best_epoch,epochs_run=len(history),train_graphs=len(sets['train']),calibration_graphs=len(sets['calibration']),history=history))
    return model

def run(baseline_only=False):
    OUT.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((DATA/'manifest.json').read_text());graph=json.loads((DATA/'graph.json').read_text());specs=manifest['scenarios']
    train_normals=[s for s in specs if s['split']=='train' and s['pipe'] is None]
    reference=fit_reference([obs(s) for s in train_normals],graph);write('reference.json',reference)
    cal_normals=[s for s in specs if s['split']=='calibration' and s['pipe'] is None]
    normal_signals=np.concatenate([baseline_predict(obs(s),graph,reference)[2] for s in cal_normals])
    threshold=float(np.quantile(normal_signals,.995,method='higher'))
    write('calibration.json',dict(shared_threshold=threshold,rule='strict max positive standardized sensor pressure deficit > higher 99.5th percentile of calibration-normal frames',calibration_normal_scenarios=[s['id'] for s in cal_normals],reference_training_normal_scenarios=[s['id'] for s in train_normals],selection='GNN epoch by mean calibration leak cross entropy; test never selects model or threshold.'))
    heldout=[s for s in specs if s['split']=='test']
    rows,replays=summarize(heldout,baseline_predict,graph,reference,threshold,'baseline')
    pd.DataFrame(rows).to_csv(OUT/'baseline_scenarios.csv',index=False);write('baseline_replays.json',replays);write('summary.json',totals(rows))
    write('status.json',dict(baseline='complete',gnn='not run' if baseline_only else 'pending'))
    if not baseline_only:
        try:
            model=train(specs,graph,reference)
            r,p=summarize(heldout,lambda o,g,r:gnn_predict(o,g,r,model),graph,reference,threshold,'gnn')
            rows+=r;replays+=p;write('status.json',dict(baseline='complete',gnn='complete'))
        except Exception:
            detail=traceback.format_exc();print(detail,flush=True);write('status.json',dict(baseline='complete',gnn='failed',blocker=detail))
    pd.DataFrame(rows).to_csv(OUT/'scenario_results.csv',index=False);pd.DataFrame(totals(rows)).to_csv(OUT/'comparison.csv',index=False)
    write('summary.json',totals(rows));write('replays.json',replays)
    write('run_manifest.json',dict(seed=SEED,feature_contract='Only fixed graph and sensor_id/timestep/pressure_m input; hidden nodes have zero dynamic features and observed flag 0. No injected node in graph.',files={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'simulation_v2/sensor_inference.py',DATA/'manifest.json',DATA/'graph.json',ROOT/'model/model.py']}))
    print(json.dumps(totals(rows),indent=2),flush=True)

if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('--baseline-only',action='store_true');run(args.parse_args().baseline_only)
