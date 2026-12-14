import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { useThree } from '@react-three/fiber';
import { FlatCharacter, CharacterPose } from './FlatCharacter';
import { frameAtWord, TOTAL_FRAMES, WORD_TIMINGS } from '../data/tiempos';

export const WorldSet: React.FC = () => {
  const frame = useCurrentFrame();

  // Exact word-anchored milestones (adapts automatically to spoken words)
  const fGum = frameAtWord('gum', 1, 75);
  const fSucceed = frameAtWord('succeeded', 1, 145);
  const fCrack = frameAtWord('cracked', 1, 180);
  const fPinhole = frameAtWord('pinhole', 1, 250);
  const fThreePanes = frameAtWord('three', 1, 410);
  const fOutside = frameAtWord('Outside', 1, 510);
  const fPressurized = frameAtWord('pressurized', 1, 610);
  const fPass = frameAtWord('pass', 1, 780);
  const fOuter = frameAtWord('outer', 1, 880);
  const fBackup = frameAtWord('backup', 1, 980);
  const fDrains = frameAtWord('drains', 1, 1080);
  const fFrost = frameAtWord('frost', 1, 1180);
  const fTouch = frameAtWord('touch', 1, 1280);
  const fSmartest = frameAtWord('smartest', 1, 1380);
  const fSubscribe = frameAtWord('Subscribe', 1, 1480);

  // Determine which scene is active based on the spoken story (variable duration!)
  type SceneId =
    | 'cabinGumCrack'
    | 'holeMacro'
    | 'threePanes'
    | 'jetSky'
    | 'pressureGauge'
    | 'airThroughHole'
    | 'outerAndBackup'
    | 'moistureAndFrost'
    | 'cabinWarning';

  let scene: SceneId = 'cabinGumCrack';
  if (frame < fPinhole - 8) scene = 'cabinGumCrack';
  else if (frame < fThreePanes - 8) scene = 'holeMacro';
  else if (frame < fOutside - 8) scene = 'threePanes';
  else if (frame < fPressurized - 8) scene = 'jetSky';
  else if (frame < fPass - 8) scene = 'pressureGauge';
  else if (frame < fOuter - 8) scene = 'airThroughHole';
  else if (frame < fDrains - 8) scene = 'outerAndBackup';
  else if (frame < fTouch - 8) scene = 'moistureAndFrost';
  else if (frame < fSmartest - 8) scene = 'cabinWarning';
  else if (frame < fSubscribe - 8) scene = 'jetSky';
  else scene = 'cabinWarning';

  // Exact choreography for Scene 1 (Cabin Gum -> Touch -> Sudden Zoom-Out -> Glass Cracks & Expression Change)
  const armProgress = interpolate(frame, [fGum - 10, fSucceed], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const isCracked = frame >= fCrack;
  const gumStuckOnHole = frame >= fSucceed;

  let cabinPose: CharacterPose = 'lookWindow';
  if (isCracked) cabinPose = 'shockRecoil';
  else if (frame >= fGum - 15) cabinPose = 'reachGum';

  // Camera Choreography:
  // 1) Starts FULL-SIZED wide frame (0 -> fGum-15)
  // 2) Focuses/zooms in on hand & gum moving toward window hole (fGum-15 -> fSucceed)
  // 3) Sudden snap zoom-out back to full cabin frame on contact (fSucceed) so glass cracking & shocked expression shine!
  useThree(({ camera }) => {
    if (scene === 'cabinGumCrack') {
      if (frame < fGum - 15) {
        // Full-sized wide cabin frame
        camera.position.set(0.15 + Math.sin(frame * 0.02) * 0.12, 1.72, 4.45);
        camera.lookAt(0.55, 1.55, -0.4);
      } else if (frame < fSucceed) {
        // Punch-in focus on hand + gum moving to glass hole
        const z = interpolate(frame, [fGum - 15, fSucceed], [4.2, 2.35], { extrapolateRight: 'clamp' });
        const x = interpolate(frame, [fGum - 15, fSucceed], [0.35, 0.85], { extrapolateRight: 'clamp' });
        camera.position.set(x, 1.48, z);
        camera.lookAt(0.95, 1.32, -0.75);
      } else {
        // Sudden zoom-out to full frame as glass cracks & character reacts!
        const postCrackZoom = interpolate(frame, [fSucceed, fSucceed + 5, fPinhole - 8], [2.4, 4.4, 4.15], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        });
        camera.position.set(0.25, 1.7, postCrackZoom);
        camera.lookAt(0.6, 1.55, -0.4);
      }
    } else if (scene === 'holeMacro') {
      const z = interpolate(frame, [fPinhole - 8, fThreePanes - 8], [3.4, 1.9], { extrapolateRight: 'clamp' });
      camera.position.set(1.12, 1.2, z);
      camera.lookAt(1.15, 1.18, -0.92);
    } else if (scene === 'threePanes') {
      const orbit = interpolate(frame, [fThreePanes - 8, fOutside - 8], [-0.45, 0.45]);
      camera.position.set(Math.sin(orbit) * 4.3, 1.85, Math.cos(orbit) * 4.3);
      camera.lookAt(0, 1.5, 0);
    } else if (scene === 'jetSky') {
      camera.position.set(-0.5 + Math.sin(frame * 0.02) * 0.4, 1.95, 4.5);
      camera.lookAt(0, 1.55, 0);
    } else if (scene === 'pressureGauge') {
      const z = interpolate(frame, [fPressurized - 8, fPass - 8], [4.1, 2.55]);
      camera.position.set(0.35, 1.7, z);
      camera.lookAt(0.5, 1.7, -0.4);
    } else if (scene === 'airThroughHole') {
      const z = interpolate(frame, [fPass - 8, fOuter - 8], [3.6, 2.2]);
      camera.position.set(0.95, 1.15, z);
      camera.lookAt(1.05, 0.98, 0);
    } else if (scene === 'outerAndBackup') {
      const targetX = frame >= fBackup ? 0.0 : -1.05;
      camera.position.set(targetX, 1.6, 2.75);
      camera.lookAt(targetX, 1.5, 0);
    } else if (scene === 'moistureAndFrost') {
      const targetY = frame >= fFrost ? 1.55 : 1.05;
      camera.position.set(0.25, targetY, 2.55);
      camera.lookAt(0.3, targetY - 0.1, -0.2);
    } else {
      camera.position.set(0.25, 1.72, 4.1);
      camera.lookAt(0.55, 1.55, -0.4);
    }
  });

  const isSkyScene =
    scene === 'threePanes' ||
    scene === 'jetSky' ||
    scene === 'airThroughHole' ||
    scene === 'outerAndBackup';

  const isCharacterSpeaking =
    frame >= fSubscribe && WORD_TIMINGS.some((w) => frame >= w.startFrame && frame <= w.endFrame);

  return (
    <>
      <color attach="background" args={[isSkyScene ? '#0284c7' : '#1e293b']} />
      <ambientLight intensity={0.95} />
      <directionalLight position={[5, 8, 6]} intensity={1.1} />

      {/* 15 Moving Clouds */}
      {Array.from({ length: 15 }).map((_, i) => {
        const x = ((i * 2.2 + frame * (0.045 + (i % 3) * 0.015)) % 14) - 7;
        const y = 0.5 + (i % 5) * 0.8;
        const z = -3.4 - (i % 4) * 0.65;
        return (
          <mesh key={i} position={[x, y, z]}>
            <sphereGeometry args={[0.26 + (i % 3) * 0.11, 12, 12]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
        );
      })}

      {/* CABIN INTERIOR SCENES (Gum/Crack, Hole Macro, Warning) */}
      {(scene === 'cabinGumCrack' || scene === 'holeMacro' || scene === 'cabinWarning') && (
        <group>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
            <planeGeometry args={[12, 12]} />
            <meshStandardMaterial color="#334155" />
          </mesh>
          <mesh position={[0, 2.2, -1.15]}>
            <boxGeometry args={[9, 4.6, 0.25]} />
            <meshStandardMaterial color="#e2e8f0" />
          </mesh>
          <mesh position={[0, 0.9, -1.01]}>
            <boxGeometry args={[9, 0.14, 0.05]} />
            <meshStandardMaterial color="#2563eb" />
          </mesh>
          <mesh position={[-1.2, 0.85, -0.35]}>
            <boxGeometry args={[0.85, 1.7, 0.35]} />
            <meshStandardMaterial color="#1d4ed8" />
          </mesh>

          {/* Bold-Outlined Cabin Window + Sky + Bleed Hole */}
          <mesh position={[1.15, 1.85, -0.98]}>
            <planeGeometry args={[1.54, 2.08]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          <mesh position={[1.15, 1.85, -0.96]}>
            <planeGeometry args={[1.32, 1.86]} />
            <meshBasicMaterial color="#38bdf8" />
          </mesh>
          <mesh position={[1.15, 1.15, -0.94]}>
            <circleGeometry args={[0.085, 24]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>

          {/* Chewing Gum Stuck on Bleed Hole at Contact */}
          {scene === 'cabinGumCrack' && gumStuckOnHole && (
            <group position={[1.15, 1.15, -0.92]}>
              <mesh scale={[1.25, 0.9, 1]}>
                <circleGeometry args={[0.15, 20]} />
                <meshBasicMaterial color="#0f172a" />
              </mesh>
              <mesh position={[0, 0, 0.005]} scale={[1.2, 0.85, 1]}>
                <circleGeometry args={[0.12, 20]} />
                <meshBasicMaterial color="#f472b6" />
              </mesh>
            </group>
          )}

          {/* Animated Spiderweb Cracks Spreading When "cracked" Is Spoken */}
          {scene === 'cabinGumCrack' && isCracked && (
            <group position={[1.15, 1.25, -0.9]}>
              {[
                { rot: 0.42, len: 1.45, x: 0.1, y: 0.35 },
                { rot: -0.52, len: 1.35, x: -0.15, y: 0.3 },
                { rot: 1.15, len: 0.95, x: 0.25, y: 0.15 },
                { rot: -1.25, len: 0.9, x: -0.22, y: 0.1 },
                { rot: 0.12, len: 1.55, x: 0.02, y: 0.5 },
              ].map((c, idx) => {
                const grow = interpolate(frame, [fCrack, fCrack + 8], [0.1, 1], {
                  extrapolateLeft: 'clamp',
                  extrapolateRight: 'clamp',
                });
                return (
                  <mesh key={idx} position={[c.x, c.y, 0]} rotation={[0, 0, c.rot]} scale={[1, grow, 1]}>
                    <planeGeometry args={[0.045, c.len]} />
                    <meshBasicMaterial color="#ffffff" />
                  </mesh>
                );
              })}
            </group>
          )}

          {/* Warning Triangle on Final Cabin Scene */}
          {scene === 'cabinWarning' && frame < fSubscribe - 8 && (
            <group position={[1.15, 1.55, -0.78]}>
              <mesh>
                <circleGeometry args={[0.45, 3]} />
                <meshBasicMaterial color="#0f172a" />
              </mesh>
              <mesh position={[0, 0, 0.005]}>
                <circleGeometry args={[0.38, 3]} />
                <meshBasicMaterial color="#ef4444" />
              </mesh>
              <mesh position={[0, 0.04, 0.01]}>
                <planeGeometry args={[0.07, 0.24]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
              <mesh position={[0, -0.16, 0.01]}>
                <circleGeometry args={[0.045, 12]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
            </group>
          )}

          <FlatCharacter
            position={[0.18, 0, -0.15]}
            turnDirection={1}
            actionStartFrame={scene === 'cabinGumCrack' ? fCrack : fTouch}
            pose={
              scene === 'holeMacro'
                ? 'inspectGlass'
                : scene === 'cabinWarning'
                ? frame >= fSubscribe - 8
                  ? 'thumbsUp'
                  : 'shockRecoil'
                : cabinPose
            }
            armProgress={armProgress}
            isSpeaking={isCharacterSpeaking}
            shirtColor="#ef4444"
          />
        </group>
      )}

      {/* 3-PANE EXPLODED WINDOW & AIR FLOW & BACKUP SHIELD */}
      {(scene === 'threePanes' || scene === 'airThroughHole' || scene === 'outerAndBackup') && (
        <group position={[0, 1.5, 0]}>
          <mesh position={[-1.05, 0, 0]}>
            <boxGeometry args={[0.18, 2.35, 1.65]} />
            <meshStandardMaterial color="#38bdf8" transparent opacity={0.82} />
          </mesh>
          <mesh position={[0, 0, 0]}>
            <boxGeometry args={[0.12, 2.35, 1.65]} />
            <meshStandardMaterial
              color={frame >= fBackup && scene === 'outerAndBackup' ? '#22d3ee' : '#7dd3fc'}
              transparent
              opacity={frame >= fBackup && scene === 'outerAndBackup' ? 0.92 : 0.65}
            />
          </mesh>
          <mesh position={[1.05, 0, 0]}>
            <boxGeometry args={[0.09, 2.35, 1.65]} />
            <meshStandardMaterial color="#bae6fd" transparent opacity={0.62} />
          </mesh>
          <mesh position={[1.1, -0.55, 0]} rotation={[0, Math.PI / 2, 0]}>
            <circleGeometry args={[0.15, 24]} />
            <meshBasicMaterial color="#ef4444" />
          </mesh>
          {[0, 1, 2].map((p) => {
            const px = 1.45 - ((frame * 0.045 + p * 0.5) % 1.45);
            return (
              <mesh key={p} position={[px, -0.55, 0.15]}>
                <sphereGeometry args={[0.075, 12, 12]} />
                <meshBasicMaterial color="#fde047" />
              </mesh>
            );
          })}
          <FlatCharacter
            position={[-1.85, -1.5, 0.75]}
            turnDirection={1}
            actionStartFrame={fThreePanes}
            pose={scene === 'airThroughHole' ? 'inspectGlass' : 'pointDiagram'}
            isSpeaking={false}
            shirtColor="#2563eb"
          />
        </group>
      )}

      {/* EXTERIOR AIRLINER IN CLOUDS */}
      {scene === 'jetSky' && (
        <group position={[0, 1.55, 0]} rotation={[0.08, -0.25, Math.sin(frame * 0.04) * 0.04]}>
          <mesh rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.62, 0.62, 3.8, 24]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
          <mesh position={[2.15, 0, 0]} rotation={[0, 0, -Math.PI / 2]}>
            <coneGeometry args={[0.62, 0.9, 24]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
          <mesh position={[-1.75, 0.75, 0]} rotation={[0, 0, 0.35]}>
            <boxGeometry args={[0.7, 1.1, 0.1]} />
            <meshStandardMaterial color="#dc2626" />
          </mesh>
          <mesh position={[1.95, 0.25, 0.42]}>
            <boxGeometry args={[0.45, 0.22, 0.35]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          <mesh position={[0.1, -0.1, 1.15]} rotation={[0.05, 0.35, 0]}>
            <boxGeometry args={[1.1, 0.08, 2.4]} />
            <meshStandardMaterial color="#cbd5e1" />
          </mesh>
          <mesh position={[0.3, -0.25, 1.1]} rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.2, 0.2, 0.75, 16]} />
            <meshStandardMaterial color="#475569" />
          </mesh>
        </group>
      )}

      {/* CABIN PRESSURE GAUGE */}
      {scene === 'pressureGauge' && (
        <group position={[0, 1.5, 0]}>
          <mesh position={[0.55, 0.25, -0.41]}>
            <circleGeometry args={[0.94, 32]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          <mesh position={[0.55, 0.25, -0.4]}>
            <circleGeometry args={[0.84, 32]} />
            <meshBasicMaterial color="#f8fafc" />
          </mesh>
          <mesh position={[0.55, 0.25, -0.39]} rotation={[0, 0, -0.4]}>
            <ringGeometry args={[0.55, 0.78, 16, 1, 0, 1.3]} />
            <meshBasicMaterial color="#ef4444" />
          </mesh>
          <group position={[0.55, 0.25, -0.38]} rotation={[0, 0, -0.3 + Math.sin(frame * 0.22) * 0.48]}>
            <mesh position={[0, 0.28, 0]}>
              <planeGeometry args={[0.055, 0.56]} />
              <meshBasicMaterial color="#0f172a" />
            </mesh>
          </group>
          <FlatCharacter
            position={[-0.85, -1.5, 0.3]}
            turnDirection={1}
            actionStartFrame={fPressurized}
            pose="sweatPanic"
            isSpeaking={false}
            shirtColor="#ef4444"
          />
        </group>
      )}

      {/* MOISTURE DRAIN & FROST FREEZE */}
      {scene === 'moistureAndFrost' && (
        <group position={[0, 1.5, 0]}>
          <mesh position={[0.35, 0, -0.3]}>
            <planeGeometry args={[2.3, 2.8]} />
            <meshStandardMaterial color="#0284c7" />
          </mesh>
          <mesh position={[0.35, -0.75, -0.28]}>
            <circleGeometry args={[0.14, 24]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          {frame < fFrost &&
            [0, 1, 2].map((d) => {
              const dropY = 0.1 - ((frame * 0.06 + d * 0.45) % 1.35);
              return (
                <mesh key={d} position={[0.35, dropY, -0.2]}>
                  <sphereGeometry args={[0.095, 12, 12]} />
                  <meshBasicMaterial color="#bae6fd" />
                </mesh>
              );
            })}
          {frame >= fFrost &&
            Array.from({ length: 12 }).map((_, fIdx) => {
              const grow = interpolate(frame, [fFrost, fFrost + 15], [0.1, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              });
              return (
                <mesh
                  key={fIdx}
                  position={[-0.25 + (fIdx % 4) * 0.38, -0.7 + Math.floor(fIdx / 4) * 0.65, -0.22]}
                  scale={[grow, grow, grow]}
                  rotation={[0, 0, fIdx * 0.6]}
                >
                  <octahedronGeometry args={[0.2, 0]} />
                  <meshBasicMaterial color="#e0f2fe" />
                </mesh>
              );
            })}
          <FlatCharacter
            position={[-1.1, -1.5, 0.45]}
            turnDirection={1}
            actionStartFrame={fFrost}
            pose={frame >= fFrost ? 'shiverCold' : 'inspectGlass'}
            isSpeaking={false}
            shirtColor="#10b981"
          />
        </group>
      )}
    </>
  );
};
