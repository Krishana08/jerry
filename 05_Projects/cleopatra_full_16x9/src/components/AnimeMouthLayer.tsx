import React from 'react';
import { Img, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { FaceRig, LipFrame, SpeakerId } from '../types';

interface AnimeMouthLayerProps {
  src: string;
  speaker: SpeakerId;
  hasAura: boolean;
  isSpeaking: boolean;
  lipFrame: LipFrame | undefined;
  faceRig?: FaceRig | null;
  localFrame: number;
  shotDurationFrames: number;
  shotIndex: number;
}

const getCameraParams = (idx: number) => {
  const presets = [
    { s0: 1.0, s1: 1.06, x0: 0, x1: -14, y0: 0, y1: -8 },
    { s0: 1.06, s1: 1.0, x0: -12, x1: 12, y0: -6, y1: 6 },
    { s0: 1.01, s1: 1.07, x0: 10, x1: -10, y0: 4, y1: -6 },
    { s0: 1.05, s1: 1.0, x0: 0, x1: 14, y0: -6, y1: 4 },
  ];
  return presets[idx % presets.length];
};

const renderVisemeSvg = (
  shape: LipFrame['s'],
  openLevel: number,
  lipHex: string
): React.ReactNode => {
  const intensity = Math.min(1, openLevel / 4);

  if (shape === 'O' || shape === 'U') {
    const rx = shape === 'U' ? 14 : 21;
    const ry = shape === 'U' ? 12 + intensity * 7 : 15 + intensity * 12;
    return (
      <svg viewBox="0 0 100 60" width="100%" height="100%">
        <ellipse
          cx="50"
          cy="30"
          rx={rx + 4}
          ry={ry + 4}
          fill={lipHex}
          opacity="0.55"
        />
        <ellipse
          cx="50"
          cy="30"
          rx={rx}
          ry={ry}
          fill="#260A0E"
          stroke="#14090A"
          strokeWidth="3.5"
        />
        <ellipse cx="50" cy={30 + ry * 0.48} rx={rx * 0.55} ry={ry * 0.35} fill="#8F3F46" opacity="0.7" />
      </svg>
    );
  }

  if (shape === 'FV') {
    return (
      <svg viewBox="0 0 100 60" width="100%" height="100%">
        <path
          d="M 16 26 Q 50 18 84 26 Q 76 42 50 43 Q 24 42 16 26 Z"
          fill="#2A0C10"
          stroke="#14090A"
          strokeWidth="3.2"
        />
        <path d="M 22 26 Q 50 22 78 26 L 75 34 Q 50 32 25 34 Z" fill="#FFF7EC" />
        <path d="M 22 41 Q 50 48 78 41" fill="none" stroke={lipHex} strokeWidth="4" opacity="0.65" />
      </svg>
    );
  }

  if (shape === 'E') {
    const h = 10 + intensity * 11;
    return (
      <svg viewBox="0 0 100 60" width="100%" height="100%">
        <path
          d={`M 14 28 Q 50 ${22 - h * 0.35} 86 28 Q 78 ${30 + h} 50 ${32 + h} Q 22 ${30 + h} 14 28 Z`}
          fill="#280B0F"
          stroke="#14090A"
          strokeWidth="3.2"
        />
        <path d="M 22 27 Q 50 24 78 27 L 74 33 Q 50 32 26 33 Z" fill="#FFF7EC" />
        <path
          d={`M 28 ${29 + h * 0.5} Q 50 ${26 + h * 0.4} 72 ${29 + h * 0.5}`}
          stroke="#964249"
          strokeWidth="4"
          strokeLinecap="round"
          fill="none"
        />
      </svg>
    );
  }

  // 'A' (open expressive speaking vowel)
  const h = 14 + intensity * 16;
  return (
    <svg viewBox="0 0 100 60" width="100%" height="100%">
      <path
        d={`M 18 24 Q 50 ${17 - h * 0.25} 82 24 Q 76 ${32 + h} 50 ${34 + h} Q 24 ${32 + h} 18 24 Z`}
        fill="#24090D"
        stroke="#14090A"
        strokeWidth="3.4"
      />
      <path d="M 24 23 Q 50 20 76 23 L 73 30 Q 50 29 27 30 Z" fill="#FFF7EC" />
      <ellipse cx="50" cy={28 + h * 0.65} rx="22" ry={Math.max(4, h * 0.32)} fill="#9E434B" />
    </svg>
  );
};

const doesCharacterMatchSpeaker = (
  shotChar: string | undefined,
  speaker: SpeakerId
): boolean => {
  if (!shotChar) return true;
  const c = shotChar.toLowerCase();
  if (speaker === 'cleopatra') return c.includes('cleopatra_vespera');
  if (speaker === 'philip') return c.includes('philip');
  if (speaker === 'eurydice') return c.includes('eurydice');
  if (speaker === 'olympias') return c.includes('olympias');
  if (speaker === 'alexander') return c.includes('alexander');
  if (speaker === 'pausanias') return c.includes('pausanias');
  return false;
};

/**
 * Animated 16:9 Cel-Shaded Portrait Stage:
 * - Smooth camera motion (zero frozen still)
 * - Feathered faceBox micro-nods synced to F0/syllable accents
 * - Localized eyeBox blinks
 * - 6-viseme SVG cel-shaded mouth replacement strictly during active voiced syllables
 * - Royal gold/violet energy aura strictly on Cleopatra / Vespera only
 */
export const AnimeMouthLayer: React.FC<AnimeMouthLayerProps> = ({
  src,
  speaker,
  hasAura,
  isSpeaking,
  lipFrame,
  faceRig,
  localFrame,
  shotDurationFrames,
  shotIndex,
}) => {
  const globalFrame = useCurrentFrame();
  const cam = getCameraParams(shotIndex);
  const progress = Math.min(1, localFrame / Math.max(1, shotDurationFrames));
  const scale = interpolate(progress, [0, 1], [cam.s0, cam.s1]);
  const tx = interpolate(progress, [0, 1], [cam.x0, cam.x1]);
  const ty = interpolate(progress, [0, 1], [cam.y0, cam.y1]);

  const speakerMatchesShot = doesCharacterMatchSpeaker(faceRig?.character, speaker);
  const portraitIsSpeaking = isSpeaking && speakerMatchesShot;

  const showAura =
    Boolean(faceRig?.hasAura) ||
    (faceRig?.character ?? '').toLowerCase().includes('cleopatra_vespera') ||
    (hasAura && speaker === 'cleopatra' && speakerMatchesShot);

  const validRig =
    Boolean(faceRig) &&
    !faceRig?.isWideEnvironment &&
    (faceRig?.confidence ?? 0) >= 0.45;
  const faceBox = faceRig?.faceBox;
  const eyeBox = faceRig?.eyeBox;
  const mouthBox = faceRig?.mouthBox;

  const nodStrength = portraitIsSpeaking ? lipFrame?.n ?? 0 : 0;
  const headNodY = validRig ? -nodStrength * 2.4 + Math.sin(globalFrame * 0.08) * 1.1 : 0;
  const headRot = validRig && portraitIsSpeaking ? Math.sin(localFrame * 0.22) * (0.25 + nodStrength * 0.45) : 0;

  // Natural eyelid blink cycle (~3.2s)
  const blinkPhase = globalFrame % 96;
  const blinkAmt =
    validRig && eyeBox && blinkPhase >= 90 && blinkPhase <= 95
      ? interpolate(blinkPhase, [90, 92.5, 95], [0, 0.9, 0])
      : 0;

  const activeViseme = portraitIsSpeaking && lipFrame && lipFrame.o > 0 && lipFrame.s !== 'rest';
  const skinHex = faceRig?.skinHex ?? '#D2A17E';
  const lipHex = faceRig?.lipHex ?? '#96584B';

  const auraPulse = 0.72 + 0.28 * Math.sin(globalFrame * 0.07);
  const faceCenterX = faceBox ? `${(faceBox.x + faceBox.width / 2) * 100}%` : '50%';
  const faceCenterY = faceBox ? `${(faceBox.y + faceBox.height / 2) * 100}%` : '35%';

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        overflow: 'hidden',
        transform: `translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) scale(${scale.toFixed(4)})`,
      }}
    >
      <Img
        src={staticFile(src)}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          objectPosition: '50% 28%',
        }}
      />

      {/* Feathered Head/Face Micro-Nod Layer (localized inside faceBox only) */}
      {validRig && faceBox && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            pointerEvents: 'none',
            WebkitMaskImage: `radial-gradient(ellipse ${Math.max(12, faceBox.width * 115)}% ${Math.max(16, faceBox.height * 115)}% at ${faceCenterX} ${faceCenterY}, rgba(0,0,0,1) 42%, rgba(0,0,0,0.5) 70%, rgba(0,0,0,0) 94%)`,
            maskImage: `radial-gradient(ellipse ${Math.max(12, faceBox.width * 115)}% ${Math.max(16, faceBox.height * 115)}% at ${faceCenterX} ${faceCenterY}, rgba(0,0,0,1) 42%, rgba(0,0,0,0.5) 70%, rgba(0,0,0,0) 94%)`,
            transformOrigin: `${faceCenterX} ${faceCenterY}`,
            transform: `translate3d(0, ${headNodY.toFixed(2)}px, 0) rotate(${headRot.toFixed(2)}deg)`,
          }}
        >
          <Img
            src={staticFile(src)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              objectPosition: '50% 28%',
            }}
          />
        </div>
      )}

      {/* Eyelid Blink strictly over eyeBox */}
      {validRig && eyeBox && blinkAmt > 0.02 && (
        <div
          style={{
            position: 'absolute',
            left: `${(eyeBox.x - eyeBox.width * 0.08) * 100}%`,
            top: `${(eyeBox.y - eyeBox.height * 0.25) * 100}%`,
            width: `${eyeBox.width * 118}%`,
            height: `${eyeBox.height * 160}%`,
            borderRadius: '50%',
            background:
              'linear-gradient(to bottom, rgba(22,15,16,0.94) 0%, rgba(36,24,22,0.86) 55%, rgba(22,15,16,0) 100%)',
            opacity: blinkAmt,
            pointerEvents: 'none',
          }}
        />
      )}

      {/* True 6-Viseme Cel-Shaded SVG Mouth (ONLY during active voiced speech; tight inside lip box) */}
      {validRig && mouthBox && activeViseme && lipFrame && (
        <div
          style={{
            position: 'absolute',
            left: `${(mouthBox.x + mouthBox.width * 0.04) * 100}%`,
            top: `${(mouthBox.y + mouthBox.height * 0.04 + headNodY * 0.0007) * 100}%`,
            width: `${mouthBox.width * 92}%`,
            height: `${mouthBox.height * 94}%`,
            pointerEvents: 'none',
          }}
        >
          {/* Tight skin-matched feather masking only the painted lip line */}
          <div
            style={{
              position: 'absolute',
              inset: '0%',
              borderRadius: '50%',
              background: `radial-gradient(ellipse at center, ${skinHex} 46%, rgba(0,0,0,0) 88%)`,
            }}
          />
          <div style={{ position: 'relative', width: '100%', height: '100%' }}>
            {renderVisemeSvg(lipFrame.s, lipFrame.o, lipHex)}
          </div>
        </div>
      )}

      {/* Royal Energy Aura — Strictly Vespera / Cleopatra Only */}
      {showAura && (
        <div
          style={{
            position: 'absolute',
            inset: '-4%',
            pointerEvents: 'none',
            background: `radial-gradient(circle at ${faceCenterX} ${faceCenterY}, rgba(230,195,103,${(isSpeaking ? 0.18 : 0.10) * auraPulse}) 0%, rgba(157,116,232,${(isSpeaking ? 0.10 : 0.05) * auraPulse}) 28%, transparent 56%)`,
            mixBlendMode: 'screen',
          }}
        />
      )}
    </div>
  );
};
