import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate } from 'remotion';
import { SceneBackdrop, SceneId } from './components/SceneBackdrop';
import { CartoonCharacter, PoseName } from './components/CartoonCharacter';
import { ThreeSceneLayer, SceneMode } from './components/ThreeSceneLayer';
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
  const fPressurized = frameAtWord('pressurized', 1, 610);
  const fOuter = frameAtWord('outer', 1, 840);
  const fBackup = frameAtWord('backup', 1, 960);
  const fDrains = frameAtWord('drains', 1, 1060);
  const fFrost = frameAtWord('frost', 1, 1170);
  const fTouch = frameAtWord('touch', 1, 1280);
  const fSubscribe = frameAtWord('Subscribe', 1, 1420);

  let mode: SceneMode | 'moistureFrost' = 'cabin';
  if (frame < fPinhole - 10) mode = 'cabin';
  else if (frame < fThree - 12) mode = 'holeMacro';
  else if (frame < fOutside - 10) mode = 'threePanes';
  else if (frame < fPressurized - 10) mode = 'jetAltitude';
  else if (frame < fOuter - 10) mode = 'pressureGauge';
  else if (frame < fDrains - 10) mode = 'outerAndBackup';
  else if (frame < fTouch - 10) mode = 'moistureFrost';
  else mode = 'cabinWarning';

  const armProgress = interpolate(frame, [fGum - 12, fTouched], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const gumOnHole = frame >= fTouched && mode === 'cabin';
  const isCracked = frame >= fCrack && mode === 'cabin';
  const frostMode = frame >= fFrost && mode === 'moistureFrost';

  let pose: PoseName = 'curious';
  if (mode === 'cabin') {
    if (isCracked) pose = 'shockRecoil';
    else if (frame >= fGum - 15) pose = 'reachGum';
  } else if (mode === 'holeMacro') {
    pose = 'inspectGlass';
  } else if (mode === 'threePanes' || mode === 'outerAndBackup') {
    pose = 'pointDiagram';
  } else if (mode === 'jetAltitude' || mode === 'pressureGauge') {
    pose = 'sweatPanic';
  } else if (mode === 'moistureFrost') {
    pose = frostMode ? 'shiverCold' : 'inspectGlass';
  } else if (mode === 'cabinWarning') {
    pose = frame >= fSubscribe - 10 ? 'waveViewer' : 'pointDiagram';
  }

  const isCabinSeated = mode === 'cabin' || mode === 'holeMacro' || mode === 'cabinWarning';
  const isViewerFacing = mode === 'cabinWarning' && frame >= fSubscribe - 10;

  let camScale = 1;
  let camX = 0;
  let camY = 0;

  if (mode === 'cabin') {
    if (frame < fGum - 15) {
      camScale = 1.0 + Math.sin(frame * 0.03) * 0.015;
    } else if (frame < fTouched) {
      camScale = interpolate(frame, [fGum - 15, fTouched], [1.02, 1.82], { extrapolateRight: 'clamp' });
      camX = interpolate(frame, [fGum - 15, fTouched], [0, -175], { extrapolateRight: 'clamp' });
      camY = interpolate(frame, [fGum - 15, fTouched], [0, 80], { extrapolateRight: 'clamp' });
    } else {
      camScale = interpolate(frame, [fTouched, fTouched + 4], [1.82, 1.0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      camX = interpolate(frame, [fTouched, fTouched + 4], [-175, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      camY = interpolate(frame, [fTouched, fTouched + 4], [80, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
    }
  } else if (mode === 'holeMacro') {
    camScale = interpolate(frame, [fPinhole - 10, fThree - 12], [1.35, 1.85], {
      extrapolateRight: 'clamp',
    });
    camX = -185;
    camY = 90;
  }

  const backdropScene: SceneId =
    mode === 'moistureFrost'
      ? 'moistureFrost'
      : mode === 'threePanes' || mode === 'jetAltitude' || mode === 'pressureGauge' || mode === 'outerAndBackup'
      ? 'threePanes'
      : 'cabin';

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
        {/* Sky/Engineering/Frost Backdrop for Cutaways; Minimal 3D Cabin for Cabin Scenes */}
        {!isCabinSeated && (
          <SceneBackdrop
            scene={backdropScene}
            gumOnHole={false}
            isCracked={false}
            crackStartFrame={0}
            frostMode={frostMode}
            frostStartFrame={fFrost}
          />
        )}

        {mode !== 'moistureFrost' && (
          <ThreeSceneLayer
            width={width}
            height={height}
            mode={mode}
            gumOnHole={gumOnHole}
            isCracked={isCracked}
            crackStartFrame={fCrack}
            startFrame={mode === 'outerAndBackup' ? fOuter - 10 : fThree - 12}
            endFrame={mode === 'outerAndBackup' ? fDrains - 10 : fOutside - 10}
            paneFocus={
              mode === 'outerAndBackup' ? (frame >= fBackup ? 'backup' : 'outer') : 'all'
            }
          />
        )}

        <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
          <CartoonCharacter
            pose={pose}
            armProgress={armProgress}
            actionStartFrame={mode === 'cabin' ? fCrack : fSubscribe}
            seated={isCabinSeated}
            facing={isViewerFacing ? 'front' : 'right'}
            x={isCabinSeated ? 335 : 105}
            y={isCabinSeated ? 665 : 655}
            scale={isCabinSeated ? 1.0 : 0.98}
          />
        </svg>
      </div>

      <WordCaptions />
      <Audio src={staticFile('audio/voice.mp3')} />
    </AbsoluteFill>
  );
};
