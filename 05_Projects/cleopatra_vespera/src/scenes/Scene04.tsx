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

export const Scene04: React.FC<SceneProps> = ({ bundle, bgm }) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[4];

  const visualRule: SceneVisualRule = {
    renderOverlay: (shot) => {
      if (shot.badgeText === 'BRONZE SWORD DRAWN') {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 196,
              left: 58,
              padding: '12px 24px',
              background: 'rgba(65, 16, 12, 0.88)',
              border: '2px solid #ffd27d',
              borderRadius: 8,
              color: '#ffe8b8',
              fontFamily: 'Georgia, serif',
              fontSize: 21,
              fontWeight: 700,
              letterSpacing: 2.2,
              boxShadow: '0 0 32px rgba(255, 178, 70, 0.45)',
            }}
          >
            BANQUET CLASH — PHILIP DRAWS HIS SWORD
          </div>
        );
      }
      return null;
    },
  };

  return (
    <>
      <SceneStage
        sceneNumber={4}
        title={bundle.spec.title}
        eraLabel="337 BC"
        locationLabel="Royal Banquet Hall, Pella"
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
