import React, { useMemo } from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';
import * as THREE from 'three';

export type CharacterPose =
  | 'lookWindow'
  | 'reachGum'
  | 'shockRecoil'
  | 'inspectGlass'
  | 'pointDiagram'
  | 'sweatPanic'
  | 'shiverCold'
  | 'thumbsUp';

interface Props {
  position: [number, number, number];
  scale?: number;
  turnDirection?: -1 | 0 | 1;
  actionStartFrame?: number;
  pose?: CharacterPose;
  armProgress?: number; // 0 to 1 smooth reach toward window hole
  isSpeaking?: boolean;
  shirtColor?: string;
}

function makeHeadTexture(turn: -1 | 0 | 1, isShocked: boolean, isCold: boolean, isBlinking: boolean, mouthOpen: boolean) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d')!;
  ctx.clearRect(0, 0, 512, 512);

  const shift = turn * 34;
  const skin = isCold ? '#bae6fd' : '#fdba74';

  // Head circle with bold black cartoon outline
  ctx.beginPath();
  ctx.arc(256, 275, 155, 0, Math.PI * 2);
  ctx.fillStyle = skin;
  ctx.fill();
  ctx.lineWidth = 14;
  ctx.strokeStyle = '#0f172a';
  ctx.stroke();

  // Styled cartoon hair with bold outline
  ctx.beginPath();
  ctx.arc(256, 255, 160, Math.PI * 1.02, Math.PI * 1.98);
  ctx.quadraticCurveTo(340 + shift * 0.4, 155, 256 + shift * 0.4, 185);
  ctx.quadraticCurveTo(185 + shift * 0.4, 145, 98, 255);
  ctx.fillStyle = '#1e293b';
  ctx.fill();
  ctx.lineWidth = 13;
  ctx.strokeStyle = '#0f172a';
  ctx.stroke();

  // Eyes (bold white cartoon eyes + pupils)
  const leftX = 205 + shift;
  const rightX = 307 + shift;
  const eyeY = 265;
  const eyeR = isShocked ? 30 : 24;

  [leftX, rightX].forEach((ex) => {
    ctx.beginPath();
    if (isBlinking) {
      ctx.moveTo(ex - 22, eyeY);
      ctx.lineTo(ex + 22, eyeY);
      ctx.lineWidth = 10;
      ctx.strokeStyle = '#0f172a';
      ctx.stroke();
    } else {
      ctx.arc(ex, eyeY, eyeR, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 9;
      ctx.strokeStyle = '#0f172a';
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(ex + turn * 7, eyeY, isShocked ? 9 : 11, 0, Math.PI * 2);
      ctx.fillStyle = '#0f172a';
      ctx.fill();
    }
  });

  // Expressive Eyebrows
  ctx.lineWidth = 12;
  ctx.lineCap = 'round';
  ctx.strokeStyle = '#0f172a';
  ctx.beginPath();
  if (isShocked) {
    ctx.moveTo(leftX - 24, eyeY - 46);
    ctx.lineTo(leftX + 20, eyeY - 34);
    ctx.moveTo(rightX - 20, eyeY - 34);
    ctx.lineTo(rightX + 24, eyeY - 46);
  } else {
    ctx.moveTo(leftX - 22, eyeY - 34);
    ctx.lineTo(leftX + 22, eyeY - 38);
    ctx.moveTo(rightX - 22, eyeY - 38);
    ctx.lineTo(rightX + 22, eyeY - 34);
  }
  ctx.stroke();

  // Mouth (closed smirk/grimace unless shocked or speaking)
  const mx = 256 + shift;
  const my = 348;
  if (mouthOpen || isShocked) {
    ctx.beginPath();
    ctx.ellipse(mx, my, isShocked ? 24 : 26, isShocked ? 32 : 18, 0, 0, Math.PI * 2);
    ctx.fillStyle = '#7f1d1d';
    ctx.fill();
    ctx.lineWidth = 9;
    ctx.strokeStyle = '#0f172a';
    ctx.stroke();
  } else if (isCold) {
    ctx.beginPath();
    ctx.moveTo(mx - 28, my);
    ctx.lineTo(mx - 14, my - 8);
    ctx.lineTo(mx, my + 6);
    ctx.lineTo(mx + 14, my - 8);
    ctx.lineTo(mx + 28, my);
    ctx.lineWidth = 9;
    ctx.strokeStyle = '#0f172a';
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(mx, my - 8, 28, 0.15 * Math.PI, 0.85 * Math.PI);
    ctx.lineWidth = 10;
    ctx.strokeStyle = '#0f172a';
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function makeTorsoTexture(shirtColor: string) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d')!;
  ctx.clearRect(0, 0, 512, 512);

  // Rounded Jacket / Shirt Body with bold black outline
  ctx.beginPath();
  ctx.roundRect(106, 40, 300, 420, 55);
  ctx.fillStyle = shirtColor;
  ctx.fill();
  ctx.lineWidth = 16;
  ctx.strokeStyle = '#0f172a';
  ctx.stroke();

  // White Collar & Center Zipper Line
  ctx.beginPath();
  ctx.moveTo(190, 44);
  ctx.lineTo(256, 125);
  ctx.lineTo(322, 44);
  ctx.fillStyle = '#f8fafc';
  ctx.fill();
  ctx.lineWidth = 12;
  ctx.strokeStyle = '#0f172a';
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(256, 125);
  ctx.lineTo(256, 455);
  ctx.lineWidth = 10;
  ctx.strokeStyle = '#0f172a';
  ctx.stroke();

  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

export const FlatCharacter: React.FC<Props> = ({
  position,
  scale = 1,
  turnDirection = 0,
  actionStartFrame = -999,
  pose = 'lookWindow',
  armProgress = 0,
  isSpeaking = false,
  shirtColor = '#ef4444',
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const breatheY = Math.sin(frame * 0.13) * 0.03;
  const shiverX = pose === 'shiverCold' ? Math.sin(frame * 1.4) * 0.045 : 0;
  const isBlinking = frame % 86 >= 82;

  const rel = frame - actionStartFrame;
  const beat =
    rel >= -5 && rel < 0
      ? interpolate(rel, [-5, 0], [0, -0.22])
      : rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 9, stiffness: 210 } })
      : 0;

  const isShocked = pose === 'shockRecoil' || pose === 'sweatPanic';
  const isCold = pose === 'shiverCold';
  const mouthOpen = isSpeaking && Math.sin(frame * 0.65) > 0;

  const headTex = useMemo(
    () => makeHeadTexture(turnDirection, isShocked, isCold, isBlinking, mouthOpen),
    [turnDirection, isShocked, isCold, isBlinking, mouthOpen]
  );
  const torsoTex = useMemo(
    () => makeTorsoTexture(isCold ? '#0284c7' : shirtColor),
    [isCold, shirtColor]
  );

  // Smoothly interpolate right arm from resting to pressing gum onto window hole
  const rightArmRot =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [0.4, 1.52])
      : pose === 'shockRecoil'
      ? interpolate(Math.min(1, Math.max(0, beat)), [0, 1], [1.52, 2.65])
      : pose === 'inspectGlass'
      ? 1.5 + Math.sin(frame * 0.15) * 0.08
      : pose === 'pointDiagram' || pose === 'thumbsUp'
      ? 2.2
      : pose === 'sweatPanic'
      ? 2.55
      : 0.35;

  const leftArmRot = isShocked ? -2.45 : pose === 'shiverCold' ? -0.75 : -0.35;
  const recoilX = pose === 'shockRecoil' ? -Math.min(0.32, Math.max(0, beat * 0.32)) : 0;
  const jumpY = pose === 'shockRecoil' ? Math.max(0, Math.sin(Math.min(1, Math.max(0, beat)) * Math.PI) * 0.28) : 0;

  return (
    <group
      position={[position[0] + shiverX + recoilX, position[1] + breatheY + jumpY, position[2]]}
      scale={[scale, scale, scale]}
    >
      {/* Bold Cartoon Torso */}
      <mesh position={[0, 0.75, 0]}>
        <planeGeometry args={[1.25, 1.35]} />
        <meshBasicMaterial map={torsoTex} transparent />
      </mesh>

      {/* Bold Cartoon Head */}
      <mesh position={[0, 1.82, 0.03]}>
        <planeGeometry args={[1.25, 1.25]} />
        <meshBasicMaterial map={headTex} transparent />
      </mesh>

      {/* Left Cartoon Arm + Outlined Ball Hand */}
      <group position={[-0.45, 1.24, 0.02]} rotation={[0, 0, leftArmRot]}>
        <mesh position={[0, -0.32, 0]}>
          <planeGeometry args={[0.2, 0.64]} />
          <meshBasicMaterial color="#0f172a" />
        </mesh>
        <mesh position={[0, -0.32, 0.005]}>
          <planeGeometry args={[0.13, 0.58]} />
          <meshBasicMaterial color={isCold ? '#0284c7' : shirtColor} />
        </mesh>
        <mesh position={[0, -0.68, 0.02]}>
          <circleGeometry args={[0.16, 20]} />
          <meshBasicMaterial color="#0f172a" />
        </mesh>
        <mesh position={[0, -0.68, 0.025]}>
          <circleGeometry args={[0.125, 20]} />
          <meshBasicMaterial color={isCold ? '#bae6fd' : '#fdba74'} />
        </mesh>
      </group>

      {/* Right Cartoon Arm + Outlined Ball Hand + Chewing Gum */}
      <group position={[0.45, 1.24, 0.05]} rotation={[0, 0, rightArmRot]}>
        <mesh position={[0, -0.32, 0]}>
          <planeGeometry args={[0.2, 0.64]} />
          <meshBasicMaterial color="#0f172a" />
        </mesh>
        <mesh position={[0, -0.32, 0.005]}>
          <planeGeometry args={[0.13, 0.58]} />
          <meshBasicMaterial color={isCold ? '#0284c7' : shirtColor} />
        </mesh>
        <mesh position={[0, -0.68, 0.02]}>
          <circleGeometry args={[0.16, 20]} />
          <meshBasicMaterial color="#0f172a" />
        </mesh>
        <mesh position={[0, -0.68, 0.025]}>
          <circleGeometry args={[0.125, 20]} />
          <meshBasicMaterial color={isCold ? '#bae6fd' : '#fdba74'} />
        </mesh>

        {/* Pink Chewing Gum Wad with Dark Outline */}
        {pose === 'reachGum' && (
          <group position={[0.06, -0.82, 0.04]}>
            <mesh scale={[1.25, 0.9, 1]}>
              <circleGeometry args={[0.16, 20]} />
              <meshBasicMaterial color="#0f172a" />
            </mesh>
            <mesh position={[0, 0, 0.005]} scale={[1.2, 0.85, 1]}>
              <circleGeometry args={[0.125, 20]} />
              <meshBasicMaterial color="#f472b6" />
            </mesh>
          </group>
        )}

        {/* Magnifying Glass Prop */}
        {pose === 'inspectGlass' && (
          <group position={[0.06, -0.88, 0.05]}>
            <mesh>
              <ringGeometry args={[0.18, 0.24, 24]} />
              <meshBasicMaterial color="#0f172a" />
            </mesh>
            <mesh position={[0, 0, 0.005]}>
              <circleGeometry args={[0.18, 24]} />
              <meshBasicMaterial color="#bae6fd" transparent opacity={0.5} />
            </mesh>
          </group>
        )}
      </group>
    </group>
  );
};
