export type CharacterId =
  | 'narrator'
  | 'vespera'
  | 'philip'
  | 'alexander'
  | 'olympias'
  | 'princess_cleopatra'
  | 'cleopatra_eurydice'
  | 'pausanias'
  | 'ptolemy'
  | 'attalus'
  | 'unknown';

export interface NormalizedBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface FaceRigEntry {
  publicPath: string;
  filename: string;
  character?: string;
  hasAura?: boolean;
  subjectBox: NormalizedBox;
  faceBox: NormalizedBox;
  eyeBox: NormalizedBox;
  mouthBox: NormalizedBox;
  detectionMethod?: string;
  confidence?: number;
  isPortraitSubject?: boolean;
  isWideEnvironment?: boolean;
  imageWidth?: number;
  imageHeight?: number;
}

export interface FaceRigManifestData {
  version?: string;
  totalImages?: number;
  byPublicPath: Record<string, FaceRigEntry>;
  byFilename: Record<string, FaceRigEntry>;
}

export interface IngestDialogueLine {
  line_id: string;
  speaker: string;
  speaker_key: string;
  alias_or_role?: string;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
  start_frame: number;
  end_frame: number;
  duration_frames: number;
  emotion?: string;
  has_aura?: boolean;
  audio_file?: string;
  audio_public_path?: string;
  text: string;
}

export interface IngestSceneSpec {
  scene_number: number;
  scene_id: string;
  title: string;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
  start_frame: number;
  end_frame: number;
  duration_frames: number;
  location_stamp?: string;
  map_beat?: string | null;
  dialogue: IngestDialogueLine[];
}

export interface MovieScriptData {
  project?: {
    channel?: string;
    title?: string;
    duration_seconds?: number;
    fps?: number;
    total_frames?: number;
    resolution?: string;
  };
  scenes: IngestSceneSpec[];
}

export interface AssetEntry {
  id: string;
  filename: string;
  public_path: string;
  media_type?: string;
  orientation?: 'landscape' | 'portrait' | string;
  character?: string;
  has_aura?: boolean;
  is_map?: boolean;
  action_tags?: string[];
  scene_suitability?: string[];
  recommended_scene?: string;
  keywords?: string[];
}

export interface AssetManifestData {
  total_assets?: number;
  assets: AssetEntry[];
}

export interface SubtitleWord {
  text: string;
  startSec?: number;
  endSec?: number;
  startFrameInScene: number;
  endFrameInScene: number;
  globalStartFrame?: number;
  globalEndFrame?: number;
}

export interface SubtitlePhrase {
  id?: string;
  lineId?: string;
  sceneNumber?: number;
  speaker?: string;
  speaker_key?: string;
  hasAura?: boolean;
  has_aura?: boolean;
  text: string;
  startFrameInScene: number;
  endFrameInScene: number;
  globalStartFrame?: number;
  globalEndFrame?: number;
  words?: SubtitleWord[];
}

export interface AudioSfxCue {
  id: string;
  sfx: string;
  audioPath: string;
  sceneNumber: number;
  globalStartSec: number;
  globalStartFrame: number;
  durationSec: number;
  durationFrames: number;
  globalEndFrame: number;
  volume?: number;
  purpose?: string;
}

export interface AudioLineEntry {
  id?: string;
  line_id?: string;
  sceneNumber?: number;
  speaker?: string;
  speaker_key?: string;
  has_aura?: boolean;
  audioPath?: string;
  audio_public_path?: string;
  durationSec?: number;
  durationFrames?: number;
  startFrameInScene?: number;
  endFrameInScene?: number;
  globalStartFrame?: number;
  globalEndFrame?: number;
  envelope30fps?: number[];
  words?: SubtitleWord[];
  subtitlePhrases?: SubtitlePhrase[];
}

export interface AudioSceneEntry {
  sceneNumber: number;
  subtitlePhrases?: SubtitlePhrase[];
  lines: AudioLineEntry[];
}

export interface AudioManifestData {
  fps?: number;
  totalDurationSec?: number;
  totalFrames?: number;
  bgm?: {
    audioPath?: string;
    durationSec?: number;
    idleVolume?: number;
    duckedVolume?: number;
    duckFadeFrames?: number;
  };
  sfxCues?: AudioSfxCue[];
  subtitlePhrases?: SubtitlePhrase[];
  scenes?: AudioSceneEntry[];
  lines?: AudioLineEntry[];
}

export interface ResolvedAudioBeat {
  id: string;
  sceneNumber: number;
  speaker: string;
  characterId: CharacterId;
  isVespera: boolean;
  text: string;
  startFrame: number; // relative to scene start
  durationFrames: number;
  audioPublicPath?: string;
  envelope?: number[];
}

export interface ResolvedSfxCue {
  id: string;
  sfx: string;
  audioPath: string;
  startFrameInScene: number;
  durationFrames: number;
  volume: number;
}

export interface ResolvedSubtitlePhrase {
  id: string;
  speaker: string;
  characterId: CharacterId;
  isVespera: boolean;
  text: string;
  startFrameInScene: number;
  endFrameInScene: number;
  words: SubtitleWord[];
}

export interface VisualSubBeat {
  id: string;
  parentLineId: string;
  sceneNumber: number;
  speaker: string;
  characterId: CharacterId;
  isVespera: boolean;
  startFrame: number; // relative to scene start
  durationFrames: number;
  speechStartFrame: number; // relative to scene start
  speechEndFrame: number; // relative to scene start
  visualSrc?: string;
  secondarySrc?: string;
  isMap?: boolean;
  faceRig?: FaceRigEntry;
  envelope?: number[];
  impactBeat?: {
    sceneFrame: number; // absolute frame inside this scene
    intensity?: number;
    flashColor?: string;
    label?: string;
  };
  badgeText?: string;
}

export const FPS = 30;
export const TOTAL_FRAMES = 11700; // 390s @ 30fps

export const SCENE_DURATIONS_FRAMES: Record<number, number> = {
  1: 1350, // 0:00 - 0:45 (45s)
  2: 1650, // 0:45 - 1:40 (55s)
  3: 1800, // 1:40 - 2:40 (60s)
  4: 1950, // 2:40 - 3:45 (65s)
  5: 2100, // 3:45 - 4:55 (70s)
  6: 1800, // 4:55 - 5:55 (60s)
  7: 1050, // 5:55 - 6:30 (35s)
};

export const SCENE_START_FRAMES: Record<number, number> = {
  1: 0,
  2: 1350,
  3: 3000,
  4: 4800,
  5: 6750,
  6: 8850,
  7: 10650,
};
