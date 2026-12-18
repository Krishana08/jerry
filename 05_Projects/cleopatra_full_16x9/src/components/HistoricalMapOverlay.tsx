import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';

interface HistoricalMapOverlayProps {
  preset: 'rewind_to_pella' | 'macedon_phalanx' | 'conquest_to_egypt';
  localFrame: number;
  durationFrames: number;
}

/** Animated 16:9 SVG Historical Route & Strategic Callout Overlay. */
export const HistoricalMapOverlay: React.FC<HistoricalMapOverlayProps> = ({
  preset,
  localFrame,
  durationFrames,
}) => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  const progress = Math.min(1, localFrame / Math.max(12, durationFrames * 0.72));
  const dashOffset = 900 * (1 - progress);
  const pulse = 0.65 + 0.35 * Math.sin((frame / fps) * 4.2);

  if (preset === 'rewind_to_pella') {
    return (
      <AbsoluteFill style={{ pointerEvents: 'none' }}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <path
            d="M 1180 740 Q 980 510 790 290"
            fill="none"
            stroke="#F2B84B"
            strokeWidth="6"
            strokeDasharray="18 14"
            strokeDashoffset={dashOffset}
            strokeLinecap="round"
          />
          <circle cx="1180" cy="740" r="14" fill="#FFFDF7" stroke="#0B090A" strokeWidth="4" />
          <circle cx="790" cy="290" r={16 * pulse + 4} fill="#F2B84B" fillOpacity="0.28" />
          <circle cx="790" cy="290" r="14" fill="#F2B84B" stroke="#0B090A" strokeWidth="4" />
          <rect x="1205" y="716" width="270" height="46" rx="8" fill="#141011" fillOpacity="0.88" stroke="#F2B84B" strokeWidth="2" />
          <text x="1340" y="746" textAnchor="middle" fill="#FFFDF7" fontSize="22" fontWeight="700" fontFamily="Georgia, serif">ALEXANDRIA · 30 BC</text>
          <rect x="500" y="266" width="265" height="46" rx="8" fill="#6E1F2A" fillOpacity="0.92" stroke="#F2B84B" strokeWidth="2" />
          <text x="632" y="296" textAnchor="middle" fill="#FFFDF7" fontSize="22" fontWeight="800" fontFamily="Georgia, serif">PELLA · 337 BC</text>
        </svg>
      </AbsoluteFill>
    );
  }

  if (preset === 'macedon_phalanx') {
    return (
      <AbsoluteFill style={{ pointerEvents: 'none' }}>
        <svg viewBox="0 0 1920 1080" width="1920" height="1080">
          <path
            d="M 860 280 L 970 590"
            fill="none"
            stroke="#FF5544"
            strokeWidth="7"
            strokeDasharray="16 12"
            strokeDashoffset={dashOffset}
          />
          <circle cx="860" cy="280" r={18 * pulse} fill="#F2B84B" fillOpacity="0.35" />
          <circle cx="860" cy="280" r="12" fill="#F2B84B" stroke="#0B090A" strokeWidth="3" />
          <circle cx="970" cy="590" r="12" fill="#FF5544" stroke="#0B090A" strokeWidth="3" />
          <rect x="580" y="256" width="250" height="44" rx="7" fill="#141011" fillOpacity="0.88" stroke="#F2B84B" strokeWidth="2" />
          <text x="705" y="285" textAnchor="middle" fill="#F2B84B" fontSize="21" fontWeight="700" fontFamily="Georgia, serif">PELLA PHALANX</text>
          <rect x="995" y="568" width="220" height="44" rx="7" fill="#141011" fillOpacity="0.88" stroke="#FF5544" strokeWidth="2" />
          <text x="1105" y="597" textAnchor="middle" fill="#FFFDF7" fontSize="21" fontWeight="700" fontFamily="Georgia, serif">ATHENS &amp; THEBES</text>
        </svg>
      </AbsoluteFill>
    );
  }

  // conquest_to_egypt
  const yearVal = Math.round(interpolate(progress, [0, 1], [336, 323]));
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <svg viewBox="0 0 1920 1080" width="1920" height="1080">
        <path
          d="M 520 340 Q 920 300 1320 490 Q 1120 690 960 760"
          fill="none"
          stroke="#F2B84B"
          strokeWidth="6"
          strokeDasharray="18 12"
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
        />
        <circle cx="520" cy="340" r="12" fill="#F2B84B" stroke="#0B090A" strokeWidth="3" />
        <circle cx="1320" cy="490" r="12" fill="#FF7744" stroke="#0B090A" strokeWidth="3" />
        <circle cx="960" cy="760" r={16 * pulse + 4} fill="#F2B84B" fillOpacity="0.32" />
        <circle cx="960" cy="760" r="14" fill="#FFFDF7" stroke="#0B090A" strokeWidth="4" />
        <rect x="780" y="795" width="360" height="48" rx="8" fill="#141011" fillOpacity="0.90" stroke="#F2B84B" strokeWidth="2" />
        <text x="960" y="827" textAnchor="middle" fill="#F2B84B" fontSize="22" fontWeight="800" fontFamily="Georgia, serif">
          PTOLEMAIC EGYPT · {yearVal} BC
        </text>
      </svg>
    </AbsoluteFill>
  );
};
