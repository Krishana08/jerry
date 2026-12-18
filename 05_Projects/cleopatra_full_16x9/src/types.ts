export const EPISODE_FPS = 30;
export const EPISODE_WIDTH = 1920;
export const EPISODE_HEIGHT = 1080;

export type SpeakerId =
  | 'cleopatra'
  | 'philip'
  | 'eurydice'
  | 'olympias'
  | 'alexander'
  | 'pausanias';

export type VisemeShape = 'rest' | 'E' | 'A' | 'O' | 'U' | 'FV';

export interface LipFrame {
  o: number; // open level 0..4
  s: VisemeShape;
  n: number; // head/syllable accent nod 0..1
}

export interface NormalizedBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface FaceRig {
  filename: string;
  character?: string;
  hasAura?: boolean;
  faceBox?: NormalizedBox;
  eyeBox?: NormalizedBox;
  mouthBox?: NormalizedBox;
  confidence?: number;
  isWideEnvironment?: boolean;
  skinHex?: string;
  lipHex?: string;
}

export interface VisualShot {
  id: string;
  src: string;
  videoSrc?: string | null;
  trimStartSec?: number;
  videoScale?: number;
  videoOffsetX?: number;
  videoOffsetY?: number;
  filename: string;
  badge: string;
  mapPreset?: 'rewind_to_pella' | 'macedon_phalanx' | 'conquest_to_egypt' | null;
  startFrameInBeat: number;
  durationFrames: number;
  faceRig?: FaceRig | null;
}

export interface ImpactCue {
  offsetSec: number;
  intensity: number;
  flashColor: string;
}

export interface SubBeat {
  id: string;
  speaker: SpeakerId;
  speakerLabel: string;
  hasAura: boolean;
  text: string;
  audioPath: string;
  startFrameInChapter: number;
  durationFrames: number;
  speechDurationFrames: number;
  speechDurationSec: number;
  impact?: ImpactCue | null;
  lips30fps: LipFrame[];
  shots: VisualShot[];
}

export interface SubtitleChunk {
  id: string;
  speaker: SpeakerId;
  speakerLabel: string;
  text: string;
  startSec: number;
  endSec: number;
}

export interface EpisodeChapter {
  sceneNumber: number;
  id: string;
  title: string;
  eraLabel: string;
  introFrames?: number;
  audioMixPath: string;
  startFrameGlobal: number;
  durationFrames: number;
  durationSec: number;
  subtitles: SubtitleChunk[];
  beats: SubBeat[];
}

export interface EpisodeTimeline {
  title: string;
  fps: number;
  width: number;
  height: number;
  totalFrames: number;
  totalDurationSec: number;
  chapters: EpisodeChapter[];
}
