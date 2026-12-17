import React, { useState } from 'react';
import RecordedDashboard from './components/RecordedDashboard';
import LegacyApp from './LegacyApp';
import SimulationStudy from './components/SimulationStudy';
import ControlledExperiments from './components/ControlledExperiments';
export default function App() {
 const [mode,setMode]=useState('recorded');
 return <><nav className="mode-bar" aria-label="Data modes"><span>JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation</span><div className="mode-buttons"><button className="btn" aria-pressed={mode==='recorded'} onClick={()=>setMode('recorded')}>Recorded campus data</button><button className="btn" aria-pressed={mode==='simulation'} onClick={()=>setMode('simulation')}>Simulated-network evaluation</button><button className="btn" aria-pressed={mode==='controlled'} onClick={()=>setMode('controlled')}>Controlled persistence</button><button className="btn" onClick={()=>setMode(mode==='legacy'?'recorded':'legacy')}>{mode==='legacy'?'Return to recorded Bengaluru data':'Open preserved synthetic demo'}</button></div></nav>{mode==='recorded'?<RecordedDashboard/>:mode==='simulation'?<SimulationStudy/>:mode==='controlled'?<ControlledExperiments/>:<><div className="legacy-warning">Legacy synthetic demonstration — known node-mapping and leak-timing defects. No measured data is assigned to these nodes.</div><LegacyApp/></>}</>;
}
