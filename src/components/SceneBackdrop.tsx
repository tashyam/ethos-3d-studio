import React from 'react';
import { useCurrentFrame, interpolate } from 'remotion';

export type SceneId =
  | 'cabin'
  | 'holeMacro'
  | 'threePanes'
  | 'freezingSky'
  | 'pressureRoom'
  | 'shieldCutaway'
  | 'moistureFrost'
  | 'cabinWarning';

interface Props {
  scene: SceneId;
  frostMode: boolean;
  frostStartFrame: number;
}

export const SceneBackdrop: React.FC<Props> = ({
  scene,
  frostMode,
  frostStartFrame,
}) => {
  const frame = useCurrentFrame();
  const cloudDrift = (frame * 2.6) % 1400;

  if (scene === 'freezingSky') {
    return (
      <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
        <defs>
          <linearGradient id="nightFreeze" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#020617" />
            <stop offset="55%" stopColor="#0f172a" />
            <stop offset="100%" stopColor="#1e3a8a" />
          </linearGradient>
        </defs>
        <rect width="1080" height="1920" fill="url(#nightFreeze)" />

        {/* Fast Wind Streaks & Freezing Snow Particles */}
        {Array.from({ length: 18 }).map((_, i) => {
          const wx = 1080 - ((frame * (16 + (i % 4) * 4) + i * 190) % 1280);
          const wy = 220 + (i * 85) % 1250;
          return (
            <g key={i}>
              <line x1={wx} y1={wy} x2={wx + 95} y2={wy + 8} stroke="#bae6fd" strokeWidth="4" strokeOpacity="0.45" strokeLinecap="round" />
              <circle cx={wx} cy={wy} r="6" fill="#ffffff" opacity="0.85" />
            </g>
          );
        })}

        {/* Presenter Platform */}
        <rect x="40" y="1430" width="380" height="24" rx="12" fill="#0f172a" stroke="#38bdf8" strokeWidth="4" />

        {/* Altitude & Temperature HUD Badge */}
        <rect x="190" y="130" width="700" height="68" rx="34" fill="#0f172a" fillOpacity="0.9" stroke="#38bdf8" strokeWidth="4" />
        <text x="540" y="174" textAnchor="middle" fill="#bae6fd" fontFamily="sans-serif" fontWeight="800" fontSize="28" letterSpacing="2">
          ALTITUDE: 35,000 FT • -55°C (-67°F)
        </text>
      </svg>
    );
  }

  if (scene === 'pressureRoom') {
    return (
      <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
        <defs>
          <linearGradient id="pressBg" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1e1b4b" />
            <stop offset="60%" stopColor="#312e81" />
            <stop offset="100%" stopColor="#1e293b" />
          </linearGradient>
        </defs>
        <rect width="1080" height="1920" fill="url(#pressBg)" />

        {/* Pulsing Red Outward Pressure Waves */}
        {[0, 1, 2].map((r) => {
          const rad = 140 + ((frame * 6 + r * 110) % 340);
          const op = Math.max(0, 1 - rad / 480);
          return (
            <circle
              key={r}
              cx="750"
              cy="780"
              r={rad}
              fill="none"
              stroke="#ef4444"
              strokeWidth="6"
              strokeOpacity={op * 0.65}
            />
          );
        })}

        <rect x="40" y="1430" width="380" height="24" rx="12" fill="#0f172a" stroke="#f87171" strokeWidth="4" />
        <rect x="210" y="130" width="660" height="68" rx="34" fill="#0f172a" fillOpacity="0.9" stroke="#ef4444" strokeWidth="4" />
        <text x="540" y="174" textAnchor="middle" fill="#fca5a5" fontFamily="sans-serif" fontWeight="800" fontSize="28" letterSpacing="2">
          CABIN PRESSURE: 8 PSI OUTWARD FORCE
        </text>
      </svg>
    );
  }

  if (scene === 'threePanes' || scene === 'shieldCutaway') {
    const isShield = scene === 'shieldCutaway';
    return (
      <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
        <defs>
          <linearGradient id="skyHigh" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={isShield ? '#0f172a' : '#0369a1'} />
            <stop offset="55%" stopColor={isShield ? '#0369a1' : '#0284c7'} />
            <stop offset="100%" stopColor="#38bdf8" />
          </linearGradient>
        </defs>
        <rect width="1080" height="1920" fill="url(#skyHigh)" />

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

        {[280, 650, 1180].map((cy, idx) => {
          const cx = ((idx * 360 + cloudDrift) % 1400) - 220;
          return (
            <g key={idx} transform={`translate(${cx}, ${cy})`} opacity="0.55">
              <ellipse cx="0" cy="0" rx="145" ry="38" fill="#f8fafc" />
              <ellipse cx="65" cy="-16" rx="95" ry="32" fill="#ffffff" />
            </g>
          );
        })}

        <rect x="40" y="1430" width="380" height="24" rx="12" fill="#0f172a" stroke="#38bdf8" strokeWidth="4" />
        <rect x="200" y="130" width="680" height="68" rx="34" fill="#0f172a" fillOpacity="0.9" stroke="#38bdf8" strokeWidth="4" />
        <text x="540" y="174" textAnchor="middle" fill="#38bdf8" fontFamily="sans-serif" fontWeight="800" fontSize="28" letterSpacing="2">
          {isShield ? 'OUTER LOAD & MIDDLE BACKUP SHIELD' : 'TRIPLE-PANE WINDOW ASSEMBLY'}
        </text>
      </svg>
    );
  }

  // Moisture & Frost Scene
  const frostGrow = frostMode
    ? interpolate(frame, [frostStartFrame, frostStartFrame + 16], [0.1, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 0;

  return (
    <svg viewBox="0 0 1080 1920" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}>
      <rect width="1080" height="1920" fill="#1e293b" />
      <rect x="40" y="1430" width="360" height="24" rx="12" fill="#0f172a" stroke="#38bdf8" strokeWidth="4" />

      <rect x="470" y="340" width="520" height="920" rx="140" fill="#475569" stroke="#0f172a" strokeWidth="10" />
      <rect x="505" y="375" width="450" height="850" rx="115" fill="#0284c7" stroke="#0f172a" strokeWidth="8" />
      <circle cx="730" cy="1110" r="22" fill="#0f172a" stroke="#f8fafc" strokeWidth="5" />

      {!frostMode &&
        [0, 1, 2, 3].map((d) => {
          const dy = 520 + ((frame * 12 + d * 155) % 580);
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

      {frostMode && (
        <g transform={`translate(730, 800) scale(${frostGrow})`}>
          <rect x="-215" y="-415" width="430" height="830" rx="105" fill="#e0f2fe" fillOpacity="0.72" />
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

      <rect x="230" y="130" width="620" height="68" rx="34" fill="#0f172a" fillOpacity="0.9" stroke="#38bdf8" strokeWidth="4" />
      <text x="540" y="174" textAnchor="middle" fill="#38bdf8" fontFamily="sans-serif" fontWeight="800" fontSize="28" letterSpacing="2">
        {frostMode ? 'BLOCKED HOLE = FROST & FOG' : 'MOISTURE DRAINAGE SYSTEM'}
      </text>
    </svg>
  );
};
