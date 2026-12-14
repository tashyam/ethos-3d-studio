import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { ThreeCanvas } from '@remotion/three';

interface Props {
  width: number;
  height: number;
  startFrame: number;
  endFrame: number;
}

const ExplodedPanesMesh: React.FC<{ startFrame: number; endFrame: number }> = ({
  startFrame,
  endFrame,
}) => {
  const frame = useCurrentFrame();
  const rotY = interpolate(frame, [startFrame, endFrame], [-0.55, 0.55], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const spread = interpolate(frame, [startFrame, startFrame + 18], [0.2, 1.15], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <group position={[0.35, 0.25, 0]} rotation={[0.14, rotY, 0]}>
      <ambientLight intensity={1.1} />
      <directionalLight position={[4, 6, 5]} intensity={1.2} />

      {/* Outer Thick Structural Glass Pane */}
      <mesh position={[-spread, 0, 0]}>
        <boxGeometry args={[0.18, 2.3, 1.65]} />
        <meshStandardMaterial color="#38bdf8" transparent opacity={0.82} />
      </mesh>

      {/* Middle Backup Shield Pane */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.12, 2.3, 1.65]} />
        <meshStandardMaterial color="#7dd3fc" transparent opacity={0.68} />
      </mesh>

      {/* Inner Cabin Pane + Red-Ringed Bleed Hole */}
      <mesh position={[spread, 0, 0]}>
        <boxGeometry args={[0.09, 2.3, 1.65]} />
        <meshStandardMaterial color="#e0f2fe" transparent opacity={0.62} />
      </mesh>
      <mesh position={[spread + 0.06, -0.58, 0]} rotation={[0, Math.PI / 2, 0]}>
        <circleGeometry args={[0.16, 24]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>

      {/* Animated Airflow Particles Passing Through Bleed Hole */}
      {[0, 1, 2].map((idx) => {
        const px = spread + 0.5 - ((frame * 0.05 + idx * 0.55) % (spread + 0.55));
        return (
          <mesh key={idx} position={[px, -0.58, 0.14]}>
            <sphereGeometry args={[0.08, 14, 14]} />
            <meshBasicMaterial color="#fde047" />
          </mesh>
        );
      })}
    </group>
  );
};

export const ThreeHeroProp: React.FC<Props> = ({ width, height, startFrame, endFrame }) => {
  return (
    <ThreeCanvas
      width={width}
      height={height}
      gl={{ alpha: true }}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    >
      <ExplodedPanesMesh startFrame={startFrame} endFrame={endFrame} />
    </ThreeCanvas>
  );
};
