import React from 'react';
import { Easing, interpolate, useCurrentFrame } from 'remotion';
import { CharacterId, SubtitleWord } from '../types';

export const CROSS_DISSOLVE_FRAMES = 12;

interface KenBurnsLayerProps {
  children: React.ReactNode;
  durationFrames: number;
  startScale?: number;
  endScale?: number;
  startX?: number;
  endX?: number;
  startY?: number;
  endY?: number;
  style?: React.CSSProperties;
}

export const KenBurnsLayer: React.FC<KenBurnsLayerProps> = ({
  children,
  durationFrames,
  startScale = 1.0,
  endScale = 1.07,
  startX = 0,
  endX = -14,
  startY = 0,
  endY = -6,
  style,
}) => {
  const frame = useCurrentFrame();
  const safeDuration = Math.max(2, durationFrames);
  const progress = interpolate(frame, [0, safeDuration], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.ease),
  });

  const scale = interpolate(progress, [0, 1], [startScale, endScale]);
  const tx = interpolate(progress, [0, 1], [startX, endX]);
  const ty = interpolate(progress, [0, 1], [startY, endY]);

  return (
    <div
      style={{
        width: '100%',
        height: '100%',
        overflow: 'hidden',
        position: 'relative',
        ...style,
      }}
    >
      <div
        style={{
          width: '100%',
          height: '100%',
          transform: `translate3d(${tx}px, ${ty}px, 0) scale(${scale})`,
          transformOrigin: '50% 45%',
        }}
      >
        {children}
      </div>
    </div>
  );
};

interface CrossDissolveProps {
  children: React.ReactNode;
  durationFrames: number;
  fadeInFrames?: number;
  fadeOutFrames?: number;
}

export const CrossDissolve: React.FC<CrossDissolveProps> = ({
  children,
  durationFrames,
  fadeInFrames = CROSS_DISSOLVE_FRAMES,
  fadeOutFrames = CROSS_DISSOLVE_FRAMES,
}) => {
  const frame = useCurrentFrame();
  const fadeIn =
    fadeInFrames > 0
      ? interpolate(frame, [0, fadeInFrames], [0, 1], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 1;
  const fadeOut =
    fadeOutFrames > 0
      ? interpolate(
          frame,
          [Math.max(0, durationFrames - fadeOutFrames), durationFrames],
          [1, 0],
          {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          }
        )
      : 1;

  return (
    <div style={{ width: '100%', height: '100%', opacity: fadeIn * fadeOut }}>
      {children}
    </div>
  );
};

export interface ImpactEvent {
  frame: number;
  intensity?: number;
  flashColor?: string;
  durationFrames?: number;
}

interface ImpactBeatContainerProps {
  children: React.ReactNode;
  impacts: ImpactEvent[];
}

export const ImpactBeatContainer: React.FC<ImpactBeatContainerProps> = ({
  children,
  impacts,
}) => {
  const frame = useCurrentFrame();

  let totalShakeX = 0;
  let totalShakeY = 0;
  let totalRot = 0;
  let flashOpacity = 0;
  let activeFlashColor = '#ffd28a';

  for (const imp of impacts) {
    const dur = imp.durationFrames ?? 20;
    const dt = frame - imp.frame;
    if (dt >= 0 && dt < dur) {
      const decay = Math.pow(1 - dt / dur, 2.1);
      const amp = (imp.intensity ?? 22) * decay;
      totalShakeX += Math.sin(dt * 2.3) * amp;
      totalShakeY += Math.cos(dt * 3.1) * amp * 0.7;
      totalRot += Math.sin(dt * 1.9) * decay * 1.1;

      if (dt < 8) {
        const localFlash = interpolate(dt, [0, 2, 8], [0.78, 0.55, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        });
        if (localFlash > flashOpacity) {
          flashOpacity = localFlash;
          activeFlashColor = imp.flashColor ?? '#ffd28a';
        }
      }
    }
  }

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative', overflow: 'hidden' }}>
      <div
        style={{
          width: '100%',
          height: '100%',
          transform: `translate3d(${totalShakeX}px, ${totalShakeY}px, 0) rotate(${totalRot}deg) scale(${
            flashOpacity > 0.05 ? 1.03 : 1
          })`,
        }}
      >
        {children}
      </div>
      {flashOpacity > 0.01 && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            background: activeFlashColor,
            opacity: flashOpacity,
            mixBlendMode: 'screen',
            pointerEvents: 'none',
            zIndex: 30,
          }}
        />
      )}
    </div>
  );
};

