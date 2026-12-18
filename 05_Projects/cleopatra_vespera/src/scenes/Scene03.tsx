import React from 'react';
import { SceneAudioMix } from '../components/AudioMix';
import { SceneStage, SceneVisualRule } from '../components/SceneStage';
import { lookupFaceRig, ResolvedSceneBundle } from '../lib/manifestAdapter';
import {
  AssetEntry,
  FaceRigManifestData,
  SCENE_DURATIONS_FRAMES,
} from '../types';

interface SceneProps {
  bundle: ResolvedSceneBundle;
  bgm?: {
    audioPath: string;
    idleVolume: number;
    duckedVolume: number;
    duckFadeFrames: number;
  };
  assets: AssetEntry[];
  faceRigManifest?: FaceRigManifestData | null;
}

export const Scene03: React.FC<SceneProps> = ({
  bundle,
  bgm,
  assets,
  faceRigManifest,
}) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[3];

  const eurydiceSrc = assets.find((a) =>
    a.filename.includes('Noblewoman_in_Pella_court')
  )?.public_path;
  const vesperaSrc = assets.find((a) =>
    a.filename.includes('Cleopatra_watching_palace_power')
  )?.public_path;

  const visualRule: SceneVisualRule = {
    splitScreen: (shot) => {
      if (shot.parentLineId === 's03_02_eurydice' && shot.id.endsWith('_shot_2')) {
        const lSrc = eurydiceSrc ?? shot.visualSrc;
        const rSrc = vesperaSrc ?? shot.secondarySrc;
        return {
          leftSrc: lSrc,
          leftName: 'Cleopatra Eurydice',
          leftId: 'cleopatra_eurydice',
          leftRig: lookupFaceRig(faceRigManifest, lSrc),
          leftLabel: 'CLEOPATRA EURYDICE (7TH WIFE)',
          rightSrc: rSrc,
          rightName: 'Cleopatra / Vespera',
          rightId: 'vespera',
          rightRig: lookupFaceRig(faceRigManifest, rSrc),
          rightLabel: 'VESPERA (WATCHING IN SECRET)',
        };
      }
      return null;
    },
    renderOverlay: (shot) => {
      if (
        shot.badgeText === 'TWO OTHER CLEOPATRAS' ||
        shot.badgeText === 'THE NAME TRAP'
      ) {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 192,
              left: 60,
              padding: '14px 22px',
              background: 'rgba(12, 9, 15, 0.88)',
              border: '1px solid rgba(230, 195, 103, 0.55)',
              borderRadius: 10,
              fontFamily: 'Georgia, serif',
            }}
          >
            <div style={{ fontSize: 13, letterSpacing: 2.2, color: '#e6c367' }}>
              THREE CLEOPATRAS IN ONE COURT
            </div>
            <div style={{ fontSize: 19, color: '#f5ebd6', marginTop: 6 }}>
              1. Princess Cleopatra (Philip’s Daughter) · 2. Cleopatra Eurydice (7th Wife) · 3. Vespera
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
        sceneNumber={3}
        title={bundle.spec.title}
        eraLabel="337 BC"
        locationLabel="Royal Court of Philip II"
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
