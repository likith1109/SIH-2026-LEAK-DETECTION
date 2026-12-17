import React, {useEffect,useMemo,useState} from 'react';

import AssetTwin from './AssetTwin';
import EventAnalysis from './EventAnalysis';

const fmt=(v,d=3)=>v==null?'—':Number(v).toLocaleString('en-IN',{maximumFractionDigits:d});
const time=t=>t?String(t).replace('T',' ').replace('.000',''):'No recorded sample';
function SensorGraph({records,onTrace}) {
  const valid=records.filter(r=>r.rate_lph!=null);
  if(!valid.length)return <div className="empty-state">No valid interval at this cursor. Advance playback to see recorded observations.</div>;
  const start=Date.parse(records[0].timestamp),end=Date.parse(records.at(-1).timestamp);
  const max=Math.max(...valid.map(r=>r.rate_lph),.01)*1.12;
  const x=r=>65+((Date.parse(r.timestamp)-start)/(end-start||1))*710;
  const y=r=>185-r.rate_lph/max*150;
  let path='',open=false;
  records.forEach(r=>{if(r.rate_lph==null){open=false;return;}path+=`${open?'L':'M'}${x(r)},${y(r)} `;open=true;});
  return <><svg viewBox="0 0 800 240" className="sensor-chart" role="img" aria-label="Derived interval-average meter rate over recorded time">
    {[0,.5,1].map(f=><g key={f}><line x1="65" x2="775" y1={185-f*150} y2={185-f*150} stroke="#27394d"/><text x="54" y={189-f*150} textAnchor="end" fill="#a7b6c9" fontSize="11">{fmt(max*f,max<1?3:1)}</text></g>)}
    <text x="14" y="22" fill="#a7b6c9" fontSize="12">L/h</text><path d={path} fill="none" stroke="#46c9df" strokeWidth="2"/>
    {records.filter(r=>r.is_anomaly && r.split==='test' && r.rate_lph!=null).map(r=><circle key={r.record_id} cx={x(r)} cy={y(r)} r="5" fill="#ffb454" tabIndex="0" role="button" aria-label={`Inspect anomaly ${r.meter_id} ${time(r.timestamp)}`} onClick={()=>onTrace(r.record_id)} onKeyDown={e=>{if(e.key==='Enter')onTrace(r.record_id);}}><title>{r.meter_id}: {fmt(r.rate_lph)} L/h · {time(r.timestamp)}</title></circle>)}
    <text x="65" y="220" fill="#a7b6c9" fontSize="11">{time(records[0].timestamp)}</text><text x="775" y="220" textAnchor="end" fill="#a7b6c9" fontSize="11">{time(records.at(-1).timestamp)}</text>
  </svg><p className="muted">Last 250 source records through cursor. Gaps break the line. Orange points are inferred held-out anomalies, not verified leaks.</p></>;
}
export default function RecordedDashboard(){
  const [inventory,setInventory]=useState(null),[analysis,setAnalysis]=useState(null);
  useEffect(()=>{fetch('/api/recordings/assets').then(r=>{if(!r.ok)throw Error('Asset inventory unavailable');return r.json();}).then(setInventory).catch(e=>setError(e.message));},[]);
  const [catalog,setCatalog]=useState(null),[index,setIndex]=useState(0),[meter,setMeter]=useState('A1FF');
  const [frame,setFrame]=useState(null),[series,setSeries]=useState(null),[trace,setTrace]=useState(null);
  const [playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1),[error,setError]=useState('');
  useEffect(()=>{const c=new AbortController();fetch('/api/recordings',{signal:c.signal}).then(r=>{if(!r.ok)throw Error('Recording catalog unavailable');return r.json();}).then(d=>{setCatalog(d);setIndex(d.default_index);}).catch(e=>{if(e.name!=='AbortError')setError(e.message);});return()=>c.abort();},[]);
  useEffect(()=>{if(!catalog)return;const c=new AbortController();setError('');
    Promise.all([fetch(`/api/recordings/frame?index=${index}`,{signal:c.signal}),fetch(`/api/recordings/series?meter_id=${encodeURIComponent(meter)}&index=${index}`,{signal:c.signal}),fetch(`/api/recordings/analysis?meter_id=${encodeURIComponent(meter)}&index=${index}`,{signal:c.signal})]).then(async rs=>{if(rs.some(r=>!r.ok))throw Error('Recorded frame request failed');return Promise.all(rs.map(r=>r.json()));}).then(([f,s,a])=>{setFrame(f);setSeries(s);setAnalysis(a);}).catch(e=>{if(e.name!=='AbortError'){setError(e.message);setPlaying(false);}});return()=>c.abort();
  },[catalog,index,meter]);
  useEffect(()=>{if(!playing||!catalog)return;const timer=setInterval(()=>setIndex(i=>{if(i>=catalog.frames-1){setPlaying(false);return i;}return i+1;}),1000/speed);return()=>clearInterval(timer);},[playing,catalog,speed]);
  async function inspect(id){setPlaying(false);try{const r=await fetch(`/api/recordings/trace?record_id=${encodeURIComponent(id)}`);if(!r.ok)throw Error('Trace unavailable');setTrace(await r.json());}catch(e){setError(e.message);}}
  function jump(event){setPlaying(false);setMeter(event.meter_id);setIndex(event.index);inspect(event.record_id);}
  const current=frame?.index===index?frame:null;
  const selected=current?.meters.find(m=>m.meter_id===meter);
  const readySeries=series?.meter_id===meter && series?.through_timestamp===catalog?.timeline[index]?series:null;
  const active=current?.meters.filter(m=>m.active_alert)||[];
  const quality=useMemo(()=>catalog?.provenance.meters.reduce((a,m)=>a+(m.quality_counts.valid||0),0),[catalog]);
  if(!catalog)return <div className="recorded-dashboard"><h1>JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation</h1><p role="status">{error||'Loading recorded Bengaluru meter history…'}</p></div>;
  const next=catalog.heldout_events.find(e=>e.index>index)||catalog.heldout_events[0];
  return <div className="recorded-dashboard">
    <header className="recorded-header"><div><div className="eyebrow">BENGALURU CAMPUS DATA PILOT</div><h1>JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation</h1><p>Recorded IIIT Bangalore meter history · water-consumption monitoring, anomaly flags, persistence review and source tracing</p></div><span className="recorded-badge">● RECORDED PLAYBACK</span></header>
    <div className="scope-note">SDG 9 · Industry, Innovation and Infrastructure. No live sensor connection. Anomaly ≠ confirmed leak. Meter locations follow the source workbook; layout is schematic, with no verified pipe connectivity or rural deployment.</div>
    {error&&<div role="alert" className="error-note">{error}</div>}
    <section className="recorded-metrics" aria-label="Recorded data summary">
      <div className="metric-card"><div className="metric-title">Documented meters</div><div className="metric-value">{catalog.provenance.meters.length}</div><div className="metric-sub">Distinct history exports selected</div></div>
      <div className="metric-card"><div className="metric-title">Usable intervals</div><div className="metric-value">{fmt(quality,0)}</div><div className="metric-sub">Gaps over 120 min excluded</div></div>
      <div className="metric-card"><div className="metric-title">Active meter advisories</div><div className="metric-value" data-testid="alert-count">{current?current.active_alert_count:'…'}</div><div className="metric-sub">Latest valid sample within 120 min</div></div>
      <div className="metric-card"><div className="metric-title">{meter} · interval average</div><div className="metric-value">{selected&&!['stale','no_sample'].includes(selected.status)?`${fmt(selected.reading?.rate_lph)} L/h`:'—'}</div><div className="metric-sub">Derived, not instantaneous flow</div></div>
    </section>
    <section className="playback-card">
      <div className="playback-heading"><div><h2>Recorded timeline</h2><p data-testid="cursor-time">{time(catalog.timeline[index])} <span className="muted">· source timezone unspecified</span></p></div><div className="playback-buttons">
        <button className="btn btn-primary" onClick={()=>{setPlaying(!playing);setTrace(null);}}>{playing?'Pause':'Play recording'}</button>
        <button className="btn" onClick={()=>{setPlaying(false);setIndex(0);setTrace(null);}}>Reset</button>
        <button className="btn" onClick={()=>{setPlaying(false);setIndex(i=>Math.max(0,i-1));setTrace(null);}}>Previous sample</button>
        <button className="btn" onClick={()=>{setPlaying(false);setIndex(i=>Math.min(catalog.frames-1,i+1));setTrace(null);}}>Next sample</button>
        <button className="btn" disabled={!next} onClick={()=>next&&jump(next)}>Next held-out alert</button>
        <label>Speed <select aria-label="Playback speed" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[1,2,5,10].map(s=><option key={s} value={s}>{s} samples/s</option>)}</select></label>
      </div></div>
      <input aria-label="Recorded timeline" type="range" min="0" max={catalog.frames-1} value={index} onChange={e=>{setPlaying(false);setIndex(Number(e.target.value));setTrace(null);}}/>
      <div className="timeline-labels"><span>{time(catalog.timeline[0])}</span><span>Sample {index+1} / {catalog.frames}</span><span>{time(catalog.timeline.at(-1))}</span></div>
    </section>
    <AssetTwin inventory={inventory} frame={current} meter={meter} onSelect={id=>{setMeter(id);setTrace(null);}}/>
    <div className="recorded-columns"><div className="recorded-left">
      <section className="panel"><div className="panel-heading"><div><h2>Meter & monitored-zone view</h2><p className="muted">SCHEMATIC · no inferred pipe routes</p></div><span className="legend">Orange: anomaly · Grey: stale / unavailable</span></div>
        <div className="meter-grid">{(current?.meters||[]).map(m=><button key={m.meter_id} data-meter-id={m.meter_id} data-status={m.status} className={`meter-tile ${m.status} ${meter===m.meter_id?'selected':''}`} onClick={()=>{setMeter(m.meter_id);setTrace(null);}}>
          <span className="meter-id">{m.active_alert?'⚠ ':''}{m.meter_id}</span><span className="meter-place">{m.installed_place}</span><strong>{['stale','no_sample'].includes(m.status)?'No fresh sample':m.reading?.rate_lph==null?'Interval unavailable':`${fmt(m.reading.rate_lph)} L/h`}</strong><span className="meter-state">{m.status.replaceAll('_',' ')} · {m.reading?.split||'no reference'}</span><span className="meter-time">Last read: {time(m.reading?.timestamp)}</span>
        </button>)}</div>{!current&&<p role="status">Loading recorded frame…</p>}
      </section>
      <section className="panel"><div className="panel-heading"><div><h2>Sensor history</h2><p className="muted">Interval volume difference / actual elapsed hours</p></div><label>Meter <select aria-label="Sensor meter" value={meter} onChange={e=>{setMeter(e.target.value);setTrace(null);}}>{catalog.provenance.meters.map(m=><option key={m.meter_id}>{m.meter_id}</option>)}</select></label></div>
        {readySeries?<SensorGraph records={readySeries.records} onTrace={inspect}/>:<p role="status">Loading sensor history…</p>}
        {selected?.reading&&<div className="sample-details"><span>Source totalizer: {fmt(selected.reading.totalizer_l)} L</span><span>Interval: {fmt(selected.reading.interval_minutes,1)} min</span><span>Quality: {selected.reading.quality}</span><button className="btn" onClick={()=>inspect(selected.reading.record_id)}>Inspect selected source record</button></div>}
      </section>
      <EventAnalysis analysis={analysis?.meter_id===meter && analysis?.through_timestamp===catalog.timeline[index]?analysis:null} meter={meter} selected={selected} onTrace={inspect}/>
      <section className="panel"><h2>Evidence & data boundaries</h2><p className="muted">Five unique meter histories, February–May 2025. The source repository documents campus water meters; collection and calibration were not independently authenticated.</p><details><summary>Provenance, units & baseline</summary><p>{catalog.provenance.units}</p><p>{catalog.provenance.timezone}</p><p>{catalog.evaluation.method}</p><p>Fit before {time(catalog.evaluation.fit_end_exclusive)}; calibration before {time(catalog.evaluation.calibration_end_exclusive)}; subsequent dates held out. No leak accuracy can be computed without ground truth.</p><p><a href={catalog.provenance.source_url} target="_blank" rel="noreferrer">IIITB upstream project · mukund01001</a> · commit {catalog.provenance.source_commit.slice(0,12)}. README claims MIT; licence file and separate dataset terms absent. Local research copy; clarify rights before redistribution.</p></details></section>
    </div><aside className="recorded-right">
      <section className={`panel advisory ${active.length?'has-alert':''}`}><h2>Traceable meter advisories</h2><p className="muted">Held-out statistical anomalies, not confirmed leaks</p>{active.length?active.map(m=><div key={m.meter_id} className="active-advisory"><strong>{m.meter_id} · review unusual pattern</strong><pre>{m.alert_text}</pre><button className="btn" onClick={()=>inspect(m.reading.record_id)}>View evidence for {m.meter_id}</button></div>):<p>No held-out anomaly in the latest fresh readings at this cursor. This does not establish a leak-free network.</p>}</section>
      <section className="panel"><h2>Held-out alert log</h2><p className="muted">{catalog.heldout_events.length} flagged source records · click to replay exact evidence</p><div className="event-list">{catalog.heldout_events.map(e=><button className="event-button" key={e.record_id} onClick={()=>jump(e)}><strong>{e.meter_id}</strong><span>{time(e.timestamp)}</span><span>{fmt(e.rate_lph)} L/h · inferred anomaly</span></button>)}</div></section>
      <section className="panel trace-panel"><h2>Source trace</h2>{trace?<><p data-testid="trace-record"><strong>{trace.meter_id}</strong> · {time(trace.timestamp)}</p><dl><dt>Source totalizer</dt><dd>{fmt(trace.totalizer_l)} L</dd><dt>Prior totalizer</dt><dd>{fmt(trace.previous_record?.totalizer_l)} L</dd><dt>Derived interval volume</dt><dd>{fmt(trace.interval_l)} L / {fmt(trace.interval_minutes,1)} min</dd><dt>Model score / threshold</dt><dd>{fmt(trace.anomaly_score,6)} / {fmt(trace.threshold,6)}</dd><dt>Split / quality</dt><dd>{trace.split} / {trace.quality}</dd></dl><p className="muted">Rows are 1-based CSV lines including the header.</p>{trace.source_refs.map(r=><p key={`${r.file}:${r.row}`}><a href={`/api/recordings/source/${encodeURIComponent(r.file)}`}>{r.file}</a> · row {r.row}</p>)}<details><summary>Previous reading source rows</summary>{trace.previous_record?.source_refs.map(r=><p key={`${r.file}:${r.row}`}>{r.file} · row {r.row}</p>)}</details><p className="muted">{trace.provenance.classification}</p></>:<p className="muted">Select a source record, an orange chart point or an alert-log entry. Exact meter ID, timestamp and original CSV rows appear here.</p>}</section>
    </aside></div>
  </div>;
}
