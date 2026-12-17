"""Generate auditable tables/figure from saved results, no training."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'simulation_v2/study';OUT=ROOT/'simulation_v2/results'
manifest=json.loads((DATA/'manifest.json').read_text())
pd.DataFrame(manifest['scenarios']).to_csv(OUT/'scenario_inventory.csv',index=False)
results=pd.read_csv(OUT/'scenario_results.csv');summary=json.loads((OUT/'summary.json').read_text())
lines=['# Held-out simulation results','', 'Synthetic WNTR experiments; adjacent-junction hits, not exact-pipe accuracy. Whole-scenario splits; no held-out pipe occurs in training or calibration.','', '| Method | Leak cases | Top-1 | Top-3 | Active event detected | Normal cases with flags | Normal flagged samples |','|---|---:|---:|---:|---:|---:|---:|']
for r in summary:
 lines.append(f"| {r['method']} | {r['leak_scenarios']} | {r['top1_hits']}/{r['leak_scenarios']} | {r['top3_hits']}/{r['leak_scenarios']} | {r['detected_leak_scenarios']}/{r['leak_scenarios']} | {r['normal_scenarios_with_flags']}/{r['normal_scenarios']} | {r['normal_flagged_frames']}/{r['normal_total_frames']} |")
lines+=['','Scenario shortlist averages per-sample candidate scores over all sensor-flagged frames, without the true active window. No detection means no shortlist. Hit denominators include all six leak scenarios. Detection is the same shared sensor-pressure deficit gate for both methods, not an independent GNN detector.','', '| Method | Scenario | True pipe | True adjacent junctions | Predicted top-3 | Top-1 hit | Top-3 hit | Delay (min) | Outside-window flags |','|---|---|---|---|---|---|---|---:|---:|']
for r in results.astype(object).where(results.notna(),'').to_dict('records'):
 lines.append(f"| {r['method']} | {r['scenario_id']} | {r['true_pipe'] or 'normal'} | {str(r['true_endpoints']).replace('|', ', ')} | {str(r['top3']).replace('|', ', ') or 'none'} | {r['top1_hit']} | {r['top3_hit']} | {r['delay_minutes']} | {r['flagged_outside_frames']} |")
(OUT/'RESULT_TABLES.md').write_text('\n'.join(lines)+'\n')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(8,4.5));x=range(len(summary));width=.3
ax.bar([i-width/2 for i in x],[r['top1_hits'] for r in summary],width,label='Adjacent-node top-1')
ax.bar([i+width/2 for i in x],[r['top3_hits'] for r in summary],width,label='Adjacent-node top-3')
ax.set_xticks(list(x),[r['method'] for r in summary]);ax.set_ylim(0,6.6);ax.set_yticks(range(7));ax.set_ylabel('Hits / 6 held-out leak scenarios');ax.set_title('Generated WNTR study — not field leak accuracy');ax.legend();fig.tight_layout();fig.savefig(OUT/'heldout_comparison.png',dpi=160);plt.close(fig)
print((OUT/'RESULT_TABLES.md').read_text())
