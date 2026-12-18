import React from 'react';
import { Composition, Series } from 'remotion';
import timelineRaw from './data/episode_timeline.json';
import {
  EPISODE_FPS,
  EPISODE_HEIGHT,
  EPISODE_WIDTH,
  EpisodeChapter,
  EpisodeTimeline,
} from './types';
import { EpisodeChapterStage } from './components/EpisodeChapterStage';

export const EPISODE_TIMELINE = timelineRaw as EpisodeTimeline;

const ChapterView: React.FC<{ sceneNumber: number }> = ({ sceneNumber }) => {
  const ch =
    EPISODE_TIMELINE.chapters.find((c) => c.sceneNumber === sceneNumber) ??
    EPISODE_TIMELINE.chapters[0];
  return <EpisodeChapterStage chapter={ch} />;
};

const FullEpisodeView: React.FC = () => {
  return (
    <Series>
      {EPISODE_TIMELINE.chapters.map((ch: EpisodeChapter) => (
        <Series.Sequence key={ch.id} durationInFrames={ch.durationFrames}>
          <EpisodeChapterStage chapter={ch} />
        </Series.Sequence>
      ))}
    </Series>
  );
};

export const Root: React.FC = () => {
  return (
    <>
      {EPISODE_TIMELINE.chapters.map((ch: EpisodeChapter) => (
        <Composition
          key={ch.id}
          id={ch.id}
          component={ChapterView}
          defaultProps={{ sceneNumber: ch.sceneNumber }}
          durationInFrames={ch.durationFrames}
          fps={EPISODE_FPS}
          width={EPISODE_WIDTH}
          height={EPISODE_HEIGHT}
        />
      ))}

      <Composition
        id="FullEpisode"
        component={FullEpisodeView}
        durationInFrames={EPISODE_TIMELINE.totalFrames}
        fps={EPISODE_FPS}
        width={EPISODE_WIDTH}
        height={EPISODE_HEIGHT}
      />
    </>
  );
};
