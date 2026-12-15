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

  const jacketColor = isCold ? '#0284c7' : '#ef4444';
  const skinColor = isCold ? '#bae6fd' : '#fdba74';

  // Consistent 3/4-right vs 3/4-front facial offset
  const faceShift = isFront ? 0 : 28;
  const zipperX = isFront ? 150 : 182;

  // Front arm target position (clean round hand, never crosses face)
  const handOffsetX =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [85, 265])
      : isShocked
      ? 115
      : pose === 'inspectGlass'
      ? 225
      : pose === 'pointDiagram'
      ? 215
      : pose === 'waveViewer'
      ? 145 + Math.sin(frame * 0.45) * 22
      : 80;

  const handOffsetY =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [115, -165])
      : isShocked
      ? 10
      : pose === 'inspectGlass'
      ? -135 + Math.sin(frame * 0.15) * 8
      : pose === 'pointDiagram'
      ? -70
      : pose === 'waveViewer'
      ? -115
      : 110;

  const elbowX = handOffsetX * 0.46;
  const elbowY = handOffsetY * 0.5 + 52;

  return (
    <g transform={`translate(${x + recoilX + shiverX}, ${y + breathe + recoilY}) scale(${scale})`}>
      {/* Legs matching body orientation */}
      {seated ? (
        <>
          <path
            d="M 95 520 L 295 520 Q 338 520 338 565 L 338 755 L 260 755 L 260 605 L 95 605 Z"
            fill="#1e293b"
            stroke="#0f172a"
            strokeWidth="8"
            strokeLinejoin="round"
          />
          <rect x="250" y="740" width="122" height="46" rx="22" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
        </>
      ) : (
        <>
          <rect x="78" y="520" width="64" height="235" rx="22" fill="#1e293b" stroke="#0f172a" strokeWidth="8" />
          <rect x="158" y="520" width="64" height="235" rx="22" fill="#1e293b" stroke="#0f172a" strokeWidth="8" />
          <rect x="72" y="740" width="90" height="42" rx="20" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
          <rect x="154" y="740" width="90" height="42" rx="20" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
        </>
      )}

      {/* Ground contact shadow so character never floats */}
      <ellipse cx="148" cy="776" rx="115" ry="18" fill="rgba(15, 23, 42, 0.45)" />

      {/* Far-side connected arm anchored cleanly inside left shoulder */}
      {(isShocked || pose === 'waveViewer') && (
        <g transform="translate(76, 305)">
          <path d="M 0 0 Q -38 55 -48 18" fill="none" stroke="#0f172a" strokeWidth="32" strokeLinecap="round" />
          <path d="M 0 0 Q -38 55 -48 18" fill="none" stroke={jacketColor} strokeWidth="18" strokeLinecap="round" />
          <circle cx="-48" cy="18" r="20" fill={skinColor} stroke="#0f172a" strokeWidth="6" />
        </g>
      )}

      {/* 3/4-Aligned Jacket Torso */}
      <rect x="48" y="255" width="190" height="295" rx="52" fill={jacketColor} stroke="#0f172a" strokeWidth="8" />
      <polygon
        points={`${zipperX - 42},258 ${zipperX},335 ${zipperX + 42},258`}
        fill="#f8fafc"
        stroke="#0f172a"
        strokeWidth="7"
      />
      <line x1={zipperX} y1="335" x2={zipperX} y2="545" stroke="#0f172a" strokeWidth="7" />

      {/* Neck */}
      <rect x="118" y="210" width="54" height="58" rx="16" fill={skinColor} stroke="#0f172a" strokeWidth="7" />

      {/* Head */}
      <circle cx="150" cy="135" r="95" fill={skinColor} stroke="#0f172a" strokeWidth="8" />

      {/* Full Natural Cartoon Hairstyle */}
      <path
        d="M 52 145 C 42 48, 125 18, 205 28 C 242 34, 258 66, 246 95 C 220 75, 175 74, 130 84 C 98 92, 86 122, 84 156 L 56 156 Z"
        fill="#0f172a"
        stroke="#0f172a"
        strokeWidth="6"
        strokeLinejoin="round"
      />

      {/* Eyes aligned with facing direction */}
      {isBlinking ? (
        <>
          <line x1={115 + faceShift} y1="134" x2={143 + faceShift} y2="134" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
          <line x1={165 + faceShift} y1="134" x2={193 + faceShift} y2="134" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
        </>
      ) : (
        <>
          <circle cx={128 + faceShift} cy="134" r={isShocked ? 21 : 16} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx={131 + faceShift + (isFront ? 0 : 4)} cy="134" r={isShocked ? 7 : 8} fill="#0f172a" />
          <circle cx={180 + faceShift} cy="134" r={isShocked ? 21 : 16} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx={183 + faceShift + (isFront ? 0 : 4)} cy="134" r={isShocked ? 7 : 8} fill="#0f172a" />
        </>
      )}

      {/* Expressive Eyebrows */}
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
          d={`M ${136 + faceShift} 183 Q ${156 + faceShift} 196 ${176 + faceShift} 181`}
          fill="none"
          stroke="#0f172a"
          strokeWidth="7"
          strokeLinecap="round"
        />
      )}

      {isShocked && (
        <circle cx="72" cy={118 + ((frame * 3) % 24)} r="8" fill="#38bdf8" stroke="#0f172a" strokeWidth="3" />
      )}

      {/* Near-Side Articulated Arm + Clean Round Hand (Zero Finger Rectangles) */}
      <g transform={`translate(${isFront ? 135 : 122}, 315)`}>
        <path
          d={`M 0 0 Q ${elbowX} ${elbowY} ${handOffsetX} ${handOffsetY}`}
          fill="none"
          stroke="#0f172a"
          strokeWidth="34"
          strokeLinecap="round"
        />
        <path
          d={`M 0 0 Q ${elbowX} ${elbowY} ${handOffsetX} ${handOffsetY}`}
          fill="none"
          stroke={jacketColor}
          strokeWidth="20"
          strokeLinecap="round"
        />

        <g transform={`translate(${handOffsetX}, ${handOffsetY})`}>
          <circle cx="0" cy="0" r="24" fill={skinColor} stroke="#0f172a" strokeWidth="6" />

          {pose === 'reachGum' && (
            <g transform="translate(26, -6)">
              <ellipse cx="0" cy="0" rx="22" ry="16" fill="#f472b6" stroke="#0f172a" strokeWidth="5" />
              <ellipse cx="-6" cy="-5" rx="7" ry="4" fill="#fbcfe8" />
            </g>
          )}

          {pose === 'inspectGlass' && (
            <g transform="translate(28, -26)">
              <line x1="-12" y1="16" x2="0" y2="4" stroke="#0f172a" strokeWidth="10" strokeLinecap="round" />
              <circle cx="26" cy="-22" r="44" fill="#bae6fd" fillOpacity="0.45" stroke="#0f172a" strokeWidth="9" />
            </g>
          )}
        </g>
      </g>
    </g>
  );
};
