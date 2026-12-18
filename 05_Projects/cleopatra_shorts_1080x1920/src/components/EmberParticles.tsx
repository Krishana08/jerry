import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { SHORTS_HEIGHT, SHORTS_WIDTH } from '../types';

interface EmberParticlesProps {
  count?: number;
  seedOffset?: number;
  opacity?: number;
}

/** Deterministic drifting torchlight embers & banquet dust specs (zero Math.random). */
export const EmberParticles: React.FC<EmberParticlesProps> = ({
  count = 22,
  seedOffset = 0,
  opacity = 0.72,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const particles = Array.from({ length: count }, (_, i) => {
    const s = i + 1 + seedOffset * 31;
    const baseX = ((s * 173) % 980) + 50;
    const baseY = ((s * 317) % 1840) + 40;
    const speedY = 38 + ((s * 19) % 52);
    const swayAmp = 14 + ((s * 11) % 24);
    const swayFreq = 0.9 + ((s * 7) % 10) * 0.14;
    const r = i % 3 === 0 ? 4.2 : i % 2 === 0 ? 2.8 : 1.9;
    const y = ((baseY - t * speedY) % (SHORTS_HEIGHT + 80) + SHORTS_HEIGHT + 80) % (SHORTS_HEIGHT + 80) - 40;
    const x = baseX + Math.sin(t * swayFreq + s) * swayAmp;
    const glow = 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(t * 3.4 + s * 1.7));
    const col = i % 4 === 0 ? '#E6DCC8' : '#F2B84B';
    return { x, y, r, glow, col };
  });

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', opacity }}>
      <svg
        viewBox={`0 0 ${SHORTS_WIDTH} ${SHORTS_HEIGHT}`}
        width={SHORTS_WIDTH}
        height={SHORTS_HEIGHT}
      >
        {particles.map((p, idx) => (
          <circle
            key={idx}
            cx={p.x}
            cy={p.y}
            r={p.r}
            fill={p.col}
            opacity={p.glow}
          />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
