"""Standalone inference: read only sensor packet, fixed graph and trained artifacts.
No simulation manifest or evaluation labels are read by this entry point.
"""
from pathlib import Path
import argparse,json,sys
import pandas as pd
import numpy as np
from sensor_inference import baseline_predict,gnn_predict
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--method',choices=['baseline','gnn'],default='baseline');p.add_argument('--output',required=True);args=p.parse_args()
 graph=json.loads((ROOT/'simulation_v2/study/graph.json').read_text());reference=json.loads((ROOT/'simulation_v2/results/reference.json').read_text());threshold=json.loads((ROOT/'simulation_v2/results/calibration.json').read_text())['shared_threshold']
 observations=pd.read_parquet(args.input)
 if args.method=='gnn':
  import torch
  sys.path.insert(0,str(ROOT/'model'));from model import Net
  torch.set_num_threads(2);model=Net(in_dim=10,hid=64,out_dim=1);model.load_state_dict(torch.load(ROOT/'simulation_v2/results/gnn_localizer.pt',map_location='cpu',weights_only=True))
  times,scores,signal=gnn_predict(observations,graph,reference,model)
 else:times,scores,signal=baseline_predict(observations,graph,reference)
 rows=[dict(timestep=int(t),flag=bool(s>threshold),candidates='|'.join(graph['candidates'][i] for i in np.argsort(-score,kind='stable')[:3]) if s>threshold else '') for t,s,score in zip(times,signal,scores)]
 pd.DataFrame(rows).to_csv(args.output,index=False)
 print('Wrote',len(rows),'sensor-only predictions')
