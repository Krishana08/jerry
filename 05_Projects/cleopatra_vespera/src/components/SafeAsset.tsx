import React, { useEffect, useState } from 'react';
import { continueRender, delayRender, OffthreadVideo, staticFile } from 'remotion';

export const normalizeStaticPath = (rawPath?: string): string | null => {
  if (!rawPath || typeof rawPath !== 'string') return null;
  let cleaned = rawPath.trim().replace(/\\/g, '/');
  if (cleaned.startsWith('public/')) {
    cleaned = cleaned.slice('public/'.length);
  }
  if (cleaned.startsWith('./public/')) {
    cleaned = cleaned.slice('./public/'.length);
  }
  if (cleaned.startsWith('/')) {
    cleaned = cleaned.slice(1);
  }
  if (!cleaned) return null;
  return cleaned;
};

export const isVideoAsset = (rawPath?: string): boolean => {
  if (!rawPath) return false;
  return /\.(mp4|webm|mov)$/i.test(rawPath);
};

interface FallbackBackdropProps {
  label?: string;
  subtitle?: string;
  variant?: 'portrait' | 'landscape' | 'map' | 'tomb';
  accentColor?: string;
  style?: React.CSSProperties;
}

export const FallbackSvgArtwork: React.FC<FallbackBackdropProps> = ({
  label = '337 BC — MACEDONIA',
  subtitle,
  variant = 'landscape',
  accentColor = '#d4af37',
  style,
}) => {
  return (
    <div
      style={{
        width: '100%',
        height: '100%',
        position: 'relative',
        overflow: 'hidden',
        background:
          variant === 'map'
            ? 'radial-gradient(circle at 50% 45%, #2a2115 0%, #140f0a 75%, #090705 100%)'
            : 'radial-gradient(circle at 50% 35%, #231926 0%, #120d14 60%, #070508 100%)',
        ...style,
      }}
    >
      <svg
        viewBox="0 0 1920 1080"
        preserveAspectRatio="xMidYMid slice"
        style={{ width: '100%', height: '100%', display: 'block' }}
      >
        <defs>
          <radialGradient id="fallbackGlow" cx="50%" cy="40%" r="55%">
            <stop offset="0%" stopColor={accentColor} stopOpacity="0.28" />
            <stop offset="65%" stopColor={accentColor} stopOpacity="0.06" />
            <stop offset="100%" stopColor="#000000" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="pillarGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#3a2e22" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#0d0a07" stopOpacity="0.9" />
          </linearGradient>
        </defs>

        <rect width="1920" height="1080" fill="url(#fallbackGlow)" />

        {/* Subtle classical columns */}
        <g opacity="0.35">
          {[140, 320, 1520, 1700].map((x) => (
            <g key={x}>
              <rect x={x} y={110} width={54} height={860} fill="url(#pillarGrad)" />
              <rect x={x - 10} y={96} width={74} height={22} fill={accentColor} opacity="0.35" />
              <rect x={x - 12} y={965} width={78} height={26} fill={accentColor} opacity="0.3" />
            </g>
          ))}
        </g>

        {variant === 'portrait' && (
          <g transform="translate(960, 560)" opacity="0.65">
            <circle cx="0" cy="-150" r="105" fill="#1b141c" stroke={accentColor} strokeWidth="2.5" strokeOpacity="0.45" />
            <path
              d="M -180 260 C -170 40, -90 -30, 0 -30 C 90 -30, 170 40, 180 260 Z"
              fill="#171119"
              stroke={accentColor}
              strokeWidth="2"
              strokeOpacity="0.35"
            />
          </g>
        )}

        {variant === 'map' && (
          <g stroke={accentColor} strokeOpacity="0.28" fill="none">
            <circle cx="960" cy="540" r="340" strokeWidth="1.5" strokeDasharray="8 8" />
            <circle cx="960" cy="540" r="460" strokeWidth="1" strokeDasharray="3 9" />
            <line x1="200" y1="540" x2="1720" y2="540" strokeWidth="1" />
            <line x1="960" y1="120" x2="960" y2="960" strokeWidth="1" />
          </g>
        )}

        {/* Frame ornament */}
        <rect
          x="48"
          y="48"
          width="1824"
          height="984"
          fill="none"
          stroke={accentColor}
          strokeOpacity="0.22"
          strokeWidth="2"
        />
      </svg>

      <div
        style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          pointerEvents: 'none',
          textAlign: 'center',
          padding: 64,
        }}
      >
        <div
          style={{
            fontFamily: 'Georgia, "Times New Roman", serif',
            fontSize: 34,
            letterSpacing: 6,
            color: accentColor,
            opacity: 0.82,
            textTransform: 'uppercase',
            textShadow: '0 2px 18px rgba(0,0,0,0.85)',
          }}
        >
          {label}
        </div>
        {subtitle && (
          <div
            style={{
              marginTop: 14,
              fontFamily: 'system-ui, sans-serif',
              fontSize: 20,
              color: '#e8dec8',
              opacity: 0.65,
              maxWidth: 780,
            }}
          >
            {subtitle}
          </div>
        )}
      </div>
    </div>
  );
};

