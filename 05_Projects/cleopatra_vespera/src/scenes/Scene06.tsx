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

export const Scene06: React.FC<SceneProps> = ({ bundle, bgm }) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[6];

  const visualRule: SceneVisualRule = {
    mapPreset: 'persia-egypt-conquest',
    mapCondition: (shot) => Boolean(shot.isMap),
    renderOverlay: (shot) => {
      if (
        shot.badgeText === 'BLOODLINE PARADOX' ||
        shot.badgeText === 'SAVE PHILIP = ERASE MYSELF'
      ) {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 192,
              right: 58,
              padding: '16px 24px',
              background: 'rgba(14, 10, 20, 0.9)',
              border: '1.5px solid #e6c367',
              borderRadius: 10,
              fontFamily: 'Georgia, serif',
              boxShadow: '0 8px 30px rgba(0,0,0,0.65)',
            }}
          >
            <div style={{ fontSize: 13, letterSpacing: 2.2, color: '#e6c367' }}>
              THE BLOODLINE PARADOX
            </div>
            <div style={{ fontSize: 19, color: '#f7ebd2', marginTop: 6 }}>
              Philip Falls → Alexander Conquers Egypt → Ptolemy Dynasty → Cleopatra VII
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
        sceneNumber={6}
        title={bundle.spec.title}
        eraLabel="336–323 BC"
        locationLabel="Macedonia → Persia → Egypt"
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
