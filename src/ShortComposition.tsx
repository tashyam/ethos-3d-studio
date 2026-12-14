import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate } from 'remotion';
import { SceneBackdrop } from './components/SceneBackdrop';
import { CartoonCharacter, PoseName } from './components/CartoonCharacter';
import { ThreeHeroProp } from './components/ThreeHeroProp';
import { WordCaptions } from './components/WordCaptions';
import { frameAtWord, TOTAL_FRAMES } from './data/tiempos';

export const ShortComposition: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const fGum = frameAtWord('gum', 1, 75);
  const fTouched = frameAtWord('touched', 1, 145);
  const fCrack = frameAtWord('cracked', 1, 175);
  const fPinhole = frameAtWord('pinhole', 1, 270);
  const fThree = frameAtWord('three', 1, 410);

  const scene: 'cabin' | 'holeMacro' | 'threePanes' =
    frame < fPinhole - 10 ? 'cabin' : frame < fThree - 12 ? 'holeMacro' : 'threePanes';

  const armProgress = interpolate(frame, [fGum - 12, fTouched], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const gumOnHole = frame >= fTouched && scene === 'cabin';
  const isCracked = frame >= fCrack && scene === 'cabin';

  let pose: PoseName = 'curious';
  if (scene === 'threePanes') pose = 'pointDiagram';
  else if (scene === 'holeMacro') pose = 'inspectGlass';
  else if (isCracked) pose = 'shockRecoil';
  else if (frame >= fGum - 15) pose = 'reachGum';

  // Camera Choreography:
  // 1. Full-sized wide cabin frame (0 -> fGum-15)
  // 2. Smooth zoom-in focusing on hand & chewing gum moving to window hole (fGum-15 -> fTouched)
  // 3. Sudden snap zoom-out back to full scene on contact (fTouched) so glass cracking & shocked reaction shine!
  let camScale = 1;
  let camX = 0;
  let camY = 0;

  if (scene === 'cabin') {
    if (frame < fGum - 15) {
      camScale = 1.0 + Math.sin(frame * 0.03) * 0.015;
    } else if (frame < fTouched) {
      camScale = interpolate(frame, [fGum - 15, fTouched], [1.02, 1.85], { extrapolateRight: 'clamp' });
      camX = interpolate(frame, [fGum - 15, fTouched], [0, -185], { extrapolateRight: 'clamp' });
      camY = interpolate(frame, [fGum - 15, fTouched], [0, 85], { extrapolateRight: 'clamp' });
    } else {
      // Sudden snap zoom-out to full frame as glass cracks & character recoils
      camScale = interpolate(frame, [fTouched, fTouched + 4], [1.85, 1.0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      camX = interpolate(frame, [fTouched, fTouched + 4], [-185, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      camY = interpolate(frame, [fTouched, fTouched + 4], [85, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
    }
  } else if (scene === 'holeMacro') {
    camScale = interpolate(frame, [fPinhole - 10, fThree - 12], [1.35, 1.95], {
      extrapolateRight: 'clamp',
    });
    camX = -195;
    camY = 95;
  }

  return (
    <AbsoluteFill style={{ backgroundColor: '#0f172a', overflow: 'hidden' }}>
      {/* 2D Illustrated Background + Multi-Pose Cartoon Character Layer */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transform: `translate(${camX}px, ${camY}px) scale(${camScale})`,
          transformOrigin: 'center center',
        }}
      >
        <SceneBackdrop
          scene={scene}
          gumOnHole={gumOnHole}
          isCracked={isCracked}
          crackStartFrame={fCrack}
        />
        <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
          <CartoonCharacter
            pose={pose}
            armProgress={armProgress}
            actionStartFrame={fCrack}
            x={scene === 'threePanes' ? 110 : 340}
            y={scene === 'threePanes' ? 760 : 660}
            scale={scene === 'threePanes' ? 0.92 : 1.0}
          />
        </svg>
      </div>

      {/* Transparent 3D Hero Prop Overlay (Only Rotates During 3-Pane Cutaway) */}
      {scene === 'threePanes' && (
        <ThreeHeroProp
          width={width}
          height={height}
          startFrame={fThree - 12}
          endFrame={TOTAL_FRAMES}
        />
      )}

      <WordCaptions />
      <Audio src={staticFile('audio/voice.mp3')} />
    </AbsoluteFill>
  );
};
