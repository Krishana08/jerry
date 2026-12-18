export const SHORTS_WIDTH = 1080;
export const SHORTS_HEIGHT = 1920;
export const SHORTS_FPS = 30;

export type ShotKind = 'video' | 'blackout';
export type SpeakerId = 'cleopatra' | 'philip' | 'none';
export type DialogueType = 'dialogue' | 'inner_monologue' | 'none';

export interface CaptionChunk {
  text: string;
  startSec: number;
  endSec: number;
}

export interface VisualMotion {
  fadeInFrames?: number;
  fadeOutFrames?: number;
  pushScaleTo?: number;
  pushOrigin?: string;
  coolMoonlight?: boolean;
  shadowContrastBoost?: boolean;
}

export interface ShotItem {
  id: string;
  shotNumber: number;
  kind: ShotKind;
  title: string;
  sourceClip: string | null;
  trimWindow: string | null;
  videoFile: string | null;
  videoSrc: string | null;
  motion?: VisualMotion;
  startFrame: number;
  durationInFrames: number;
  startSec: number;
  durationSec: number;
  endSec: number;
  speaker: SpeakerId;
  dialogueType: DialogueType;
  text: string;
  voDurationRawSec?: number;
  voTempoApplied?: number;
  voDurationFinalSec?: number;
  voTailClearanceSec?: number;
  captionChunks: CaptionChunk[];
}

export interface ResolvedTimeline {
  projectTitle: string;
  fps: number;
  width: number;
  height: number;
  totalFrames: number;
  totalDurationSec: number;
  tracks: {
    Native_Dialogue: string;
    VO_InnerMonologue: string;
    Ambience_Foley: string;
    Music_Score: string;
    MasterMix: string;
  };
  masterAudioStats: {
    integratedLufs: number;
    truePeakDbTp: number;
    sampleRate: number;
  };
  voTimingReport: Array<{
    shotId: string;
    rawSec: number;
    tempoApplied: number;
    finalSec: number;
    leadSec: number;
    slotSec: number;
    tailClearanceSec: number;
  }>;
  shots: ShotItem[];
}
