import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { ShotItem } from '../types';

interface SpeakerCaptionsProps {
  shots: ShotItem[];
}

/**
 * Shorts-Safe Razor-Sharp Movie Subtitles:
 *  - Lower safe zone: bottom 500px, left 72px, right 192px (clears Shorts UI & handle overlays)
 *  - Feathered lower dark gradient scrim ONLY behind caption band (rgba(0,0,0,0.40) -> 0%)
 *  - Crisp dark stroke (3px rgba(10,8,6,0.92), paintOrder: 'stroke fill') + soft drop shadow
 *  - Color coding:
 *      * Philip II spoken dialogue (Shot 3): #F2B84B (warm gold, bold upright)
 *      * Cleopatra spoken dialogue (Shot 5): #FFFDF7 (crisp ivory white, bold upright)
 *      * Inner monologue (Shots 1,2,4,6,7): #E6DCC8 (muted cream, italic semi-bold)
 */
export const SpeakerCaptions: React.FC<SpeakerCaptionsProps> = ({ shots }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  let activeText: string | null = null;
  let activeColor = '#FFFDF7';
  let isInner = false;
  let chunkAgeSec = 0;

  for (const sh of shots) {
    if (!sh.captionChunks || sh.captionChunks.length === 0) continue;
    const ch = sh.captionChunks.find((c) => t >= c.startSec && t < c.endSec);
    if (ch) {
      activeText = ch.text;
      isInner = sh.dialogueType === 'inner_monologue';
      activeColor = isInner
        ? '#E6DCC8'
        : sh.speaker === 'philip'
          ? '#F2B84B'
          : '#FFFDF7';
      chunkAgeSec = t - ch.startSec;
      break;
    }
  }

  if (!activeText) return null;

  const popScale = interpolate(chunkAgeSec, [0, 0.06], [0.97, 1.0], {
    extrapolateRight: 'clamp',
  });
  const op = interpolate(chunkAgeSec, [0, 0.05], [0.7, 1.0], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {/* Soft feathered dark scrim strictly behind lower caption band */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 390,
          height: 360,
          background:
            'linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.40) 48%, rgba(0,0,0,0.34) 72%, rgba(0,0,0,0) 100%)',
          opacity: op,
          pointerEvents: 'none',
        }}
      />

      <div
        style={{
          position: 'absolute',
          left: 72,
          right: 192,
          bottom: 500,
          display: 'flex',
          justifyContent: 'center',
          textAlign: 'center',
          opacity: op,
          transform: `scale(${popScale})`,
        }}
      >
        <span
          style={{
            fontFamily: isInner
              ? 'Georgia, "Times New Roman", serif'
              : 'system-ui, -apple-system, BlinkMacSystemFont, sans-serif',
            fontSize: isInner ? 44 : 47,
            fontWeight: isInner ? 600 : 800,
            fontStyle: isInner ? 'italic' : 'normal',
            lineHeight: 1.24,
            letterSpacing: isInner ? '0.012em' : '0.016em',
            color: activeColor,
            WebkitTextStroke: '3px rgba(10, 8, 6, 0.92)',
            paintOrder: 'stroke fill',
            textShadow:
              '0 4px 14px rgba(0, 0, 0, 0.92), 0 2px 4px rgba(0, 0, 0, 0.96)',
          }}
        >
          {activeText}
        </span>
      </div>
    </AbsoluteFill>
  );
};
