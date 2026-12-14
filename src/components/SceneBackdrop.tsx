import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';

export type SceneId = 'cabin' | 'holeMacro' | 'threePanes' | 'jetAltitude' | 'moistureFrost' | 'cabinWarning';

interface Props {
  scene: SceneId;
  gumOnHole: boolean;
  isCracked: boolean;
  crackStartFrame: number;
  frostMode: boolean;
  frostStartFrame: number;
}

export const SceneBackdrop: React.FC<Props> = ({
  scene,
  gumOnHole,
  isCracked,
  crackStartFrame,
  frostMode,
  frostStartFrame,
}) => {
  const frame = useCurrentFrame();
  const cloudDrift = (frame * 2.4) % 1400;

  if (scene === 'threePanes' || scene === 'jetAltitude') {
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

        {/* Subtle Engineering Grid */}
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

        {/* Drifting Clouds */}
        {[280, 650, 1180].map((cy, idx) => {
          const cx = ((idx * 360 + cloudDrift) % 1400) - 220;
          return (
            <g key={idx} transform={`translate(${cx}, ${cy})`} opacity="0.6">
              <ellipse cx="0" cy="0" rx="145" ry="38" fill="#f8fafc" />
              <ellipse cx="65" cy="-16" rx="95" ry="32" fill="#ffffff" />
            </g>
          );
        })}

        {/* Sleek Ground Platform Bar for Standing Presenter */}
        <rect x="40" y="1430" width="380" height="24" rx="12" fill="#0f172a" stroke="#38bdf8" strokeWidth="4" />

        {/* Header Badge */}
        <rect x="210" y="130" width="660" height="68" rx="34" fill="#0f172a" fillOpacity="0.88" stroke="#38bdf8" strokeWidth="4" />
        <text
          x="540"
          y="174"
          textAnchor="middle"
          fill="#38bdf8"
          fontFamily="sans-serif"
          fontWeight="800"
          fontSize="28"
          letterSpacing="2"
        >
          {scene === 'threePanes' ? 'TRIPLE-PANE WINDOW ASSEMBLY' : '35,000 FT CABIN PRESSURE'}
        </text>
      </svg>
    );
  }

  if (scene === 'moistureFrost') {
    const frostGrow = frostMode
      ? interpolate(frame, [frostStartFrame, frostStartFrame + 18], [0.1, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 0;

    return (
      <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
        <rect width="1080" height="1920" fill="#1e293b" />
        {/* Ground Bar for Standing Presenter */}
        <rect x="40" y="1430" width="360" height="24" rx="12" fill="#0f172a" stroke="#38bdf8" strokeWidth="4" />

        {/* Large Cross-Section Window Frame on Right */}
        <rect x="470" y="340" width="520" height="920" rx="140" fill="#475569" stroke="#0f172a" strokeWidth="10" />
        <rect x="505" y="375" width="450" height="850" rx="115" fill="#0284c7" stroke="#0f172a" strokeWidth="8" />

        {/* Bleed Hole at Bottom of Window */}
        <circle cx="730" cy="1110" r="22" fill="#0f172a" stroke="#f8fafc" strokeWidth="5" />

        {/* Animated Water Droplets Draining Through Bleed Hole */}
        {!frostMode &&
          [0, 1, 2, 3].map((d) => {
            const dy = 520 + ((frame * 11 + d * 155) % 580);
            return (
              <path
                key={d}
                d={`M 730 ${dy - 18} C 744 ${dy}, 744 ${dy + 16}, 730 ${dy + 16} C 716 ${dy + 16}, 716 ${dy}, 730 ${dy - 18} Z`}
                fill="#bae6fd"
                stroke="#0f172a"
                strokeWidth="3"
              />
            );
          })}

        {/* Organic Branching Frost & Fog Crystals When Blocked */}
        {frostMode && (
          <g transform={`translate(730, 800) scale(${frostGrow})`}>
            <rect x="-215" y="-415" width="430" height="830" rx="105" fill="#e0f2fe" fillOpacity="0.68" />
            {[
              [-110, -220],
              [95, -180],
              [-85, 40],
              [105, 95],
              [0, -60],
              [-45, 220],
              [80, 240],
            ].map(([fx, fy], idx) => (
              <g key={idx} transform={`translate(${fx}, ${fy})`} stroke="#ffffff" strokeWidth="7" strokeLinecap="round">
                <line x1="-45" y1="0" x2="45" y2="0" />
                <line x1="0" y1="-45" x2="0" y2="45" />
                <line x1="-32" y1="-32" x2="32" y2="32" />
                <line x1="-32" y1="32" x2="32" y2="-32" />
              </g>
            ))}
          </g>
        )}

        <rect x="230" y="130" width="620" height="68" rx="34" fill="#0f172a" fillOpacity="0.88" stroke="#38bdf8" strokeWidth="4" />
        <text x="540" y="174" textAnchor="middle" fill="#38bdf8" fontFamily="sans-serif" fontWeight="800" fontSize="28" letterSpacing="2">
          {frostMode ? 'BLOCKED HOLE = FROST & FOG' : 'MOISTURE DRAINAGE SYSTEM'}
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

      <rect width="1080" height="1920" fill="url(#cabinWall)" />
      <path d="M 520 0 Q 485 960 520 1920" stroke="#94a3b8" strokeWidth="6" fill="none" />
      <path d="M 995 0 Q 965 960 995 1920" stroke="#94a3b8" strokeWidth="6" fill="none" />
      <path d="M 0 0 L 1080 0 L 1080 230 Q 540 285 0 230 Z" fill="#e2e8f0" stroke="#64748b" strokeWidth="6" />
      <rect x="610" y="175" width="160" height="26" rx="10" fill="#94a3b8" stroke="#475569" strokeWidth="4" />
      <rect x="0" y="1140" width="1080" height="34" fill="#1d4ed8" />
      <rect x="0" y="1174" width="1080" height="10" fill="#38bdf8" />
      <rect x="0" y="1480" width="1080" height="440" fill="#1e293b" />

      {/* Oval Window */}
      <rect x="575" y="400" width="370" height="510" rx="150" fill="#475569" stroke="#1e293b" strokeWidth="8" />
      <rect x="595" y="420" width="330" height="470" rx="135" fill="url(#windowSky)" stroke="#0f172a" strokeWidth="6" />

      <g clipPath="url(#windowClip)">
        <ellipse cx={640 + ((frame * 2.5) % 420) - 80} cy="560" rx="110" ry="34" fill="#ffffff" opacity="0.9" />
        <ellipse cx={580 + ((frame * 1.8) % 420) - 60} cy="690" rx="130" ry="40" fill="#f8fafc" opacity="0.8" />
        <polygon points="620,430 690,430 610,880 570,880" fill="#ffffff" opacity="0.22" />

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

      <circle cx="760" cy="815" r="14" fill="#0f172a" stroke="#e2e8f0" strokeWidth="3" />

      {gumOnHole && (
        <g transform="translate(760, 815)">
          <ellipse cx="0" cy="0" rx="28" ry="21" fill="#f472b6" stroke="#0f172a" strokeWidth="5" />
          <ellipse cx="-7" cy="-6" rx="9" ry="5" fill="#fbcfe8" />
        </g>
      )}

      {scene === 'holeMacro' && (
        <circle cx="760" cy="815" r={34 + Math.sin(frame * 0.35) * 6} fill="none" stroke="#ef4444" strokeWidth="7" />
      )}

      {/* Red Warning Badge in Final Cabin Scene */}
      {scene === 'cabinWarning' && (
        <g transform={`translate(760, 640) scale(${1 + Math.sin(frame * 0.25) * 0.06})`}>
          <polygon points="0,-75 72,55 -72,55" fill="#ef4444" stroke="#0f172a" strokeWidth="9" strokeLinejoin="round" />
          <rect x="-7" y="-32" width="14" height="46" rx="6" fill="#ffffff" />
          <circle cx="0" cy="32" r="8" fill="#ffffff" />
        </g>
      )}

      {/* Passenger Seat */}
      <g transform="translate(60, 740)">
        <rect x="0" y="0" width="155" height="690" rx="45" fill="#1e40af" stroke="#0f172a" strokeWidth="8" />
        <rect x="20" y="-45" width="135" height="145" rx="35" fill="#2563eb" stroke="#0f172a" strokeWidth="8" />
        <rect x="70" y="540" width="380" height="150" rx="36" fill="#1d4ed8" stroke="#0f172a" strokeWidth="8" />
      </g>
    </svg>
  );
};
