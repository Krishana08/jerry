import React from 'react';
import { SceneAudioMix } from '../components/AudioMix';
import { SceneStage, SceneVisualRule } from '../components/SceneStage';
import { ResolvedSceneBundle } from '../lib/manifestAdapter';
import { SCENE_DURATIONS_FRAMES } from '../types';

interface SceneProps {
  bundle: ResolvedSceneBundle;
  bgm?: {
    audioPath: string;
    idleVolume: number;
    duckedVolume: number;
    duckFadeFrames: number;
  };
}

export const Scene02: React.FC<SceneProps> = ({ bundle, bgm }) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[2];

  const visualRule: SceneVisualRule = {
    mapPreset: 'macedon-pella',
    mapCondition: (shot) => Boolean(shot.isMap),
    renderOverlay: (shot) => {
      if (shot.badgeText === 'ALEXANDRIA VS. PELLA') {
        return (
          <div
            style={{
              position: 'absolute',
              top: 165,
              left: 58,
              display: 'flex',
              gap: 16,
              fontFamily: 'Georgia, serif',
            }}
          >
            <div
              style={{
                padding: '12px 20px',
                background: 'rgba(18, 15, 22, 0.84)',
                border: '1px solid rgba(230, 195, 103, 0.5)',
                borderRadius: 8,
              }}
            >
              <div style={{ fontSize: 13, color: '#e6c367', letterSpacing: 2 }}>
                30 BC ALEXANDRIA
              </div>
              <div style={{ fontSize: 20, color: '#f6eedc', marginTop: 4 }}>
                Marble Libraries & Silk
              </div>
            </div>
            <div
              style={{
                padding: '12px 20px',
                background: 'rgba(26, 14, 12, 0.84)',
                border: '1px solid rgba(217, 123, 89, 0.65)',
                borderRadius: 8,
              }}
            >
              <div style={{ fontSize: 13, color: '#e89878', letterSpacing: 2 }}>
                337 BC PELLA
              </div>
              <div style={{ fontSize: 20, color: '#f6eedc', marginTop: 4 }}>
                Mud, Iron & Undiluted Wine
              </div>
            </div>
          </div>
        );
      }
      if (shot.badgeText === '18-FT SARISSA PHALANX') {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 192,
              left: 60,
              padding: '12px 22px',
              background: 'rgba(12, 9, 10, 0.85)',
              borderLeft: '4px solid #d97b59',
              borderRadius: '0 8px 8px 0',
              fontFamily: 'Georgia, serif',
            }}
          >
            <div style={{ fontSize: 13, color: '#e89878', letterSpacing: 2 }}>
              MACEDONIAN PHALANX DOCTRINE
            </div>
            <div style={{ fontSize: 22, color: '#f8f0dc', fontWeight: 700, marginTop: 4 }}>
              18-Foot Ash & Bronze Sarissa Pike
            </div>
          </div>
        );
      }
      return null;
    },
  };

  return (
    <>
      <SceneStage
        sceneNumber={2}
        title={bundle.spec.title}
        eraLabel="337 BC"
        locationLabel="Pella War Camp, Macedon"
        durationFrames={durationFrames}
        shots={bundle.visualShots}
        subtitlePhrases={bundle.subtitlePhrases}
        defaultBackdropSrc={bundle.visualShots[0]?.visualSrc}
        visualRule={visualRule}
      />
      <SceneAudioMix
        audioBeats={bundle.audioBeats}
        sfxCues={bundle.sfxCues}
        bgm={bgm}
        sceneDurationFrames={durationFrames}
      />
    </>
  );
};
