import { isVesperaCharacter } from '../components/LivingCharacterFrame';
import {
  AssetEntry,
  AssetManifestData,
  AudioLineEntry,
  AudioManifestData,
  CharacterId,
  FaceRigEntry,
  FaceRigManifestData,
  FPS,
  IngestDialogueLine,
  IngestSceneSpec,
  MovieScriptData,
  ResolvedAudioBeat,
  ResolvedSfxCue,
  ResolvedSubtitlePhrase,
  SCENE_DURATIONS_FRAMES,
  SCENE_START_FRAMES,
  SubtitlePhrase,
  VisualSubBeat,
} from '../types';

export const normalizeCharacterId = (
  speakerKey?: string,
  speaker?: string
): CharacterId => {
  const k = (speakerKey ?? '').trim().toLowerCase();
  if (k === 'narrator') return 'narrator';
  if (k === 'cleopatra_vespera') return 'vespera';
  if (k === 'king_philip_ii') return 'philip';
  if (k === 'young_prince_alexander' || k === 'young_king_alexander') return 'alexander';
  if (k === 'queen_olympias') return 'olympias';
  if (k === 'princess_cleopatra') return 'princess_cleopatra';
  if (k === 'cleopatra_eurydice') return 'cleopatra_eurydice';
  if (k === 'pausanias') return 'pausanias';

  const s = (speaker ?? '').trim().toLowerCase();
  if (!s || s === 'narrator' || s === 'voiceover' || s === 'vo') return 'narrator';
  if (s.includes('eurydice')) return 'cleopatra_eurydice';
  if (s.includes('princess')) return 'princess_cleopatra';
  if (s.includes('vespera') || s === 'cleopatra' || s.includes('cleopatra vii')) {
    return 'vespera';
  }
  if (s.includes('philip')) return 'philip';
  if (s.includes('alexander')) return 'alexander';
  if (s.includes('olympias')) return 'olympias';
  if (s.includes('pausanias')) return 'pausanias';
  if (s.includes('ptolemy')) return 'ptolemy';
  return 'unknown';
};

export interface CuratedShotSpec {
  assetFileMatch: string;
  badgeText?: string;
  isMap?: boolean;
}

