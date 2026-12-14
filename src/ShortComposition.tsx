import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate } from 'remotion';
import { SceneBackdrop, SceneId } from './components/SceneBackdrop';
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
  const fOutside = frameAtWord('Outside', 1, 510);
  const fOuter = frameAtWord('outer', 1, 840);
  const fBackup = frameAtWord('backup', 1, 960);
  const fDrains = frameAtWord('drains', 1, 1060);
  const fFrost = frameAtWord('frost', 1, 1170);
  const fTouch = frameAtWord('touch', 1, 1280);

  let scene: SceneId = 'cabin';
  if (frame < fPinhole - 10) scene = 'cabin';
  else if (frame < fThree - 12) scene = 'holeMacro';
  else if (frame < fOutside - 10) scene = 'threePanes';
  else if (frame < fOuter - 10) scene = 'jetAltitude';
  else if (frame < fDrains - 10) scene = 'threePanes';
  else if (frame < fTouch - 10) scene = 'moistureFrost';
  else scene = 'cabinWarning';

  const armProgress = interpolate(frame, [fGum - 12, fTouched], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const gumOnHole = frame >= fTouched && scene === 'cabin';
  const isCracked = frame >= fCrack && scene === 'cabin';
  const frostMode = frame >= fFrost && scene === 'moistureFrost';

  let pose: PoseName = 'curious';
  if (scene === 'cabin') {
    if (isCracked) pose = 'shockRecoil';
    else if (frame >= fGum - 15) pose = 'reachGum';
  } else if (scene === 'holeMacro') {
    pose = 'inspectGlass';
  } else if (scene === 'threePanes') {
    pose = frame >= fBackup ? 'thumbsUp' : 'pointDiagram';
  } else if (scene === 'jetAltitude') {
    pose = 'sweatPanic';
  } else if (scene === 'moistureFrost') {
    pose = frostMode ? 'shiverCold' : 'inspectGlass';
  } else if (scene === 'cabinWarning') {
    pose = 'thumbsUp';
  }

  const isCabinSeated = scene === 'cabin' || scene === 'holeMacro' || scene === 'cabinWarning';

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
    camScale = interpolate(frame, [fPinhole - 10, fThree - 12], [1.35, 1.9], {
      extrapolateRight: 'clamp',
    });
    camX = -195;
    camY = 95;
  }

  return (
    <AbsoluteFill style={{ backgroundColor: '#0f172a', overflow: 'hidden' }}>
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
          frostMode={frostMode}
          frostStartFrame={fFrost}
        />
        <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
          <CartoonCharacter
            pose={pose}
            armProgress={armProgress}
            actionStartFrame={scene === 'cabin' ? fCrack : fTouch}
            seated={isCabinSeated}
            x={isCabinSeated ? 340 : 105}
            y={isCabinSeated ? 660 : 655}
            scale={isCabinSeated ? 1.0 : 0.98}
          />
        </svg>
      </div>

      {(scene === 'threePanes' || scene === 'jetAltitude') && (
        <ThreeHeroProp
          width={width}
          height={height}
          mode={scene}
          startFrame={scene === 'threePanes' ? fThree - 12 : fOutside - 10}
          endFrame={TOTAL_FRAMES}
          highlightBackup={frame >= fBackup}
        />
      )}

      <WordCaptions />
      <Audio src={staticFile('audio/voice.mp3')} />
    </AbsoluteFill>
  );
};
