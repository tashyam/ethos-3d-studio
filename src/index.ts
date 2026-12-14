import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { ShortComposition } from './ShortComposition';
import { FPS, TOTAL_FRAMES } from './data/tiempos';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="EthosShort"
        component={ShortComposition}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
      />
      <Composition
        id="EthosLong"
        component={ShortComposition}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={1920}
        height={1080}
      />
    </>
  );
};

registerRoot(RemotionRoot);
