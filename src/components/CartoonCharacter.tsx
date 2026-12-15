import React from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';

export type PoseName =
  | 'curious'
  | 'reachGum'
  | 'shockRecoil'
  | 'inspectGlass'
  | 'pointDiagram'
  | 'sweatPanic'
  | 'shiverCold'
  | 'waveViewer';

interface Props {
  pose: PoseName;
  armProgress?: number;
  actionStartFrame?: number;
  seated?: boolean;
  facing?: 'right' | 'front';
  x?: number;
  y?: number;
  scale?: number;
}

interface Joint2D {
  x: number;
  y: number;
}

export const CartoonCharacter: React.FC<Props> = ({
  pose,
  armProgress = 0,
  actionStartFrame = 0,
  seated = true,
  facing = 'right',
  x = 340,
  y = 660,
  scale = 1,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const breathe = Math.sin(frame * 0.14) * 5;
  const shiverX = pose === 'shiverCold' ? Math.sin(frame * 1.5) * 7 : 0;
  const isBlinking = frame % 85 >= 81;
  const isShocked = pose === 'shockRecoil' || pose === 'sweatPanic';
  const isCold = pose === 'shiverCold';
  const isFront = facing === 'front';

  const rel = frame - actionStartFrame;
  const beat =
    rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 9, stiffness: 210 } })
      : 0;

  const recoilX = pose === 'shockRecoil' ? -beat * 42 : 0;
  const recoilY = pose === 'shockRecoil' ? -Math.sin(Math.min(1, beat) * Math.PI) * 28 : 0;

  // =========================================================================
  // STEP 1: SKELETAL STICK-FIGURE RIG (Defines exact facing, joints & targets)
  // =========================================================================
  const pelvis: Joint2D = { x: 148, y: 520 };
  const thorax: Joint2D = { x: 148, y: 310 };
  const headCenter: Joint2D = { x: 150, y: 135 };
  const nearShoulder: Joint2D = { x: isFront ? 138 : 126, y: 318 };
  const farShoulder: Joint2D = { x: 88, y: 315 };

  // Target coordinates calibrated directly to the window bleed hole at bottom-center of pane!
  const bleedHoleTarget: Joint2D = { x: 382, y: 312 };

  let nearWrist: Joint2D = { x: 205, y: 425 };
  if (pose === 'reachGum') {
    nearWrist = {
      x: interpolate(armProgress, [0, 1], [210, bleedHoleTarget.x]),
      y: interpolate(armProgress, [0, 1], [425, bleedHoleTarget.y]),
    };
  } else if (pose === 'inspectGlass') {
    nearWrist = {
      x: bleedHoleTarget.x - 12,
      y: bleedHoleTarget.y - 6 + Math.sin(frame * 0.15) * 6,
    };
  } else if (pose === 'pointDiagram') {
    nearWrist = { x: 345, y: 245 };
  } else if (pose === 'waveViewer') {
    nearWrist = {
      x: 275 + Math.sin(frame * 0.45) * 22,
      y: 200,
    };
  } else if (isShocked) {
    nearWrist = { x: 245, y: 330 };
  }

  const nearElbow: Joint2D = {
    x: nearShoulder.x + (nearWrist.x - nearShoulder.x) * 0.46,
    y: nearShoulder.y + (nearWrist.y - nearShoulder.y) * 0.5 + 48,
  };

  // Far-side wrist anchored cleanly near chest/hip (never floating detached near head!)
  const farWrist: Joint2D = isShocked
    ? { x: 185, y: 335 }
    : pose === 'waveViewer'
    ? { x: 64, y: 420 }
    : { x: 92, y: 435 };
  const farElbow: Joint2D = {
    x: (farShoulder.x + farWrist.x) * 0.5 - 12,
    y: (farShoulder.y + farWrist.y) * 0.5 + 24,
  };

  // =========================================================================
  // STEP 2: APPLY UPPER CHARACTER SKIN OVER SKELETAL JOINTS
  // =========================================================================
  const jacketColor = isCold ? '#0284c7' : '#ef4444';
  const skinColor = isCold ? '#bae6fd' : '#fdba74';
  const faceShift = isFront ? 0 : 20;
  const zipperX = isFront ? 150 : 182;

  return (
    <g transform={`translate(${x + recoilX + shiverX}, ${y + breathe + recoilY}) scale(${scale})`}>
      {/* Ground Contact Shadow */}
      <ellipse cx={pelvis.x} cy={778} rx="115" ry="18" fill="rgba(15, 23, 42, 0.48)" />

      {/* Legs driven by pelvis joint */}
      {seated ? (
        <>
          <path
            d={`M 95 ${pelvis.y} L 295 ${pelvis.y} Q 338 ${pelvis.y} 338 565 L 338 755 L 260 755 L 260 605 L 95 605 Z`}
            fill="#1e293b"
            stroke="#0f172a"
            strokeWidth="8"
            strokeLinejoin="round"
          />
          <rect x="250" y="740" width="122" height="46" rx="22" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
        </>
      ) : (
        <>
          <rect x="78" y={pelvis.y} width="64" height="235" rx="22" fill="#1e293b" stroke="#0f172a" strokeWidth="8" />
          <rect x="158" y={pelvis.y} width="64" height="235" rx="22" fill="#1e293b" stroke="#0f172a" strokeWidth="8" />
          <rect x="72" y="740" width="90" height="42" rx="20" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
          <rect x="154" y="740" width="90" height="42" rx="20" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
        </>
      )}

      {/* Far-Side Skeletal Arm (Connected Shoulder -> Elbow -> Circle Hand) */}
      <path
        d={`M ${farShoulder.x} ${farShoulder.y} Q ${farElbow.x} ${farElbow.y} ${farWrist.x} ${farWrist.y}`}
        fill="none"
        stroke="#0f172a"
        strokeWidth="30"
        strokeLinecap="round"
      />
      <path
        d={`M ${farShoulder.x} ${farShoulder.y} Q ${farElbow.x} ${farElbow.y} ${farWrist.x} ${farWrist.y}`}
        fill="none"
        stroke={jacketColor}
        strokeWidth="16"
        strokeLinecap="round"
      />
      <circle cx={farWrist.x} cy={farWrist.y} r="20" fill={skinColor} stroke="#0f172a" strokeWidth="6" />

      {/* Torso & Collar */}
      <rect x="48" y="255" width="190" height="295" rx="52" fill={jacketColor} stroke="#0f172a" strokeWidth="8" />
      <polygon
        points={`${zipperX - 42},258 ${zipperX},335 ${zipperX + 42},258`}
        fill="#f8fafc"
        stroke="#0f172a"
        strokeWidth="7"
      />
      <line x1={zipperX} y1="335" x2={zipperX} y2="545" stroke="#0f172a" strokeWidth="7" />

      {/* Neck & Head */}
      <rect x="118" y="210" width="54" height="58" rx="16" fill={skinColor} stroke="#0f172a" strokeWidth="7" />
      <circle cx={headCenter.x} cy={headCenter.y} r="95" fill={skinColor} stroke="#0f172a" strokeWidth="8" />
      <path
        d="M 52 145 C 42 48, 125 18, 205 28 C 242 34, 258 66, 246 95 C 220 75, 175 74, 130 84 C 98 92, 86 122, 64 156 L 56 156 Z"
        fill="#0f172a"
        stroke="#0f172a"
        strokeWidth="6"
        strokeLinejoin="round"
      />

      {/* Eyes aligned with skeletal facing direction */}
      {isBlinking ? (
        <>
          <line x1={115 + faceShift} y1="134" x2={148 + faceShift} y2="134" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
          <line x1={165 + faceShift} y1="134" x2={198 + faceShift} y2="134" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
        </>
      ) : (
        <>
          <circle cx={128 + faceShift} cy="134" r={isShocked ? 21 : 16} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx={131 + faceShift + (isFront ? 0 : 4)} cy="134" r={isShocked ? 7 : 8} fill="#0f172a" />
          <circle cx={180 + faceShift} cy="134" r={isShocked ? 21 : 16} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx={183 + faceShift + (isFront ? 0 : 4)} cy="134" r={isShocked ? 7 : 8} fill="#0f172a" />
        </>
      )}

      {/* Eyebrows */}
      {isShocked ? (
        <>
          <line x1={110 + faceShift} y1="95" x2={143 + faceShift} y2="106" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
          <line x1={165 + faceShift} y1="106" x2={198 + faceShift} y2="95" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
        </>
      ) : (
        <>
          <line x1={112 + faceShift} y1="108" x2={144 + faceShift} y2="104" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
          <line x1={164 + faceShift} y1="104" x2={196 + faceShift} y2="108" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
        </>
      )}

      {/* Mouth */}
      {isShocked ? (
        <ellipse cx={154 + faceShift} cy="188" rx="17" ry="23" fill="#7f1d1d" stroke="#0f172a" strokeWidth="6" />
      ) : isCold ? (
        <path
          d={`M ${132 + faceShift} 186 L ${144 + faceShift} 179 L ${156 + faceShift} 190 L ${168 + faceShift} 179 L ${180 + faceShift} 186`}
          fill="none"
          stroke="#1e3a8a"
          strokeWidth="7"
          strokeLinecap="round"
        />
      ) : (
        <path
          d={`M ${136 + faceShift} 185 Q ${156 + faceShift} 196 ${176 + faceShift} 181`}
          fill="none"
          stroke="#0f172a"
          strokeWidth="7"
          strokeLinecap="round"
        />
      )}

      {/* Near-Side Skeletal Arm (Connected Shoulder -> Elbow -> Pure Circle Hand, ZERO stick lines!) */}
      <path
        d={`M ${nearShoulder.x} ${nearShoulder.y} Q ${nearElbow.x} ${nearElbow.y} ${nearWrist.x} ${nearWrist.y}`}
        fill="none"
        stroke="#0f172a"
        strokeWidth="34"
        strokeLinecap="round"
      />
      <path
        d={`M ${nearShoulder.x} ${nearShoulder.y} Q ${nearElbow.x} ${nearElbow.y} ${nearWrist.x} ${nearWrist.y}`}
        fill="none"
        stroke={jacketColor}
        strokeWidth="20"
        strokeLinecap="round"
      />
      <circle cx={nearWrist.x} cy={nearWrist.y} r="23" fill={skinColor} stroke="#0f172a" strokeWidth="6" />

      {/* Chewing Gum held cleanly in front of circular hand */}
      {pose === 'reachGum' && (
        <ellipse cx={nearWrist.x + 24} cy={nearWrist.y} rx="15" ry="11" fill="#f472b6" stroke="#0f172a" strokeWidth="5" />
      )}
    </g>
  );
};
