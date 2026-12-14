import React, { useMemo } from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';
import * as THREE from 'three';

interface Props {
  position: [number, number, number];
  turnDirection?: -1 | 0 | 1;
  actionStartFrame?: number;
  shirtColor?: string;
}

export const FlatCharacter: React.FC<Props> = ({
  position,
  turnDirection = 0,
  actionStartFrame = -999,
  shirtColor = '#2563eb',
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const breatheY = Math.sin(frame * 0.14) * 0.04;
  const idleTilt = Math.sin(frame * 0.08) * 0.035;
  const isBlinking = frame % 95 >= 91;

  const rel = frame - actionStartFrame;
  const beatOffset =
    rel >= -5 && rel < 0
      ? interpolate(rel, [-5, 0], [0, -0.18])
      : rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 11, stiffness: 180 } }) * 0.35
      : 0;

  const featureShiftX = turnDirection * 0.16;
  const shadeBrightness = turnDirection === 0 ? 1.0 : 0.88;

  const bodyCol = useMemo(
    () => new THREE.Color(shirtColor).multiplyScalar(shadeBrightness),
    [shirtColor, shadeBrightness]
  );
  const headCol = useMemo(
    () => new THREE.Color('#fcd34d').multiplyScalar(shadeBrightness),
    [shadeBrightness]
  );

  return (
    <group
      position={[position[0], position[1] + breatheY + beatOffset, position[2]]}
      rotation={[0, 0, idleTilt]}
    >
      <mesh position={[0, 0.75, 0]}>
        <planeGeometry args={[0.95, 1.3]} />
        <meshStandardMaterial color={bodyCol} roughness={0.7} />
      </mesh>
      <mesh position={[0, 1.75, 0.02]}>
        <circleGeometry args={[0.45, 32]} />
        <meshStandardMaterial color={headCol} roughness={0.6} />
      </mesh>
      <mesh position={[-0.14 + featureShiftX, 1.82, 0.04]} scale={[1, isBlinking ? 0.1 : 1, 1]}>
        <circleGeometry args={[0.055, 16]} />
        <meshBasicMaterial color="#111827" />
      </mesh>
      <mesh position={[0.14 + featureShiftX, 1.82, 0.04]} scale={[1, isBlinking ? 0.1 : 1, 1]}>
        <circleGeometry args={[0.055, 16]} />
        <meshBasicMaterial color="#111827" />
      </mesh>
      <mesh
        position={[featureShiftX, 1.62, 0.04]}
        scale={[1, 0.5 + Math.abs(Math.sin(frame * 0.55)) * 1.3, 1]}
      >
        <planeGeometry args={[0.18, 0.09]} />
        <meshBasicMaterial color="#7f1d1d" />
      </mesh>
      <mesh position={[-0.62, 0.85 + beatOffset * 1.5, 0.05]}>
        <sphereGeometry args={[0.14, 16, 16]} />
        <meshStandardMaterial color={headCol} />
      </mesh>
      <mesh position={[0.62, 0.85 + beatOffset * 1.5, 0.05]}>
        <sphereGeometry args={[0.14, 16, 16]} />
        <meshStandardMaterial color={headCol} />
      </mesh>
    </group>
  );
};