interface SafeAssetProps {
  src?: string;
  alt?: string;
  fallbackLabel?: string;
  fallbackSubtitle?: string;
  fallbackVariant?: 'portrait' | 'landscape' | 'map' | 'tomb';
  accentColor?: string;
  style?: React.CSSProperties;
  imgStyle?: React.CSSProperties;
  muted?: boolean;
  playbackRate?: number;
  startFrom?: number;
  endAt?: number;
}

export const SafeAsset: React.FC<SafeAssetProps> = ({
  src,
  alt = '',
  fallbackLabel,
  fallbackSubtitle,
  fallbackVariant = 'landscape',
  accentColor = '#d4af37',
  style,
  imgStyle,
  muted = true,
  playbackRate = 1,
  startFrom,
  endAt,
}) => {
  const normalized = normalizeStaticPath(src);
  const resolvedUrl = normalized ? staticFile(normalized) : null;
  const isVideo = isVideoAsset(normalized ?? undefined);

  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>(
    resolvedUrl ? (isVideo ? 'ready' : 'loading') : 'error'
  );
  const [videoFailed, setVideoFailed] = useState(false);

  useEffect(() => {
    if (!resolvedUrl) {
      setStatus('error');
      return;
    }
    if (isVideo) {
      setVideoFailed(false);
      setStatus('ready');
      return;
    }

    let cancelled = false;
    const handle = delayRender(`Loading asset ${normalized}`);
    const image = new window.Image();

    image.onload = () => {
      if (!cancelled) {
        setStatus('ready');
      }
      continueRender(handle);
    };

    image.onerror = () => {
      if (!cancelled) {
        setStatus('error');
      }
      continueRender(handle);
    };

    image.src = resolvedUrl;

    return () => {
      cancelled = true;
      continueRender(handle);
    };
  }, [resolvedUrl, normalized, isVideo]);

  if (!resolvedUrl || status === 'error' || (isVideo && videoFailed)) {
    return (
      <FallbackSvgArtwork
        label={fallbackLabel ?? alt}
        subtitle={fallbackSubtitle}
        variant={fallbackVariant}
        accentColor={accentColor}
        style={style}
      />
    );
  }

  if (isVideo) {
    return (
      <div style={{ width: '100%', height: '100%', position: 'relative', ...style }}>
        <OffthreadVideo
          src={resolvedUrl}
          muted={muted}
          playbackRate={playbackRate}
          startFrom={startFrom}
          endAt={endAt}
          onError={() => setVideoFailed(true)}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            ...imgStyle,
          }}
        />
      </div>
    );
  }

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative', ...style }}>
      <img
        src={resolvedUrl}
        alt={alt}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          display: status === 'ready' ? 'block' : 'none',
          ...imgStyle,
        }}
      />
    </div>
  );
};
