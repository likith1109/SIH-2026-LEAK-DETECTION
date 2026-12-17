import React from 'react';

export default function ScenarioSelector({ scenarios, currentScenario, onSelectScenario, loading }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
      <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', fontWeight: 500 }}>
        Scenario:
      </label>
      <select
        value={currentScenario}
        onChange={(e) => onSelectScenario(e.target.value)}
        disabled={loading}
        style={{
          background: 'var(--bg-card)',
          color: '#fff',
          border: '1px solid var(--border-color)',
          borderRadius: '6px',
          padding: '6px 12px',
          fontSize: '0.85rem',
          fontFamily: 'var(--font-sans)',
          cursor: 'pointer',
          outline: 'none'
        }}
      >
        {scenarios.map((sc) => (
          <option key={sc.scenario_id} value={sc.scenario_id}>
            {sc.name} {sc.has_leak ? `(Leak on ${sc.leak_pipe})` : '(Baseline)'} [{sc.split}]
          </option>
        ))}
      </select>
    </div>
  );
}
