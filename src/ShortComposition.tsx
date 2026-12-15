import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate } from 'remotion';
import { SceneBackdrop, SceneId } from './components/SceneBackdrop';
import { CartoonCharacter, PoseName } from './components/CartoonCharacter';
import { ThreeSceneLayer, ThreeMode } from './components/ThreeSceneLayer';
import { WordCaptions } from './components/WordCaptions';
import { frameAtWord, TOTAL_FRAMES } from './data/tiempos';

export const ShortComposition: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const fGum = frameAtWord('gum', 1, Math.round(TOTAL_FRAMES * 0.05));
  const fTouched = frameAtWord('touched', 1, Math.round(TOTAL_FRAMES * 0.10));
  const fCrack = frameAtWord('cracked', 1, Math.round(TOTAL_FRAMES * 0.13));
  const fPinhole = frameAtWord('pinhole', 1, Math.round(TOTAL_FRAMES * 0.20));
  const fThree = frameAtWord('three', 1, Math.round(TOTAL_FRAMES * 0.30));
  const fOutside = frameAtWord('Outside', 1, Math.round(TOTAL_FRAMES * 0.38));
  const fPressurized = frameAtWord('pressurized', 1, Math.round(TOTAL_FRAMES * 0.46));
  const fForce = frameAtWord('force', 1, Math.round(TOTAL_FRAMES * 0.53));
  const fOuter = frameAtWord('outer', 1, Math.round(TOTAL_FRAMES * 0.60));
  const fBackup = frameAtWord('backup', 1, Math.round(TOTAL_FRAMES * 0.68));
  const fDrains = frameAtWord('drains', 1, Math.round(TOTAL_FRAMES * 0.75));
  const fFrost = frameAtWord('frost', 1, Math.round(TOTAL_FRAMES * 0.82));
  const fTouch = frameAtWord('touch', 1, Math.round(TOTAL_FRAMES * 0.89));
  const fSubscribe = frameAtWord('Subscribe', 1, Math.round(TOTAL_FRAMES * 0.94));

  let mode: ThreeMode | 'moistureFrost' = 'cabin';
  if (frame < fPinhole - 8) mode = 'cabin';
  else if (frame < fThree - 8) mode = 'holeMacro';
  else if (frame < fOutside - 8) mode = 'threePanes';
  else if (frame < fPressurized - 8) mode = 'freezingSky';
  else if (frame < fOuter - 8) mode = 'pressureRoom';
  else if (frame < fDrains - 8) mode = 'shieldCutaway';
  else if (frame < fTouch - 8) mode = 'moistureFrost';
  else mode = 'cabinWarning';

  const armProgress = interpolate(frame, [fGum - 10, fTouched], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const gumOnHole = frame >= fTouched && mode === 'cabin';
  const isCracked = frame >= fCrack && mode === 'cabin';
  const frostMode = frame >= fFrost && mode === 'moistureFrost';

  let pose: PoseName = 'curious';
  if (mode === 'cabin') {
    if (isCracked) pose = 'shockRecoil';
    else if (frame >= fGum - 12) pose = 'reachGum';
  } else if (mode === 'holeMacro') {
    pose = 'inspectGlass';
  } else if (mode === 'threePanes' || mode === 'shieldCutaway') {
    pose = 'pointDiagram';
  } else if (mode === 'freezingSky') {
    pose = 'shiverCold';
  } else if (mode === 'pressureRoom') {
    pose = 'sweatPanic';
  } else if (mode === 'moistureFrost') {
    pose = frostMode ? 'shiverCold' : 'inspectGlass';
  } else if (mode === 'cabinWarning') {
    pose = frame >= fSubscribe - 8 ? 'waveViewer' : 'pointDiagram';
  }

  const isCabinSeated = mode === 'cabin' || mode === 'holeMacro' || mode === 'cabinWarning';
  const isViewerFacing = mode === 'cabinWarning' && frame >= fSubscribe - 8;

  let camScale = 1;
  let camX = 0;
  let camY = 0;

  if (mode === 'cabin') {
    if (frame < fGum - 12) {
      camScale = 1.0 + Math.sin(frame * 0.03) * 0.015;
    } else if (frame < fTouched) {
      camScale = interpolate(frame, [fGum - 12, fTouched], [1.02, 1.78], { extrapolateRight: 'clamp' });
      camX = interpolate(frame, [fGum - 12, fTouched], [0, -165], { extrapolateRight: 'clamp' });
      camY = interpolate(frame, [fGum - 12, fTouched], [0, 75], { extrapolateRight: 'clamp' });
    } else {
      camScale = interpolate(frame, [fTouched, fTouched + 4], [1.78, 1.0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      camX = interpolate(frame, [fTouched, fTouched + 4], [-165, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      camY = interpolate(frame, [fTouched, fTouched + 4], [75, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
    }
  } else if (mode === 'holeMacro') {
    camScale = interpolate(frame, [fPinhole - 8, fThree - 8], [1.32, 1.78], {
      extrapolateRight: 'clamp',
    });
    camX = -175;
    camY = 85;
  } else if (mode === 'pressureRoom' && frame >= fForce) {
    // Sub-beat camera punch-in when "massive outward force" is spoken
    camScale = interpolate(frame, [fForce, fForce + 10], [1.0, 1.18], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    camX = -65;
  } else if (mode === 'shieldCutaway' && frame >= fBackup) {
    // Sub-beat camera punch-in when "backup shield" is spoken
    camScale = interpolate(frame, [fBackup, fBackup + 10], [1.0, 1.18], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    camX = -65;
  }

  const backdropScene: SceneId =
    mode === 'moistureFrost'
      ? 'moistureFrost'
      : mode === 'freezingSky'
      ? 'freezingSky'
      : mode === 'pressureRoom'
      ? 'pressureRoom'
      : mode === 'shieldCutaway'
      ? 'shieldCutaway'
      : mode === 'threePanes'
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
        {!isCabinSeated && (
          <SceneBackdrop
            scene={backdropScene}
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
            startFrame={mode === 'shieldCutaway' ? fOuter - 8 : fThree - 8}
            endFrame={mode === 'shieldCutaway' ? fDrains - 8 : fOutside - 8}
            paneFocus={
              mode === 'shieldCutaway' ? (frame >= fBackup ? 'backup' : 'outer') : 'all'
            }
            pressureStage={frame >= fForce ? 'force' : 'gauge'}
          />
        )}

                {node === 'freezingSky' && (
          <img
            src={staticFile('layers/airliner_25d.svg')}
            style={{
              position: 'absolute',
              left: 340,
              top: 630 + Math.sin(frame * 0.08) * 14,
              width: 710,
              transform: `rotate(${Math.sin(frame * 0.05) * 2.5}deg)`,
              filter: 'drop-shadow(0 24px 36px rgba(0, 0, 0, 0.55))',
            }}
          />
        )}

        {node === 'moistureFrost' && (
          <div
            style={{
              position: 'absolute',
              left: 552,
              top: 560,
              width: 396,
              height: 550,
              borderRadius: 24,
              backdropFilter: 'blur(9px)',
              WebkitBackdropFilter: 'blur(9px)',
              background: 'radial-gradient(circle at 50% 60%, rgba(224,242,254,0.35), rgba(186,230,253,0.58))',
              border: '3px solid rgba(255,255,255,0.45)',
              pointerEvents: 'none',
            }}
          />
        )}

        <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
          <CartoonCharacter
            pose={pose}
            armProgress={armProgress}
            actionStartFrame={mode === 'cabin' ? fCrack : fSubscribe}
            seated={isCabinSeated}
            facing={isViewerFacing ? 'front' : 'right'}
            x={isCabinSeated ? 335 : 95}
            y={isCabinSeated ? 665 : 655}
            scale={isCabinSeated ? 1.0 : 0.96}
          />
        </svg>
      </div>

      <WordCaptions />
      <Audio src={staticFile('audio/voice.mp3')} />
    </AbsoluteFill>
  );
};