// Curated rapid visual choreography (2.5s-4.2s cuts) across all 39 lines utilizing ~90 Drive assets
const CURATED_LINE_SHOTS: Record<string, CuratedShotSpec[]> = {
  // SCENE 1 (45s -> ~13 shots, ~3.4s avg)
  s01_00_narrator: [
    { assetFileMatch: 'image_20261210150903', badgeText: 'ALEXANDRIA, 30 BC' },
    { assetFileMatch: 'Cleopatra_observing_broken_royal_64b6ccc4', badgeText: '300 YEARS EARLIER' },
    { assetFileMatch: 'Cleopatra_waking_in_stone_hall_7ed5e201', badgeText: '337 BC — MACEDONIA' },
  ],
  s01_01_cleopatra: [
    { assetFileMatch: 'Queen_waking_in_stone_hall_1e52fc31', badgeText: '30 BC → 337 BC DROP' },
    { assetFileMatch: 'Cleopatra_looking_at_lineage_thread_1662f62c', badgeText: 'MACEDONIAN BLOODLINE' },
    { assetFileMatch: 'Cleopatra_speaking_in_palace_hall_33a42f3c', badgeText: 'GREEK TONGUE' },
    { assetFileMatch: 'Map_showing_Macedonia_and_Egypt_bc680428', badgeText: 'ALEXANDRIA → PELLA', isMap: true },
    { assetFileMatch: 'Woman_standing_between_split_loc_b747208e', badgeText: 'NO MARBLE. ONLY STONE.' },
    { assetFileMatch: 'Queen_in_stone_hall_641feea7', badgeText: 'KING PHILIP II' },
    { assetFileMatch: 'Cleopatra_speaking_amid_shadowy_3f627d5a', badgeText: 'CLEOPATRA STAYS DEAD' },
    { assetFileMatch: 'Cleopatra_speaking_with_half-smirk_039f54ee', badgeText: 'ALIAS: VESPERA' },
  ],
  s01_02_narrator: [
    { assetFileMatch: 'Woman_walking_past_guards_6f00264b', badgeText: 'ENTER VESPERA' },
    { assetFileMatch: 'Queen_speaking_near_patrolling_g_16adb0d7', badgeText: 'ONE SLIP MEANS DEATH' },
  ],

  // SCENE 2 (55s -> ~15 shots, ~3.6s avg)
  s02_00_narrator: [
    { assetFileMatch: 'Queen_looking_over_terrain_fortress_0f3f9827', badgeText: 'PELLA WAR CAMP — 337 BC' },
    { assetFileMatch: 'King_Philip_II_in_hall_777706a2', badgeText: 'IRON DISCIPLINE' },
  ],
  s02_01_philip: [
    { assetFileMatch: 'King_Philip_holding_wine_goblet_41440616', badgeText: 'UNDILUTED WINE SYMPOSIUM' },
    { assetFileMatch: 'King_standing_in_court_hall_c6ff59b2', badgeText: 'MACEDONIAN STRENGTH' },
    { assetFileMatch: 'King_Philip_II_walking_arena_c494150e', badgeText: '18-FT SARISSA PHALANX' },
    { assetFileMatch: 'Queen_watching_soldiers_drill_bdcadd29', badgeText: 'ASH & BRONZE PIKES' },
  ],
  s02_02_vespera: [
    { assetFileMatch: 'Queen_holding_wine_goblet_9dab1484', badgeText: 'ALEXANDRIA VS. PELLA' },
    { assetFileMatch: 'Cleopatra_standing_beside_parchm_2f0e98c9', badgeText: 'SILK VS. WOODSMOKE' },
    { assetFileMatch: 'Tactical_historical_map_of_Maced_92d8b1f6', badgeText: 'PELLA vs. ATHENS & THEBES', isMap: true },
    { assetFileMatch: 'Queen_observing_war_camp_hall_952586bb', badgeText: 'DEADLIEST WAR MACHINE' },
    { assetFileMatch: 'Cleopatra_speaking_with_calculat_6ff8d358', badgeText: 'A LOADED WEAPON' },
  ],
  s02_03_narrator: [
    { assetFileMatch: 'Queen_attending_wild_hunt_assembly_3fab3320', badgeText: 'BOAR & LION HUNT CULTURE' },
    { assetFileMatch: 'Cleopatra_walking_through_stone_32d8516e', badgeText: 'LOYALTY TEST' },
    { assetFileMatch: 'Woman_looking_toward_shadows_8735a090', badgeText: 'PHILIP WATCHES EVERYONE' },
  ],

  // SCENE 3 (60s -> ~17 shots, ~3.5s avg)
  s03_00_narrator: [
    { assetFileMatch: 'King_Philip_II_in_court_223998f8', badgeText: 'COURT OF PELLA — 337 BC' },
    { assetFileMatch: 'Cleopatra_observing_court_intrigue_a0127fa8', badgeText: 'MARRIAGE IS WARFARE' },
  ],
  s03_01_vespera: [
    { assetFileMatch: 'Queen_watching_in_throne_hall_9007f88d', badgeText: 'THE NAME TRAP' },
    { assetFileMatch: 'Macedonian_princess_watching_cel_e860e2f6', badgeText: 'PRINCESS CLEOPATRA (DAUGHTER)' },
    { assetFileMatch: 'Noblewoman_in_Pella_court_cadeec02', badgeText: 'CLEOPATRA EURYDICE (7TH WIFE)' },
    { assetFileMatch: 'Cleopatra_watching_palace_power_ae72fef7', badgeText: 'TWO OTHER CLEOPATRAS' },
  ],
  s03_02_eurydice: [
    { assetFileMatch: 'Noblewoman_reacts_to_banquet_con_a74a8db2', badgeText: 'CLEOPATRA EURYDICE' },
    { assetFileMatch: 'Noblewoman_in_Pella_court_cadeec02', badgeText: 'MACEDONIAN SUCCESSION' },
  ],
  s03_03_vespera_monologue: [
    { assetFileMatch: 'Princess_observing_royal_court_t_8d587b36', badgeText: 'PRINCESS WATCHING' },
    { assetFileMatch: 'Cleopatra_turning_toward_palace_f287bd38', badgeText: 'THREE CLEOPATRAS' },
    { assetFileMatch: 'Queen_reacting_in_palace_corridor_70a6af19', badgeText: 'SECRET IDENTITY' },
  ],
  s03_03_vespera: [
    { assetFileMatch: 'Woman_posing_in_calculated_thought_170fae61', badgeText: 'DECLARATION OF WAR' },
    { assetFileMatch: 'Queen_holding_strategic_stance_e1ac3112', badgeText: 'ONE SPARK TO IGNITE' },
    { assetFileMatch: 'Queen_smiling_in_shadowy_hall_71045215', badgeText: 'DYNASTY ON EDGE' },
  ],
  s03_04_narrator: [
    { assetFileMatch: 'Queen_Olympias_emerges_from_shadow_01f64501', badgeText: 'OLYMPIAS OF EPIRUS' },
    { assetFileMatch: 'Woman_standing_in_dim_hall_9ac92f70', badgeText: 'INSULTED QUEEN' },
  ],

  // SCENE 4 (65s -> ~18 shots, ~3.6s avg)
  s04_00_narrator: [
    { assetFileMatch: 'Queen_Olympias_emerges_from_shadow_01f64501', badgeText: 'EPIRUS SERPENT RITES' },
    { assetFileMatch: 'Queen_at_tense_banquet_table_9140412e', badgeText: 'ROYAL BANQUET HALL' },
  ],
  s04_01_olympias: [
    { assetFileMatch: 'Queen_Olympias_emerges_from_shadow_01f64501', badgeText: 'QUEEN OLYMPIAS' },
    { assetFileMatch: 'Queen_Cleopatra_watching_Olympias_8cabe22d', badgeText: 'WHOSE BLOOD IN ALEXANDER' },
    { assetFileMatch: 'Queen_standing_in_hall_5a36f5fa', badgeText: 'WHEN OLYMPIAS CALLS' },
  ],
  s04_02_vespera: [
    { assetFileMatch: 'Queen_holding_goblet_at_banquet_1bb8a61e', badgeText: 'EGYPT vs. MACEDON' },
    { assetFileMatch: 'Woman_leaning_forward_challengin_c4524325', badgeText: 'A DEADLY STORM' },
  ],
  s04_02b_narrator: [
    { assetFileMatch: 'Queen_at_tense_banquet_table_9140412e', badgeText: 'ATTALUS INSULTS ALEXANDER' },
    { assetFileMatch: 'Prince_Alexander_at_chaotic_banquet_31f1cf36', badgeText: 'WINE GOBLET THROWN' },
  ],
  s04_03_alexander: [
    { assetFileMatch: 'Prince_Alexander_at_chaotic_banquet_31f1cf36', badgeText: 'PRINCE ALEXANDER' },
    { assetFileMatch: 'Prince_Alexander_stepping_forward_5be88c6e', badgeText: 'SAY THAT AGAIN!' },
  ],
  s04_04_philip: [
    { assetFileMatch: 'King_Philip_drawing_sword_768797bb', badgeText: 'KING PHILIP II' },
    { assetFileMatch: 'King_Philip_drawing_sword_in_585e83fc', badgeText: 'BRONZE SWORD DRAWN' },
  ],
  s04_04b_narrator: [
    { assetFileMatch: 'King_Philip_drawing_sword_lunging_c5600a8e', badgeText: 'BRONZE SWORD DRAWN' },
    { assetFileMatch: 'King_Philip_II_drawing_sword_7c479250', badgeText: 'PHILIP STUMBLES' },
  ],
  s04_05_alexander: [
    { assetFileMatch: 'Prince_Alexander_stepping_forward_5be88c6e', badgeText: 'EUROPE TO ASIA' },
    { assetFileMatch: 'Cleopatra_watches_banquet_chaos_3f48c395', badgeText: 'FATHER vs. SON' },
  ],
  s04_06_vespera_monologue: [
    { assetFileMatch: 'Queen_speaking_in_royal_hall_c77d60f7', badgeText: 'THE KING’S FATE SEALED' },
    { assetFileMatch: 'Cleopatra_watches_banquet_chaos_3f48c395', badgeText: 'SHATTERED DYNASTY' },
  ],

  // SCENE 5 (70s -> ~20 shots, ~3.5s avg)
  s05_00_narrator: [
    { assetFileMatch: 'Cleopatra_watches_royal_wedding_1de68810', badgeText: 'SUMMER 336 BC — AIGAI' },
    { assetFileMatch: 'Cleopatra_watching_wedding_at_th_e2d5bdf5', badgeText: 'ROYAL WEDDING' },
    { assetFileMatch: 'King_walking_into_stone_theater_178d85c6', badgeText: 'THEATER OF AIGAI' },
  ],
  s05_01_philip: [
    { assetFileMatch: 'King_Philip_walking_in_theater_473083ae', badgeText: 'UNARMED IN WHITE ROBES' },
    { assetFileMatch: 'King_walking_into_stone_theater_178d85c6', badgeText: 'NO BODYGUARDS' },
  ],
  s05_01b_vespera_monologue: [
    { assetFileMatch: 'Woman_spotting_danger_from_above_351885be', badgeText: 'UPPER STONE TIERS' },
    { assetFileMatch: 'Cleopatra_looking_grim_in_theater_b80bba04', badgeText: 'FATAL GAP BEHIND HIM' },
  ],
  s05_02_vespera: [
    { assetFileMatch: 'Queen_speaking_urgently_from_tiers_4018ddc7', badgeText: 'LOOK BEHIND YOU!' },
  ],
  s05_02b_narrator: [
    { assetFileMatch: 'Bodyguard_in_theater_commotion_17863d54', badgeText: 'PAUSANIAS SPRINTS' },
    { assetFileMatch: 'Bodyguard_lunging_at_king_452de307', badgeText: 'CONCEALED CELTIC BLADE' },
  ],
  s05_03_pausanias: [
    { assetFileMatch: 'Bodyguard_lunges_at_king_940b6da2', badgeText: 'CELTIC DAGGER LUNGE' },
    { assetFileMatch: 'Bodyguard_stabbing_King_Philip_II_4cdad37b', badgeText: 'KING PHILIP II FALLS' },
  ],
  s05_03b_narrator: [
    { assetFileMatch: 'Bodyguard_lunges_toward_king_fe924177', badgeText: 'THEATER ERUPTS' },
    { assetFileMatch: 'Assassination_attempt_on_King_Ph_8d119062', badgeText: 'ESCAPE HORSES' },
    { assetFileMatch: 'Guards_rushing_in_stone_theater_f049c2b9', badgeText: 'ASSASSIN CUT DOWN' },
  ],
  s05_04_vespera: [
    { assetFileMatch: 'Cleopatra_looking_grim_in_theater_b80bba04', badgeText: 'DEAD IN SECONDS' },
    { assetFileMatch: 'Cleopatra_speaking_grimly_493abd4c', badgeText: 'SUSPECT: PAUSANIAS · OLYMPIAS' },
    { assetFileMatch: 'Woman_spotting_danger_from_above_351885be', badgeText: 'SUSPECT: ALEXANDER' },
    { assetFileMatch: 'Queen_speaking_urgently_from_tiers_4018ddc7', badgeText: 'SUSPECT: PERSIAN GOLD' },
  ],
  s05_05_narrator: [
    { assetFileMatch: 'Guards_rushing_in_stone_theater_f049c2b9', badgeText: 'THRONE STANDS EMPTY' },
  ],

  // SCENE 6 (60s -> ~17 shots, ~3.5s avg)
  s06_00_narrator: [
    { assetFileMatch: 'Alexander_steps_into_light_7185c27b', badgeText: '20-YEAR-OLD KING' },
    { assetFileMatch: 'Queen_watching_young_king_step_336af975', badgeText: 'PALACE PURGES' },
  ],
  s06_01_alexander: [
    { assetFileMatch: 'King_Alexander_tracing_map_paths_08d81568', badgeText: 'MARCH EAST TO PERSIA' },
    { assetFileMatch: 'Alexander_steps_into_light_7185c27b', badgeText: 'ENDS OF THE EARTH' },
  ],
  s06_01b_narrator: [
    { assetFileMatch: 'Woman_reviewing_map_9e10b850', badgeText: 'MACEDON → PERSIA → EGYPT' },
    { assetFileMatch: 'Queen_examining_map_table_90480567', badgeText: 'GREATEST CONQUEST' },
    { assetFileMatch: 'Conquest_map_stretching_to_Egypt_05464781', badgeText: 'CONQUEST ROUTE', isMap: true },
  ],
  s06_02_vespera: [
    { assetFileMatch: 'Cleopatra_speaking_beside_conque_8152c1f7', badgeText: 'TWENTY YEARS OLD' },
    { assetFileMatch: 'Conquest_map_stretching_to_Egypt_05464781', badgeText: 'PERSIA → EGYPT CONQUEST', isMap: true },
    { assetFileMatch: 'Cleopatra_speaking_over_map_table_4232a601', badgeText: 'GENERAL PTOLEMY → EGYPT' },
    { assetFileMatch: 'Queen_facing_peril_amid_purges_a720a1be', badgeText: 'BLOODLINE PARADOX' },
    { assetFileMatch: 'Queen_speaking_with_conflicted_e_efc58d7f', badgeText: 'SAVE PHILIP = ERASE MYSELF' },
  ],
  s06_03_vespera_monologue: [
    { assetFileMatch: 'Cleopatra_looking_at_lineage_thread_1662f62c', badgeText: 'PTOLEMAIC EGYPT' },
    { assetFileMatch: 'Queen_examining_map_table_90480567', badgeText: 'LIBRARY OF ALEXANDRIA' },
    { assetFileMatch: 'Queen_facing_peril_amid_purges_a720a1be', badgeText: 'SILENCE FOR THE FUTURE' },
  ],

  // SCENE 7 (35s -> ~10 shots, ~3.4s avg)
  s07_00_narrator: [
    { assetFileMatch: 'Cleopatra_facing_Olympias_in_sho_a7154b80', badgeText: 'CORRIDOR CONFRONTATION' },
    { assetFileMatch: 'Two_queens_facing_in_showdown_65cb146b', badgeText: 'OLYMPIAS BLOCKS VESPERA' },
  ],
  s07_01_olympias: [
    { assetFileMatch: 'Two_queens_facing_in_showdown_65cb146b', badgeText: 'FINAL STANDOFF' },
    { assetFileMatch: 'Queen_Olympias_emerges_from_shadow_01f64501', badgeText: 'WHOSE SIDE ARE YOU ON?' },
  ],
  s07_02_vespera: [
    { assetFileMatch: 'Woman_with_resolute_expression_445ebe47', badgeText: 'KNIFE’S EDGE' },
    { assetFileMatch: 'Cleopatra_speaking_to_viewer_a18a6f7f', badgeText: 'WHAT WOULD YOU DO?' },
    { assetFileMatch: 'Queen_standing_before_tomb_doors_d70e7819', badgeText: 'COMMENT BELOW' },
    { assetFileMatch: 'Cleopatra_speaking_before_tomb_d_967b7aa6', badgeText: 'SEALED TOMBS' },
    { assetFileMatch: 'Woman_entering_subterranean_ston_ce2abab2', badgeText: 'VERGINA & AMPHIPOLIS' },
    { assetFileMatch: 'Cleopatra_exploring_dark_stone_tomb_4adc4ee1', badgeText: 'VERGINA & AMPHIPOLIS TOMBS' },
    { assetFileMatch: 'Cleopatra_examining_glowing_gold_195ef42c', badgeText: 'NEXT EPISODE' },
  ],
};

