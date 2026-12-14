import React from 'react';
import { useCurrentFrame } from 'remotion';
import { useThree } from '@react-three/fiber';
import { FlatCharacter } from './FlatCharacter';
import scriptRows from '../data/script.json';
import { frameAtWord } from '../data/tiempos';

export const WorldSet: React.FC = () => {
  const frame = useCurrentFrame();
  useThree(({ camera }) => {
    const angle = Math.sin(frame * 0.015) * 0.28;
    const zoom = 5.2 + Math.cos(frame * 0.02) * 0.65;
    camera.position.set(Math.sin(angle) * zoom, 1.9 + Math.sin(frame * 0.01) * 0.25, Math.cos(angle) * zoom);
    camera.lookAt(0, 1.4, 0);
  });

  const activeGagFrame = scriptRows.reduce((latest, row) => {
    const f = frameAtWord(row.gagWord, 1, -999);
    return f <= frame && f > latest ? f : latest;
  }, -999);

  return (
    <>
      <color attach="background" args={['#0f172a']} />
      <ambientLight intensity={0.65} />
      <directionalLight position={[4, 7, 5]} intensity={1.1} />

      {/* 3D Cabin Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[14, 14]} />
        <meshStandardMaterial color="#1e293b" />
      </mesh>

      {/* 3D Airplane Cabin Wall & Window Frame (Z = -1.2 for head safety clearance) */}
      <mesh position={[0, 2.2, -1.2]}>
        <boxGeometry args={[8, 4.4, 0.3]} />
        <meshStandardMaterial color="#334155" />
      </mesh>

      {/* Glowing Sky Window + Bleed Hole */}
      <mesh position={[1.4, 2.1, -1.02]}>
        <planeGeometry args={[1.3, 1.8]} />
        <meshBasicMaterial color="#38bdf8" />
      </mesh>
      <mesh position={[1.4, 1.35, -1.0]}>
        <circleGeometry args={[0.06, 16]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>

      {/* 15 Moving Background Clouds & Particles */}
      {Array.from({ length: 15 }).map((_, i) => {
        const x = ((i * 1.7 + frame * (0.02 + (i % 3) * 0.01)) % 10) - 5;
        const y = 0.6 + (i % 5) * 0.7;
        const z = -2.5 - (i % 4) * 0.6;
        return (
          <mesh key={i} position={[x, y, z]}>
            <sphereGeometry args={[0.18 + (i % 3) * 0.08, 12, 12]} />
            <meshStandardMaterial color="#94a3b8" />
          </mesh>
        );
      })}

      {/* Hero Character Trying to Plug the Hole */}
      <FlatCharacter
        position={[0.45, 0, 0]}
        turnDirection={1}
        actionStartFrame={activeGagFrame}
        shirtColor="#ef4444"
      />
      {/* Companion Character */}
      <FlatCharacter
        position={[-1.1, 0, 0.2]}
        turnDirection={-1}
        actionStartFrame={activeGagFrame + 6}
        shirtColor="#3b82f6"
      />
    </>
  );
};
