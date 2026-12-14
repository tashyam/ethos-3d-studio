import React from 'react';
import { useCurrentFrame, interpolate, spring, useVideoConfig } from 'remotion';

export type PoseName = 'curious' | 'reachGum' | 'shockRecoil' | 'inspectGlass' | 'pointDiagram';

interface Props {
  pose: PoseName;
  armProgress?: number; // 0 -> 1 reach toward bleed hole (760, 815)
  actionStartFrame?: number;
  x?: number;
  y?: number;
  scale?: number;
}

export const CartoonCharacter: React.FC<Props> = ({
  pose,
  armProgress = 0,
  actionStartFrame = 0,
  x = 340,
  y = 660,
  scale = 1,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const breathe = Math.sin(frame * 0.14) * 5;
  const isBlinking = frame % 85 >= 81;
  const isShocked = pose === 'shockRecoil';

  const rel = frame - actionStartFrame;
  const beat =
    rel >= 0
      ? spring({ frame: rel, fps, config: { damping: 9, stiffness: 210 } })
      : 0;

  const recoilX = isShocked ? -beat * 48 : 0;
  const recoilY = isShocked ? -Math.sin(Math.min(1, beat) * Math.PI) * 35 : 0;

  // Shoulder at (145, 315) inside character space; bleed hole is at (760, 815) in world space
  // Target hand offset relative to shoulder when armProgress = 1:
  const handOffsetX =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [95, 275])
      : pose === 'shockRecoil'
      ? interpolate(Math.min(1, beat), [0, 1], [275, -35])
      : pose === 'inspectGlass'
      ? 235
      : pose === 'pointDiagram'
      ? 250
      : 90;

  const handOffsetY =
    pose === 'reachGum'
      ? interpolate(armProgress, [0, 1], [115, -160])
      : pose === 'shockRecoil'
      ? interpolate(Math.min(1, beat), [0, 1], [-160, -145])
      : pose === 'inspectGlass'
      ? -135 + Math.sin(frame * 0.15) * 8
      : pose === 'pointDiagram'
      ? -95
      : 110;

  const elbowX = handOffsetX * 0.48;
  const elbowY = handOffsetY * 0.52 + 45;

  return (
    <g transform={`translate(${x + recoilX}, ${y + breathe + recoilY}) scale(${scale})`}>
      {/* Seated Legs & White Sneakers */}
      <path
        d="M 85 520 L 290 520 Q 335 520 335 565 L 335 760 L 255 760 L 255 605 L 85 605 Z"
        fill="#1e293b"
        stroke="#0f172a"
        strokeWidth="8"
        strokeLinejoin="round"
      />
      <rect x="245" y="745" width="125" height="48" rx="22" fill="#f8fafc" stroke="#0f172a" strokeWidth="8" />

      {/* Red Jacket Torso */}
      <rect x="45" y="255" width="190" height="295" rx="52" fill="#ef4444" stroke="#0f172a" strokeWidth="8" />
      {/* White Shirt Collar & Zipper */}
      <polygon points="105,258 150,335 195,258" fill="#f8fafc" stroke="#0f172a" strokeWidth="7" />
      <line x1="150" y1="335" x2="150" y2="545" stroke="#0f172a" strokeWidth="7" />

      {/* Neck */}
      <rect x="118" y="210" width="54" height="58" rx="16" fill="#fdba74" stroke="#0f172a" strokeWidth="7" />

      {/* Head */}
      <circle cx="150" cy="135" r="95" fill="#fdba74" stroke="#0f172a" strokeWidth="8" />

      {/* Styled Dark Hair */}
      <path
        d="M 55 125 C 55 40, 245 35, 245 125 C 225 85, 185 75, 155 95 C 120 70, 80 85, 55 125 Z"
        fill="#0f172a"
        stroke="#0f172a"
        strokeWidth="6"
      />

      {/* Eyes (Looking Right Toward Window) */}
      {isBlinking ? (
        <>
          <line x1="125" y1="132" x2="155" y2="132" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
          <line x1="182" y1="132" x2="212" y2="132" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
        </>
      ) : (
        <>
          <circle cx="140" cy="132" r={isShocked ? 22 : 17} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx="147" cy="132" r={isShocked ? 7 : 8} fill="#0f172a" />
          <circle cx="196" cy="132" r={isShocked ? 22 : 17} fill="#ffffff" stroke="#0f172a" strokeWidth="6" />
          <circle cx="203" cy="132" r={isShocked ? 7 : 8} fill="#0f172a" />
        </>
      )}

      {/* Expressive Eyebrows */}
      {isShocked ? (
        <>
          <line x1="120" y1="92" x2="155" y2="104" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
          <line x1="180" y1="104" x2="215" y2="92" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
        </>
      ) : (
        <>
          <line x1="122" y1="106" x2="156" y2="102" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
          <line x1="180" y1="102" x2="214" y2="106" stroke="#0f172a" strokeWidth="8" strokeLinecap="round" />
        </>
      )}

      {/* Mouth: Closed Smirk by Default; Wide Shocked "O" Only When Glass Cracks */}
      {isShocked ? (
        <ellipse cx="172" cy="186" rx="18" ry="24" fill="#7f1d1d" stroke="#0f172a" strokeWidth="6" />
      ) : (
        <path d="M 152 182 Q 174 195 194 180" fill="none" stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
      )}

      {/* Sweat Drops When Shocked */}
      {isShocked && (
        <circle cx="72" cy={115 + ((frame * 3) % 24)} r="8" fill="#38bdf8" stroke="#0f172a" strokeWidth="3" />
      )}

      {/* Articulated Reaching Arm + Cartoon Hand With Fingers */}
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
          stroke="#ef4444"
          strokeWidth="20"
          strokeLinecap="round"
        />

        {/* Hand + Fingers at End of Arm */}
        <g transform={`translate(${handOffsetX}, ${handOffsetY})`}>
          <circle cx="0" cy="0" r="22" fill="#fdba74" stroke="#0f172a" strokeWidth="6" />
          {/* Index Finger Pointing / Pinching */}
          <rect x="12" y="-10" width="26" height="12" rx="6" fill="#fdba74" stroke="#0f172a" strokeWidth="5" />

          {/* Pink Chewing Gum Held Between Fingers */}
          {pose === 'reachGum' && (
            <g transform="translate(36, -6)">
              <ellipse cx="0" cy="0" rx="22" ry="16" fill="#f472b6" stroke="#0f172a" strokeWidth="5" />
              <ellipse cx="-6" cy="-5" rx="7" ry="4" fill="#fbcfe8" />
            </g>
          )}

          {/* Magnifying Glass Held Up to Window Hole */}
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
