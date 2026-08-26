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

  const isLive = Boolean(anomalyData.is_p3_p4_live);
  const truth = anomalyData.simulation_truth || {};

  // Real P3/P4 data references
  const p3Loc = anomalyData.p3_localization;
  const p4Iso = anomalyData.p4_isolation;
  const p4Alert = anomalyData.p4_alert;

  // Fallback demo references
  const p5Anomaly = anomalyData.p5_demo_derived_anomaly || {};
  const p5Rec = anomalyData.p5_demo_recommendation || {};
  const p5Alert = anomalyData.p5_demo_alert_preview || {};

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Leak Telemetry / Ground-Truth Card (Always Preserved) */}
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

      {/* Anomaly Detection & Localization Card */}
      <div className="side-card">
        <div className="side-card-title">
          <span>🔍 Anomaly Localization</span>
          {isLive ? (
            <span className="badge badge-truth">P3 Pipeline</span>
          ) : (
            <span className="badge badge-demo">P5 Demo Derived</span>
          )}
        </div>

        {isLive && p3Loc ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div className="data-row">
              <span className="data-label">Primary Candidate:</span>
              <span className="data-value" style={{ color: 'var(--color-danger)', fontWeight: 700 }}>
                {p3Loc.primary_candidate}
              </span>
            </div>
            {p3Loc.alternate_candidates && p3Loc.alternate_candidates.length > 0 && (
              <div className="data-row">
                <span className="data-label">Alternates:</span>
                <span className="data-value">{p3Loc.alternate_candidates.join(', ')}</span>
              </div>
            )}
            <div className="data-row">
              <span className="data-label">Anomaly Score (Z):</span>
              <span className="data-value" style={{ color: p3Loc.anomaly_score_z >= 1.5 ? '#f87171' : '#fbbf24' }}>
                {Number(p3Loc.anomaly_score_z).toFixed(3)}
              </span>
            </div>
            <div className="data-row">
              <span className="data-label">Assessed Severity:</span>
              <span className="data-value" style={{ color: p4Alert?.severity_code === 'CRITICAL' ? 'var(--color-danger)' : 'var(--color-warning)' }}>
                {p4Alert?.severity || p5Anomaly.severity}
              </span>
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '2px', lineHeight: 1.3 }}>
              <strong>Method:</strong> {p3Loc.method}
            </div>
            {p3Loc.reliability_note && (
              <div style={{ fontSize: '0.68rem', color: '#fbbf24', background: 'rgba(245, 158, 11, 0.1)', padding: '4px 6px', borderRadius: '4px', marginTop: '4px' }}>
                ⚠️ <em>{p3Loc.reliability_note}</em>
              </div>
            )}
          </div>
        ) : (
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
        )}
      </div>

      {/* Valve Isolation Plan Card */}
      <div className="side-card">
        <div className="side-card-title">
          <span>🛠️ Valve Isolation Plan</span>
          {isLive ? (
            <span className="badge badge-truth">P4 Decision Engine</span>
          ) : (
            <span className="badge badge-demo">{p5Rec.label || 'P5 Demo Recommendation'}</span>
          )}
        </div>

        {isLive && p4Iso ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div className="data-row">
              <span className="data-label">Auto-Recommended:</span>
              <span className="data-value" style={{ color: p4Iso.auto_recommended ? 'var(--color-success)' : 'var(--color-danger)' }}>
                {p4Iso.auto_recommended ? 'YES (Safe)' : 'NO (Manual Hold)'}
              </span>
            </div>
            <div className="data-row">
              <span className="data-label">Valves to Close:</span>
              <span className="data-value" style={{ color: p4Iso.valves_to_close?.length > 0 ? '#38bdf8' : 'var(--text-muted)' }}>
                {p4Iso.valves_to_close?.length > 0 ? p4Iso.valves_to_close.join(', ') : 'None (Safety Hold)'}
              </span>
            </div>
            <div className="data-row">
              <span className="data-label">Disruption Risk:</span>
              <span className="data-value" style={{ color: p4Iso.disruption_pct > 25 ? 'var(--color-danger)' : 'inherit' }}>
                {Number(p4Iso.disruption_pct).toFixed(1)}% of network
              </span>
            </div>

            {p4Iso.actions && p4Iso.actions.length > 0 && (
              <div style={{ marginTop: '4px' }}>
                <span style={{ fontSize: '0.73rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                  Operational Actions:
                </span>
                <ol style={{ paddingLeft: '18px', fontSize: '0.73rem', display: 'flex', flexDirection: 'column', gap: '4px', marginTop: '3px' }}>
                  {p4Iso.actions.map((act, idx) => (
                    <li key={idx} style={{ color: 'var(--text-primary)' }}>
                      {act}
                    </li>
                  ))}
                </ol>
              </div>
            )}

            {p4Iso.cautions && p4Iso.cautions.length > 0 && (
              <div style={{ fontSize: '0.68rem', color: 'var(--color-danger)', background: 'rgba(239, 68, 68, 0.08)', padding: '4px 6px', borderRadius: '4px', marginTop: '4px' }}>
                {p4Iso.cautions.map((c, idx) => (
                  <div key={idx}>⚠️ {c}</div>
                ))}
              </div>
            )}
          </div>
        ) : p5Rec.action_steps && p5Rec.action_steps.length > 0 ? (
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

      {/* Alert Preview Card */}
      <div className="side-card">
        <div className="side-card-title">
          <span>📢 Alert Preview</span>
          {isLive ? (
            <span className="badge badge-truth">
              {p4Alert?.llm_used ? 'P4 LLM Briefing' : 'P4 Formatted Alert'}
            </span>
          ) : (
            <span className="badge badge-demo">{p5Alert.label || 'Demo Alert Preview'}</span>
          )}
        </div>

        {isLive && p4Alert?.llm_used && p4Alert?.llm_briefing ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <pre
              style={{
                background: 'rgba(0, 0, 0, 0.35)',
                border: '1px solid var(--border-color)',
                borderRadius: '6px',
                padding: '8px',
                fontSize: '0.72rem',
                fontFamily: 'var(--font-sans)',
                whiteSpace: 'pre-wrap',
                color: 'var(--text-primary)'
              }}
            >
              {p4Alert.llm_briefing}
            </pre>
          </div>
        ) : (
          <pre
            style={{
              background: 'rgba(0, 0, 0, 0.35)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              padding: '8px',
              fontSize: '0.70rem',
              fontFamily: 'var(--font-mono)',
              whiteSpace: 'pre-wrap',
              color: inLeakWindow ? '#fca5a5' : 'var(--text-secondary)'
            }}
          >
            {isLive ? p4Alert?.alert_text : p5Alert.text}
          </pre>
        )}

        <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: '2px' }}>
          {isLive ? (
            p4Alert?.llm_used ? (
              <span>🤖 Live LLM Operator Briefing Active</span>
            ) : (
              <span>ℹ️ JalRakshak P4 Deterministic Field Alert</span>
            )
          ) : (
            <em>{p5Alert.note}</em>
          )}
        </div>
      </div>
    </div>
  );
}

