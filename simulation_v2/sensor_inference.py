"""Inference boundary: fixed base graph plus whitelisted sensor pressure packets only.
No scenario ID, split, pipe, leak node, true location, hidden node measurements,
or event timing is accepted by the prediction functions.
"""
import numpy as np
import pandas as pd

def pressure_packet(observations,graph):
    if set(observations.columns)!={'timestep','sensor_id','pressure_m'}:
        raise ValueError('Only timestep, sensor_id and pressure_m are accepted')
    if set(observations.sensor_id)!=set(graph['sensors']):raise ValueError('Unexpected sensor identities')
    if observations.duplicated(['timestep','sensor_id']).any():raise ValueError('Duplicate sensor identity')
    p=observations.pivot(index='timestep',columns='sensor_id',values='pressure_m').sort_index().reindex(columns=graph['sensors'])
    if p.isna().any().any() or not np.isfinite(p.to_numpy()).all():raise ValueError('Incomplete/nonfinite observation packet')
    return p.index.to_numpy(),p.to_numpy()

def graph_arrays(graph):
    names=graph['node_ids'];edges=[]
    for edge in graph['edges']:
        u,v=names.index(edge['src']),names.index(edge['dst']);edges.extend([[u,v],[v,u]])
    static=np.array([[n['x'],n['y'],n['elevation'],float(n['type']==0),float(n['type']==1),float(n['type']==2)] for n in graph['nodes']])
    return static,np.array(edges,dtype=np.int64).T

def fit_reference(normal_packets,graph):
    packets=[pressure_packet(p,graph) for p in normal_packets]
    times=packets[0][0];assert all(np.array_equal(t,times) for t,p in packets)
    values=np.stack([p for t,p in packets]);static,_=graph_arrays(graph)
    return {'times':times.tolist(),'pressure_mean':values.mean(0).tolist(),'pressure_scale':np.maximum(values.std(0),.5).tolist(),'static_mean':static.mean(0).tolist(),'static_std':np.maximum(static.std(0),1).tolist(),'input_mean':float(values.mean()),'input_std':float(max(values.std(),1))}

def sensor_features(observations,graph,reference):
    times,pressures=pressure_packet(observations,graph)
    expected=np.column_stack([np.interp(times,reference['times'],np.array(reference['pressure_mean'])[:,i]) for i in range(len(graph['sensors']))])
    scales=np.column_stack([np.interp(times,reference['times'],np.array(reference['pressure_scale'])[:,i]) for i in range(len(graph['sensors']))])
    residual=(expected-pressures)/scales
    static,edges=graph_arrays(graph); static=(static-np.array(reference['static_mean']))/np.array(reference['static_std'])
    x=np.zeros((len(times),len(static),10),dtype=np.float32);x[:,:,:6]=static
    for j,name in enumerate(graph['sensors']):
        idx=graph['node_ids'].index(name)
        x[:,idx,6]=(pressures[:,j]-reference['input_mean'])/reference['input_std']
        x[:,idx,7]=residual[:,j]
        x[:,idx,8]=(expected[:,j]-reference['input_mean'])/reference['input_std']
        x[:,idx,9]=1
    return times,x,edges,residual

def baseline_predict(observations,graph,reference):
    times,_,_,residual=sensor_features(observations,graph,reference)
    ids=graph['node_ids'];dist=np.full((len(ids),len(ids)),np.inf);np.fill_diagonal(dist,0)
    for e in graph['edges']:
        i,j=ids.index(e['src']),ids.index(e['dst']);dist[i,j]=dist[j,i]=1
    for k in range(len(ids)):dist=np.minimum(dist,dist[:,k,None]+dist[None,k,:])
    weights=np.array([[1/(1+dist[ids.index(c),ids.index(s)]) for c in graph['candidates']] for s in graph['sensors']])
    scores=np.maximum(residual,0)@weights
    return times,scores,np.maximum(residual,0).max(axis=1)

def gnn_predict(observations,graph,reference,model):
    import torch
    from torch_geometric.data import Data,Batch
    times,x,edges,residual=sensor_features(observations,graph,reference)
    ei=torch.tensor(edges);mask=[graph['node_ids'].index(n) for n in graph['candidates']];out=[]
    model.eval()
    with torch.no_grad():
        for start in range(0,len(x),64):
            batch=Batch.from_data_list([Data(x=torch.from_numpy(row),edge_index=ei) for row in x[start:start+64]])
            scores=model(batch.x,batch.edge_index).reshape(-1,len(graph['node_ids']))[:,mask]
            out.extend(torch.softmax(scores,dim=1).numpy().tolist())
    return times,np.array(out),np.maximum(residual,0).max(axis=1)
