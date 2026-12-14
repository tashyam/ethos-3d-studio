import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';

interface Props {
  scene: 'cabin' | 'holeMacro' | 'threePanes';
  gumOnHole: boolean;
  isCracked: boolean;
  crackStartFrame: number;
}

export const SceneBackdrop: React.FC<Props> = ({
  scene,
  gumOnHole,
  isCracked,
  crackStartFrame,
}) => {
  const frame = useCurrentFrame();
  const cloudDrift = (frame * 2.2) % 1400;

  if (scene === 'threePanes') {
    return (
      <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
        <defs>
          <linearGradient id="skyHigh" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0369a1" />
            <stop offset="55%" stopColor="#0284c7" />
            <stop offset="100%" stopColor="#38bdf8" />
          </linearGradient>
        </defs>
        <rect width="1080" height="1920" fill="url(#skyHigh)" />
        {/* Subtle Engineering Grid Lines */}
        {Array.from({ length: 12 }).map((_, i) => (
          <line
            key={`h-${i}`}
            x1="0"
            y1={i * 160}
            x2="1080"
            y2={i * 160}
            stroke="#bae6fd"
            strokeOpacity="0.16"
            strokeWidth="2"
          />
        ))}
        {/* Drifting High-Altitude Clouds */}
        {[240, 620, 1180, 1520].map((cy, idx) => {
          const cx = ((idx * 340 + cloudDrift) % 1380) - 200;
          return (
            <g key={idx} transform={`translate(${cx}, ${cy})`} opacity="0.55">
              <ellipse cx="0" cy="0" rx="140" ry="38" fill="#f8fafc" />
              <ellipse cx="65" cy="-16" rx="95" ry="32" fill="#ffffff" />
            </g>
          );
        })}
        {/* Diagram Header Pill */}
        <rect x="240" y="140" width="600" height="64" rx="32" fill="#0f172a" fillOpacity="0.82" />
        <text
          x="540"
          y="182"
          textAnchor="middle"
          fill="#38bdf8"
          fontFamily="sans-serif"
          fontWeight="800"
          fontSize="28"
          letterSpacing="2"
        >
          TRIPLE-PANE WINDOW ASSEMBLY
        </text>
      </svg>
    );
  }

  const crackScale = isCracked
    ? interpolate(frame, [crackStartFrame, crackStartFrame + 6], [0.1, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 0;

  return (
    <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
      <defs>
        <linearGradient id="cabinWall" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#f1f5f9" />
          <stop offset="65%" stopColor="#cbd5e1" />
          <stop offset="100%" stopColor="#94a3b8" />
        </linearGradient>
        <linearGradient id="windowSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0284c7" />
          <stop offset="60%" stopColor="#38bdf8" />
          <stop offset="100%" stopColor="#bae6fd" />
        </linearGradient>
        <clipPath id="windowClip">
          <rect x="595" y="420" width="330" height="470" rx="135" />
        </clipPath>
      </defs>

      {/* Cabin Interior Wall */}
      <rect width="1080" height="1920" fill="url(#cabinWall)" />

      {/* Curved Fuselage Panel Seams */}
      <path d="M 520 0 Q 485 960 520 1920" stroke="#94a3b8" strokeWidth="6" fill="none" />
      <path d="M 995 0 Q 965 960 995 1920" stroke="#94a3b8" strokeWidth="6" fill="none" />

      {/* Overhead Luggage Bin */}
      <path d="M 0 0 L 1080 0 L 1080 230 Q 540 285 0 230 Z" fill="#e2e8f0" stroke="#64748b" strokeWidth="6" />
      <rect x="610" y="175" width="160" height="26" rx="10" fill="#94a3b8" stroke="#475569" strokeWidth="4" />

      {/* Blue Airline Accent Stripe */}
      <rect x="0" y="1140" width="1080" height="34" fill="#1d4ed8" />
      <rect x="0" y="1174" width="1080" height="10" fill="#38bdf8" />

      {/* Dark Cabin Floor */}
      <rect x="0" y="1480" width="1080" height="440" fill="#1e293b" />

      {/* Recessed Oval Aircraft Window */}
      <rect x="575" y="400" width="370" height="510" rx="150" fill="#475569" stroke="#1e293b" strokeWidth="8" />
      <rect x="595" y="420" width="330" height="470" rx="135" fill="url(#windowSky)" stroke="#0f172a" strokeWidth="6" />

      {/* Moving Clouds Visible Inside the Window */}
      <g clipPath="url(#windowClip)">
        <ellipse cx={640 + ((frame * 2.5) % 420) - 80} cy="560" rx="110" ry="34" fill="#ffffff" opacity="0.9" />
        <ellipse cx={580 + ((frame * 1.8) % 420) - 60} cy="690" rx="130" ry="40" fill="#f8fafc" opacity="0.8" />
        {/* Sun Glint Reflection on Glass */}
        <polygon points="620,430 690,430 610,880 570,880" fill="#ffffff" opacity="0.22" />

        {/* Spiderweb Cracks Spreading From Bleed Hole */}
        {isCracked && (
          <g transform={`translate(760, 815) scale(${crackScale})`} stroke="#ffffff" strokeLinecap="round" fill="none">
            <path d="M 0 0 L -85 -140 L -130 -260" strokeWidth="7" />
            <path d="M 0 0 L 75 -160 L 125 -310" strokeWidth="7" />
            <path d="M 0 0 L -15 -195 L 25 -340" strokeWidth="6" />
            <path d="M 0 0 L -125 -55 L -165 -95" strokeWidth="5" />
            <path d="M 0 0 L 115 -45 L 155 -85" strokeWidth="5" />
            <path d="M -45 -75 L 0 -95 L 42 -80" strokeWidth="4" />
            <path d="M -85 -140 L -10 -165 L 75 -160" strokeWidth="4" />
          </g>
        )}
      </g>

      {/* The Famous Bleed Hole at Bottom of Inner Pane */}
      <circle cx="760" cy="815" r="14" fill="#0f172a" stroke="#e2e8f0" strokeWidth="3" />

      {/* Pink Chewing Gum Pressed Onto Bleed Hole */}
      {gumOnHole && (
        <g transform="translate(760, 815)">
          <ellipse cx="0" cy="0" rx="28" ry="21" fill="#f472b6" stroke="#0f172a" strokeWidth="5" />
          <ellipse cx="-7" cy="-6" rx="9" ry="5" fill="#fbcfe8" />
        </g>
      )}

      {/* Pulsing Red Target Ring in Macro Shot */}
      {scene === 'holeMacro' && (
        <circle
          cx="760"
          cy="815"
          r={34 + Math.sin(frame * 0.35) * 6}
          fill="none"
          stroke="#ef4444"
          strokeWidth="7"
        />
      )}

      {/* Passenger Seat Backrest & Cushion (Left Side) */}
      <g transform="translate(60, 740)">
        <rect x="0" y="0" width="155" height="690" rx="45" fill="#1e40af" stroke="#0f172a" strokeWidth="8" />
        <rect x="20" y="-45" width="135" height="145" rx="35" fill="#2563eb" stroke="#0f172a" strokeWidth="8" />
        <rect x="70" y="540" width="380" height="150" rx="36" fill="#1d4ed8" stroke="#0f172a" strokeWidth="8" />
      </g>
    </svg>
  );
};
