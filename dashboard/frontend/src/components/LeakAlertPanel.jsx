import React from 'react';

export default function LeakAlertPanel({
  anomalyData,
  telemetryData,
  inLeakWindow,
  currentTimestep
}) {
  if (!anomalyData) {
    return (
      <div className="side-card">
        <span style={{ color: 'var(--text-muted)' }}>Loading decision support data...</span>
      </div>
    );
  }

  const truth = anomalyData.simulation_truth;
  const p5Anomaly = anomalyData.anomaly || anomalyData.p5_demo_derived_anomaly || {};
const p5Rec = anomalyData.recommendation || anomalyData.p5_demo_recommendation || {};
const p5Alert = anomalyData.alert_preview || anomalyData.p5_demo_alert_preview || {};

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Leak Telemetry / Ground-Truth Card */}
      <div className="side-card">
        <div className="side-card-title">
          <span>🎯 Leak Telemetry Details</span>
          <span className={`badge ${inLeakWindow ? 'badge-danger' : 'badge-truth'}`}>
            {inLeakWindow ? 'Active Leak' : 'Scenario Info'}
          </span>
        </div>

        {anomalyData.has_leak ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
            <div className="data-row">
              <span className="data-label">Target Pipe:</span>
              <span className="data-value">{truth.leak_pipe}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Injected Node:</span>
              <span className="data-value">{truth.leak_node}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Leak Active Window:</span>
              <span className="data-value">{truth.active_window_str}</span>
            </div>
            <div className="data-row">
              <span className="data-label">Orifice Area:</span>
              <span className="data-value">{(truth.leak_area_m2 * 10000).toFixed(1)} cm²</span>
            </div>
            <div className="data-row">
              <span className="data-label">Est. Water Loss Rate:</span>
              <span className="data-value" style={{ color: inLeakWindow ? 'var(--color-danger)' : 'inherit' }}>
                {telemetryData?.metrics?.estimated_loss_m3h !== undefined
                  ? `${Number(telemetryData.metrics.estimated_loss_m3h).toFixed(2)} m³/h`
                  : '0.00 m³/h'}
              </span>
            </div>
            <div className="data-row">
              <span className="data-label">Leak Flow Rate:</span>
              <span className="data-value" style={{ color: inLeakWindow ? 'var(--color-danger)' : 'inherit' }}>
                {telemetryData?.metrics?.leak_flow_m3s !== undefined
                  ? `${Number(telemetryData.metrics.leak_flow_m3s).toFixed(5)} m³/s`
                  : '0.00000 m³/s'}
              </span>
            </div>
            <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: '2px' }}>
              Basis: {telemetryData?.metrics?.leak_loss_basis || 'Physics-derived leak estimate'}
            </div>
          </div>
        ) : (
          <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            Baseline normal scenario. No synthetic leaks injected.
          </div>
        )}
      </div>

      {/* Anomaly Detection Status Card (P5 Demo-Derived) */}
      <div className="side-card">
        <div className="side-card-title">
          <span>🔍 Anomaly Detection Status</span>
          <span className="badge badge-demo">P5 Demo Derived</span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <div className="data-row">
            <span className="data-label">Derived State:</span>
            <span
              className="data-value"
              style={{
                color: p5Anomaly.status === 'ANOMALY_DETECTED' ? 'var(--color-danger)' : 'var(--color-success)'
              }}
            >
              {p5Anomaly.status}
            </span>
          </div>
          <div className="data-row">
            <span className="data-label">Severity Level:</span>
            <span className="data-value">{p5Anomaly.severity}</span>
          </div>
          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '2px', lineHeight: 1.3 }}>
            <strong>Basis:</strong> {p5Anomaly.severity_basis}
          </div>
          <div style={{ fontSize: '0.68rem', color: 'var(--color-warning)', background: 'rgba(245, 158, 11, 0.08)', padding: '4px 6px', borderRadius: '4px', marginTop: '4px' }}>
            ℹ️ <em>{p5Anomaly.note}</em>
          </div>
        </div>
      </div>

      {/* Recommended Valve Isolation Card */}
      <div className="side-card">
        <div className="side-card-title">
          <span>🛠️ Valve Isolation Plan</span>
          <span className="badge badge-demo">{p5Rec.label}</span>
        </div>

        {p5Rec.action_steps && p5Rec.action_steps.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
              Segment to Isolate: <strong style={{ color: '#fff' }}>{p5Rec.isolated_segment}</strong>
            </div>
            <ol style={{ paddingLeft: '18px', fontSize: '0.75rem', display: 'flex', flexDirection: 'column', gap: '4px' }}>
              {p5Rec.action_steps.map((step, idx) => (
                <li key={idx} style={{ color: 'var(--text-primary)' }}>
                  {step}
                </li>
              ))}
            </ol>
            <div style={{ fontSize: '0.68rem', color: 'var(--color-warning)', background: 'rgba(245, 158, 11, 0.08)', padding: '4px 6px', borderRadius: '4px', marginTop: '4px' }}>
              ℹ️ <em>{p5Rec.note}</em>
            </div>
          </div>
        ) : (
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            No isolation required under current network conditions.
          </div>
        )}
      </div>

      {/* AI Alert Preview Card */}
      <div className="side-card">
        <div className="side-card-title">
          <span>📢 Alert Preview</span>
          <span className="badge badge-demo">{p5Alert.label}</span>
        </div>

        <pre
          style={{
            background: 'rgba(0, 0, 0, 0.35)',
            border: '1px solid var(--border-color)',
            borderRadius: '6px',
            padding: '8px',
            fontSize: '0.72rem',
            fontFamily: 'var(--font-mono)',
            whiteSpace: 'pre-wrap',
            color: inLeakWindow ? '#fca5a5' : 'var(--text-secondary)'
          }}
        >
          {p5Alert.llm_briefing || p5Alert.text}
        </pre>
        <div style={{ fontSize: '0.68rem', color: 'var(--color-warning)', background: 'rgba(245, 158, 11, 0.08)', padding: '4px 6px', borderRadius: '4px' }}>
          ℹ️ <em>{p5Alert.note}</em>
        </div>
      </div>
    </div>
  );
}
