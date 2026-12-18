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

export const Scene05: React.FC<SceneProps> = ({ bundle, bgm }) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[5];

  const visualRule: SceneVisualRule = {
    renderOverlay: (shot) => {
      if (shot.badgeText === 'CELTIC DAGGER LUNGE') {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 196,
              left: 58,
              padding: '12px 24px',
              background: 'rgba(95, 12, 16, 0.9)',
              border: '2px solid #ff6b6b',
              borderRadius: 8,
              color: '#ffecec',
              fontFamily: 'Georgia, serif',
              fontSize: 21,
              fontWeight: 700,
              letterSpacing: 2.2,
              boxShadow: '0 0 35px rgba(255, 60, 60, 0.5)',
            }}
          >
            336 BC — ASSASSINATION AT THE THEATER OF AIGAI
          </div>
        );
      }
      if (shot.parentLineId === 's05_04_vespera') {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 192,
              left: 60,
              padding: '14px 22px',
              background: 'rgba(12, 9, 14, 0.88)',
              borderLeft: '4px solid #d64545',
              borderRadius: '0 8px 8px 0',
              fontFamily: 'Georgia, serif',
            }}
          >
            <div style={{ fontSize: 13, letterSpacing: 2.2, color: '#ff8a8a' }}>
              WHISPERS IN THE AFTERMATH
            </div>
            <div style={{ fontSize: 20, color: '#f6eedc', marginTop: 4 }}>
              Suspects: Pausanias · Queen Olympias · Prince Alexander · Persian Gold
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
        sceneNumber={5}
        title={bundle.spec.title}
        eraLabel="SUMMER 336 BC"
        locationLabel="Theater of Aigai"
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
