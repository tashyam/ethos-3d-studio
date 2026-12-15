import React, { useMemo } from 'react';
import { useCurrentFrame, interpolate } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';

export type ThreeMode =
  | 'cabin'
  | 'holeMacro'
  | 'threePanes'
  | 'freezingSky'
  | 'pressureRoom'
  | 'shieldCutaway'
  | 'cabinWarning';

interface Props {
  width: number;
  height: number;
  mode: ThreeMode;
  gumOnHole: boolean;
  isCracked: boolean;
  crackStartFrame: number;
  startFrame: number;
  endFrame: number;
  paneFocus: 'all' | 'outer' | 'backup';
  pressureStage: 'gauge' | 'force';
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
    <group position={[0, -1.42, 0]}>
      <ambientLight intensity={0.95} />
      <directionalLight position={[3, 7, 5]} intensity={1.15} />

      {/* 3D Cabin Floor + Blue Aisle Strip */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[12, 12]} />
        <meshStandardMaterial color="#1e293b" roughness={0.85} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-1.35, 0.01, 0]}>
        <planeGeometry args={[0.14, 12]} />
        <meshBasicMaterial color="#38bdf8" />
      </mesh>

      {/* Curved Fuselage Wall & Ribs */}
      <mesh position={[0.2, 2.2, -1.25]}>
        <boxGeometry args={[10, 4.8, 0.22]} />
        <meshStandardMaterial color="#e2e8f0" roughness={0.55} />
      </mesh>
      {[-1.75, -0.1, 2.05].map((rx, idx) => (
        <mesh key={idx} position={[rx, 2.2, -1.1]}>
          <boxGeometry args={[0.22, 4.6, 0.16]} />
          <meshStandardMaterial color="#cbd5e1" />
        </mesh>
      ))}
      <mesh position={[0.2, 0.92, -1.08]}>
        <boxGeometry args={[10, 0.12, 0.06]} />
        <meshStandardMaterial color="#2563eb" />
      </mesh>

      {/* Overhead Luggage Bin */}
      <mesh position={[0.1, 3.38, -0.65]} rotation={[0.32, 0, 0]}>
        <boxGeometry args={[9, 0.72, 1.05]} />
        <meshStandardMaterial color="#f8fafc" />
      </mesh>

      {/* Minimal 3D Airplane Chair Aligned Under Seated Character */}
      <group position={[-0.45, 0, -0.22]}>
        <mesh position={[0.15, 0.56, 0.12]}>
          <boxGeometry args={[1.05, 0.24, 0.95]} />
          <meshStandardMaterial color="#1d4ed8" />
        </mesh>
        <mesh position={[-0.36, 1.25, 0.12]} rotation={[0, 0, 0.12]}>
          <boxGeometry args={[0.28, 1.42, 0.92]} />
          <meshStandardMaterial color="#1e40af" />
        </mesh>
        <mesh position={[-0.42, 2.02, 0.12]} rotation={[0, 0, 0.12]}>
          <boxGeometry args={[0.3, 0.36, 0.68]} />
          <meshStandardMaterial color="#3b82f6" />
        </mesh>
        <mesh position={[0.18, 0.86, 0.58]}>
          <boxGeometry args={[0.85, 0.12, 0.13]} />
          <meshStandardMaterial color="#0f172a" />
        </mesh>
        <mesh position={[0.18, 0.86, -0.34]}>
          <boxGeometry args={[0.85, 0.12, 0.13]} />
          <meshStandardMaterial color="#0f172a" />
        </mesh>
      </group>

      {/* 3D Recessed Airplane Window */}
      <group position={[0.88, 1.82, -1.08]}>
        <mesh>
          <boxGeometry args={[1.34, 1.84, 0.08]} />
          <meshStandardMaterial color="#1e293b" />
        </mesh>
        <mesh position={[0, 0, 0.03]}>
          <boxGeometry args={[1.18, 1.68, 0.06]} />
          <meshStandardMaterial color="#f8fafc" />
        </mesh>
        <mesh position={[0, 0, 0.065]}>
          <planeGeometry args={[1.04, 1.54]} />
          <meshBasicMaterial color="#38bdf8" />
        </mesh>
        <mesh position={[((frame * 0.015) % 0.76) - 0.38, 0.25, 0.07]}>
          <sphereGeometry args={[0.21, 12, 12]} />
          <meshBasicMaterial color="#ffffff" />
        </mesh>
        <mesh position={[0, -0.56, 0.075]}>
          <circleGeometry args={[0.07, 24]} />
          <meshBasicMaterial color="#090d16" />
        </mesh>

        {gumOnHole && (
          <group position={[0, -0.56, 0.09]}>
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

        {isCracked && (
          <group position={[0, -0.48, 0.085]} scale={[1, crackScale, 1]}>
            {[
              { rot: 0.38, len: 1.2, x: 0.13, y: 0.36 },
              { rot: -0.46, len: 1.15, x: -0.14, y: 0.34 },
              { rot: 0.95, len: 0.78, x: 0.22, y: 0.15 },
              { rot: -1.05, len: 0.75, x: -0.2, y: 0.13 },
              { rot: 0.08, len: 1.3, x: 0.02, y: 0.48 },
            ].map((c, idx) => (
              <mesh key={idx} position={[c.x, c.y, 0]} rotation={[0, 0, c.rot]}>
                <planeGeometry args={[0.032, c.len]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
            ))}
          </group>
        )}

        {showWarning && (
          <group position={[0, 0, 0.092]}>
            {/* Layered Frosted Condensation Blur Haze across the Window Glass */}
            <mesh position={[0, -0.02, 0]}>
              <planeGeometry args={[1.02, 1.50]} />
              <meshBasicMaterial color="#e0f2fe" transparent opacity={0.44} />
            </mesh>
            <mesh position={[0, -0.18, 0.004]}>
              <planeGeometry args={[0.96, 1.15]} />
              <meshBasicMaterial color="#bae6fd" transparent opacity={0.28} />
            </mesh>
            {/* Non-identical Multi-Scale Condensation Beads & Micro-Mist */}
            {[
              [-0.31, 0.44, 0.022], [-0.14, 0.38, 0.056], [0.19, 0.48, 0.031],
              [0.34, 0.28, 0.064], [-0.26, 0.16, 0.044], [0.04, 0.19, 0.019],
              [0.24, -0.04, 0.052], [-0.36, -0.12, 0.026], [-0.08, -0.18, 0.068],
              [0.33, -0.29, 0.035], [-0.22, -0.39, 0.049], [0.12, -0.45, 0.024],
              [-0.33, -0.56, 0.058], [0.27, -0.60, 0.041], [0.02, 0.56, 0.028],
            ].map(([dx, dy, dr], idx) => (
              <mesh
                key={idx}
                position={[dx, dy - ((frame * 0.0035 + idx * 0.09) % 0.18), 0.012]}
                scale={[1, 1.18, 0.65]}
              >
                <sphereGeometry args={[dr, 16, 16]} />
                <meshStandardMaterial color="#e0f2fe" roughness={0.08} metalness={0.15} transparent opacity={0.88} />
              </mesh>
            ))}
          </group>
        )}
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
      new THREE.Vector2(0.22, -1.2),
      new THREE.Vector2(0.35, -0.45),
      new THREE.Vector2(0.36, 0.65),
      new THREE.Vector2(0.31, 1.15),
      new THREE.Vector2(0.15, 1.48),
      new THREE.Vector2(0.0, 1.65),
    ];
    return new THREE.LatheGeometry(pts, 28);
  }, []);

  const hoverY = Math.sin(frame * 0.08) * 0.1;
  const bankZ = Math.sin(frame * 0.06) * 0.08;

  return (
    <group position={[0.56, 0.3 + hoverY, 0]} rotation={[0.2, -0.55, bankZ]} scale={[0.68, 0.68, 0.68]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[4, 8, 5]} intensity={1.35} />

      <mesh geometry={fuselageGeo} rotation={[0, 0, -Math.PI / 2]}>
        <meshStandardMaterial color="#f8fafc" roughness={0.35} />
      </mesh>

      <mesh position={[0.08, -0.02, 0]} rotation={[0, 0, Math.PI / 2]}>
        <cylinderGeometry args={[0.366, 0.366, 1.35, 28, 1, true]} />
        <meshStandardMaterial color="#1d4ed8" side={THREE.DoubleSide} />
      </mesh>

      <mesh position={[1.25, 0.15, 0.19]} rotation={[0, 0.3, -0.35]}>
        <boxGeometry args={[0.26, 0.13, 0.24]} />
        <meshBasicMaterial color="#0f172a" />
      </mesh>

      {[-0.5, -0.22, 0.06, 0.34, 0.62, 0.88].map((wx, idx) => (
        <mesh key={idx} position={[wx, 0.1, 0.368]}>
          <circleGeometry args={[0.036, 12]} />
          <meshBasicMaterial color="#fef08a" />
        </mesh>
      ))}

      <mesh position={[-1.32, 0.56, 0.02]} rotation={[0, 0, 0.38]}>
        <boxGeometry args={[0.48, 0.85, 0.06]} />
        <meshStandardMaterial color="#ef4444" />
      </mesh>
      <mesh position={[-1.25, 0.12, 0]} rotation={[0, 0.25, 0]}>
        <boxGeometry args={[0.35, 0.05, 1.15]} />
        <meshStandardMaterial color="#cbd5e1" />
      </mesh>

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
    </group>
  );
};

