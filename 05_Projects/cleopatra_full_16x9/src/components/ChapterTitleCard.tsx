import React from 'react';
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { EpisodeChapter } from '../types';

const ROMAN_NUMERALS = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];

interface ChapterTitleCardProps {
  chapter: EpisodeChapter;
}

export const ChapterTitleCard: React.FC<ChapterTitleCardProps> = ({ chapter }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = Math.max(12, chapter.introFrames || 36);

  const enter = spring({
    frame,
    fps,
    config: { damping: 18, stiffness: 160, mass: 0.85 },
  });

  const textOpacity = interpolate(frame, [0, 5, dur - 7, dur], [0.25, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const ruleWidth = interpolate(enter, [0, 1], [60, 440]);
  const scale = interpolate(frame, [0, dur], [1.03, 1.0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const roman = ROMAN_NUMERALS[chapter.sceneNumber] ?? String(chapter.sceneNumber);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#0C090A',
        justifyContent: 'center',
        alignItems: 'center',
        overflow: 'hidden',
      }}
    >
      {/* Subtle warm brazier radial glow matching Macedonian stone hall palette */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(circle at 50% 48%, rgba(110, 31, 42, 0.34) 0%, rgba(242, 184, 75, 0.11) 40%, rgba(10, 8, 9, 0.96) 78%)',
        }}
      />

      {/* Subtle ink frame border */}
      <div
        style={{
          position: 'absolute',
          inset: 44,
          border: '1px solid rgba(242, 184, 75, 0.22)',
          pointerEvents: 'none',
        }}
      />

      {/* Drifting subtle embers */}
      {[0, 1, 2, 3, 4, 5].map((idx) => {
        const y = 780 - ((frame * (1.8 + idx * 0.35) + idx * 95) % 520);
        const x = 320 + idx * 240 + Math.sin(frame * 0.09 + idx) * 28;
        return (
          <div
            key={idx}
            style={{
              position: 'absolute',
              left: x,
              top: y,
              width: idx % 2 === 0 ? 5 : 3,
              height: idx % 2 === 0 ? 5 : 3,
              borderRadius: '50%',
              backgroundColor: '#F2B84B',
              opacity: 0.35,
              boxShadow: '0 0 10px #F2B84B',
            }}
          />
        );
      })}

      {/* Center Act/Chapter Plaque */}
      <div
        style={{
          opacity: textOpacity,
          transform: `scale(${scale.toFixed(4)}) translateY(${interpolate(enter, [0, 1], [14, 0]).toFixed(1)}px)`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          textAlign: 'center',
          maxWidth: 1280,
          padding: '0 80px',
        }}
      >
        {/* Minimal 16-ray Macedonian Vergina Sunburst motif */}
        <svg
          width={56}
          height={56}
          viewBox="-32 -32 64 64"
          style={{
            marginBottom: 18,
            opacity: 0.9,
            transform: `rotate(${(frame * 0.45).toFixed(2)}deg)`,
          }}
        >
          <circle cx={0} cy={0} r={6} fill="#F2B84B" />
          {Array.from({ length: 12 }).map((_, i) => {
            const ang = (i * 30 * Math.PI) / 180;
            const len = i % 2 === 0 ? 25 : 17;
            return (
              <line
                key={i}
                x1={Math.cos(ang) * 8}
                y1={Math.sin(ang) * 8}
                x2={Math.cos(ang) * len}
                y2={Math.sin(ang) * len}
                stroke="#F2B84B"
                strokeWidth={i % 2 === 0 ? 2.2 : 1.3}
                strokeLinecap="round"
              />
            );
          })}
        </svg>

        <div
          style={{
            fontFamily: 'system-ui, sans-serif',
            fontSize: 20,
            fontWeight: 800,
            letterSpacing: '0.28em',
            color: '#F2B84B',
            textTransform: 'uppercase',
            marginBottom: 14,
          }}
        >
          CHAPTER {roman} · {chapter.eraLabel}
        </div>

        <div
          style={{
            fontFamily: 'Georgia, "Times New Roman", serif',
            fontSize: 54,
            fontWeight: 700,
            lineHeight: 1.18,
            color: '#FFFDF7',
            textShadow: '0 6px 26px rgba(0,0,0,0.9)',
          }}
        >
          {chapter.title}
        </div>

        <div
          style={{
            marginTop: 22,
            height: 2,
            width: ruleWidth,
            background:
              'linear-gradient(90deg, rgba(242,184,75,0) 0%, #F2B84B 50%, rgba(242,184,75,0) 100%)',
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
