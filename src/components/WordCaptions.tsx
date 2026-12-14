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
        bottom: '9%',
        width: '100%',
        textAlign: 'center',
        pointerEvents: 'none',
        fontFamily: 'Impact, Arial Black, sans-serif',
        fontWeight: 900,
        fontSize: 64,
        letterSpacing: 1.5,
        color: '#ffffff',
        WebkitTextStroke: '3px #0f172a',
        textShadow: '0 6px 14px rgba(0,0,0,0.9)',
        textTransform: 'uppercase',
      }}
    >
      {active.word}
    </div>
  );
};