const findAssetByMatch = (
  assets: AssetEntry[],
  matchStr: string,
  sceneNumber: number,
  characterId: CharacterId
): AssetEntry | undefined => {
  const m = matchStr.toLowerCase();
  const direct = assets.find(
    (a) =>
      a.filename.toLowerCase().includes(m) ||
      a.id.toLowerCase().includes(m) ||
      a.public_path.toLowerCase().includes(m)
  );
  if (direct) return direct;

  const sceneKey = `scene_0${sceneNumber}`;
  const charMatches = assets.filter((a) => {
    const c = (a.character ?? '').toLowerCase();
    if (characterId === 'vespera') return c === 'cleopatra_vespera';
    if (characterId === 'philip') return c === 'king_philip_ii';
    if (characterId === 'alexander') return c.includes('alexander');
    if (characterId === 'olympias') return c === 'queen_olympias';
    if (characterId === 'pausanias') return c === 'pausanias';
    return a.scene_suitability?.includes(sceneKey);
  });
  return (
    charMatches.find((a) => a.scene_suitability?.includes(sceneKey)) ??
    charMatches[0] ??
    assets[0]
  );
};

export const lookupFaceRig = (
  faceRigManifest: FaceRigManifestData | null | undefined,
  publicPath?: string
): FaceRigEntry | undefined => {
  if (!faceRigManifest || !publicPath) return undefined;
  if (faceRigManifest.byPublicPath?.[publicPath]) {
    return faceRigManifest.byPublicPath[publicPath];
  }
  const fname = publicPath.split('/').pop() ?? '';
  if (fname && faceRigManifest.byFilename?.[fname]) {
    return faceRigManifest.byFilename[fname];
  }
  return undefined;
};

