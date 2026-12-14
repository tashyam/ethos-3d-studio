import React from 'react';
import { useCurrentFrame } from 'remotion';
import { WORD_TIMINGS } from '../data/tiempos';

export const WordCaptions: React.FC = () => {
  const frame = useCurrentFrame();
  const active = WORD_TIMINGS.find((w) => frame >= w.startFrame && frame <= w.endFrame + 4);
  if (!active) return null;

  return (
    <div
      style={{
        position: 'absolute',
        bottom: '16%',
        width: '100%',
        textAlign: 'center',
        fontFamily: 'sans-serif',
        fontWeight: 900,
        fontSize: 68,
        color: '#facc15',
        textShadow: '0 6px 18px rgba(0,0,0,0.95)',
        textTransform: 'uppercase',
      }}
    >
      {active.word}
    </div>
  );
};
