import React from 'react';
import { Sequence, useCurrentFrame } from 'remotion';
import {
  CharacterId,
  FaceRigEntry,
  ResolvedSubtitlePhrase,
  VisualSubBeat,
} from '../types';
import {
  ChapterLowerThird,
  CrossDissolve,
  HistoricalMapOverlay,
  ImpactBeatContainer,
  ImpactEvent,
  KenBurnsLayer,
  MapRoutePreset,
  SubtitleBar,
} from './CinematicMotion';
import { LivingCharacterFrame } from './LivingCharacterFrame';
import { SafeAsset } from './SafeAsset';

export interface SceneVisualRule {
  mapPreset?: MapRoutePreset;
  mapCondition?: (shot: VisualSubBeat, index: number) => boolean;
  splitScreen?: (shot: VisualSubBeat, index: number) => {
    leftSrc?: string;
    leftName: string;
    leftId?: CharacterId;
    leftRig?: FaceRigEntry;
    rightSrc?: string;
    rightName: string;
    rightId?: CharacterId;
    rightRig?: FaceRigEntry;
    leftLabel?: string;
    rightLabel?: string;
  } | null;
  renderOverlay?: (
    shot: VisualSubBeat,
    index: number,
    localFrame: number
  ) => React.ReactNode;
}

interface SceneStageProps {
  sceneNumber: number;
  title: string;
  eraLabel: string;
  locationLabel?: string;
  durationFrames: number;
  shots: VisualSubBeat[];
  subtitlePhrases?: ResolvedSubtitlePhrase[];
  defaultBackdropSrc?: string;
  visualRule?: SceneVisualRule;
}

const getKenBurnsParams = (index: number) => {
  const presets = [
    { startScale: 1.0, endScale: 1.06, startX: 0, endX: -12, startY: 0, endY: -6 },
    { startScale: 1.05, endScale: 1.0, startX: -10, endX: 10, startY: -5, endY: 5 },
    { startScale: 1.01, endScale: 1.07, startX: 10, endX: -10, startY: 4, endY: -5 },
    { startScale: 1.05, endScale: 1.0, startX: 0, endX: 12, startY: -6, endY: 4 },
  ];
  return presets[index % presets.length];
};

