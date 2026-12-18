import React from 'react';
import { interpolate, staticFile, useCurrentFrame } from 'remotion';
import { CharacterId, FaceRigEntry } from '../types';
import { isVideoAsset, normalizeStaticPath, SafeAsset } from './SafeAsset';

export const isVesperaCharacter = (
  characterName?: string,
  characterId?: CharacterId,
  assetPath?: string
): boolean => {
  if (characterId === 'vespera') return true;
  if (
    characterId &&
    characterId !== 'unknown' &&
    characterId !== 'narrator'
  ) {
    return false;
  }

  const name = (characterName ?? '').trim().toLowerCase();
  if (name) {
    if (name.includes('eurydice') || name.includes('princess')) {
      return false;
    }
    if (
      name.includes('vespera') ||
      name === 'cleopatra' ||
      name.includes('cleopatra vii')
    ) {
      return true;
    }
    return false;
  }

  const path = (assetPath ?? '').toLowerCase();
  if (!path) return false;
  if (
    path.includes('princess') ||
    path.includes('eurydice') ||
    path.includes('noblewoman') ||
    path.includes('philip') ||
    path.includes('alexander') ||
    path.includes('olympias') ||
    path.includes('pausanias') ||
    path.includes('ptolemy')
  ) {
    return false;
  }
  return (
    path.includes('cleopatra_speaking') ||
    path.includes('cleopatra_watching') ||
    path.includes('vespera') ||
    path.includes('cleopatra_')
  );
};

interface LivingCharacterFrameProps {
  src?: string;
  characterName: string;
  characterId?: CharacterId;
  faceRig?: FaceRigEntry;
  isSpeaking?: boolean;
  speechEnvelope?: number[];
  localFrame?: number;
  lineDurationFrames?: number;
  style?: React.CSSProperties;
  objectPosition?: string;
  framing?: 'full' | 'portrait' | 'split';
  accentColor?: string;
  flipHorizontal?: boolean;
  dimmed?: boolean;
}

const sampleEnvelope = (
  envelope: number[] | undefined,
  localFrame: number,
  durationFrames: number
): number => {
  if (!envelope || envelope.length === 0 || durationFrames <= 0) {
    const syllabic =
      0.42 +
      0.34 * Math.sin(localFrame * 0.56) +
      0.22 * Math.cos(localFrame * 0.29);
    return Math.max(0.05, Math.min(1, syllabic));
  }
  const idx = Math.max(
    0,
    Math.min(
      envelope.length - 1,
      Math.round((localFrame / Math.max(1, durationFrames)) * (envelope.length - 1))
    )
  );
  return Math.max(0, Math.min(1, envelope[idx] ?? 0.2));
};

