import React from 'react';
import { Audio, staticFile } from 'remotion';
import { ResolvedTimeline } from '../types';

interface BanquetAudioMixProps {
  timeline: ResolvedTimeline;
}

/**
 * 4-Track Audio Architecture (zero synthetic pings/beeps):
 *  1. Native_Dialogue   - Native audio from uploaded .mp4 clips (~ -14 LUFS, 4f edge fades)
 *  2. VO_InnerMonologue - Filtered internal-thought VO (120Hz HPF, 7.5kHz LPF, subtle room reverb)
 *  3. Ambience_Foley    - Real banquet murmur/fire/foley/impact tracks when provided in assets/audio/ambience/
 *  4. Music_Score       - Real score.mp3 when provided (auto-ducked under speech, hard cut at Shot 8)
 */
export const BanquetAudioMix: React.FC<BanquetAudioMixProps> = ({ timeline }) => {
  return (
    <>
      <Audio src={staticFile(timeline.tracks.Native_Dialogue)} volume={1.0} />
      <Audio src={staticFile(timeline.tracks.VO_InnerMonologue)} volume={0.96} />
      <Audio src={staticFile(timeline.tracks.Ambience_Foley)} volume={0.90} />
      <Audio src={staticFile(timeline.tracks.Music_Score)} volume={0.85} />
    </>
  );
};