export interface ResolvedSceneBundle {
  spec: IngestSceneSpec;
  audioBeats: ResolvedAudioBeat[];
  sfxCues: ResolvedSfxCue[];
  subtitlePhrases: ResolvedSubtitlePhrase[];
  visualShots: VisualSubBeat[];
}

export interface ResolvedMoviePlan {
  bgm: {
    audioPath: string;
    idleVolume: number;
    duckedVolume: number;
    duckFadeFrames: number;
  };
  assets: AssetEntry[];
  faceRigManifest?: FaceRigManifestData | null;
  scenes: Record<number, ResolvedSceneBundle>;
}

const buildFallbackPhrasesForLine = (
  line: IngestDialogueLine,
  speechStart: number,
  speechEnd: number,
  characterId: CharacterId,
  isVespera: boolean
): ResolvedSubtitlePhrase[] => {
  const wordsRaw = line.text.trim().split(/\s+/).filter(Boolean);
  if (wordsRaw.length === 0) return [];
  const totalFrames = Math.max(15, speechEnd - speechStart);
  const chunkSize = 8;
  const phrases: ResolvedSubtitlePhrase[] = [];
  const numChunks = Math.max(1, Math.ceil(wordsRaw.length / chunkSize));

  for (let i = 0; i < numChunks; i++) {
    const slice = wordsRaw.slice(i * chunkSize, (i + 1) * chunkSize);
    const pStart = speechStart + Math.floor((i * totalFrames) / numChunks);
    const pEnd =
      i === numChunks - 1
        ? speechEnd
        : speechStart + Math.floor(((i + 1) * totalFrames) / numChunks) - 1;
    const pDur = Math.max(4, pEnd - pStart);
    const words = slice.map((w, wi) => ({
      text: w,
      startFrameInScene: pStart + Math.floor((wi * pDur) / slice.length),
      endFrameInScene:
        wi === slice.length - 1
          ? pEnd
          : pStart + Math.floor(((wi + 1) * pDur) / slice.length) - 1,
    }));
    phrases.push({
      id: `${line.line_id}_p${i + 1}`,
      speaker: line.speaker,
      characterId,
      isVespera,
      text: slice.join(' '),
      startFrameInScene: pStart,
      endFrameInScene: pEnd,
      words,
    });
  }
  return phrases;
};

