import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame } from 'remotion';
import { EmberParticles } from './EmberParticles';

interface PovBlackoutShotProps {
  durationInFrames: number;
}

/**
 * Shot 8 (`0:28.0–0:30.0`): Pure Cinematic Blackout.
 * No title card, no documentary slate—just a smooth ease into pure night black
 * with faint dying embers fading to nothing before 0:30.0.
 */
export const PovBlackoutShot: React.FC<PovBlackoutShotProps> = ({
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const dyingEmbers = interpolate(
    frame,
    [0, Math.max(12, Math.floor(durationInFrames * 0.72))],
    [0.24, 0],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    }
  );

  return (
    <AbsoluteFill style={{ backgroundColor: '#000000', overflow: 'hidden' }}>
      {dyingEmbers > 0.005 && (
        <EmberParticles count={10} seedOffset={88} opacity={dyingEmbers} />
      )}
    </AbsoluteFill>
  );
};
