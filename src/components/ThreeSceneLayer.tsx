import React, { useMemo } from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';

export type SceneMode =
  | 'cabin'
  | 'holeMacro'
  | 'threePanes'
  | 'jetAltitude'
  | 'pressureGauge'
  | 'outerAndBackup'
  | 'cabinWarning';

interface Props {
  width: number;
  height: number;
  mode: SceneMode;
  gumOnHole: boolean;
  isCracked: boolean;
  crackStartFrame: number;
  startFrame: number;
  endFrame: number;
  paneFocus: 'all' | 'outer' | 'backup';
}

const CabinInterior3D: React.FC<{
  gumOnHole: boolean;
  isCracked: boolean;
  crackStartFrame: number;
  showWarning: boolean;
}> = ({ gumOnHole, isCracked, crackStartFrame, showWarning }) => {
  const frame = useCurrentFrame();
  const crackScale = isCracked
    ? interpolate(frame, [crackStartFrame, crackStartFrame + 6], [0.1, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      })
    : 0;

  return (
    <group position={[0, -1.55, 0]}>
      <ambientLight intensity={0.95} />
      <directionalLight position={[3, 7, 5]} intensity={1.15} />

      {/* 3D Cabin Floor + Blue Aisle Accent */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[12, 12]} />
        <meshStandardMaterial color="#1e293b" roughness={0.85} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-1.4, 0.01, 0]}>
        <planeGeometry args={[0.14, 12]} />
        <meshBasicMaterial color="#38bdf8" />
      </mesh>

      {/* Curved 3D Cabin Fuselage Wall & Structural Ribs */}
      <mesh position={[0.2, 2.2, -1.25]}>
        <boxGeometry args={[10, 4.8, 0.22]} />
        <meshStandardMaterial color="#e2e8f0" roughness={0.55} />
      </mesh>
      {[-1.8, -0.1, 2.1].map((rx, idx) => (
        <mesh key={idx} position={[rx, 2.2, -1.1]}>
          <boxGeometry args={[0.22, 4.6, 0.16]} />
          <meshStandardMaterial color="#cbd5e1" />
        </mesh>
      ))}
      <mesh position={[0.2, 0.92, -1.08]}>
        <boxGeometry args={[10, 0.12, 0.06]} />
        <meshStandardMaterial color="#2563eb" />
      </mesh>

      {/* 3D Overhead Luggage Bin */}
      <mesh position={[0.1, 3.38, -0.65]} rotation={[0.32, 0, 0]}>
        <boxGeometry args={[9, 0.72, 1.05]} />
        <meshStandardMaterial color="#f8fafc" />
      </mesh>

      {/* Minimal 3D Airplane Chair (Seat Cushion, Backrest, Headrest, Armrests) */}
      <group position={[-0.45, 0, -0.25]}>
        {/* Seat Cushion */}
        <mesh position={[0.15, 0.56, 0.12]}>
          <boxGeometry args={[1.05, 0.24, 0.95]} />
          <meshStandardMaterial color="#1d4ed8" />
        </mesh>
        {/* Backrest */}
        <mesh position={[-0.36, 1.25, 0.12]} rotation={[0, 0, 0.12]}>
          <boxGeometry args={[0.28, 1.42, 0.92]} />
          <meshStandardMaterial color="#1e40af" />
        </mesh>
        {/* Headrest */}
        <mesh position={[-0.42, 2.02, 0.12]} rotation={[0, 0, 0.12]}>
          <boxGeometry args={[0.3, 0.36, 0.68]} />
          <meshStandardMaterial color="#3b82f6" />
        </mesh>
        {/* Near & Far Armrests */}
        <mesh position={[0.18, 0.86, 0.58]}>
          <boxGeometry args={[0.85, 0.12, 0.13]} />
          <meshStandardMaterial color="#0f172a" />
        </mesh>
        <mesh position={[0.18, 0.86, -0.34]}>
          <boxGeometry args={[0.85, 0.12, 0.13]} />
          <meshStandardMaterial color="#0f172a" />
        </mesh>
      </group>

      {/* 3D Recessed Airplane Window + Sky Glass + Bleed Hole */}
      <group position={[0.92, 1.82, -1.08]}>
        <mesh>
          <boxGeometry args={[1.38, 1.88, 0.08]} />
          <meshStandardMaterial color="#1e293b" />
        </mesh>
        <mesh position={[0, 0, 0.03]}>
          <boxGeometry args={[1.22, 1.72, 0.06]} />
          <meshStandardMaterial color="#f8fafc" />
        </mesh>
        <mesh position={[0, 0, 0.065]}>
          <planeGeometry args={[1.08, 1.58]} />
          <meshBasicMaterial color="#38bdf8" />
        </mesh>
        {/* Drifting Cloud Outside Window */}
        <mesh position={[((frame * 0.015) % 0.8) - 0.4, 0.25, 0.07]}>
          <sphereGeometry args={[0.22, 12, 12]} />
          <meshBasicMaterial color="#ffffff" />
        </mesh>
        {/* Bleed Hole */}
        <mesh position={[0, -0.58, 0.075]}>
          <circleGeometry args={[0.072, 24]} />
          <meshBasicMaterial color="#090d16" />
        </mesh>

        {/* Gum Stuck on Bleed Hole */}
        {gumOnHole && (
          <group position={[0, -0.58, 0.09]}>
            <mesh scale={[1.25, 0.9, 1]}>
              <circleGeometry args={[0.14, 20]} />
              <meshBasicMaterial color="#090d16" />
            </mesh>
            <mesh position={[0, 0, 0.005]} scale={[1.2, 0.85, 1]}>
              <circleGeometry args={[0.11, 20]} />
              <meshBasicMaterial color="#f472b6" />
            </mesh>
          </group>
        )}

        {/* Spiderweb Cracks */}
        {isCracked && (
          <group position={[0, -0.5, 0.085]} scale={[1, crackScale, 1]}>
            {[
              { rot: 0.38, len: 1.25, x: 0.14, y: 0.38 },
              { rot: -0.46, len: 1.18, x: -0.15, y: 0.35 },
              { rot: 0.95, len: 0.8, x: 0.24, y: 0.16 },
              { rot: -1.05, len: 0.78, x: -0.22, y: 0.14 },
              { rot: 0.08, len: 1.35, x: 0.02, y: 0.5 },
            ].map((c, idx) => (
              <mesh key={idx} position={[c.x, c.y, 0]} rotation={[0, 0, c.rot]}>
                <planeGeometry args={[0.032, c.len]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
            ))}
          </group>
        )}

        {/* Warning Triangle Badge */}
        {showWarning && (
          <group position={[0, 0.15, 0.1]} scale={[1 + Math.sin(frame * 0.25) * 0.07, 1 + Math.sin(frame * 0.25) * 0.07, 1]}>
            <mesh>
              <circleGeometry args={[0.36, 3]} />
              <meshBasicMaterial color="#ef4444" />
            </mesh>
            <mesh position={[0, 0.03, 0.01]}>
              <planeGeometry args={[0.06, 0.22]} />
              <meshBasicMaterial color="#ffffff" />
            </mesh>
            <mesh position={[0, -0.15, 0.01]}>
              <circleGeometry args={[0.04, 12]} />
              <meshBasicMaterial color="#ffffff" />
            </mesh>
          </group>
        )}
      </group>
    </group>
  );
};

