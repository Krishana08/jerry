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

export const Scene07: React.FC<SceneProps> = ({
  bundle,
  bgm,
  assets,
  faceRigManifest,
}) => {
  const durationFrames = SCENE_DURATIONS_FRAMES[7];

  const olympiasSrc = assets.find((a) =>
    a.filename.includes('Queen_Olympias_emerges')
  )?.public_path;
  const vesperaSrc = assets.find((a) =>
    a.filename.includes('Cleopatra_facing_Olympias')
  )?.public_path;

  const visualRule: SceneVisualRule = {
    mapPreset: 'vergina-amphipolis',
    mapCondition: (shot) => shot.badgeText === 'VERGINA & AMPHIPOLIS TOMBS',
    splitScreen: (shot) => {
      if (shot.parentLineId === 's07_01_olympias') {
        const lSrc = olympiasSrc ?? shot.visualSrc;
        const rSrc = vesperaSrc ?? shot.visualSrc;
        return {
          leftSrc: lSrc,
          leftName: 'Queen Olympias',
          leftId: 'olympias',
          leftRig: lookupFaceRig(faceRigManifest, lSrc),
          leftLabel: 'QUEEN OLYMPIAS',
          rightSrc: rSrc,
          rightName: 'Cleopatra / Vespera',
          rightId: 'vespera',
          rightRig: lookupFaceRig(faceRigManifest, rSrc),
          rightLabel: 'VESPERA (CLEOPATRA VII)',
        };
      }
      return null;
    },
    renderOverlay: (shot) => {
      if (
        shot.badgeText === 'WHAT WOULD YOU DO?' ||
        shot.badgeText === 'COMMENT BELOW'
      ) {
        return (
          <div
            style={{
              position: 'absolute',
              top: 165,
              left: 58,
              maxWidth: 460,
              padding: '16px 24px',
              background: 'rgba(14, 10, 20, 0.9)',
              border: '1.5px solid rgba(230, 195, 103, 0.78)',
              borderLeft: '4px solid #e6c367',
              borderRadius: 10,
              textAlign: 'left',
              fontFamily: 'Georgia, serif',
              boxShadow: '0 8px 32px rgba(0, 0, 0, 0.65)',
            }}
          >
            <div style={{ fontSize: 13, letterSpacing: 2.4, color: '#e6c367' }}>
              YOUR CHOICE AT AIGAI
            </div>
            <div
              style={{
                fontSize: 22,
                lineHeight: 1.32,
                fontWeight: 700,
                color: '#faf2df',
                marginTop: 6,
              }}
            >
              Stay Silent to Save Your Bloodline — or Strike Olympias First?
            </div>
          </div>
        );
      }
      if (shot.badgeText === 'VERGINA & AMPHIPOLIS TOMBS') {
        return (
          <div
            style={{
              position: 'absolute',
              bottom: 196,
              right: 58,
              maxWidth: 480,
              padding: '14px 22px',
              background: 'rgba(12, 9, 14, 0.9)',
              border: '1.5px solid #e6c367',
              borderRadius: 10,
              fontFamily: 'Georgia, serif',
            }}
          >
            <div style={{ fontSize: 13, letterSpacing: 2.2, color: '#e6c367' }}>
              NEXT EPISODE BRIDGE
            </div>
            <div style={{ fontSize: 21, fontWeight: 700, color: '#f8f0dc', marginTop: 4 }}>
              Inside the Royal Tombs of Vergina & Amphipolis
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
        sceneNumber={7}
        title={bundle.spec.title}
        eraLabel="336 BC → NEXT EPISODE"
        locationLabel="Vergina & Amphipolis Tombs"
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
