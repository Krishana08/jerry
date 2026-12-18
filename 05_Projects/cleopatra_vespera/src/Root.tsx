import React from 'react';
import { Composition } from 'remotion';
import { Movie } from './Movie';
import { FPS, SCENE_DURATIONS_FRAMES, TOTAL_FRAMES } from './types';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="CleopatraVesperaMovie"
        component={Movie}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={{}}
      />
      {[1, 2, 3, 4, 5, 6, 7].map((sceneNum) => (
        <Composition
          key={`Scene0${sceneNum}`}
          id={`Scene0${sceneNum}`}
          component={Movie}
          durationInFrames={SCENE_DURATIONS_FRAMES[sceneNum]}
          fps={FPS}
          width={1920}
          height={1080}
          defaultProps={{ onlyScene: sceneNum }}
        />
      ))}
    </>
  );
};