const Airliner3D: React.FC = () => {
  const frame = useCurrentFrame();
  const fuselageGeo = useMemo(() => {
    const pts = [
      new THREE.Vector2(0.0, -1.65),
      new THREE.Vector2(0.24, -1.2),
      new THREE.Vector2(0.36, -0.5),
      new THREE.Vector2(0.38, 0.65),
      new THREE.Vector2(0.32, 1.15),
      new THREE.Vector2(0.16, 1.48),
      new THREE.Vector2(0.0, 1.65),
    ];
    return new THREE.LatheGeometry(pts, 28);
  }, []);

  const hoverY = Math.sin(frame * 0.06) * 0.08;
  const bankZ = Math.sin(frame * 0.05) * 0.07;

  return (
    <group position={[0.58, 0.28 + hoverY, 0]} rotation={[0.18, -0.58, bankZ]} scale={[0.78, 0.78, 0.78]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[4, 8, 5]} intensity={1.35} />

      {/* Sculpted Aerodynamic Fuselage */}
      <mesh geometry={fuselageGeo} rotation={[0, 0, -Math.PI / 2]}>
        <meshStandardMaterial color="#f8fafc" roughness={0.35} />
      </mesh>

      {/* Blue Airline Livery Belly & Stripe */}
      <mesh position={[0.05, -0.04, 0]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.384, 0.37, 1.6, 24]} />
        <meshStandardMaterial color="#1d4ed8" />
      </mesh>

      {/* Cockpit Windshield */}
      <mesh position={[1.25, 0.16, 0.2]} rotation={[0, 0.3, -0.35]}>
        <boxGeometry args={[0.26, 0.13, 0.24]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>

      {/* Row of Glowing Passenger Windows */}
      {[-0.6, -0.3, 0, 0.3, 0.6, 0.9].map((wx, idx) => (
        <mesh key={idx} position={[wx, 0.1, 0.37]}>
          <circleGeometry args={[0.036, 12]} />
          <meshBasicMaterial color="#fef08a" />
        </mesh>
      ))}

      {/* Vertical Tail Stabilizer + Horizontal Tail Wings */}
      <mesh position={[-1.25, 0.55, 0]} rotation={[0, 0, 0.42]}>
        <boxGeometry args={[0.48, 0.85, 0.06]} />
        <meshStandardMaterial color="#ef4444" />
      </mesh>
      <mesh position={[-1.25, 0.12, 0]} rotation={[0, 0.25, 0]}>
        <boxGeometry args={[0.35, 0.05, 1.15]} />
        <meshStandardMaterial color="#cbd5e1" />
      </mesh>

      {/* Swept Main Wings + Winglets + Twin Turbofan Engines */}
      <mesh position={[0.05, -0.08, 0.95]} rotation={[0.04, 0.38, 0]}>
        <boxGeometry args={[0.72, 0.06, 1.85]} />
        <meshStandardMaterial color="#e2e8f0" />
      </mesh>
      <mesh position={[-0.28, 0.05, 1.82]} rotation={[0.25, 0.38, 0]}>
        <boxGeometry args={[0.22, 0.32, 0.05]} />
        <meshStandardMaterial color="#ef4444" />
      </mesh>
      <mesh position={[0.05, -0.08, -0.95]} rotation={[-0.04, -0.38, 0]}>
        <boxGeometry args={[0.72, 0.06, 1.85]} />
        <meshStandardMaterial color="#e2e8f0" />
      </mesh>
      <mesh position={[0.22, -0.2, 0.78]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.14, 0.14, 0.55, 18]} />
        <meshStandardMaterial color="#475569" />
      </mesh>

      {/* 3D Outward Cabin Pressure Arrows (Shaft + Cone) */}
      {[-0.45, 0.2, 0.85].map((ax, i) => {
        const pulse = Math.sin(frame * 0.28 + i) * 0.16;
        return (
          <group key={i} position={[ax, 0.65 + pulse, 0.25]}>
            <mesh position={[0, -0.18, 0]}>
              <cylinderGeometry args={[0.035, 0.035, 0.24, 12]} />
              <meshBasicMaterial color="#ef4444" />
            </mesh>
            <mesh position={[0, 0.05, 0]}>
              <coneGeometry args={[0.12, 0.26, 14]} />
              <meshBasicMaterial color="#ef4444" />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

const PressureGauge3D: React.FC = () => {
  const frame = useCurrentFrame();
  const needleRot = -0.5 + Math.sin(frame * 0.22) * 0.55;

  return (
    <group position={[0.62, 0.25, 0]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[3, 6, 5]} intensity={1.2} />
      <mesh position={[0, 0, -0.05]}>
        <cylinderGeometry args={[1.05, 1.05, 0.16, 36]} rotation={[Math.PI / 2, 0, 0]} />
        <meshStandardMaterial color="#0f172a" />
      </mesh>
      <mesh position={[0, 0, 0.04]}>
        <circleGeometry args={[0.92, 36]} />
        <meshBasicMaterial color="#f8fafc" />
      </mesh>
      <mesh position={[0, 0, 0.05]} rotation={[0, 0, -0.45]}>
        <ringGeometry args={[0.6, 0.86, 20, 1, 0, 1.35]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>
      <group position={[0, 0, 0.06]} rotation={[0, 0, needleRot]}>
        <mesh position={[0, 0.32, 0]}>
          <boxGeometry args={[0.06, 0.64, 0.04]} />
          <meshBasicMaterial color="#0f172a" />
        </mesh>
      </group>
      <mesh position={[0, 0, 0.08]}>
        <sphereGeometry args={[0.1, 16, 16]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>
    </group>
  );
};

const ExplodedPanes3D: React.FC<{
  startFrame: number;
  endFrame: number;
  paneFocus: 'all' | 'outer' | 'backup';
}> = ({ startFrame, endFrame, paneFocus }) => {
  const frame = useCurrentFrame();
  const rotY = interpolate(frame, [startFrame, endFrame], [-0.42, 0.42], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const spread = interpolate(frame, [startFrame, startFrame + 18], [0.25, 1.02], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <group position={[0.75, 0.22, 0]} rotation={[0.14, rotY, 0]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[4, 6, 5]} intensity={1.25} />

      {/* Outer Pane */}
      <mesh position={[-spread, 0, 0]}>
        <boxGeometry args={[0.2, 2.25, 1.55]} />
        <meshStandardMaterial
          color={paneFocus === 'outer' ? '#f59e0b' : '#38bdf8'}
          transparent
          opacity={paneFocus === 'outer' ? 0.95 : 0.82}
        />
      </mesh>

      {/* Middle Backup Pane */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.13, 2.25, 1.55]} />
        <meshStandardMaterial
          color={paneFocus === 'backup' ? '#22d3ee' : '#7dd3fc'}
          transparent
          opacity={paneFocus === 'backup' ? 0.96 : 0.68}
        />
      </mesh>

      {/* Inner Pane + Bleed Hole */}
      <mesh position={[spread, 0, 0]}>
        <boxGeometry args={[0.09, 2.25, 1.55]} />
        <meshStandardMaterial color="#e0f2fe" transparent opacity={0.65} />
      </mesh>
      <mesh position={[spread + 0.06, -0.55, 0]} rotation={[0, Math.PI / 2, 0]}>
        <circleGeometry args={[0.16, 24]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>

      {[0, 1, 2].map((idx) => {
        const px = spread + 0.45 - ((frame * 0.05 + idx * 0.52) % (spread + 0.5));
        return (
          <mesh key={idx} position={[px, -0.55, 0.14]}>
            <sphereGeometry args={[0.08, 14, 14]} />
            <meshBasicMaterial color="#fde047" />
          </mesh>
        );
      })}
    </group>
  );
};

export const ThreeSceneLayer: React.FC<Props> = ({
  width,
  height,
  mode,
  gumOnHole,
  isCracked,
  crackStartFrame,
  startFrame,
  endFrame,
  paneFocus,
}) => {
  return (
    <ThreeCanvas
      width={width}
      height={height}
      gl={{ alpha: true }}
      style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}
    >
      {(mode === 'cabin' || mode === 'holeMacro' || mode === 'cabinWarning') && (
        <CabinInterior3D
          gumOnHole={gumOnHole}
          isCracked={isCracked}
          crackStartFrame={crackStartFrame}
          showWarning={mode === 'cabinWarning'}
        />
      )}
      {mode === 'jetAltitude' && <Airliner3D />}
      {mode === 'pressureGauge' && <PressureGauge3D />}
      {(mode === 'threePanes' || mode === 'outerAndBackup') && (
        <ExplodedPanes3D startFrame={startFrame} endFrame={endFrame} paneFocus={paneFocus} />
      )}
    </ThreeCanvas>
  );
};
