import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { useThree } from '@react-three/fiber';
import { FlatCharacter, CharacterPose } from './FlatCharacter';
import { frameAtWord, TOTAL_FRAMES } from '../data/tiempos';

export const WorldSet: React.FC = () => {
  const frame = useCurrentFrame();

  const fGum = frameAtWord('gum', 1, 75);
  const fTouched = frameAtWord('touched', 1, 145);
  const fCrack = frameAtWord('cracked', 1, 175);
  const fPinhole = frameAtWord('pinhole', 1, 270);
  const fThree = frameAtWord('three', 1, 410);

  type SceneMode = 'cabinSequence' | 'holeMacro' | 'threePanes';
  let mode: SceneMode = 'cabinSequence';
  if (frame < fPinhole - 10) mode = 'cabinSequence';
  else if (frame < fThree - 12) mode = 'holeMacro';
  else mode = 'threePanes';

  const armProgress = interpolate(frame, [fGum - 12, fTouched], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const isCracked = frame >= fCrack;
  const gumAttached = frame >= fTouched;

  let pose: CharacterPose = 'lookWindow';
  if (mode === 'holeMacro') pose = 'inspectGlass';
  else if (isCracked) pose = 'shockRecoil';
  else if (frame >= fGum - 15) pose = 'reachGum';

  // Camera Choreography:
  // 1. Starts FULL-SIZED wide angled 3D cabin shot (0 -> fGum-15)
  // 2. Smoothly punches in onto hand + gum moving toward window hole (fGum-15 -> fTouched)
  // 3. Sudden snap zoom-out to full cabin frame on contact (fTouched) as glass cracks & character recoils!
  useThree(({ camera }) => {
    if (mode === 'cabinSequence') {
      if (frame < fGum - 15) {
        camera.position.set(-0.65 + Math.sin(frame * 0.02) * 0.15, 1.85, 4.75);
        camera.lookAt(0.35, 1.5, -0.3);
      } else if (frame < fTouched) {
        const z = interpolate(frame, [fGum - 15, fTouched], [4.4, 2.35], { extrapolateRight: 'clamp' });
        const x = interpolate(frame, [fGum - 15, fTouched], [-0.4, 0.72], { extrapolateRight: 'clamp' });
        camera.position.set(x, 1.52, z);
        camera.lookAt(0.88, 1.38, -0.7);
      } else {
        // Sudden zoom-out to full scene so glass cracks + shocked reaction land together
        const z = interpolate(frame, [fTouched, fTouched + 4, fPinhole - 10], [2.4, 4.65, 4.35], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        });
        camera.position.set(-0.55, 1.82, z);
        camera.lookAt(0.35, 1.5, -0.3);
      }
    } else if (mode === 'holeMacro') {
      const z = interpolate(frame, [fPinhole - 10, fThree - 12], [3.3, 1.85], { extrapolateRight: 'clamp' });
      camera.position.set(0.85, 1.25, z);
      camera.lookAt(1.05, 1.22, -0.92);
    } else {
      const orbit = interpolate(frame, [fThree - 12, TOTAL_FRAMES], [-0.42, 0.42]);
      camera.position.set(Math.sin(orbit) * 4.4, 1.85, Math.cos(orbit) * 4.4);
      camera.lookAt(0, 1.5, 0);
    }
  });

  return (
    <>
      <color attach="background" args={[mode === 'threePanes' ? '#0284c7' : '#0f172a']} />
      <ambientLight intensity={0.85} />
      <directionalLight position={[4, 8, 6]} intensity={1.25} />
      <pointLight position={[1.2, 2.0, -0.5]} intensity={0.9} color="#7dd3fc" />

      {/* Volumetric Sky & Drifting Clouds Outside the Window */}
      {Array.from({ length: 16 }).map((_, i) => {
        const x = ((i * 2.1 + frame * (0.045 + (i % 3) * 0.015)) % 14) - 7;
        const y = 0.6 + (i % 5) * 0.75;
        const z = -3.6 - (i % 4) * 0.65;
        return (
          <mesh key={i} position={[x, y, z]}>
            <sphereGeometry args={[0.3 + (i % 3) * 0.12, 14, 14]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
        );
      })}

      {/* TRUE 3D AIRLINER CABIN INTERIOR */}
      {(mode === 'cabinSequence' || mode === 'holeMacro') && (
        <group>
          {/* Cabin Carpet Floor + Aisle Lighting Strip */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
            <planeGeometry args={[12, 14]} />
            <meshStandardMaterial color="#1e293b" roughness={0.85} />
          </mesh>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-1.45, 0.01, 0]}>
            <planeGeometry args={[0.12, 14]} />
            <meshBasicMaterial color="#38bdf8" />
          </mesh>

          {/* Angled 3D Fuselage Wall & Structural Ribs */}
          <mesh position={[0.4, 2.2, -1.25]} rotation={[0, -0.08, 0]}>
            <boxGeometry args={[10, 4.8, 0.25]} />
            <meshStandardMaterial color="#e2e8f0" roughness={0.5} />
          </mesh>
          {[-2.2, -0.3, 2.4].map((rx, idx) => (
            <mesh key={idx} position={[rx, 2.2, -1.08]}>
              <boxGeometry args={[0.24, 4.6, 0.16]} />
              <meshStandardMaterial color="#cbd5e1" />
            </mesh>
          ))}

          {/* Overhead Luggage Bin */}
          <mesh position={[0.1, 3.35, -0.65]} rotation={[0.35, 0, 0]}>
            <boxGeometry args={[9, 0.75, 1.1]} />
            <meshStandardMaterial color="#f1f5f9" />
          </mesh>

          {/* 3D Passenger Seat (Cushion, Backrest, Headrest, Armrest) */}
          <group position={[-0.15, 0, -0.25]}>
            {/* Seat Cushion */}
            <mesh position={[0.1, 0.55, 0.15]}>
              <boxGeometry args={[1.05, 0.24, 0.95]} />
              <meshStandardMaterial color="#1d4ed8" />
            </mesh>
            {/* Seat Backrest */}
            <mesh position={[-0.38, 1.25, 0.15]} rotation={[0, 0, 0.12]}>
              <boxGeometry args={[0.28, 1.45, 0.92]} />
              <meshStandardMaterial color="#1e40af" />
            </mesh>
            {/* Headrest Pillow */}
            <mesh position={[-0.44, 2.02, 0.15]} rotation={[0, 0, 0.12]}>
              <boxGeometry args={[0.3, 0.36, 0.65]} />
              <meshStandardMaterial color="#3b82f6" />
            </mesh>
            {/* Armrest */}
            <mesh position={[0.15, 0.85, 0.62]}>
              <boxGeometry args={[0.85, 0.12, 0.14]} />
              <meshStandardMaterial color="#0f172a" />
            </mesh>
          </group>

          {/* Foreground Seat Back on Far Left for 3D Depth */}
          <mesh position={[-1.95, 1.15, 0.85]} rotation={[0, 0.15, 0.1]}>
            <boxGeometry args={[0.32, 1.9, 1.1]} />
            <meshStandardMaterial color="#1e3a8a" />
          </mesh>

          {/* Recessed 3D Airplane Window Frame + Sky Glass + Bleed Hole */}
          <group position={[1.12, 1.82, -1.06]}>
            {/* Dark Rubber Seal */}
            <mesh>
              <boxGeometry args={[1.45, 1.95, 0.08]} />
              <meshStandardMaterial color="#1e293b" />
            </mesh>
            {/* Inner Bezel */}
            <mesh position={[0, 0, 0.03]}>
              <boxGeometry args={[1.28, 1.78, 0.06]} />
              <meshStandardMaterial color="#f8fafc" />
            </mesh>
            {/* Sky Glass */}
            <mesh position={[0, 0, 0.065]}>
              <planeGeometry args={[1.14, 1.64]} />
              <meshBasicMaterial color="#38bdf8" />
            </mesh>
            {/* Sun Glint */}
            <mesh position={[-0.25, 0.45, 0.07]} rotation={[0, 0, 0.4]}>
              <planeGeometry args={[0.18, 0.7]} />
              <meshBasicMaterial color="#bae6fd" transparent opacity={0.45} />
            </mesh>
            {/* Bleed Hole */}
            <mesh position={[0, -0.62, 0.075]}>
              <circleGeometry args={[0.075, 24]} />
              <meshBasicMaterial color="#090d16" />
            </mesh>

            {/* Chewing Gum Pressed Onto Bleed Hole */}
            {gumAttached && (
              <group position={[0, -0.62, 0.09]}>
                <mesh scale={[1.25, 0.9, 1]}>
                  <circleGeometry args={[0.15, 20]} />
                  <meshBasicMaterial color="#090d16" />
                </mesh>
                <mesh position={[0, 0, 0.005]} scale={[1.2, 0.85, 1]}>
                  <circleGeometry args={[0.115, 20]} />
                  <meshBasicMaterial color="#f472b6" />
                </mesh>
              </group>
            )}

            {/* Realistic Spiderweb Cracks Spreading From the Gum */}
            {isCracked && (
              <group position={[0, -0.52, 0.085]}>
                {[
                  { rot: 0.38, len: 1.35, x: 0.14, y: 0.42 },
                  { rot: -0.46, len: 1.25, x: -0.16, y: 0.38 },
                  { rot: 0.95, len: 0.85, x: 0.28, y: 0.18 },
                  { rot: -1.05, len: 0.82, x: -0.26, y: 0.15 },
                  { rot: 0.08, len: 1.45, x: 0.02, y: 0.55 },
                  { rot: 1.45, len: 0.65, x: 0.22, y: -0.02 },
                ].map((c, idx) => {
                  const grow = interpolate(frame, [fCrack, fCrack + 7], [0.1, 1], {
                    extrapolateLeft: 'clamp',
                    extrapolateRight: 'clamp',
                  });
                  return (
                    <mesh key={idx} position={[c.x, c.y, 0]} rotation={[0, 0, c.rot]} scale={[1, grow, 1]}>
                      <planeGeometry args={[0.032, c.len]} />
                      <meshBasicMaterial color="#ffffff" />
                    </mesh>
                  );
                })}
              </group>
            )}
          </group>

          {/* Complete Seated Character in Seat */}
          <FlatCharacter
            position={[-0.08, 0.05, 0.12]}
            turnDirection={1}
            actionStartFrame={fCrack}
            pose={pose}
            armProgress={armProgress}
            seated={true}
            shirtColor="#dc2626"
          />
        </group>
      )}

      {/* 3-PANE EXPLODED WINDOW REVEAL */}
      {mode === 'threePanes' && (
        <group position={[0, 1.5, 0]}>
          <mesh position={[-1.05, 0, 0]}>
            <boxGeometry args={[0.18, 2.35, 1.65]} />
            <meshStandardMaterial color="#38bdf8" transparent opacity={0.82} />
          </mesh>
          <mesh position={[0, 0, 0]}>
            <boxGeometry args={[0.12, 2.35, 1.65]} />
            <meshStandardMaterial color="#7dd3fc" transparent opacity={0.68} />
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
            position={[-1.75, -1.5, 0.75]}
            turnDirection={1}
            actionStartFrame={fThree}
            pose="pointDiagram"
            seated={false}
            shirtColor="#2563eb"
          />
        </group>
      )}
    </>
  );
};