export const resolveMoviePlan = (
  scriptData: MovieScriptData,
  assetManifest: AssetManifestData,
  audioManifest?: AudioManifestData | null,
  faceRigManifest?: FaceRigManifestData | null
): ResolvedMoviePlan => {
  const assets = assetManifest.assets ?? [];

  const audioById = new Map<string, AudioLineEntry>();
  const scenePhrasesFromAudio = new Map<number, SubtitlePhrase[]>();

  for (const s of audioManifest?.scenes ?? []) {
    if (s.subtitlePhrases && s.subtitlePhrases.length > 0) {
      scenePhrasesFromAudio.set(s.sceneNumber, s.subtitlePhrases);
    }
    for (const l of s.lines ?? []) {
      const id = l.line_id ?? l.id;
      if (id) audioById.set(id, l);
    }
  }
  for (const l of audioManifest?.lines ?? []) {
    const id = l.line_id ?? l.id;
    if (id && !audioById.has(id)) audioById.set(id, l);
  }
  for (const p of audioManifest?.subtitlePhrases ?? []) {
    if (p.sceneNumber) {
      const arr = scenePhrasesFromAudio.get(p.sceneNumber) ?? [];
      arr.push(p);
      scenePhrasesFromAudio.set(p.sceneNumber, arr);
    }
  }

  const bgm = {
    audioPath: audioManifest?.bgm?.audioPath ?? 'audio/bgm.mp3',
    idleVolume: audioManifest?.bgm?.idleVolume ?? 0.35,
    duckedVolume: audioManifest?.bgm?.duckedVolume ?? 0.125,
    duckFadeFrames: audioManifest?.bgm?.duckFadeFrames ?? 8,
  };

  const scenes: Record<number, ResolvedSceneBundle> = {};

  for (let i = 0; i < 7; i++) {
    const sceneNumber = i + 1;
    const rawScene =
      scriptData.scenes.find((s) => s.scene_number === sceneNumber) ??
      scriptData.scenes[i];
    const sceneDurationFrames = SCENE_DURATIONS_FRAMES[sceneNumber];
    const sceneStartFrame = SCENE_START_FRAMES[sceneNumber];
    const lines: IngestDialogueLine[] = rawScene?.dialogue ?? [];

    const audioBeats: ResolvedAudioBeat[] = [];
    const visualShots: VisualSubBeat[] = [];
    const fallbackPhrases: ResolvedSubtitlePhrase[] = [];

    for (let li = 0; li < lines.length; li++) {
      const line = lines[li];
      const audioEntry = audioById.get(line.line_id);
      const nextAudioEntry =
        li < lines.length - 1 ? audioById.get(lines[li + 1].line_id) : undefined;

      const speechStart =
        audioEntry?.startFrameInScene !== undefined
          ? Math.max(0, audioEntry.startFrameInScene)
          : Math.max(0, line.start_frame - sceneStartFrame);

      const relSlotStart = li === 0 ? 0 : speechStart;

      const nextRelSlotStart =
        li < lines.length - 1
          ? Math.max(
              relSlotStart + 15,
              Math.min(
                sceneDurationFrames,
                nextAudioEntry?.startFrameInScene !== undefined
                  ? nextAudioEntry.startFrameInScene
                  : lines[li + 1].start_frame - sceneStartFrame
              )
            )
          : sceneDurationFrames;

      const windowFrames = Math.max(15, nextRelSlotStart - relSlotStart);

      const audioDurFrames =
        audioEntry?.durationFrames !== undefined
          ? Math.min(sceneDurationFrames - speechStart, audioEntry.durationFrames)
          : Math.min(
              sceneDurationFrames - speechStart,
              Math.max(15, Math.round((audioEntry?.durationSec ?? line.duration_sec) * FPS))
            );
      const speechEnd =
        audioEntry?.endFrameInScene !== undefined
          ? Math.min(sceneDurationFrames, audioEntry.endFrameInScene)
          : speechStart + audioDurFrames;

      const characterId = normalizeCharacterId(line.speaker_key, line.speaker);
      const isVespera =
        line.has_aura === true || isVesperaCharacter(line.speaker, characterId);

      const audioPublicPath =
        audioEntry?.audioPath ??
        audioEntry?.audio_public_path ??
        line.audio_public_path;

      const envelope = audioEntry?.envelope30fps;

      audioBeats.push({
        id: line.line_id,
        sceneNumber,
        speaker: line.speaker,
        characterId,
        isVespera,
        text: line.text,
        startFrame: speechStart,
        durationFrames: Math.max(1, audioDurFrames),
        audioPublicPath,
        envelope,
      });

      if (audioEntry?.subtitlePhrases && audioEntry.subtitlePhrases.length > 0) {
        for (const p of audioEntry.subtitlePhrases) {
          fallbackPhrases.push({
            id: p.id ?? `${line.line_id}_p_${fallbackPhrases.length}`,
            speaker: p.speaker ?? line.speaker,
            characterId: normalizeCharacterId(p.speaker_key, p.speaker ?? line.speaker),
            isVespera:
              Boolean(p.hasAura ?? p.has_aura) ||
              isVesperaCharacter(p.speaker ?? line.speaker, characterId),
            text: p.text,
            startFrameInScene: p.startFrameInScene,
            endFrameInScene: p.endFrameInScene,
            words: p.words ?? [],
          });
        }
      } else {
        fallbackPhrases.push(
          ...buildFallbackPhrasesForLine(
            line,
            speechStart,
            speechEnd,
            characterId,
            isVespera
          )
        );
      }

      // Curated rapid cuts (2.5-4.2s)
      const curated = CURATED_LINE_SHOTS[line.line_id] ?? [
        { assetFileMatch: line.speaker_key },
      ];
      const subDur = Math.floor(windowFrames / curated.length);

      for (let ci = 0; ci < curated.length; ci++) {
        const spec = curated[ci];
        const subStart = relSlotStart + ci * subDur;
        const subEnd =
          ci === curated.length - 1 ? relSlotStart + windowFrames : subStart + subDur;

        const matched = findAssetByMatch(
          assets,
          spec.assetFileMatch,
          sceneNumber,
          characterId
        );
        const secondary = findAssetByMatch(
          assets,
          sceneNumber === 6 ? 'Conquest_map' : 'Map_showing',
          sceneNumber,
          characterId
        );

        visualShots.push({
          id: `${line.line_id}_shot_${ci + 1}`,
          parentLineId: line.line_id,
          sceneNumber,
          speaker: line.speaker,
          characterId,
          isVespera,
          startFrame: subStart,
          durationFrames: Math.max(12, subEnd - subStart),
          speechStartFrame: speechStart,
          speechEndFrame: speechEnd,
          visualSrc: matched?.public_path,
          secondarySrc: secondary?.public_path,
          isMap: Boolean(spec.isMap || matched?.is_map),
          faceRig: lookupFaceRig(faceRigManifest, matched?.public_path),
          envelope,
          badgeText: spec.badgeText,
        });
      }
    }

    // Prefer top-level / scene-level subtitlePhrases from audio_manifest.json if present
    const manifestPhrases = scenePhrasesFromAudio.get(sceneNumber);
    const subtitlePhrases: ResolvedSubtitlePhrase[] =
      manifestPhrases && manifestPhrases.length > 0
        ? manifestPhrases.map((p, idx) => {
            const cId = normalizeCharacterId(p.speaker_key, p.speaker);
            return {
              id: p.id ?? `s0${sceneNumber}_phrase_${idx + 1}`,
              speaker: p.speaker ?? 'NARRATOR',
              characterId: cId,
              isVespera:
                Boolean(p.hasAura ?? p.has_aura) ||
                isVesperaCharacter(p.speaker, cId),
              text: p.text,
              startFrameInScene: p.startFrameInScene,
              endFrameInScene: p.endFrameInScene,
              words: p.words ?? [],
            };
          })
        : fallbackPhrases;

    const sfxCues: ResolvedSfxCue[] = (audioManifest?.sfxCues ?? [])
      .filter((c) => c.sceneNumber === sceneNumber)
      .map((c) => ({
        id: c.id,
        sfx: c.sfx,
        audioPath: c.audioPath,
        startFrameInScene: Math.max(
          0,
          Math.min(sceneDurationFrames - 15, c.globalStartFrame - sceneStartFrame)
        ),
        durationFrames: Math.max(15, c.durationFrames),
        volume: c.volume ?? 0.7,
      }));

    // Sync visual ImpactBeats directly with sword_clash (Scene 4) & dagger_impact (Scene 5)
    for (const cue of sfxCues) {
      if (cue.sfx === 'sword_clash' || cue.sfx === 'dagger_impact') {
        const hostShot =
          visualShots.find(
            (s) =>
              cue.startFrameInScene >= s.startFrame &&
              cue.startFrameInScene < s.startFrame + s.durationFrames
          ) ?? visualShots[0];
        if (hostShot) {
          hostShot.impactBeat = {
            sceneFrame: cue.startFrameInScene,
            intensity: cue.sfx === 'dagger_impact' ? 30 : 26,
            flashColor: cue.sfx === 'dagger_impact' ? '#ff4b4b' : '#ffd27d',
            label: cue.sfx === 'dagger_impact' ? 'ASSASSINATION' : 'SWORD CLASH',
          };
        }
      }
    }

    scenes[sceneNumber] = {
      spec: rawScene,
      audioBeats,
      sfxCues,
      subtitlePhrases,
      visualShots,
    };
  }

  return {
    bgm,
    assets,
    faceRigManifest,
    scenes,
  };
};