const PressureGauge3D: React.FC<{ stage: 'gauge' | 'force' }> = ({ stage }) => {
  const frame = useCurrentFrame();
  const needleRot = stage === 'force' ? -0.95 + Math.sin(frame * 0.45) * 0.18 : -0.35 + Math.sin(frame * 0.2) * 0.45;
  const scalePulse = stage === 'force' ? 1.05 + Math.sin(frame * 0.3) * 0.05 : 0.95;

  return (
    <group position={[0.58, 0.28, 0]} scale={[scalePulse, scalePulse, scalePulse]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[3, 6, 5]} intensity={1.2} />

      <mesh position={[0, 0, -0.06]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.96, 0.96, 0.14, 36]} />
        <meshStandardMaterial color="#0f172a" />
      </mesh>
      <mesh position={[0, 0, 0.02]}>
        <circleGeometry args={[0.84, 36]} />
        <meshBasicMaterial color="#f8fafc" />
      </mesh>
      <mesh position={[0, 0, 0.03]} rotation={[0, 0, -0.45]}>
        <ringGeometry args={[0.54, 0.78, 20, 1, 0, 1.35]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>
      <group position={[0, 0, 0.04]} rotation={[0, 0, needleRot]}>
        <mesh position={[0, 0.29, 0]}>
          <boxGeometry args={[0.055, 0.58, 0.04]} />
          <meshBasicMaterial color="#0f172a" />
        </mesh>
      </group>
      <mesh position={[0, 0, 0.06]}>
        <sphereGeometry args={[0.09, 16, 16]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>

      {[-0.92, 0.92].map((ax, i) => {
        const push = Math.sin(frame * 0.28 + i) * 0.14;
        return (
          <group key={i} position={[ax + (ax > 0 ? push : -push), 0, 0]} rotation={[0, 0, ax > 0 ? -Math.PI / 2 : Math.PI / 2]}>
            <mesh position={[0, -0.16, 0]}>
              <cylinderGeometry args={[0.038, 0.038, 0.22, 12]} />
              <meshBasicMaterial color="#ef4444" />
            </mesh>
            <mesh position={[0, 0.05, 0]}>
              <coneGeometry args={[0.12, 0.24, 14]} />
              <meshBasicMaterial color="#ef4444" />
            </mesh>
          </group>
        );
      })}
    </group>
  );
};

const ExplodedPanes3D: React.FC<{
  startFrame: number;
  endFrame: number;
  paneFocus: 'all' | 'outer' | 'backup';
}> = ({ startFrame, endFrame, paneFocus }) => {
  const frame = useCurrentFrame();
  const rotY = interpolate(frame, [startFrame, Math.max(startFrame + 1, endFrame)], [-0.38, 0.38], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const spread = interpolate(frame, [startFrame, startFrame + 16], [0.22, 0.72], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <group position={[0.58, 0.24, 0]} rotation={[0.14, rotY, 0]} scale={[0.86, 0.86, 0.86]}>
      <ambientLight intensity={1.15} />
      <directionalLight position={[4, 6, 5]} intensity={1.25} />

      <mesh position={[-spread, 0, 0]}>
        <boxGeometry args={[0.18, 2.2, 1.5]} />
        <meshStandardMaterial
          color={paneFocus === 'outer' ? '#f59e0b' : '#38bdf8'}
          transparent
          opacity={paneFocus === 'outer' ? 0.95 : 0.82}
        />
      </mesh>

      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.12, 2.2, 1.5]} />
        <meshStandardMaterial
          color={paneFocus === 'backup' ? '#22d3ee' : '#7dd3fc'}
          transparent
          opacity={paneFocus === 'backup' ? 0.96 : 0.68}
        />
      </mesh>

      <mesh position={[spread, 0, 0]}>
        <boxGeometry args={[0.09, 2.2, 1.5]} />
        <meshStandardMaterial color="#e0f2fe" transparent opacity={0.65} />
      </mesh>
      <mesh position={[spread + 0.06, -0.52, 0]} rotation={[0, Math.PI / 2, 0]}>
        <circleGeometry args={[0.15, 24]} />
        <meshBasicMaterial color="#ef4444" />
      </mesh>

      {[0, 1, 2].map((idx) => {
        const px = spread + 0.38 - ((frame * 0.045 + idx * 0.45) % (spread + 0.42));
        return (
          <mesh key={idx} position={[px, -0.52, 0.14]}>
            <sphereGeometry args={[0.075, 14, 14]} />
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
  pressureStage,
}) => {
  return (
    <ThreeCanvas
      width={width}
      height={height}
      camera={{ position: [0, 0, 6.2], fov: 50 }}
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
      {mode === 'freezingSky' && <Airliner3D />}
      {mode === 'pressureRoom' && <PressureGauge3D stage={pressureStage} />}
      {(mode === 'threePanes' || mode === 'shieldCutaway') && (
        <ExplodedPanes3D startFrame={startFrame} endFrame={endFrame} paneFocus={paneFocus} />
      )}
    </ThreeCanvas>
  );
};
