import React from 'react';
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
} from 'remotion';
import { EpisodeChapter, SpeakerId } from '../types';
import { AnimeMouthLayer } from './AnimeMouthLayer';
import { ChapterTitleCard } from './ChapterTitleCard';
import { HistoricalMapOverlay } from './HistoricalMapOverlay';

interface EpisodeChapterStageProps {
  chapter: EpisodeChapter;
}

const getSpeakerColor = (spk: SpeakerId): string => {
  switch (spk) {
    case 'philip':
      return '#F2B84B';
    case 'olympias':
    case 'pausanias':
      return '#FF7A70';
    case 'alexander':
      return '#88C9FF';
    case 'eurydice':
      return '#E6DCC8';
    case 'cleopatra':
    default:
      return '#FFFDF7';
  }
};

export const EpisodeChapterStage: React.FC<EpisodeChapterStageProps> = ({
  chapter,
}) => {
  const chFrame = useCurrentFrame();
  const chSec = chFrame / 30;
  const inIntro = chFrame < (chapter.introFrames ?? 0);

  // Locate active beat & visual shot inside chapter
  const activeBeat =
    chapter.beats.find(
      (b) =>
        chFrame >= b.startFrameInChapter &&
        chFrame < b.startFrameInChapter + b.durationFrames
    ) ?? chapter.beats[chapter.beats.length - 1];

  const beatLocalFrame = Math.max(0, chFrame - activeBeat.startFrameInChapter);
  const isSpeaking = !inIntro && beatLocalFrame < activeBeat.speechDurationFrames;
  const lipFrame = isSpeaking
    ? activeBeat.lips30fps[
        Math.min(activeBeat.lips30fps.length - 1, beatLocalFrame)
      ]
    : undefined;

  // Impact shake/flash calculation for dramatic clashes & dagger strikes
  let shakeX = 0;
  let shakeY = 0;
  let flashOp = 0;
  let flashColor = '#FFD28A';

  if (!inIntro && activeBeat.impact) {
    const impFrame = Math.round(activeBeat.impact.offsetSec * 30);
    const dt = beatLocalFrame - impFrame;
    if (dt >= 0 && dt <= 18) {
      const decay = 1 - dt / 18;
      const amp = activeBeat.impact.intensity * decay;
      shakeX = Math.sin(dt * 2.7) * amp;
      shakeY = Math.cos(dt * 3.3) * amp * 0.65;
      flashOp = dt <= 5 ? 0.42 * (1 - dt / 5) : 0;
      flashColor = activeBeat.impact.flashColor;
    }
  }

  // Exact word-synced subtitle chunk (0ms lag, vanishes cleanly during pauses)
  const activeSub = chapter.subtitles.find(
    (s) => chSec >= s.startSec && chSec < s.endSec
  );

  // Brief top-left tag only for Chapter 1 (cold-open without full-screen title card)
  const titleBadgeOp =
    (chapter.introFrames ?? 0) === 0
      ? interpolate(chFrame, [0, 12, 85, 108], [0, 1, 1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 0;

  return (
    <AbsoluteFill style={{ backgroundColor: '#0A0809', overflow: 'hidden' }}>
      <Audio src={staticFile(chapter.audioMixPath)} volume={1.0} />

      {(chapter.introFrames ?? 0) > 0 && (
        <Sequence from={0} durationInFrames={chapter.introFrames}>
          <ChapterTitleCard chapter={chapter} />
        </Sequence>
      )}

      <AbsoluteFill
        style={{
          transform: `translate(${shakeX.toFixed(1)}px, ${shakeY.toFixed(1)}px)`,
        }}
      >
        {chapter.beats.map((beat, bIdx) => (
          <Sequence
            key={beat.id}
            from={beat.startFrameInChapter}
            durationInFrames={beat.durationFrames}
          >
            {beat.shots.map((shot, sIdx) => {
              const sGlobalInBeat = shot.startFrameInBeat;
              const sDur = shot.durationFrames;
              const vScale = shot.videoScale ?? 1;
              const vX = shot.videoOffsetX ?? 0;
              const vY = shot.videoOffsetY ?? 0;
              return (
                <Sequence
                  key={shot.id}
                  from={sGlobalInBeat}
                  durationInFrames={sDur}
                >
                  <CrossFadeShot durationFrames={sDur} fadeEdges={0}>
                    {shot.videoSrc ? (
                      <AbsoluteFill style={{ overflow: 'hidden', backgroundColor: '#0A0809' }}>
                        <OffthreadVideo
                          src={staticFile(shot.videoSrc)}
                          startFrom={Math.round((shot.trimStartSec ?? 0) * 30)}
                          muted
                          style={{
                            width: '100%',
                            height: '100%',
                            objectFit: 'cover',
                            transform:
                              vScale !== 1 || vX !== 0 || vY !== 0
                                ? `scale(${vScale.toFixed(3)}) translate(${vX}%, ${vY}%)`
                                : undefined,
                            transformOrigin: 'center center',
                          }}
                        />
                      </AbsoluteFill>
                    ) : (
                      <AnimeMouthLayer
                        src={shot.src}
                        speaker={beat.speaker}
                        hasAura={beat.hasAura}
                        isSpeaking={
                          chFrame >= beat.startFrameInChapter &&
                          chFrame <
                            beat.startFrameInChapter + beat.speechDurationFrames
                        }
                        lipFrame={lipFrame}
                        faceRig={shot.faceRig}
                        localFrame={Math.max(
                          0,
                          beatLocalFrame - shot.startFrameInBeat
                        )}
                        shotDurationFrames={sDur}
                        shotIndex={bIdx * 4 + sIdx}
                      />
                    )}
                    {shot.mapPreset && (
                      <HistoricalMapOverlay
                        preset={shot.mapPreset}
                        localFrame={Math.max(
                          0,
                          beatLocalFrame - shot.startFrameInBeat
                        )}
                        durationFrames={sDur}
                      />
                    )}
                  </CrossFadeShot>
                </Sequence>
              );
            })}
          </Sequence>
        ))}

        {/* Warm cinematic torch vignette */}
        <AbsoluteFill
          style={{
            pointerEvents: 'none',
            background:
              'radial-gradient(ellipse at 50% 42%, transparent 45%, rgba(10,7,6,0.56) 100%), linear-gradient(180deg, rgba(10,7,6,0.28) 0%, transparent 16%, transparent 72%, rgba(8,6,5,0.72) 100%)',
          }}
        />
      </AbsoluteFill>

      {/* Impact flash overlay */}
      {flashOp > 0.01 && (
        <AbsoluteFill
          style={{
            backgroundColor: flashColor,
            opacity: flashOp,
            pointerEvents: 'none',
          }}
        />
      )}

      {/* Brief Chapter Opening Tag (fades cleanly after 3.5s) */}
      {titleBadgeOp > 0.01 && (
        <div
          style={{
            position: 'absolute',
            top: 52,
            left: 72,
            opacity: titleBadgeOp,
            padding: '10px 22px',
            borderRadius: 6,
            backgroundColor: 'rgba(14, 10, 12, 0.84)',
            borderLeft: '4px solid #F2B84B',
            boxShadow: '0 6px 24px rgba(0,0,0,0.55)',
          }}
        >
          <div
            style={{
              fontFamily: 'system-ui, sans-serif',
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.18em',
              color: '#F2B84B',
            }}
          >
            {chapter.eraLabel}
          </div>
          <div
            style={{
              fontFamily: 'Georgia, serif',
              fontSize: 24,
              fontWeight: 700,
              color: '#FFFDF7',
              marginTop: 2,
            }}
          >
            {chapter.title}
          </div>
        </div>
      )}

      {/* Exact Word-Synced Subtitles (16:9 YouTube Safe Zone: >= 72px bottom clearance) */}
      {activeSub && (
        <AbsoluteFill style={{ pointerEvents: 'none' }}>
          <div
            style={{
              position: 'absolute',
              left: 0,
              right: 0,
              bottom: 0,
              height: 220,
              background:
                'linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.55) 55%, rgba(0,0,0,0.72) 100%)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              left: 160,
              right: 160,
              bottom: 64,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              textAlign: 'center',
            }}
          >
            <span
              style={{
                fontFamily: 'system-ui, sans-serif',
                fontSize: 16,
                fontWeight: 800,
                letterSpacing: '0.16em',
                color: getSpeakerColor(activeSub.speaker),
                textShadow: '0 2px 8px rgba(0,0,0,0.95)',
                marginBottom: 6,
                opacity: 0.9,
              }}
            >
              {activeSub.speakerLabel}
            </span>
            <span
              style={{
                fontFamily: 'Georgia, "Times New Roman", serif',
                fontSize: 40,
                fontWeight: 700,
                lineHeight: 1.25,
                color: getSpeakerColor(activeSub.speaker),
                WebkitTextStroke: '3px rgba(10, 8, 6, 0.92)',
                paintOrder: 'stroke fill',
                textShadow: '0 4px 16px rgba(0, 0, 0, 0.95)',
              }}
            >
              {activeSub.text}
            </span>
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

const CrossFadeShot: React.FC<{
  durationFrames: number;
  fadeEdges?: number;
  children: React.ReactNode;
}> = ({ durationFrames, fadeEdges = 0, children }) => {
  const frame = useCurrentFrame();
  if (fadeEdges <= 0) {
    return <AbsoluteFill>{children}</AbsoluteFill>;
  }
  const fadeIn = interpolate(frame, [0, fadeEdges], [0.65, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return <AbsoluteFill style={{ opacity: fadeIn }}>{children}</AbsoluteFill>;
};