export type MapRoutePreset =
  | 'alexandria-to-pella-rewind'
  | 'macedon-pella'
  | 'persia-egypt-conquest'
  | 'vergina-amphipolis';

interface HistoricalMapOverlayProps {
  preset: MapRoutePreset;
  startFrame?: number;
  durationFrames?: number;
  opacity?: number;
  compact?: boolean;
}

const MAP_CONFIGS: Record<
  MapRoutePreset,
  {
    title: string;
    eraStart: string;
    eraEnd: string;
    points: { name: string; x: number; y: number }[];
    pathD: string;
    zoomCenter: { x: number; y: number };
  }
> = {
  'alexandria-to-pella-rewind': {
    title: 'CHRONO-REWIND: 300 YEARS BACK',
    eraStart: '30 BC — ALEXANDRIA',
    eraEnd: '337 BC — PELLA, MACEDONIA',
    points: [
      { name: 'ALEXANDRIA', x: 1120, y: 800 },
      { name: 'AEGEAN SEA', x: 760, y: 520 },
      { name: 'PELLA', x: 460, y: 260 },
    ],
    pathD: 'M 1120 800 Q 920 620 760 520 T 460 260',
    zoomCenter: { x: 460, y: 260 },
  },
  'macedon-pella': {
    title: 'KINGDOM OF MACEDON — 337 BC',
    eraStart: '337 BC',
    eraEnd: 'ROYAL CAPITAL: PELLA',
    points: [
      { name: 'PELLA', x: 540, y: 340 },
      { name: 'AIGAI (VERGINA)', x: 500, y: 430 },
      { name: 'AMPHIPOLIS', x: 720, y: 310 },
    ],
    pathD: 'M 540 340 L 500 430 M 540 340 L 720 310',
    zoomCenter: { x: 560, y: 360 },
  },
  'persia-egypt-conquest': {
    title: 'THE CONQUEST THAT MADE THE PTOLEMIES',
    eraStart: '334 BC — HELLESPONT',
    eraEnd: '323 BC — ALEXANDRIA / EGYPT',
    points: [
      { name: 'PELLA', x: 310, y: 270 },
      { name: 'GAUGAMELA (PERSIA)', x: 1160, y: 420 },
      { name: 'EGYPT (PTOLEMY)', x: 760, y: 760 },
    ],
    pathD: 'M 310 270 Q 760 240 1160 420 Q 980 650 760 760',
    zoomCenter: { x: 760, y: 760 },
  },
  'vergina-amphipolis': {
    title: 'THE ROYAL TOMBS OF MACEDONIA',
    eraStart: 'VERGINA (AIGAI)',
    eraEnd: 'AMPHIPOLIS (KASTA TOMB)',
    points: [
      { name: 'VERGINA (PHILIP II?)', x: 480, y: 540 },
      { name: 'AMPHIPOLIS (WHO LIES HERE?)', x: 1080, y: 420 },
    ],
    pathD: 'M 480 540 Q 780 390 1080 420',
    zoomCenter: { x: 780, y: 470 },
  },
};