export const LivingCharacterFrame: React.FC<LivingCharacterFrameProps> = ({
  src,
  characterName,
  characterId,
  faceRig,
  isSpeaking = false,
  speechEnvelope,
  localFrame,
  lineDurationFrames = 90,
  style,
  objectPosition = '50% 25%',
  framing = 'full',
  accentColor = '#d4af37',
  flipHorizontal = false,
  dimmed = false,
}) => {
  const globalFrame = useCurrentFrame();
  const frame = localFrame ?? globalFrame;
  const isVideo = isVideoAsset(src);

  const normalized = normalizeStaticPath(src);
  const resolvedUrl = normalized ? staticFile(normalized) : null;

  // Strict guard: Royal energy aura ONLY on Cleopatra VII / Vespera
  const showRoyalAura =
    Boolean(faceRig?.hasAura) || isVesperaCharacter(characterName, characterId, src);

  // Energy value during active speech (0 when silent)
  const energy = isSpeaking
    ? sampleEnvelope(speechEnvelope, frame, lineDurationFrames)
    : 0;

  const hasValidRig =
    Boolean(faceRig) &&
    !faceRig?.isWideEnvironment &&
    (faceRig?.confidence ?? 0) >= 0.45;

  const faceBox = faceRig?.faceBox;
  const eyeBox = faceRig?.eyeBox;
  const mouthBox = faceRig?.mouthBox;

  // Center of aura tracks detected face when available
  const auraCenterX = faceBox
    ? (faceBox.x + faceBox.width / 2) * 100
    : 50;
  const auraCenterY = faceBox
    ? (faceBox.y + faceBox.height * 0.65) * 100
    : 40;

  // Localized subtle breathing / head micro-nod ONLY inside feathered faceBox
  const faceBreathScale = hasValidRig
    ? 1 + Math.sin(globalFrame * 0.055) * (isSpeaking ? 0.007 : 0.004)
    : 1;
  const faceNodY =
    hasValidRig && isSpeaking ? -energy * 2.2 + Math.sin(frame * 0.25) * 1.1 : 0;
  const faceNodRot =
    hasValidRig && isSpeaking ? Math.sin(frame * 0.2) * (0.35 + energy * 0.55) : 0;

  // Natural localized eyelid blink strictly over eyeBox (~every 104 frames)
  const blinkCycle = globalFrame % 104;
  const blinkStrength =
    hasValidRig && eyeBox && blinkCycle >= 98 && blinkCycle <= 102
      ? interpolate(blinkCycle, [98, 100, 102], [0, 0.88, 0])
      : 0;

  // Audio-driven localized mouth/jaw articulation strictly over mouthBox
  const mouthDropPx = isSpeaking ? energy * 3.8 : 0;
  const mouthScaleY = isSpeaking ? 1 + energy * 0.14 : 1;
  const mouthShadowOpacity = isSpeaking ? Math.min(0.62, energy * 0.68) : 0;

  // Subtle royal aura animation for Vespera ONLY
  const auraPulse = 0.72 + 0.28 * Math.sin(globalFrame * 0.06);
  const auraRotate = (globalFrame * 0.35) % 360;

  const containerFilter = dimmed
    ? 'brightness(0.55) saturate(0.8)'
    : isSpeaking
      ? 'brightness(1.03) contrast(1.02)'
      : 'brightness(0.96)';

  const faceOriginX = faceBox ? `${(faceBox.x + faceBox.width / 2) * 100}%` : '50%';
  const faceOriginY = faceBox ? `${(faceBox.y + faceBox.height / 2) * 100}%` : '35%';
  const faceMaskCenterX = faceOriginX;
  const faceMaskCenterY = faceOriginY;
  const faceMaskRx = faceBox ? `${Math.max(12, faceBox.width * 115)}%` : '18%';
  const faceMaskRy = faceBox ? `${Math.max(16, faceBox.height * 115)}%` : '24%';

  const mouthOriginX = mouthBox
    ? `${(mouthBox.x + mouthBox.width / 2) * 100}%`
    : '50%';
  const mouthOriginY = mouthBox
    ? `${(mouthBox.y + mouthBox.height * 0.25) * 100}%`
    : '42%';

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        overflow: 'hidden',
        ...style,
      }}
    >
      {/* 1. Rock-solid outer background/environment layer (ZERO whole-image wobble!) */}
      <div
        style={{
          position: 'relative',
          zIndex: 1,
          width: '100%',
          height: '100%',
          transform: flipHorizontal ? 'scaleX(-1)' : undefined,
          filter: containerFilter,
        }}
      >
        <SafeAsset
          src={src}
          alt={characterName}
          fallbackLabel={characterName}
          fallbackSubtitle={
            showRoyalAura ? 'CLEOPATRA VII — ALIAS: VESPERA' : undefined
          }
          fallbackVariant="portrait"
          accentColor={showRoyalAura ? '#e6c367' : accentColor}
          imgStyle={{
            objectPosition,
            objectFit: 'cover',
          }}
        />
      </div>

      {/* 2. Localized Feathered Face-Box Micro-Acting (only when valid portrait rig & not video) */}
      {!isVideo && resolvedUrl && hasValidRig && faceBox && !flipHorizontal && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            zIndex: 2,
            pointerEvents: 'none',
            WebkitMaskImage: `radial-gradient(ellipse ${faceMaskRx} ${faceMaskRy} at ${faceMaskCenterX} ${faceMaskCenterY}, rgba(0,0,0,1) 38%, rgba(0,0,0,0.6) 65%, rgba(0,0,0,0) 92%)`,
            maskImage: `radial-gradient(ellipse ${faceMaskRx} ${faceMaskRy} at ${faceMaskCenterX} ${faceMaskCenterY}, rgba(0,0,0,1) 38%, rgba(0,0,0,0.6) 65%, rgba(0,0,0,0) 92%)`,
            transformOrigin: `${faceOriginX} ${faceOriginY}`,
            transform: `translate3d(0, ${faceNodY}px, 0) scale(${faceBreathScale}) rotate(${faceNodRot}deg)`,
          }}
        >
          <img
            src={resolvedUrl}
            alt=""
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              objectPosition,
              filter: containerFilter,
            }}
          />
        </div>
      )}

      {/* 3. Localized Eyelid Blink strictly over eyeBox */}
      {!isVideo && hasValidRig && eyeBox && blinkStrength > 0.02 && !flipHorizontal && (
        <div
          style={{
            position: 'absolute',
            left: `${(eyeBox.x - eyeBox.width * 0.08) * 100}%`,
            top: `${(eyeBox.y - eyeBox.height * 0.2) * 100}%`,
            width: `${eyeBox.width * 116}%`,
            height: `${eyeBox.height * 150}%`,
            zIndex: 4,
            pointerEvents: 'none',
            borderRadius: '50%',
            background:
              'linear-gradient(to bottom, rgba(20,14,16,0.92) 0%, rgba(36,24,22,0.88) 55%, rgba(20,14,16,0) 100%)',
            opacity: blinkStrength,
            transform: `scaleY(${0.35 + blinkStrength * 0.85})`,
            transformOrigin: '50% 25%',
          }}
        />
      )}

      {/* 4. Audio-Driven Localized Mouth/Jaw Articulation strictly over mouthBox */}
      {!isVideo &&
        resolvedUrl &&
        hasValidRig &&
        mouthBox &&
        isSpeaking &&
        !flipHorizontal && (
          <>
            {/* Feathered lower-lip/jaw micro-drop patch */}
            <div
              style={{
                position: 'absolute',
                inset: 0,
                zIndex: 4,
                pointerEvents: 'none',
                WebkitMaskImage: `radial-gradient(ellipse ${Math.max(
                  2.6,
                  mouthBox.width * 95
                )}% ${Math.max(
                  2.2,
                  mouthBox.height * 145
                )}% at ${mouthOriginX} ${
                  (mouthBox.y + mouthBox.height * 0.6) * 100
                }%, rgba(0,0,0,1) 35%, rgba(0,0,0,0.45) 70%, rgba(0,0,0,0) 95%)`,
                maskImage: `radial-gradient(ellipse ${Math.max(
                  2.6,
                  mouthBox.width * 95
                )}% ${Math.max(
                  2.2,
                  mouthBox.height * 145
                )}% at ${mouthOriginX} ${
                  (mouthBox.y + mouthBox.height * 0.6) * 100
                }%, rgba(0,0,0,1) 35%, rgba(0,0,0,0.45) 70%, rgba(0,0,0,0) 95%)`,
                transformOrigin: `${mouthOriginX} ${mouthOriginY}`,
                transform: `translate3d(0, ${mouthDropPx}px, 0) scaleY(${mouthScaleY})`,
              }}
            >
              <img
                src={resolvedUrl}
                alt=""
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  objectPosition,
                  filter: containerFilter,
                }}
              />
            </div>

            {/* Subtle dark oral aperture pulse inside mouthBox */}
            <div
              style={{
                position: 'absolute',
                left: `${(mouthBox.x + mouthBox.width * 0.14) * 100}%`,
                top: `${(mouthBox.y + mouthBox.height * 0.18) * 100}%`,
                width: `${mouthBox.width * 72}%`,
                height: `${Math.max(0.5, mouthBox.height * (0.35 + energy * 0.65)) * 100}%`,
                zIndex: 5,
                pointerEvents: 'none',
                borderRadius: '50%',
                background:
                  'radial-gradient(ellipse at center, rgba(16,8,8,0.85) 0%, rgba(28,12,12,0.5) 60%, rgba(0,0,0,0) 100%)',
                opacity: mouthShadowOpacity,
              }}
            />
          </>
        )}

      {/* 5. Royal Energy Aura — strictly gated to Cleopatra / Vespera */}
      {showRoyalAura && (
        <div
          style={{
            position: 'absolute',
            inset: '-4%',
            pointerEvents: 'none',
            zIndex: 6,
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: `radial-gradient(circle at ${auraCenterX}% ${auraCenterY}%, rgba(212, 175, 55, ${
                (isSpeaking ? 0.2 : 0.12) * auraPulse
              }) 0%, rgba(124, 77, 196, ${
                (isSpeaking ? 0.12 : 0.07) * auraPulse
              }) 28%, rgba(0, 0, 0, 0) 56%)`,
              mixBlendMode: 'screen',
              filter: 'blur(14px)',
            }}
          />
          <svg
            viewBox="0 0 1000 1000"
            style={{
              position: 'absolute',
              left: `${auraCenterX}%`,
              top: `${auraCenterY}%`,
              width: framing === 'portrait' ? '74%' : '46%',
              height: 'auto',
              transform: `translate(-50%, -50%) rotate(${auraRotate}deg)`,
              opacity: isSpeaking ? 0.34 : 0.18,
            }}
          >
            <circle
              cx="500"
              cy="500"
              r="340"
              fill="none"
              stroke="#e6c367"
              strokeWidth="1.4"
              strokeDasharray="10 18"
            />
            <circle
              cx="500"
              cy="500"
              r="395"
              fill="none"
              stroke="#9d74e8"
              strokeWidth="1"
              strokeDasharray="4 22"
            />
          </svg>
        </div>
      )}

      {/* Speaking Voice Cadence Micro-Badge on portrait frames */}
      {isSpeaking && framing === 'portrait' && (
        <div
          style={{
            position: 'absolute',
            top: 16,
            right: 16,
            zIndex: 8,
            display: 'flex',
            alignItems: 'center',
            gap: 4,
            padding: '5px 10px',
            borderRadius: 999,
            background: 'rgba(10, 8, 12, 0.72)',
            border: `1px solid ${showRoyalAura ? '#e6c367' : 'rgba(255,255,255,0.22)'}`,
          }}
        >
          {[0.6, 1.0, 0.75, 0.9].map((mult, i) => (
            <div
              key={i}
              style={{
                width: 3,
                height: Math.max(4, Math.round((6 + energy * 12) * mult)),
                borderRadius: 2,
                background: showRoyalAura ? '#e6c367' : '#f2e8cf',
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
};
