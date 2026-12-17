import React from 'react';

export default function NetworkGraph({
  graphData,
  telemetryData,
  selectedNode,
  onSelectNode,
  inLeakWindow
}) {
  if (!graphData || !graphData.nodes || graphData.nodes.length === 0) {
    return (
      <div className="graph-canvas-area">
        <span style={{ color: 'var(--text-muted)' }}>Loading network topology...</span>
      </div>
    );
  }

  // Determine coordinate bounding box to fit SVG nicely
  const xs = graphData.nodes.map((n) => n.x);
  const ys = graphData.nodes.map((n) => n.y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);

  const padding = 80;
  const width = Math.max(800, maxX - minX + padding * 2);
  const height = Math.max(600, maxY - minY + padding * 2);

  // SVG coordinate transformation (flip Y so lower Y is at bottom if necessary)
  const scaleX = (x) => x - minX + padding;
  const scaleY = (y) => (maxY - y) + padding; // Flip Y for typical cartesian

  // Index telemetry by node_idx
  const telemetryMap = {};
  if (telemetryData && telemetryData.nodes) {
    telemetryData.nodes.forEach((t) => {
      telemetryMap[t.node_idx] = t;
    });
  }

  return (
    <div className="graph-container-card">
      <div className="card-header-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span>🌐 Simulated pipeline network</span>
          <span className="badge badge-truth">P1 Ground-Truth Geometry</span>
        </div>
        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
          {graphData.nodes.length} Nodes • {graphData.links.length} Pipes
        </div>
      </div>

      <div className="graph-canvas-area">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          style={{ width: '100%', height: '100%', maxHeight: '520px' }}
        >
          {/* Defs for animations / filters */}
          <defs>
            <filter id="glow-leak" x="-50%" y="-50%" width="200%" height="200%">
              <feDropShadow dx="0" dy="0" stdDeviation="6" floodColor="#ef4444" />
            </filter>
            <filter id="glow-sensor" x="-50%" y="-50%" width="200%" height="200%">
              <feDropShadow dx="0" dy="0" stdDeviation="4" floodColor="#10b981" />
            </filter>
          </defs>

          {/* Render Pipes / Links */}
          {graphData.links.map((link) => {
            const srcNode = graphData.nodes[link.source];
            const dstNode = graphData.nodes[link.target];
            if (!srcNode || !dstNode) return null;

            const x1 = scaleX(srcNode.x);
            const y1 = scaleY(srcNode.y);
            const x2 = scaleX(dstNode.x);
            const y2 = scaleY(dstNode.y);

            return (
              <g key={link.id}>
                <line
                  x1={x1}
                  y1={y1}
                  x2={x2}
                  y2={y2}
                  stroke={link.is_valve ? '#f59e0b' : 'rgba(255, 255, 255, 0.22)'}
                  strokeWidth={link.is_valve ? 4 : Math.max(2, (link.diameter || 0.2) * 12)}
                  strokeDasharray={link.is_valve ? '5,5' : 'none'}
                />
                {/* Pipe label at midpoint */}
                <text
                  x={(x1 + x2) / 2}
                  y={(y1 + y2) / 2 - 4}
                  fill="var(--text-muted)"
                  fontSize="9"
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  {link.id}
                </text>
              </g>
            );
          })}

          {/* Render Nodes */}
          {graphData.nodes.map((node) => {
            const cx = scaleX(node.x);
            const cy = scaleY(node.y);
            const t = telemetryMap[node.idx];

            const isSelected = selectedNode && selectedNode.idx === node.idx;
            const isLeakNode = node.type === 'leak_node';
            const isSensor = node.is_sensor;
            const isLeakActive = isLeakNode && inLeakWindow;

            let fillColor = 'var(--node-junction)';
            let radius = 10;

            if (node.type === 'reservoir') {
              fillColor = 'var(--node-reservoir)';
              radius = 16;
            } else if (node.type === 'tank') {
              fillColor = 'var(--node-tank)';
              radius = 14;
            } else if (isLeakNode) {
              fillColor = isLeakActive ? 'var(--node-leak)' : '#9ca3af';
              radius = isLeakActive ? 14 : 9;
            }

            return (
              <g
                key={node.id}
                onClick={() => onSelectNode({ ...node, telemetry: t })}
                style={{ cursor: 'pointer' }}
              >
                {/* Active leak pulsing ring */}
                {isLeakActive && (
                  <circle
                    cx={cx}
                    cy={cy}
                    r={radius + 8}
                    fill="none"
                    stroke="#ef4444"
                    strokeWidth="2"
                    filter="url(#glow-leak)"
                  >
                    <animate
                      attributeName="r"
                      values={`${radius + 4};${radius + 14};${radius + 4}`}
                      dur="1.5s"
                      repeatCount="indefinite"
                    />
                    <animate
                      attributeName="stroke-opacity"
                      values="1;0.2;1"
                      dur="1.5s"
                      repeatCount="indefinite"
                    />
                  </circle>
                )}

                {/* Sensor indicator ring */}
                {isSensor && !isLeakActive && (
                  <circle
                    cx={cx}
                    cy={cy}
                    r={radius + 4}
                    fill="none"
                    stroke="#10b981"
                    strokeWidth="1.5"
                    strokeDasharray="2,2"
                    filter="url(#glow-sensor)"
                  />
                )}

                {/* Main Node Circle */}
                <circle
                  cx={cx}
                  cy={cy}
                  r={radius}
                  fill={fillColor}
                  stroke={isSelected ? '#fff' : 'rgba(0,0,0,0.5)'}
                  strokeWidth={isSelected ? 3 : 1.5}
                />

                {/* Node ID label */}
                <text
                  x={cx}
                  y={cy + radius + 14}
                  fill={isLeakActive ? '#ef4444' : '#fff'}
                  fontSize="11"
                  fontWeight={isLeakActive || isSelected ? 'bold' : 'normal'}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  {node.id}
                </text>

                {/* Dynamic Pressure Badge under label */}
                {t && (
                  <text
                    x={cx}
                    y={cy + radius + 25}
                    fill={isLeakActive ? '#fca5a5' : 'var(--text-secondary)'}
                    fontSize="9"
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    {t.pressure.toFixed(1)}m
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      {/* Legend Footer */}
      <div className="legend-bar">
        <div className="legend-item">
          <div className="legend-dot" style={{ background: 'var(--node-reservoir)' }} />
          <span>Reservoir (R1)</span>
        </div>
        <div className="legend-item">
          <div className="legend-dot" style={{ background: 'var(--node-tank)' }} />
          <span>Tank (T1)</span>
        </div>
        <div className="legend-item">
          <div className="legend-dot" style={{ background: 'var(--node-junction)' }} />
          <span>Junction (J1..J15)</span>
        </div>
        <div className="legend-item">
          <div className="legend-dot" style={{ background: '#10b981', border: '1px dashed #fff' }} />
          <span>Sparse Sensor (P2 Mask)</span>
        </div>
        <div className="legend-item">
          <div className="legend-dot" style={{ background: 'var(--node-leak)' }} />
          <span>Active Leak Node</span>
        </div>
      </div>
    </div>
  );
}
