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
  | 'thumbsUp';

interface Props {
  pose: PoseName;
  armProgress?: number;
  actionStartFrame?: number;
  seated?: boolean;
  x?: number;
  y?: number;
  scale?: number;
}

export const CartoonCharacter: React.FC<Props> = ({
  pose,
  armProgress = 0,
  actionStartFrame = 0,
  seated = true,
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

  const rel = frame - actionStartFrame;
  const beat =
    rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 9, stiffness: 210 } })
      : 0;

  const recoilX = pose === 'shockRecoil' ? -beat * 44 : 0;
  const recoilY = pose === 'shockRecoil' ? -Math.sin(Math.min(1, beat) * Math.PI) * 30 : 0;

  const jacketColor = isCold ? '#0284c7' : '#ef4444';
  const skinColor = isCold ? '#bae6fd' : '#fdba74';

  // Arm target positions (never crosses in front of face!)
  const handOffsetX =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [95, 275])
      : isShocked
      ? 115
      : pose === 'inspectGlass'
      ? 235
      : pose === 'pointDiagram'
      ? 220
      : pose === 'thumbsUp'
      ? 145
      : 90;

  const handOffsetY =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [115, -160])
      : isShocked
      ? 15
      : pose === 'inspectGlass'
      ? -135 + Math.sin(frame * 0.15) * 8
      : pose === 'pointDiagram'
      ? -65
      : pose === 'thumbsUp'
      ? -25
      : 110;

  const elbowX = handOffsetX * 0.45;
  const elbowY = handOffsetY * 0.5 + 55;

  return (
    <g transform={`translate(${x + recoilX + shiverX}, ${y + breathe + recoilY}) scale(${scale})`}>
      {/* Legs: Seated in Cabin OR Standing Upright in Cutaways */}
      {seated ? (
        <>
          <path
            d="M 85 520 L 290 520 Q 335 520 335 565 L 335 760 L 255 760 L 255 605 L 85 605 Z"
            fill="#1e293b"
            stroke="#0f172a"
            strokeWidth="8"
            strokeLinejoin="round"
          />
          <rect x="245" y="745" width="125" height="48" rx="22" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
        </>
      ) : (
        <>
          <rect x="75" y="520" width="66" height="235" rx="22" fill="#1e293b" stroke="#0f172a" strokeWidth="8" />
          <rect x="155" y="520" width="66" height="235" rx="22" fill="#1e293b" stroke="#0f172a" strokeWidth="8" />
          <rect x="65" y="740" width="95" height="44" rx="20" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
          <rect x="148" y="740" width="95" height="44" rx="20" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />
        </>
      )}

      {/* Left Back Arm (visible in panic/shock pose without blocking face) */}
      {isShocked && (
        <g transform="translate(65, 315)">
          <path d="M 0 0 Q -55 45 -75 -15" fill="none" stroke="#0f172a" strokeWidth="32" strokeLinecap="round" />
          <path d="M 0 0 Q -55 45 -75 -15" fill="none" stroke={jacketColor} strokeWidth="18" strokeLinecap="round" />
          <circle cx="-75" cy="-15" r="20" fill={skinColor} stroke="#0f172a" strokeWidth="6" />
        </g>
      )}

      {/* Jacket Torso */}
      <rect x="45" y="255" width="190" height="295" rx="52" fill={jacketColor} stroke="#0f172a" strokeWidth="8" />
      <polygon points="105,258 150,335 195,258" fill="#f8fafc" stroke="#0f172a" strokeWidth="7" />
      <line x1="150" y1="335" x2="150" y2="545" stroke="#0f172a" strokeWidth="7" />

      {/* Neck */}
      <rect x="118" y="210" width="54" height="58" rx="16" fill={skinColor} stroke="#0f172a" strokeWidth="7" />

      {/* Head */}
      <circle cx="150" cy="135" r="95" fill={skinColor} stroke="#0f172a" strokeWidth="8" />

      {/* Natural Full Cartoon Hairstyle (Covers top of head with styled quiff & sideburn) */}
      <path
        d="M 52 145 C 42 48, 125 18, 205 28 C 242 34, 258 66, 246 95 C 220 75, 175 74, 130 84 C 98 92, 86 122, 84 156 L 56 156 Z"
        fill="#0f172a"
        stroke="#0f172a"
        strokeWidth="6"
        strokeLinejoin="round"
      />

      {/* Eyes */}
      {isBlinking ? (
        <>
          <line x1="125" y1="134" x2="155" y2="134" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
          <line x1="182" y1="134" x2="212" y2="134" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
        </>
      ) : (
        <>
          <circle cx="140" cy="134" r={isShocked ? 22 : 17} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx="147" cy="134" r={isShocked ? 7 : 8} fill="#0f172a" />
          <circle cx="196" cy="134" r={isShocked ? 22 : 17} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx="203" cy="134" r={isShocked ? 7 : 8} fill="#0f172a" />
        </>
      )}

      {/* Expressive Eyebrows */}
      {isShocked ? (
        <>
          <line x1="120" y1="95" x2="155" y2="106" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
          <line x1="180" y1="106" x2="215" y2="95" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
        </>
      ) : (
        <>
          <line x1="122" y1="108" x2="156" y2="104" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
          <line x1="180" y1="104" x2="214" y2="108" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
        </>
      )}

      {/* Mouth */}
      {isShocked ? (
        <ellipse cx="172" cy="188" rx="18" ry="24" fill="#7f1d1d" stroke="#0f172a" strokeWidth="6" />
      ) : isCold ? (
        <path d="M 148 186 L 160 179 L 172 190 L 184 179 L 196 186" fill="none" stroke="#1e3a8a" strokeWidth="7" strokeLinecap="round" />
      ) : (
        <path d="M 152 184 Q 174 197 194 182" fill="none" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
      )}

      {/* Sweat Drops When Shocked */}
      {isShocked && (
        <circle cx="72" cy={118 + ((frame * 3) % 24)} r="8" fill="#38bdf8" stroke="#0f172a" strokeWidth="3" />
      )}

      {/* Articulated Front Arm + Hand */}
      <g transform="translate(145, 315)">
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
          <circle cx="0" cy="0" r="22" fill={skinColor} stroke="#0f172a" strokeWidth="6" />
          {pose === 'thumbsUp' ? (
            <rect x="-6" y="-34" width="14" height="26" rx="7" fill={skinColor} stroke="#0f172a" strokeWidth="5" />
          ) : (
            <rect x="12" y="-10" width="26" height="12" rx="6" fill={skinColor} stroke="#0f172a" strokeWidth="5" />
          )}

          {pose === 'reachGum' && (
            <g transform="translate(36, -6)">
              <ellipse cx="0" cy="0" rx="22" ry="16" fill="#f472b6" stroke="#0f172a" strokeWidth="5" />
              <ellipse cx="-6" cy="-5" rx="7" ry="4" fill="#fbcfe8" />
            </g>
          )}

          {pose === 'inspectGlass' && (
            <g transform="translate(32, -28)">
              <line x1="-14" y1="18" x2="0" y2="4" stroke="#0f172a" strokeWidth="10" strokeLinecap="round" />
              <circle cx="28" cy="-24" r="44" fill="#bae6fd" fillOpacity="0.45" stroke="#0f172a" strokeWidth="9" />
            </g>
          )}
        </g>
      </g>
    </g>
  );
};