export const HistoricalMapOverlay: React.FC<HistoricalMapOverlayProps> = ({
  preset,
  startFrame = 0,
  durationFrames = 180,
  opacity = 0.9,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const cfg = MAP_CONFIGS[preset];
  const local = Math.max(0, frame - startFrame);
  const progress = interpolate(local, [0, Math.max(20, durationFrames * 0.72)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });

  const zoomScale = interpolate(progress, [0, 1], [1.0, 1.15]);
  const dashOffset = interpolate(progress, [0, 1], [1400, 0]);

  return (
    <div
      style={{
        position: compact ? 'relative' : 'absolute',
        inset: compact ? undefined : 0,
        width: '100%',
        height: '100%',
        opacity,
        pointerEvents: 'none',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <svg
        viewBox="0 0 1600 960"
        style={{
          width: '100%',
          height: '100%',
          background:
            'radial-gradient(circle at 50% 50%, rgba(44, 32, 18, 0.45) 0%, rgba(12, 9, 6, 0.78) 100%)',
        }}
      >
        <defs>
          <filter id="mapGoldGlow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        <g
          transform={`translate(${800 - cfg.zoomCenter.x * (zoomScale - 1) * 0.45}, ${
            480 - cfg.zoomCenter.y * (zoomScale - 1) * 0.45
          }) scale(${zoomScale}) translate(-800, -480)`}
        >
          <g stroke="rgba(212, 175, 55, 0.14)" strokeWidth="1">
            {[200, 400, 600, 800, 1000, 1200, 1400].map((x) => (
              <line key={`vx-${x}`} x1={x} y1={60} x2={x} y2={900} />
            ))}
            {[160, 320, 480, 640, 800].map((y) => (
              <line key={`hz-${y}`} x1={100} y1={y} x2={1500} y2={y} />
            ))}
          </g>

          <path
            d="M 180 140 L 580 140 L 660 280 L 540 460 L 420 560 L 340 440 L 210 380 Z"
            fill="rgba(186, 152, 98, 0.14)"
            stroke="rgba(212, 175, 55, 0.35)"
            strokeWidth="2"
          />
          <path
            d="M 760 240 L 1380 200 L 1420 580 L 1060 620 L 820 440 Z"
            fill="rgba(186, 152, 98, 0.12)"
            stroke="rgba(212, 175, 55, 0.3)"
            strokeWidth="2"
          />
          <path
            d="M 640 720 L 1220 700 L 1180 890 L 680 880 Z"
            fill="rgba(186, 152, 98, 0.14)"
            stroke="rgba(212, 175, 55, 0.35)"
            strokeWidth="2"
          />

          <path
            d={cfg.pathD}
            fill="none"
            stroke="#e6c367"
            strokeWidth="5"
            strokeDasharray="1400"
            strokeDashoffset={dashOffset}
            strokeLinecap="round"
            filter="url(#mapGoldGlow)"
          />

          {cfg.points.map((pt, idx) => {
            const threshold = idx / Math.max(1, cfg.points.length - 1);
            const pinScale = interpolate(
              progress,
              [Math.max(0, threshold - 0.15), threshold + 0.05],
              [0, 1],
              { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
            );
            const pulse = 1 + 0.18 * Math.sin((frame + idx * 11) * 0.12);
            return (
              <g
                key={pt.name}
                transform={`translate(${pt.x}, ${pt.y}) scale(${pinScale})`}
              >
                <circle
                  r={22 * pulse}
                  fill="rgba(230, 195, 103, 0.18)"
                  stroke="#e6c367"
                  strokeWidth="1.5"
                />
                <circle r={8} fill="#f5d98a" />
                <rect
                  x={16}
                  y={-18}
                  width={Math.max(130, pt.name.length * 13 + 28)}
                  height={34}
                  rx={6}
                  fill="rgba(14, 10, 7, 0.85)"
                  stroke="rgba(230, 195, 103, 0.55)"
                />
                <text
                  x={28}
                  y={5}
                  fill="#f8ecd1"
                  fontFamily="Georgia, serif"
                  fontSize="18"
                  fontWeight="bold"
                  letterSpacing="1.5"
                >
                  {pt.name}
                </text>
              </g>
            );
          })}
        </g>

        <g transform="translate(80, 60)">
          <rect
            width="640"
            height="86"
            rx="8"
            fill="rgba(12, 9, 7, 0.82)"
            stroke="rgba(230, 195, 103, 0.45)"
          />
          <text
            x="24"
            y="34"
            fill="#e6c367"
            fontFamily="Georgia, serif"
            fontSize="20"
            fontWeight="bold"
            letterSpacing="2.5"
          >
            {cfg.title}
          </text>
          <text
            x="24"
            y="66"
            fill="#f2e8cf"
            fontFamily="system-ui, sans-serif"
            fontSize="18"
            letterSpacing="1.2"
          >
            {progress < 0.5 ? cfg.eraStart : cfg.eraEnd}
          </text>
        </g>
      </svg>
    </div>
  );
};

const SPEAKER_COLORS: Record<CharacterId, string> = {
  vespera: '#e6c367',
  narrator: '#cbb89d',
  philip: '#d97b59',
  alexander: '#7eb6e6',
  olympias: '#c77dff',
  princess_cleopatra: '#f2a2c8',
  cleopatra_eurydice: '#e89878',
  pausanias: '#d64545',
  ptolemy: '#8bc39a',
  attalus: '#b89470',
  unknown: '#e0d6c2',
};

interface SubtitleBarProps {
  speaker: string;
  characterId: CharacterId;
  text: string;
  words?: SubtitleWord[];
  sceneFrame?: number;
  isVespera?: boolean;
}

export const SubtitleBar: React.FC<SubtitleBarProps> = ({
  speaker,
  characterId,
  text,
  words,
  sceneFrame = 0,
  isVespera = false,
}) => {
  if (!text) return null;
  const badgeColor = isVespera ? '#e6c367' : SPEAKER_COLORS[characterId] ?? '#e0d6c2';

  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 0,
        padding: '28px 110px 38px',
        background:
          'linear-gradient(to top, rgba(6, 4, 8, 0.94) 0%, rgba(6, 4, 8, 0.72) 58%, rgba(6, 4, 8, 0) 100%)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        zIndex: 25,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          marginBottom: 10,
          padding: '4px 16px',
          borderRadius: 999,
          background: 'rgba(18, 13, 20, 0.88)',
          border: `1.5px solid ${badgeColor}`,
          color: badgeColor,
          fontFamily: 'Georgia, "Times New Roman", serif',
          fontSize: 17,
          fontWeight: 700,
          letterSpacing: 2.2,
          textTransform: 'uppercase',
          boxShadow: isVespera
            ? '0 0 18px rgba(230, 195, 103, 0.35)'
            : '0 2px 10px rgba(0,0,0,0.6)',
        }}
      >
        {speaker}
      </div>
      <div
        style={{
          maxWidth: 1480,
          textAlign: 'center',
          color: '#faf4e6',
          fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif',
          fontSize: 34,
          lineHeight: 1.34,
          fontWeight: 600,
          textShadow: '0 2px 12px rgba(0,0,0,0.95), 0 0 4px rgba(0,0,0,0.9)',
        }}
      >
        {words && words.length > 0
          ? words.map((w, idx) => {
              const isSpokenNow =
                sceneFrame >= w.startFrameInScene &&
                sceneFrame <= w.endFrameInScene;
              const isAlreadySpoken = sceneFrame > w.endFrameInScene;
              return (
                <span
                  key={`${w.text}-${idx}`}
                  style={{
                    color: isSpokenNow
                      ? '#ffe082'
                      : isAlreadySpoken
                        ? '#faf4e6'
                        : '#d8ceb8',
                    textShadow: isSpokenNow
                      ? '0 0 14px rgba(255, 224, 130, 0.55), 0 2px 10px rgba(0,0,0,0.95)'
                      : '0 2px 12px rgba(0,0,0,0.95)',
                  }}
                >
                  {w.text}
                  {idx < words.length - 1 ? ' ' : ''}
                </span>
              );
            })
          : text}
      </div>
    </div>
  );
};

interface ChapterLowerThirdProps {
  sceneNumber: number;
  title: string;
  eraLabel: string;
  locationLabel?: string;
}

export const ChapterLowerThird: React.FC<ChapterLowerThirdProps> = ({
  sceneNumber,
  title,
  eraLabel,
  locationLabel,
}) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 16, 145, 170], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const slideX = interpolate(frame, [0, 20], [-28, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  if (opacity <= 0.01) return null;

  return (
    <div
      style={{
        position: 'absolute',
        top: 46,
        left: 58,
        zIndex: 22,
        opacity,
        transform: `translateX(${slideX}px)`,
        background: 'rgba(12, 9, 14, 0.82)',
        borderLeft: '4px solid #e6c367',
        padding: '14px 24px',
        borderRadius: '0 8px 8px 0',
        boxShadow: '0 8px 28px rgba(0,0,0,0.55)',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          fontFamily: 'Georgia, serif',
          fontSize: 15,
          letterSpacing: 3,
          color: '#e6c367',
          textTransform: 'uppercase',
          marginBottom: 4,
        }}
      >
        ACT {sceneNumber} · {eraLabel}
        {locationLabel ? ` · ${locationLabel}` : ''}
      </div>
      <div
        style={{
          fontFamily: 'Georgia, "Times New Roman", serif',
          fontSize: 27,
          fontWeight: 700,
          color: '#f8f0dc',
          letterSpacing: 0.6,
        }}
      >
        {title}
      </div>
    </div>
  );
};
