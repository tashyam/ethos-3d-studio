import React from 'react';
import { useCurrentFrame } from 'remotion';
import { WORD_TIMINGS } from '../data/tiempos';

export const WordCaptions: React.FC = () => {
  const frame = useCurrentFrame();
  const active = WORD_TIMINGS.find((w) => frame >= w.startFrame && frame <= w.endFrame + 3);
  if (!active) return null;

  return (
    <div
      style={{
        position: 'absolute',
        bottom: '8.5%',
        width: '100%',
        display: 'flex',
        justifyContent: 'center',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          backgroundColor: 'rgba(15, 23, 42, 0.88)',
          border: '3px solid #38bdf8',
          borderRadius: 20,
          padding: '10px 28px',
          fontFamily: 'Impact, Arial Black, sans-serif',
          fontWeight: 900,
          fontSize: 58,
          letterSpacing: 1.5,
          color: '#facc15',
          textShadow: '0 3px 6px rgba(0,0,0,0.9)',
          textTransform: 'uppercase',
        }}
      >
        {active.word}
      </div>
    </div>
  );
};
