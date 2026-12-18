import React, { useMemo } from 'react';
import { Series } from 'remotion';
import assetManifestJson from './data/asset_manifest.json';
import audioManifestJson from './data/audio_manifest.json';
import faceRigManifestJson from './data/face_rig_manifest.json';
import movieScriptJson from './data/movie_script.json';
import { resolveMoviePlan } from './lib/manifestAdapter';
import { Scene01 } from './scenes/Scene01';
import { Scene02 } from './scenes/Scene02';
import { Scene03 } from './scenes/Scene03';
import { Scene04 } from './scenes/Scene04';
import { Scene05 } from './scenes/Scene05';
import { Scene06 } from './scenes/Scene06';
import { Scene07 } from './scenes/Scene07';
import {
  AssetManifestData,
  AudioManifestData,
  FaceRigManifestData,
  MovieScriptData,
  SCENE_DURATIONS_FRAMES,
} from './types';

export interface MovieProps {
  onlyScene?: number;
}

export const Movie: React.FC<MovieProps> = ({ onlyScene }) => {
  const plan = useMemo(
    () =>
      resolveMoviePlan(
        movieScriptJson as unknown as MovieScriptData,
        assetManifestJson as unknown as AssetManifestData,
        audioManifestJson as unknown as AudioManifestData,
        faceRigManifestJson as unknown as FaceRigManifestData
      ),
    []
  );

  if (onlyScene === 1) {
    return <Scene01 bundle={plan.scenes[1]} bgm={plan.bgm} />;
  }
  if (onlyScene === 2) {
    return <Scene02 bundle={plan.scenes[2]} bgm={plan.bgm} />;
  }
  if (onlyScene === 3) {
    return (
      <Scene03
        bundle={plan.scenes[3]}
        bgm={plan.bgm}
        assets={plan.assets}
        faceRigManifest={plan.faceRigManifest}
      />
    );
  }
  if (onlyScene === 4) {
    return <Scene04 bundle={plan.scenes[4]} bgm={plan.bgm} />;
  }
  if (onlyScene === 5) {
    return <Scene05 bundle={plan.scenes[5]} bgm={plan.bgm} />;
  }
  if (onlyScene === 6) {
    return <Scene06 bundle={plan.scenes[6]} bgm={plan.bgm} />;
  }
  if (onlyScene === 7) {
    return (
      <Scene07
        bundle={plan.scenes[7]}
        bgm={plan.bgm}
        assets={plan.assets}
        faceRigManifest={plan.faceRigManifest}
      />
    );
  }

  return (
    <Series>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[1]}>
        <Scene01 bundle={plan.scenes[1]} bgm={plan.bgm} />
      </Series.Sequence>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[2]}>
        <Scene02 bundle={plan.scenes[2]} bgm={plan.bgm} />
      </Series.Sequence>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[3]}>
        <Scene03
          bundle={plan.scenes[3]}
          bgm={plan.bgm}
          assets={plan.assets}
          faceRigManifest={plan.faceRigManifest}
        />
      </Series.Sequence>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[4]}>
        <Scene04 bundle={plan.scenes[4]} bgm={plan.bgm} />
      </Series.Sequence>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[5]}>
        <Scene05 bundle={plan.scenes[5]} bgm={plan.bgm} />
      </Series.Sequence>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[6]}>
        <Scene06 bundle={plan.scenes[6]} bgm={plan.bgm} />
      </Series.Sequence>
      <Series.Sequence durationInFrames={SCENE_DURATIONS_FRAMES[7]}>
        <Scene07
          bundle={plan.scenes[7]}
          bgm={plan.bgm}
          assets={plan.assets}
          faceRigManifest={plan.faceRigManifest}
        />
      </Series.Sequence>
    </Series>
  );
};