export const SceneStage: React.FC<SceneStageProps> = ({
  sceneNumber,
  title,
  eraLabel,
  locationLabel,
  durationFrames,
  shots,
  subtitlePhrases = [],
  defaultBackdropSrc,
  visualRule,
}) => {
  const sceneFrame = useCurrentFrame();

  const impacts: ImpactEvent[] = shots
    .filter((s) => Boolean(s.impactBeat))
    .map((s) => ({
      frame: s.impactBeat!.sceneFrame,
      intensity: s.impactBeat?.intensity ?? 26,
      flashColor: s.impactBeat?.flashColor ?? '#ffd28a',
      durationFrames: 22,
    }));

  // Exact word/phrase subtitle sync — ZERO lag, hides cleanly when speech stops
  const activePhrase = subtitlePhrases.find(
    (p) =>
      sceneFrame >= p.startFrameInScene && sceneFrame <= p.endFrameInScene
  );

  return (
    <div
      style={{
        width: 1920,
        height: 1080,
        position: 'relative',
        overflow: 'hidden',
        backgroundColor: '#09070b',
      }}
    >
      <ImpactBeatContainer impacts={impacts}>
        <div style={{ position: 'absolute', inset: 0, opacity: 0.35 }}>
          <SafeAsset
            src={defaultBackdropSrc}
            fallbackLabel={`${eraLabel} — ${title}`}
            fallbackVariant="landscape"
          />
        </div>

        {shots.map((shot, idx) => {
          const isLast = idx === shots.length - 1;
          const nextStart = isLast ? durationFrames : shots[idx + 1].startFrame;
          const seqEnd = Math.min(durationFrames, nextStart + 10);
          const seqDuration = Math.max(12, seqEnd - shot.startFrame);
          const kb = getKenBurnsParams(idx);
          const localFrame = Math.max(0, sceneFrame - shot.startFrame);

          const isSpeechNow =
            sceneFrame >= shot.speechStartFrame && sceneFrame <= shot.speechEndFrame;
          const speechLocalFrame = Math.max(0, sceneFrame - shot.speechStartFrame);
          const speechDuration = Math.max(
            1,
            shot.speechEndFrame - shot.speechStartFrame
          );

          const showMap =
            visualRule?.mapPreset && visualRule?.mapCondition
              ? visualRule.mapCondition(shot, idx)
              : Boolean(shot.isMap && visualRule?.mapPreset);

          const splitCfg = visualRule?.splitScreen
            ? visualRule.splitScreen(shot, idx)
            : null;

          const primarySrc = shot.visualSrc ?? defaultBackdropSrc;

          return (
            <Sequence
              key={shot.id}
              from={Math.max(0, shot.startFrame)}
              durationInFrames={seqDuration}
            >
              <CrossDissolve
                durationFrames={seqDuration}
                fadeInFrames={10}
                fadeOutFrames={10}
              >
                <div style={{ width: '100%', height: '100%', position: 'relative' }}>
                  <div
                    style={{
                      position: 'absolute',
                      inset: 0,
                      filter: 'blur(24px) brightness(0.32)',
                      transform: 'scale(1.12)',
                    }}
                  >
                    <SafeAsset
                      src={shot.secondarySrc ?? defaultBackdropSrc ?? primarySrc}
                      fallbackLabel={title}
                      fallbackVariant={shot.isMap ? 'map' : 'landscape'}
                    />
                  </div>

                  {splitCfg ? (
                    <div
                      style={{
                        position: 'absolute',
                        inset: 0,
                        display: 'flex',
                        gap: 8,
                      }}
                    >
                      <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
                        <KenBurnsLayer durationFrames={seqDuration} {...kb}>
                          <LivingCharacterFrame
                            src={splitCfg.leftSrc}
                            characterName={splitCfg.leftName}
                            characterId={splitCfg.leftId}
                            faceRig={splitCfg.leftRig}
                            isSpeaking={isSpeechNow && shot.characterId === splitCfg.leftId}
                            speechEnvelope={shot.envelope}
                            localFrame={speechLocalFrame}
                            lineDurationFrames={speechDuration}
                            framing="split"
                          />
                        </KenBurnsLayer>
                        {splitCfg.leftLabel && (
                          <div
                            style={{
                              position: 'absolute',
                              top: 42,
                              left: 42,
                              padding: '8px 18px',
                              background: 'rgba(10, 8, 12, 0.82)',
                              border: '1px solid rgba(230, 195, 103, 0.55)',
                              borderRadius: 6,
                              color: '#f5e6c4',
                              fontFamily: 'Georgia, serif',
                              fontSize: 20,
                              letterSpacing: 1.5,
                              zIndex: 10,
                            }}
                          >
                            {splitCfg.leftLabel}
                          </div>
                        )}
                      </div>

                      <div
                        style={{
                          width: 4,
                          background:
                            'linear-gradient(to bottom, rgba(230,195,103,0), rgba(230,195,103,0.9), rgba(230,195,103,0))',
                          zIndex: 8,
                        }}
                      />

                      <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
                        <KenBurnsLayer
                          durationFrames={seqDuration}
                          startScale={1.05}
                          endScale={1.0}
                          startX={-10}
                          endX={10}
                        >
                          <LivingCharacterFrame
                            src={splitCfg.rightSrc}
                            characterName={splitCfg.rightName}
                            characterId={splitCfg.rightId}
                            faceRig={splitCfg.rightRig}
                            isSpeaking={isSpeechNow && shot.characterId === splitCfg.rightId}
                            speechEnvelope={shot.envelope}
                            localFrame={speechLocalFrame}
                            lineDurationFrames={speechDuration}
                            framing="split"
                          />
                        </KenBurnsLayer>
                        {splitCfg.rightLabel && (
                          <div
                            style={{
                              position: 'absolute',
                              top: 42,
                              left: 42,
                              padding: '8px 18px',
                              background: 'rgba(10, 8, 12, 0.82)',
                              border: '1px solid rgba(230, 195, 103, 0.55)',
                              borderRadius: 6,
                              color: '#f5e6c4',
                              fontFamily: 'Georgia, serif',
                              fontSize: 20,
                              letterSpacing: 1.5,
                              zIndex: 10,
                            }}
                          >
                            {splitCfg.rightLabel}
                          </div>
                        )}
                      </div>
                    </div>
                  ) : (
                    <KenBurnsLayer durationFrames={seqDuration} {...kb}>
                      <LivingCharacterFrame
                        src={primarySrc}
                        characterName={shot.speaker}
                        characterId={shot.characterId}
                        faceRig={shot.faceRig}
                        isSpeaking={isSpeechNow && shot.characterId !== 'narrator'}
                        speechEnvelope={shot.envelope}
                        localFrame={speechLocalFrame}
                        lineDurationFrames={speechDuration}
                        framing="full"
                      />
                    </KenBurnsLayer>
                  )}

                  {showMap && visualRule?.mapPreset && (
                    <div style={{ position: 'absolute', inset: 0, zIndex: 12 }}>
                      <HistoricalMapOverlay
                        preset={visualRule.mapPreset}
                        startFrame={0}
                        durationFrames={seqDuration}
                        opacity={shot.isMap ? 0.72 : 0.88}
                      />
                    </div>
                  )}

                  {!splitCfg && shot.badgeText && (
                    <div
                      style={{
                        position: 'absolute',
                        top: 44,
                        right: 54,
                        zIndex: 16,
                        padding: '10px 20px',
                        borderRadius: 8,
                        background: 'rgba(12, 9, 15, 0.84)',
                        border: '1.5px solid rgba(230, 195, 103, 0.65)',
                        color: '#f5d98a',
                        fontFamily: 'Georgia, serif',
                        fontSize: 18,
                        fontWeight: 700,
                        letterSpacing: 2,
                        textTransform: 'uppercase',
                        boxShadow: '0 8px 24px rgba(0,0,0,0.55)',
                      }}
                    >
                      {shot.badgeText}
                    </div>
                  )}

                  {visualRule?.renderOverlay && (
                    <div
                      style={{
                        position: 'absolute',
                        inset: 0,
                        zIndex: 15,
                        pointerEvents: 'none',
                      }}
                    >
                      {visualRule.renderOverlay(shot, idx, localFrame)}
                    </div>
                  )}

                  <div
                    style={{
                      position: 'absolute',
                      inset: 0,
                      background:
                        'radial-gradient(ellipse at center, rgba(0,0,0,0) 58%, rgba(0,0,0,0.62) 100%)',
                      pointerEvents: 'none',
                      zIndex: 18,
                    }}
                  />
                </div>
              </CrossDissolve>
            </Sequence>
          );
        })}
      </ImpactBeatContainer>

      <ChapterLowerThird
        sceneNumber={sceneNumber}
        title={title}
        eraLabel={eraLabel}
        locationLabel={locationLabel}
      />

      {activePhrase && (
        <SubtitleBar
          speaker={activePhrase.speaker}
          characterId={activePhrase.characterId}
          text={activePhrase.text}
          words={activePhrase.words}
          sceneFrame={sceneFrame}
          isVespera={activePhrase.isVespera}
        />
      )}
    </div>
  );
};
