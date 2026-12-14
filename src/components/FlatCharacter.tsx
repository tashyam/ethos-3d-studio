import React, { useMemo } from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';
import * as THREE from 'three';

export type EmotionType = 'neutral' | 'panic' | 'shock' | 'point' | 'jump' | 'nod';

interface Props {
  position: [number, number, number];
  turnDirection?: -1 | 0 | 1;
  actionStartFrame?: number;
  emotion?: EmotionType;
  shirtColor?: string;
  hairColor?: string;
  holdingGum?: boolean;
  reachTarget?: [number, number];
}

export const FlatCharacter: React.FC<Props> = ({
  position,
  turnDirection = 0,
  actionStartFrame = -999,
  emotion = 'neutral',
  shirtColor = '#2563eb',
  hairColor = '#1e293b',
  holdingGum = false,
  reachTarget,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Continuous breathing & blink (Zero-Freeze Rule)
  const breatheY = Math.sin(frame * 0.14) * 0.04;
  const idleTilt = Math.sin(frame * 0.08) * 0.03;
  const isBlinking = frame % 92 >= 88;

  // 3-Beat Gesture: Anticipation (-5f) -> Action (spring) -> Settle
  const rel = frame - actionStartFrame;
  const beatOffset =
    rel >= -5 && rel < 0
      ? interpolate(rel, [-5, 0], [0, -0.18])
      : rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 10, stiffness: 190 } }) * 0.32
      : 0;

  const featureShiftX = turnDirection * 0.15;
  const shadeBrightness = turnDirection === 0 ? 1.0 : 0.9;

  const bodyCol = useMemo(
    () => new THREE.Color(shirtColor).multiplyScalar(shadeBrightness),
    [shirtColor, shadeBrightness]
  );
  const skinCol = useMemo(
    () => new THREE.Color('#fdba74').multiplyScalar(shadeBrightness),
    [shadeBrightness]
  );

  // Expressive eyebrow angles based on emotion
  const leftBrowRot =
    emotion === 'panic' || emotion === 'shock' ? 0.38 : emotion === 'point' ? -0.22 : 0.05;
  const rightBrowRot =
    emotion === 'panic' || emotion === 'shock' ? -0.38 : emotion === 'point' ? 0.22 : -0.05;

  // Right arm angle (reaches toward target prop when active)
  const rightArmRot = reachTarget
    ? 1.15 + Math.sin(frame * 0.25) * 0.12
    : emotion === 'point' || emotion === 'jump'
    ? 1.9 + beatOffset
    : 0.25 + Math.sin(frame * 0.12) * 0.08;

  const leftArmRot =
    emotion === 'panic' || emotion === 'shock'
      ? -2.1 - beatOffset
      : -0.25 - Math.sin(frame * 0.12) * 0.08;

  return (
    <group
      position={[position[0], position[1] + breatheY + (emotion === 'jump' ? beatOffset : beatOffset * 0.35), position[2]]}
      rotation={[0, 0, idleTilt]}
    >
      {/* Torso + Collar */}
      <mesh position={[0, 0.75, 0]}>
        <planeGeometry args={[0.92, 1.28]} />
        <meshStandardMaterial color={bodyCol} roughness={0.65} />
      </mesh>
      <mesh position={[0, 1.32, 0.01]}>
        <planeGeometry args={[0.45, 0.16]} />
        <meshBasicMaterial color="#f8fafc" />
      </mesh>

      {/* Head + Hair Cap */}
      <mesh position={[0, 1.78, 0.02]}>
        <circleGeometry args={[0.46, 32]} />
        <meshStandardMaterial color={skinCol} roughness={0.55} />
      </mesh>
      <mesh position={[0, 2.02, 0.03]}>
        <circleGeometry args={[0.47, 32, 0, Math.PI]} />
        <meshStandardMaterial color={hairColor} />
      </mesh>

      {/* Eyebrows */}
      <mesh position={[-0.14 + featureShiftX, 1.93, 0.05]} rotation={[0, 0, leftBrowRot]}>
        <planeGeometry args={[0.15, 0.035]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>
      <mesh position={[0.14 + featureShiftX, 1.93, 0.05]} rotation={[0, 0, rightBrowRot]}>
        <planeGeometry args={[0.15, 0.035]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>

      {/* Eyes (White Sclera + Pupil) */}
      <mesh position={[-0.14 + featureShiftX, 1.82, 0.04]} scale={[1, isBlinking ? 0.1 : 1, 1]}>
        <circleGeometry args={[0.075, 16]} />
        <meshBasicMaterial color="#ffffff" />
      </mesh>
      <mesh position={[-0.14 + featureShiftX + turnDirection * 0.02, 1.82, 0.05]} scale={[1, isBlinking ? 0.1 : 1, 1]}>
        <circleGeometry args={[0.04, 16]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>

      <mesh position={[0.14 + featureShiftX, 1.82, 0.04]} scale={[1, isBlinking ? 0.1 : 1, 1]}>
        <circleGeometry args={[0.075, 16]} />
        <meshBasicMaterial color="#ffffff" />
      </mesh>
      <mesh position={[0.14 + featureShiftX + turnDirection * 0.02, 1.82, 0.05]} scale={[1, isBlinking ? 0.1 : 1, 1]}>
        <circleGeometry args={[0.04, 16]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>

      {/* Mouth */}
      <mesh
        position={[featureShiftX, 1.61, 0.05]}
        scale={[
          emotion === 'shock' || emotion === 'panic' ? 0.85 : 1.1,
          emotion === 'shock' || emotion === 'panic'
            ? 1.7
            : 0.45 + Math.abs(Math.sin(frame * 0.55)) * 1.1,
          1,
        ]}
      >
        <circleGeometry args={[0.08, 16]} />
        <meshBasicMaterial color="#7f1d1d" />
      </mesh>

      {/* Left Articulated Arm + Ball Hand */}
      <group position={[-0.48, 1.25, 0.04]} rotation={[0, 0, leftArmRot]}>
        <mesh position={[0, -0.32, 0]}>
          <planeGeometry args={[0.16, 0.65]} />
          <meshStandardMaterial color={bodyCol} />
        </mesh>
        <mesh position={[0, -0.68, 0.02]}>
          <sphereGeometry args={[0.13, 16, 16]} />
          <meshStandardMaterial color={skinCol} />
        </mesh>
      </group>

      {/* Right Articulated Arm + Ball Hand (+ Optional Chewing Gum Prop) */}
      <group position={[0.48, 1.25, 0.06]} rotation={[0, 0, rightArmRot]}>
        <mesh position={[0, -0.32, 0]}>
          <planeGeometry args={[0.16, 0.65]} />
          <meshStandardMaterial color={bodyCol} />
        </mesh>
        <mesh position={[0, -0.68, 0.02]}>
          <sphereGeometry args={[0.13, 16, 16]} />
          <meshStandardMaterial color={skinCol} />
        </mesh>
        {holdingGum && (
          <mesh position={[0.06, -0.78, 0.04]} scale={[1 + Math.sin(frame * 0.3) * 0.15, 0.85, 1]}>
            <sphereGeometry args={[0.14, 16, 16]} />
            <meshStandardMaterial color="#f472b6" roughness={0.3} />
          </mesh>
        )}
      </group>
    </group>
  );
};
