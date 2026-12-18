import React from 'react';
import {
  AbsoluteFill,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
} from 'remotion';
import { ShotItem } from '../types';

interface VideoClipShotProps {
  shot: ShotItem;
}

/**
 * Full-bleed 1080x1920 animated shot via <OffthreadVideo>.
 * Applies consistent warm-amber dark edge vignetting, matched shadow/contrast grading,
 * and optional soft ease-in / push-in / fade-to-black without shutter bars or comic frames.
 */
export const VideoClipShot: React.FC<VideoClipShotProps> = ({ shot }) => {
  const frame = useCurrentFrame();
  const dur = shot.durationInFrames;
  const m = shot.motion ?? {};

  if (!shot.videoSrc) {
    return <AbsoluteFill style={{ backgroundColor: '#000000' }} />;
  }

  const pushTo = m.pushScaleTo ?? 1.0;
  const scale =
    pushTo !== 1.0
      ? interpolate(frame, [0, dur], [1.0, pushTo], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 1.0;

  const fadeInBlack =
    m.fadeInFrames && m.fadeInFrames > 0
      ? interpolate(frame, [0, m.fadeInFrames], [1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 0;

  const fadeOutBlack =
    m.fadeOutFrames && m.fadeOutFrames > 0
      ? interpolate(frame, [dur - m.fadeOutFrames, dur], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 0;

  const blackOverlay = Math.max(fadeInBlack, fadeOutBlack);

  const filterStr = m.shadowContrastBoost
    ? 'contrast(1.07) saturate(0.96) brightness(0.96)'
    : 'contrast(1.02) saturate(1.02)';

  return (
    <AbsoluteFill style={{ backgroundColor: '#000000', overflow: 'hidden' }}>
      <OffthreadVideo
        src={staticFile(shot.videoSrc)}
        muted
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `scale(${scale.toFixed(4)})`,
          transformOrigin: m.pushOrigin ?? '50% 50%',
          filter: filterStr,
        }}
      />

      {/* Subtle cool moonlit wash on Shot 7 exit */}
      {m.coolMoonlight && (
        <AbsoluteFill
          style={{
            pointerEvents: 'none',
            background:
              'linear-gradient(180deg, rgba(16,28,54,0.34) 0%, rgba(12,20,38,0.18) 60%, rgba(4,7,14,0.52) 100%)',
          }}
        />
      )}

      {/* Consistent subtle warm-amber dark edge vignette across all 7 shots */}
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          background:
            'radial-gradient(ellipse at 50% 42%, rgba(242,184,75,0.03) 34%, rgba(12,9,7,0.44) 100%), linear-gradient(180deg, rgba(10,7,5,0.28) 0%, rgba(0,0,0,0) 14%, rgba(0,0,0,0) 70%, rgba(8,6,4,0.58) 100%)',
        }}
      />

      {blackOverlay > 0.005 && (
        <AbsoluteFill
          style={{
            backgroundColor: '#000000',
            opacity: blackOverlay,
            pointerEvents: 'none',
          }}
        />
      )}
    </AbsoluteFill>
  );
};
