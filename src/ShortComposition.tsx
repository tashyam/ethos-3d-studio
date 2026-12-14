import React from 'react';
import { AbsoluteFill, Audio, staticFile, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { WorldSet } from './components/WorldSet';
import { WordCaptions } from './components/WordCaptions';

export const ShortComposition: React.FC = () => {
  const { width, height } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: '#0f172a' }}>
      <ThreeCanvas width={width} height={height}>
        <WorldSet />
      </ThreeCanvas>
      <WordCaptions />
      <Audio src={staticFile('audio/voice.mp3')} />
    </AbsoluteFill>
  );
};
