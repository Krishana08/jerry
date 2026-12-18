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

export const Scene01: React.FC<SceneProps> = ({ bundle, bgm }) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[1];

  const visualRule: SceneVisualRule = {
    mapPreset: 'alexandria-to-pella-rewind',
    mapCondition: (shot) => Boolean(shot.isMap),
    renderOverlay: (shot, index) => {
      if (index === 0) {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 190,
              left: 60,
              padding: '14px 24px',
              background: 'rgba(12, 9, 14, 0.84)',
              borderLeft: '4px solid #e6c367',
              borderRadius: '0 8px 8px 0',
              color: '#f7ebd2',
              fontFamily: 'Georgia, serif',
            }}
          >
            <div style={{ fontSize: 14, letterSpacing: 2.5, color: '#e6c367' }}>
              CHRONOLOGICAL DISPLACEMENT
            </div>
            <div style={{ fontSize: 26, fontWeight: 700, marginTop: 4 }}>
              30 BC → 337 BC (−300 YEARS)
            </div>
          </div>
        );
      }
      if (shot.badgeText === 'ALIAS: VESPERA') {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 190,
              right: 60,
              padding: '16px 26px',
              background: 'rgba(16, 10, 22, 0.88)',
              border: '1.5px solid #e6c367',
              borderRadius: 10,
              boxShadow: '0 0 28px rgba(230, 195, 103, 0.28)',
              textAlign: 'right',
              fontFamily: 'Georgia, serif',
            }}
          >
            <div style={{ fontSize: 14, letterSpacing: 2.5, color: '#cbb89d' }}>
              TRUE NAME SEALED: CLEOPATRA VII
            </div>
            <div style={{ fontSize: 28, fontWeight: 700, color: '#e6c367', marginTop: 4 }}>
              COVER ALIAS: VESPERA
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
        sceneNumber={1}
        title={bundle.spec.title}
        eraLabel="30 BC → 337 BC"
        locationLabel="Alexandria → Pella, Macedonia"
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
