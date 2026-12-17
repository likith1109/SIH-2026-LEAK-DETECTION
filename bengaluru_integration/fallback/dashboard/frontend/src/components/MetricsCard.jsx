import React from 'react';

export default function MetricsCard({ metrics, selectedNode, timeStr, scenarioId, inLeakWindow }) {
  const isLeak = inLeakWindow;

  return (
    <div className="metrics-row">
      <div className={`metric-card ${isLeak ? 'alert' : ''}`}>
        <div className="metric-title">System Status</div>
        <div className="metric-value" style={{ fontSize: '1.1rem', color: isLeak ? 'var(--color-danger)' : 'var(--color-success)' }}>
          {isLeak ? '🚨 LEAK ACTIVE' : '✓ NORMAL HYDRAULICS'}
        </div>
        <div className="metric-sub">
          {scenarioId.toUpperCase()} @ {timeStr}
        </div>
      </div>

      <div className="metric-card">
        <div className="metric-title">Avg Network Pressure</div>
        <div className="metric-value">
          {metrics ? `${metrics.avg_pressure_m} m` : '--'}
        </div>
        <div className="metric-sub">Head across all junctions</div>
      </div>

      <div className="metric-card">
        <div className="metric-title">Total Network Outflow</div>
        <div className="metric-value">
          {metrics ? `${metrics.total_demand_m3_h} m³/h` : '--'}
        </div>
        <div className="metric-sub">
          {metrics ? `(${metrics.total_demand_m3_s} m³/s)` : '--'}
        </div>
      </div>

      <div className="metric-card">
        <div className="metric-title">
          {selectedNode ? `Node: ${selectedNode.id}` : 'Selected Element'}
        </div>
        <div className="metric-value" style={{ fontSize: '1.1rem' }}>
          {selectedNode ? (
            <span>
              {selectedNode.telemetry ? `${selectedNode.telemetry.pressure} m` : 'No Telemetry'}
            </span>
          ) : (
            <span style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Click node on graph</span>
          )}
        </div>
        <div className="metric-sub">
          {selectedNode ? (
            <span>
              Dem: {selectedNode.telemetry ? `${selectedNode.telemetry.demand} m³/s` : '0'} | Elev: {selectedNode.elevation}m
            </span>
          ) : (
            'View local telemetry'
          )}
        </div>
      </div>
    </div>
  );
}
