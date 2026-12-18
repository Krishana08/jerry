import React from 'react';
import { Audio, interpolate, Sequence, staticFile, useCurrentFrame } from 'remotion';
import { ResolvedAudioBeat, ResolvedSfxCue } from '../types';
import { normalizeStaticPath } from './SafeAsset';

interface SceneAudioMixProps {
  audioBeats: ResolvedAudioBeat[];
  sfxCues?: ResolvedSfxCue[];
  bgm?: {
    audioPath: string;
    idleVolume: number;
    duckedVolume: number;
    duckFadeFrames: number;
  };
  sceneDurationFrames: number;
}

export const SceneAudioMix: React.FC<SceneAudioMixProps> = ({
  audioBeats,
  sfxCues = [],
  bgm,
  sceneDurationFrames,
}) => {
  const frame = useCurrentFrame();
  const normalizedBgm = normalizeStaticPath(bgm?.audioPath ?? 'audio/bgm.mp3');
  const idleVol = bgm?.idleVolume ?? 0.35;
  const duckedVol = bgm?.duckedVolume ?? 0.125; // ~ -18 dB
  const fade = Math.max(2, bgm?.duckFadeFrames ?? 8);

  // Compute smooth ducking factor (0 = idle, 1 = speech active)
  let speechDuck = 0;
  for (const b of audioBeats) {
    if (!b.audioPublicPath) continue;
    const end = b.startFrame + b.durationFrames;
    if (frame >= b.startFrame - fade && frame <= end + fade) {
      const inRamp = interpolate(frame, [b.startFrame - fade, b.startFrame], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      const outRamp = interpolate(frame, [end, end + fade], [1, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
      speechDuck = Math.max(speechDuck, Math.min(inRamp, outRamp));
    }
  }

  const bgmVolume = interpolate(speechDuck, [0, 1], [idleVol, duckedVol]);

  return (
    <>
      {normalizedBgm && (
        <Audio
          src={staticFile(normalizedBgm)}
          volume={() => bgmVolume}
          loop
        />
      )}

      {audioBeats.map((beat) => {
        const audioPath = normalizeStaticPath(beat.audioPublicPath);
        if (!audioPath || beat.durationFrames <= 0) return null;

        return (
          <Sequence
            key={`vo-${beat.id}`}
            from={Math.max(0, beat.startFrame)}
            durationInFrames={Math.max(
              1,
              Math.min(sceneDurationFrames - beat.startFrame, beat.durationFrames)
            )}
          >
            <Audio src={staticFile(audioPath)} volume={1.0} />
          </Sequence>
        );
      })}

      {sfxCues.map((cue) => {
        const sfxPath = normalizeStaticPath(cue.audioPath);
        if (!sfxPath) return null;
        return (
          <Sequence
            key={`sfx-${cue.id}`}
            from={Math.max(0, cue.startFrameInScene)}
            durationInFrames={Math.max(
              1,
              Math.min(sceneDurationFrames - cue.startFrameInScene, cue.durationFrames)
            )}
          >
            <Audio src={staticFile(sfxPath)} volume={cue.volume} />
          </Sequence>
        );
      })}
    </>
  );
};
