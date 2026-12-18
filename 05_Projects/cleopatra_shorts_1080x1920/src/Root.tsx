import React from 'react';
import { Composition } from 'remotion';
import { HYBRID_TIMELINE, ShortsMovie } from './ShortsMovie';
import { SHORTS_FPS, SHORTS_HEIGHT, SHORTS_WIDTH } from './types';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="CleopatraShorts1080x1920"
      component={ShortsMovie}
      durationInFrames={HYBRID_TIMELINE.totalFrames}
      fps={SHORTS_FPS}
      width={SHORTS_WIDTH}
      height={SHORTS_HEIGHT}
    />
  );
};
