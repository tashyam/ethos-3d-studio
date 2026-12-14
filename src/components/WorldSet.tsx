import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { useThree } from '@react-three/fiber';
import { FlatCharacter, EmotionType } from './FlatCharacter';
import scriptRows from '../data/script.json';
import { frameAtWord, TOTAL_FRAMES } from '../data/tiempos';

export const WorldSet: React.FC = () => {
  const frame = useCurrentFrame();
  const progress = frame / Math.max(TOTAL_FRAMES, 1);

  // Determine active script row and gag trigger
  let activeRow = scriptRows[0];
  let activeGagFrame = 0;
  for (const row of scriptRows) {
    const f = frameAtWord(row.gagWord, 1, -1);
    if (f !== -1 && f <= frame) {
      activeRow = row;
      activeGagFrame = f;
    }
  }

  // 5 Distinct Visual Scenes matching the story even with sound OFF
  // Scene 1: 0-15% (Gum hook + window crack)
  // Scene 2: 15-35% (3-Pane Glass Cutaway Diagram)
  // Scene 3: 35-68% (Exterior Airplane + Cabin Pressure Arrows + Backup Shield)
  // Scene 4: 68-85% (Moisture Drain vs Frost Freezing)
  // Scene 5: 85-100% (Cabin Warning Sign & Payoff)
  const sceneIndex =
    progress < 0.15 ? 1 : progress < 0.35 ? 2 : progress < 0.68 ? 3 : progress < 0.85 ? 4 : 5;

  // Dynamic camera movement per scene (always moving smoothly)
  useThree(({ camera }) => {
    if (sceneIndex === 1) {
      const zoom = interpolate(progress, [0, 0.15], [4.1, 3.2]);
      camera.position.set(0.35 + Math.sin(frame * 0.03) * 0.15, 1.65, zoom);
      camera.lookAt(0.65, 1.55, -0.4);
    } else if (sceneIndex === 2) {
      const orbit = Math.sin(frame * 0.025) * 0.75;
      camera.position.set(Math.sin(orbit) * 4.4, 1.9, Math.cos(orbit) * 4.4);
      camera.lookAt(0, 1.5, 0);
    } else if (sceneIndex === 3) {
      camera.position.set(-0.4 + Math.sin(frame * 0.02) * 0.4, 2.0 + Math.cos(frame * 0.02) * 0.2, 5.2);
      camera.lookAt(0, 1.5, 0);
    } else if (sceneIndex === 4) {
      const push = interpolate(progress, [0.68, 0.85], [4.2, 3.3]);
      camera.position.set(Math.sin(frame * 0.03) * 0.2, 1.6, push);
      camera.lookAt(0, 1.5, 0);
    } else {
      camera.position.set(Math.sin(frame * 0.025) * 0.35, 1.75, 4.3);
      camera.lookAt(0, 1.55, 0);
    }
  });

  const crackFrame = frameAtWord('cracked', 1, 90);
  const showCracks = frame >= crackFrame;

  return (
    <>
      <color attach="background" args={[sceneIndex === 3 || sceneIndex === 2 ? '#0284c7' : '#1e293b']} />
      <ambientLight intensity={0.85} />
      <directionalLight position={[4, 8, 6]} intensity={1.2} />

      {/* 15 Moving Sky Clouds Visible in Background */}
      {Array.from({ length: 15 }).map((_, i) => {
        const x = ((i * 2.1 + frame * (0.04 + (i % 3) * 0.015)) % 14) - 7;
        const y = 0.4 + (i % 5) * 0.85;
        const z = -3.2 - (i % 4) * 0.7;
        return (
          <mesh key={i} position={[x, y, z]}>
            <sphereGeometry args={[0.28 + (i % 3) * 0.12, 12, 12]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
        );
      })}

      {/* SCENE 1 & SCENE 5: AIRPLANE CABIN INTERIOR + WINDOW + CHEWING GUM */}
      {(sceneIndex === 1 || sceneIndex === 5) && (
        <group>
          {/* Bright Cabin Floor & Wall */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
            <planeGeometry args={[12, 12]} />
            <meshStandardMaterial color="#334155" />
          </mesh>
          <mesh position={[0, 2.2, -1.1]}>
            <boxGeometry args={[9, 4.6, 0.25]} />
            <meshStandardMaterial color="#cbd5e1" />
          </mesh>

          {/* Cabin Window Frame & Bright Sky Glass */}
          <mesh position={[1.15, 1.85, -0.95]}>
            <planeGeometry args={[1.45, 2.0]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          <mesh position={[1.15, 1.85, -0.93]}>
            <planeGeometry args={[1.25, 1.8]} />
            <meshBasicMaterial color="#38bdf8" />
          </mesh>

          {/* The Famous Bleed Hole */}
          <mesh position={[1.15, 1.15, -0.91]}>
            <circleGeometry args={[0.075, 20]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>

          {/* Spiderweb Glass Cracks when "cracked" is spoken */}
          {showCracks && sceneIndex === 1 && (
            <group position={[1.15, 1.35, -0.9]}>
              <mesh rotation={[0, 0, 0.5]}>
                <planeGeometry args={[0.04, 1.3]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
              <mesh rotation={[0, 0, -0.6]}>
                <planeGeometry args={[0.04, 1.2]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
              <mesh rotation={[0, 0, 1.3]}>
                <planeGeometry args={[0.03, 0.9]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
            </group>
          )}

          {/* Scene 5 Red Warning Sign over the hole */}
          {sceneIndex === 5 && (
            <group position={[1.15, 1.55, -0.75]} scale={[1 + Math.sin(frame * 0.25) * 0.08, 1 + Math.sin(frame * 0.25) * 0.08, 1]}>
              <mesh>
                <circleGeometry args={[0.42, 3]} />
                <meshBasicMaterial color="#ef4444" />
              </mesh>
              <mesh position={[0, 0.03, 0.01]}>
                <planeGeometry args={[0.07, 0.28]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
              <mesh position={[0, -0.18, 0.01]}>
                <circleGeometry args={[0.045, 12]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
            </group>
          )}

          {/* Passenger Character */}
          <FlatCharacter
            position={[0.25, 0, -0.15]}
            turnDirection={1}
            actionStartFrame={activeGagFrame}
            emotion={(sceneIndex === 1 ? 'panic' : 'nod') as EmotionType}
            shirtColor="#ef4444"
            holdingGum={sceneIndex === 1}
            reachTarget={sceneIndex === 1 ? [1.15, 1.15] : undefined}
          />
        </group>
      )}

      {/* SCENE 2: 3-PANE EXPLODED WINDOW DIAGRAM */}
      {sceneIndex === 2 && (
        <group position={[0, 1.5, 0]}>
          {/* Outer Pane (Thick) */}
          <mesh position={[-1.1, 0, 0]}>
            <boxGeometry args={[0.14, 2.3, 1.6]} />
            <meshStandardMaterial color="#38bdf8" transparent opacity={0.75} />
          </mesh>
          {/* Middle Backup Pane */}
          <mesh position={[0, 0, 0]}>
            <boxGeometry args={[0.1, 2.3, 1.6]} />
            <meshStandardMaterial color="#7dd3fc" transparent opacity={0.65} />
          </mesh>
          {/* Inner Pane with Glowing Bleed Hole */}
          <mesh position={[1.1, 0, 0]}>
            <boxGeometry args={[0.08, 2.3, 1.6]} />
            <meshStandardMaterial color="#bae6fd" transparent opacity={0.6} />
          </mesh>
          <mesh position={[1.16, -0.65, 0]} rotation={[0, Math.PI / 2, 0]}>
            <circleGeometry args={[0.14, 20]} />
            <meshBasicMaterial color="#ef4444" />
          </mesh>
          {/* Presenter Character Pointing at the 3 Panes */}
          <FlatCharacter
            position={[-1.85, -1.5, 0.7]}
            turnDirection={1}
            actionStartFrame={activeGagFrame}
            emotion="point"
            shirtColor="#2563eb"
          />
        </group>
      )}

      {/* SCENE 3: EXTERIOR AIRPLANE + CABIN PRESSURE ARROWS */}
      {sceneIndex === 3 && (
        <group position={[0, 1.5, 0]}>
          {/* Stylized 3D Airplane Fuselage */}
          <mesh rotation={[0, 0, Math.PI / 2]}>
            <cylinderGeometry args={[0.75, 0.75, 4.4, 24]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
          {/* Airplane Wing */}
          <mesh position={[0.1, -0.1, 0.9]} rotation={[0.1, 0.3, 0]}>
            <boxGeometry args={[1.3, 0.08, 2.8]} />
            <meshStandardMaterial color="#94a3b8" />
          </mesh>
          {/* Pulsing Red Cabin Pressure Arrows Pushing Outward */}
          {[-0.9, 0, 0.9].map((xPos, idx) => {
            const pulse = Math.sin(frame * 0.25 + idx) * 0.25;
            return (
              <mesh key={idx} position={[xPos, 0.95 + pulse, 0.5]}>
                <coneGeometry args={[0.18, 0.45, 12]} />
                <meshBasicMaterial color="#ef4444" />
              </mesh>
            );
          })}
          {/* Glowing Blue Backup Shield Ring */}
          <mesh position={[0, 0, 0.85]}>
            <torusGeometry args={[0.62, 0.06, 12, 32]} />
            <meshBasicMaterial color="#22d3ee" />
          </mesh>
        </group>
      )}

      {/* SCENE 4: MOISTURE DRAIN VS FROST CRYSTALS */}
      {sceneIndex === 4 && (
        <group position={[0, 1.5, 0]}>
          {/* Window Pane */}
          <mesh position={[0, 0, -0.3]}>
            <planeGeometry args={[2.6, 3.0]} />
            <meshStandardMaterial color="#0284c7" />
          </mesh>
          {/* Bleed Hole */}
          <mesh position={[0, -0.85, -0.28]}>
            <circleGeometry args={[0.14, 20]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          {/* Animated Falling Water Droplets */}
          {[0, 1, 2].map((d) => {
            const dropY = -0.2 - ((frame * 0.05 + d * 0.45) % 1.3);
            return (
              <mesh key={d} position={[0, dropY, -0.2]}>
                <sphereGeometry args={[0.09, 12, 12]} />
                <meshBasicMaterial color="#7dd3fc" />
              </mesh>
            );
          })}
          {/* Frost Crystals on Right Side */}
          {Array.from({ length: 8 }).map((_, fIdx) => (
            <mesh
              key={fIdx}
              position={[0.55 + (fIdx % 3) * 0.25, -0.6 + Math.floor(fIdx / 3) * 0.55, -0.22]}
              rotation={[0, 0, fIdx * 0.7]}
            >
              <octahedronGeometry args={[0.18, 0]} />
              <meshBasicMaterial color="#e0f2fe" />
            </mesh>
          ))}
          <FlatCharacter
            position={[-1.35, -1.5, 0.4]}
            turnDirection={1}
            actionStartFrame={activeGagFrame}
            emotion="shock"
            shirtColor="#10b981"
          />
        </group>
      )}
    </>
  );
};
