import React, { useEffect, useRef } from 'react';

export default function TimelineBar({
  allTimesteps,
  currentTimestep,
  timeStr,
  onTimestepChange,
  isPlaying,
  setIsPlaying,
  playbackSpeed,
  setPlaybackSpeed,
  inLeakWindow,
  metadata
}) {
  const timerRef = useRef(null);

  const leakStart = metadata?.leak_start_s || 0;
  const leakEnd = metadata?.leak_end_s || 0;
  const hasLeak = !!metadata?.leak_pipe_name;

  // Handle auto-playback
  useEffect(() => {
    if (isPlaying && allTimesteps && allTimesteps.length > 0) {
      timerRef.current = setInterval(() => {
        onTimestepChange((prev) => {
          const curIdx = allTimesteps.indexOf(prev);
          if (curIdx === -1 || curIdx >= allTimesteps.length - 1) {
            return allTimesteps[0]; // loop back to 0
          }
          return allTimesteps[curIdx + 1];
        });
      }, 1000 / playbackSpeed);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isPlaying, allTimesteps, playbackSpeed, onTimestepChange]);

  const maxT = allTimesteps && allTimesteps.length > 0 ? allTimesteps[allTimesteps.length - 1] : 86400;
  const minT = allTimesteps && allTimesteps.length > 0 ? allTimesteps[0] : 0;

  // Calculate percentage of leak window for timeline marker
  const leakStartPct = maxT > 0 ? (leakStart / maxT) * 100 : 0;
  const leakEndPct = maxT > 0 ? (leakEnd / maxT) * 100 : 0;
  const leakWidthPct = leakEndPct - leakStartPct;

  return (
    <div className="timeline-card">
      <div className="timeline-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div className="playback-controls">
            <button
              className={`btn ${isPlaying ? 'btn-primary' : ''}`}
              onClick={() => setIsPlaying(!isPlaying)}
            >
              {isPlaying ? '⏸ Pause' : '▶ Play 24h'}
            </button>
            <button
              className="btn"
              onClick={() => onTimestepChange(minT)}
              title="Reset to 00:00"
            >
              ⏮ Reset
            </button>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>Speed:</span>
            {[1, 2, 5, 10].map((s) => (
              <button
                key={s}
                className="btn"
                style={{
                  padding: '2px 6px',
                  fontSize: '0.75rem',
                  borderColor: playbackSpeed === s ? 'var(--color-accent)' : 'var(--border-color)',
                  color: playbackSpeed === s ? 'var(--color-accent)' : 'inherit'
                }}
                onClick={() => setPlaybackSpeed(s)}
              >
                {s}x
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {hasLeak && (
            <span style={{ fontSize: '0.75rem', color: inLeakWindow ? 'var(--color-danger)' : 'var(--text-muted)' }}>
              Leak Window: {Math.floor(leakStart / 3600).toString().padStart(2, '0')}:00 - {Math.floor(leakEnd / 3600).toString().padStart(2, '0')}:00
            </span>
          )}
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '1.1rem', fontWeight: 'bold', color: 'var(--color-accent)' }}>
            ⏱ {timeStr} ({currentTimestep}s)
          </span>
        </div>
      </div>

      <div style={{ position: 'relative', width: '100%' }}>
        {/* Visual indicator for active leak window on the scrubber */}
        {hasLeak && leakWidthPct > 0 && (
          <div
            style={{
              position: 'absolute',
              top: '6px',
              left: `${leakStartPct}%`,
              width: `${leakWidthPct}%`,
              height: '8px',
              background: 'rgba(239, 68, 68, 0.35)',
              borderRadius: '4px',
              pointerEvents: 'none',
              zIndex: 1
            }}
            title="Active Leak Window"
          />
        )}
        <input
          type="range"
          min={minT}
          max={maxT}
          step={300}
          value={currentTimestep}
          onChange={(e) => onTimestepChange(Number(e.target.value))}
          className="timeline-scrubber"
        />
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: 'var(--text-muted)' }}>
        <span>00:00 (Start)</span>
        <span>06:00</span>
        <span>12:00 (Midday)</span>
        <span>18:00</span>
        <span>24:00 (End)</span>
      </div>
    </div>
  );
}
