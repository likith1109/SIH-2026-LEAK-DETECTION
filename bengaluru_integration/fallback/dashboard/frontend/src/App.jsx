import React, { useState, useEffect } from 'react';
import NetworkGraph from './components/NetworkGraph';
import TimelineBar from './components/TimelineBar';
import MetricsCard from './components/MetricsCard';
import LeakAlertPanel from './components/LeakAlertPanel';
import ScenarioSelector from './components/ScenarioSelector';

export default function App() {
  const [scenarios, setScenarios] = useState([]);
  const [currentScenario, setCurrentScenario] = useState('leak_4');
  const [currentTimestep, setCurrentTimestep] = useState(28800); // 08:00
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(2);

  const [graphData, setGraphData] = useState(null);
  const [telemetryData, setTelemetryData] = useState(null);
  const [anomalyData, setAnomalyData] = useState(null);
  const [selectedNode, setSelectedNode] = useState(null);
  const [loading, setLoading] = useState(false);

  // 1. Fetch available scenarios on load
  useEffect(() => {
    fetch('/api/scenarios')
      .then((res) => res.json())
      .then((json) => {
        if (json.status === 'success' && json.scenarios) {
          setScenarios(json.scenarios);
        }
      })
      .catch((err) => console.error('Failed to load scenarios:', err));
  }, []);

  // 2. Fetch network graph structure when scenario changes
  useEffect(() => {
    setLoading(true);
    fetch(`/api/network?scenario_id=${currentScenario}`)
      .then((res) => res.json())
      .then((json) => {
        if (json.status === 'success') {
          setGraphData(json.data);
          setSelectedNode(null);
        }
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load network graph:', err);
        setLoading(false);
      });
  }, [currentScenario]);

  // 3. Fetch telemetry & anomaly details when timestep or scenario changes
  useEffect(() => {
    fetch(`/api/timeseries?scenario_id=${currentScenario}&timestep=${currentTimestep}`)
      .then((res) => res.json())
      .then((json) => {
        if (json.status === 'success') {
          setTelemetryData(json.data);
          // If a node is currently selected, update its local telemetry
          if (selectedNode) {
            const updatedT = json.data.nodes.find((n) => n.node_idx === selectedNode.idx);
            setSelectedNode((prev) => (prev ? { ...prev, telemetry: updatedT } : null));
          }
        }
      })
      .catch((err) => console.error('Failed to load timeseries frame:', err));

    fetch(`/api/anomaly-details?scenario_id=${currentScenario}&timestep=${currentTimestep}`)
      .then((res) => res.json())
      .then((json) => {
        if (json.status === 'success') {
          setAnomalyData(json.data);
        }
      })
      .catch((err) => console.error('Failed to load anomaly details:', err));
  }, [currentScenario, currentTimestep]);

  const inLeakWindow = telemetryData?.in_leak_window || false;
  const timeStr = telemetryData?.time_str || '00:00';
  const allTimesteps = telemetryData?.all_timesteps || [];

  return (
    <div className="dashboard-container">
      {/* Top Header */}
      <header className="dashboard-header">
        <div className="header-left">
          <div className="logo-badge">💧 JalRakshak</div>
          <div>
            <h1 className="header-title">Pipeline Monitoring and Leak Localisation</h1>
            <p className="header-subtitle">Leak Localization & Operational Dashboard (P5 Track)</p>
          </div>
        </div>

        <div className="header-right">
          <ScenarioSelector
            scenarios={scenarios}
            currentScenario={currentScenario}
            onSelectScenario={(sc) => {
              setCurrentScenario(sc);
              setCurrentTimestep(0);
            }}
            loading={loading}
          />
        </div>
      </header>

      {/* Main Content Layout */}
      <main className="dashboard-body">
        {/* Left Column: Network Map + Scrubber + KPI row */}
        <section className="left-panel">
          <MetricsCard
            metrics={telemetryData?.metrics}
            selectedNode={selectedNode}
            timeStr={timeStr}
            scenarioId={currentScenario}
            inLeakWindow={inLeakWindow}
          />

          <NetworkGraph
            graphData={graphData}
            telemetryData={telemetryData}
            selectedNode={selectedNode}
            onSelectNode={setSelectedNode}
            inLeakWindow={inLeakWindow}
          />

          <TimelineBar
            allTimesteps={allTimesteps}
            currentTimestep={currentTimestep}
            timeStr={timeStr}
            onTimestepChange={setCurrentTimestep}
            isPlaying={isPlaying}
            setIsPlaying={setIsPlaying}
            playbackSpeed={playbackSpeed}
            setPlaybackSpeed={setPlaybackSpeed}
            inLeakWindow={inLeakWindow}
            metadata={graphData?.metadata}
          />
        </section>

        {/* Right Column: Leak Details, Isolation Plan & Alert Cards */}
        <aside className="right-panel">
          <LeakAlertPanel
            anomalyData={anomalyData}
            telemetryData={telemetryData}
            inLeakWindow={inLeakWindow}
            currentTimestep={currentTimestep}
          />
        </aside>
      </main>
    </div>
  );
}
