import React from 'react';
import { AbsoluteFill, Sequence } from 'remotion';
import timelineRaw from './data/resolved_timeline.json';
import { ResolvedTimeline, ShotItem } from './types';
import { VideoClipShot } from './components/VideoClipShot';
import { PovBlackoutShot } from './components/PovBlackoutShot';
import { SpeakerCaptions } from './components/SpeakerCaptions';
import { BanquetAudioMix } from './components/BanquetAudioMix';

export const HYBRID_TIMELINE = timelineRaw as ResolvedTimeline;

const renderShotContent = (shot: ShotItem): React.ReactNode => {
  if (shot.kind === 'blackout') {
    return <PovBlackoutShot durationInFrames={shot.durationInFrames} />;
  }
  return <VideoClipShot shot={shot} />;
};

export const ShortsMovie: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: '#000000' }}>
      {HYBRID_TIMELINE.shots.map((shot) => (
        <Sequence
          key={shot.id}
          from={shot.startFrame}
          durationInFrames={shot.durationInFrames}
        >
          {renderShotContent(shot)}
        </Sequence>
      ))}

      <SpeakerCaptions shots={HYBRID_TIMELINE.shots} />
      <BanquetAudioMix timeline={HYBRID_TIMELINE} />
    </AbsoluteFill>
  );
};
