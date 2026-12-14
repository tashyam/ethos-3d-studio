import React, { useMemo } from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';
import * as THREE from 'three';

export type CharacterPose =
  | 'lookWindow'
  | 'reachGum'
  | 'shockRecoil'
  | 'inspectGlass'
  | 'pointDiagram';

interface Props {
  position: [number, number, number];
  scale?: number;
  turnDirection?: -1 | 0 | 1;
  actionStartFrame?: number;
  pose?: CharacterPose;
  armProgress?: number;
  seated?: boolean;
  shirtColor?: string;
}

function makeCharacterSheet(
  turn: -1 | 0 | 1,
  isShocked: boolean,
  isBlinking: boolean,
  shirtColor: string,
  seated: boolean
) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 768;
  const ctx = canvas.getContext('2d')!;
  ctx.clearRect(0, 0, 512, 768);

  const shift = turn * 28;
  const skin = '#fdba74';

  // 1. Seated Pants / Legs (prevents floating torso cutoff)
  ctx.fillStyle = '#1e293b';
  ctx.strokeStyle = '#090d16';
  ctx.lineWidth = 12;
  if (seated) {
    // Seated thighs + knees bent forward
    ctx.beginPath();
    ctx.roundRect(145, 510, 235, 95, 32);
    ctx.fill();
    ctx.stroke();

    ctx.beginPath();
    ctx.roundRect(305, 535, 85, 175, 28);
    ctx.fill();
    ctx.stroke();

    // Sneakers
    ctx.beginPath();
    ctx.roundRect(295, 685, 125, 52, 22);
    ctx.fillStyle = '#f8fafc';
    ctx.fill();
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.roundRect(165, 515, 78, 195, 24);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.roundRect(268, 515, 78, 195, 24);
    ctx.fill();
    ctx.stroke();
  }

  // 2. Torso Jacket with Collar & Shading
  ctx.beginPath();
  ctx.roundRect(138, 295, 236, 245, 48);
  ctx.fillStyle = shirtColor;
  ctx.fill();
  ctx.lineWidth = 13;
  ctx.strokeStyle = '#090d16';
  ctx.stroke();

  // Collar + Shirt Center
  ctx.beginPath();
  ctx.moveTo(205, 298);
  ctx.lineTo(256, 365);
  ctx.lineTo(307, 298);
  ctx.fillStyle = '#f8fafc';
  ctx.fill();
  ctx.lineWidth = 10;
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(256, 365);
  ctx.lineTo(256, 535);
  ctx.lineWidth = 9;
  ctx.stroke();

  // 3. Neck
  ctx.beginPath();
  ctx.roundRect(228, 255, 56, 55, 16);
  ctx.fillStyle = skin;
  ctx.fill();
  ctx.lineWidth = 10;
  ctx.stroke();

  // 4. Head
  ctx.beginPath();
  ctx.arc(256, 175, 112, 0, Math.PI * 2);
  ctx.fillStyle = skin;
  ctx.fill();
  ctx.lineWidth = 12;
  ctx.strokeStyle = '#090d16';
  ctx.stroke();

  // 5. Styled Hair
  ctx.beginPath();
  ctx.arc(256, 162, 116, Math.PI * 1.03, Math.PI * 1.97);
  ctx.quadraticCurveTo(320 + shift * 0.4, 92, 256 + shift * 0.4, 115);
  ctx.quadraticCurveTo(195 + shift * 0.4, 85, 140, 162);
  ctx.fillStyle = '#0f172a';
  ctx.fill();
  ctx.lineWidth = 11;
  ctx.stroke();

  // 6. Eyes
  const leftX = 218 + shift;
  const rightX = 294 + shift;
  const eyeY = 172;
  const eyeR = isShocked ? 23 : 18;

  [leftX, rightX].forEach((ex) => {
    ctx.beginPath();
    if (isBlinking) {
      ctx.moveTo(ex - 16, eyeY);
      ctx.lineTo(ex + 16, eyeY);
      ctx.lineWidth = 8;
      ctx.strokeStyle = '#090d16';
      ctx.stroke();
    } else {
      ctx.arc(ex, eyeY, eyeR, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 7;
      ctx.strokeStyle = '#090d16';
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(ex + turn * 6, eyeY, isShocked ? 7 : 9, 0, Math.PI * 2);
      ctx.fillStyle = '#090d16';
      ctx.fill();
    }
  });

  // 7. Expressive Eyebrows
  ctx.lineWidth = 10;
  ctx.lineCap = 'round';
  ctx.strokeStyle = '#090d16';
  ctx.beginPath();
  if (isShocked) {
    ctx.moveTo(leftX - 18, eyeY - 36);
    ctx.lineTo(leftX + 15, eyeY - 25);
    ctx.moveTo(rightX - 15, eyeY - 25);
    ctx.lineTo(rightX + 18, eyeY - 36);
  } else {
    ctx.moveTo(leftX - 16, eyeY - 25);
    ctx.lineTo(leftX + 16, eyeY - 29);
    ctx.moveTo(rightX - 16, eyeY - 29);
    ctx.lineTo(rightX + 16, eyeY - 25);
  }
  ctx.stroke();

  // 8. Mouth (Closed focused expression unless shocked)
  const mx = 256 + shift;
  const my = 232;
  if (isShocked) {
    ctx.beginPath();
    ctx.ellipse(mx, my, 19, 25, 0, 0, Math.PI * 2);
    ctx.fillStyle = '#7f1d1d';
    ctx.fill();
    ctx.lineWidth = 7;
    ctx.strokeStyle = '#090d16';
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(mx, my - 5, 20, 0.15 * Math.PI, 0.85 * Math.PI);
    ctx.lineWidth = 8;
    ctx.strokeStyle = '#090d16';
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

export const FlatCharacter: React.FC<Props> = ({
  position,
  scale = 1,
  turnDirection = 1,
  actionStartFrame = -999,
  pose = 'lookWindow',
  armProgress = 0,
  seated = true,
  shirtColor = '#dc2626',
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const breatheY = Math.sin(frame * 0.13) * 0.025;
  const isBlinking = frame % 85 >= 81;
  const isShocked = pose === 'shockRecoil';

  const rel = frame - actionStartFrame;
  const beat =
    rel >= -5 && rel < 0
      ? interpolate(rel, [-5, 0], [0, -0.2])
      : rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 9, stiffness: 210 } })
      : 0;

  const sheetTex = useMemo(
    () => makeCharacterSheet(turnDirection, isShocked, isBlinking, shirtColor, seated),
    [turnDirection, isShocked, isBlinking, shirtColor, seated]
  );

  // Arm rotation anchored directly onto the shoulder pivot (zero floating gap)
  const rightArmRot =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [0.35, 1.48])
      : pose === 'shockRecoil'
      ? interpolate(Math.min(1, Math.max(0, beat)), [0, 1], [1.48, 2.55])
      : pose === 'inspectGlass'
      ? 1.42 + Math.sin(frame * 0.14) * 0.07
      : pose === 'pointDiagram'
      ? 2.05
      : 0.35;

  const recoilX = isShocked ? -Math.min(0.28, Math.max(0, beat * 0.28)) : 0;
  const jumpY = isShocked ? Math.max(0, Math.sin(Math.min(1, Math.max(0, beat)) * Math.PI) * 0.22) : 0;

  return (
    <group
      position={[position[0] + recoilX, position[1] + breatheY + jumpY, position[2]]}
      scale={[scale, scale, scale]}
    >
      {/* Full Illustrated 2.5D Character Body */}
      <mesh position={[0, 1.35, 0]}>
        <planeGeometry args={[1.8, 2.7]} />
        <meshBasicMaterial map={sheetTex} transparent />
      </mesh>

      {/* Anchored Shoulder Joint + Articulated Reaching Arm */}
      <group position={[0.28, 1.52, 0.03]} rotation={[0, 0, rightArmRot]}>
        {/* Rounded Shoulder Cap (eliminates seam) */}
        <mesh position={[0, 0, 0]}>
          <circleGeometry args={[0.14, 20]} />
          <meshBasicMaterial color="#090d16" />
        </mesh>
        <mesh position={[0, 0, 0.005]}>
          <circleGeometry args={[0.1, 20]} />
          <meshBasicMaterial color={shirtColor} />
        </mesh>

        {/* Sleeve */}
        <mesh position={[0, -0.34, 0]}>
          <planeGeometry args={[0.24, 0.68]} />
          <meshBasicMaterial color="#090d16" />
        </mesh>
        <mesh position={[0, -0.34, 0.005]}>
          <planeGeometry args={[0.16, 0.62]} />
          <meshBasicMaterial color={shirtColor} />
        </mesh>

        {/* Outlined Ball Hand */}
        <mesh position={[0, -0.7, 0.015]}>
          <circleGeometry args={[0.17, 20]} />
          <meshBasicMaterial color="#090d16" />
        </mesh>
        <mesh position={[0, -0.7, 0.02]}>
          <circleGeometry args={[0.13, 20]} />
          <meshBasicMaterial color="#fdba74" />
        </mesh>

        {/* Pink Chewing Gum Wad */}
        {pose === 'reachGum' && (
          <group position={[0.05, -0.84, 0.03]}>
            <mesh scale={[1.25, 0.9, 1]}>
              <circleGeometry args={[0.16, 20]} />
              <meshBasicMaterial color="#090d16" />
            </mesh>
            <mesh position={[0, 0, 0.005]} scale={[1.2, 0.85, 1]}>
              <circleGeometry args={[0.12, 20]} />
              <meshBasicMaterial color="#f472b6" />
            </mesh>
          </group>
        )}

        {/* Magnifying Glass */}
        {pose === 'inspectGlass' && (
          <group position={[0.06, -0.92, 0.04]}>
            <mesh>
              <ringGeometry args={[0.2, 0.27, 24]} />
              <meshBasicMaterial color="#090d16" />
            </mesh>
            <mesh position={[0, 0, 0.005]}>
              <circleGeometry args={[0.2, 24]} />
              <meshBasicMaterial color="#bae6fd" transparent opacity={0.45} />
            </mesh>
          </group>
        )}
      </group>
    </group>
  );
};
