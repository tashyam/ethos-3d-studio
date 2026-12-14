import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { ThreeCanvas } from '@remotion/three';

interface Props {
  width: number;
  height: number;
  mode: 'threePanes' | 'jetAltitude';
  startFrame: number;
  endFrame: number;
  highlightBackup: boolean;
}

const ExplodedPanesMesh: React.FC<{ startFrame: number; endFrame: number; highlightBackup: boolean }> = ({
  startFrame,
  endFrame,
  highlightBackup,
}) => {
  const frame = useCurrentFrame();
  const rotY = interpolate(frame, [startFrame, endFrame], [-0.45, 0.45], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const spread = interpolate(frame, [startFrame, startFrame + 18], [0.25, 1.05], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <group position={[0.78, 0.22, 0]} rotation={[0.14, rotY, 0]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[4, 6, 5]} intensity={1.25} />

      {/* Outer Pane */}
      <mesh position={[-spread, 0, 0]}>
        <boxGeometry args={[0.18, 2.25, 1.55]} />
        <meshStandardMaterial color="#38bdf8" transparent opacity={0.85} />
      </mesh>

      {/* Middle Backup Shield Pane */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.12, 2.25, 1.55]} />
        <meshStandardMaterial
          color={highlightBackup ? '#22d3ee' : '#7dd3fc'}
          transparent
          opacity={highlightBackup ? 0.95 : 0.7}
        />
      </mesh>

      {/* Inner Pane + Bleed Hole */}
      <mesh position={[spread, 0, 0]}>
        <boxGeometry args={[0.09, 2.25, 1.55]} />
        <meshStandardMaterial color="#e0f2fe" transparent opacity={0.65} />
      </mesh>
      <mesh position={[spread + 0.06, -0.55, 0]} rotation={[0, Math.PI / 2, 0]}>
        <circleGeometry args={[0.16, 24]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>

      {/* Airflow Particles Passing Through Bleed Hole */}
      {[0, 1, 2].map((idx) => {
        const px = spread + 0.45 - ((frame * 0.05 + idx * 0.52) % (spread + 0.5));
        return (
          <mesh key={idx} position={[px, -0.55, 0.14]}>
            <sphereGeometry args={[0.08, 14, 14]} />
            <meshBasicMaterial color="#fde047" />
          </mesh>
        );
      })}
    </group>
  );
};

const AirlinerMesh: React.FC = () => {
  const frame = useCurrentFrame();
  const bank = Math.sin(frame * 0.05) * 0.08;

  return (
    <group position={[0.72, 0.25, 0]} rotation={[0.12, -0.45 + Math.sin(frame * 0.03) * 0.2, bank]}>
      <ambientLight intensity={1.1} />
      <directionalLight position={[4, 8, 5]} intensity={1.3} />

      {/* Fuselage + Nose + Tail */}
      <mesh rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.48, 0.48, 3.1, 24]} />
        <meshStandardMaterial color="#f8fafc" />
      </mesh>
      <mesh position={[1.85, 0, 0]} rotation={[0, 0, -Math.PI / 2]}>
        <coneGeometry args={[0.48, 0.72, 24]} />
        <meshStandardMaterial color="#f8fafc" />
      </mesh>
      <mesh position={[-1.4, 0.62, 0]} rotation={[0, 0, 0.35]}>
        <boxGeometry args={[0.58, 0.92, 0.08]} />
        <meshStandardMaterial color="#ef4444" />
      </mesh>
      {/* Cockpit Windshield */}
      <mesh position={[1.65, 0.2, 0.32]}>
        <boxGeometry args={[0.38, 0.18, 0.28]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>
      {/* Swept Wings & Engine */}
      <mesh position={[0.1, -0.08, 0.95]} rotation={[0.05, 0.35, 0]}>
        <boxGeometry args={[0.92, 0.07, 2.05]} />
        <meshStandardMaterial color="#cbd5e1" />
      </mesh>
      <mesh position={[0.25, -0.22, 0.9]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.17, 0.17, 0.65, 16]} />
        <meshStandardMaterial color="#475569" />
      </mesh>

      {/* Outward Cabin Pressure Arrows */}
      {[-0.6, 0.2, 1.0].map((ax, i) => {
        const pulse = Math.sin(frame * 0.25 + i) * 0.18;
        return (
          <mesh key={i} position={[ax, 0.75 + pulse, 0.35]}>
            <coneGeometry args={[0.15, 0.38, 12]} />
            <meshBasicMaterial color="#ef4444" />
          </mesh>
        );
      })}
    </group>
  );
};

export const ThreeHeroProp: React.FC<Props> = ({
  width,
  height,
  mode,
  startFrame,
  endFrame,
  highlightBackup,
}) => {
  return (
    <ThreeCanvas
      width={width}
      height={height}
      gl={{ alpha: true }}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    >
      {mode === 'threePanes' ? (
        <ExplodedPanesMesh startFrame={startFrame} endFrame={endFrame} highlightBackup={highlightBackup} />
      ) : (
        <AirlinerMesh />
      )}
    </ThreeCanvas>
  );
};
