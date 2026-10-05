export type TrackId = string;

/** A whole project. Code is the source of truth; everything else is settings or mixer state. */
export interface Project {
  formatVersion: 1;
  id: string;
  title: string;
  settings: SongSettings;
  /** Arrangement code (song.aura): sections and which tracks play in each. */
  songCode: string;
  tracks: Track[];
  /** Seed for every seeded-random operator, so a project always sounds the same. */
  seed: number;
}

export interface SongSettings {
  bpm: number;
  /** [beats per bar, beat unit], e.g. [4, 4]. */
  meter: [number, number];
  /** e.g. "C:minor". Read by .scale() when no scale is given. */
  key?: string;
  /** Used when the song code has no arrangement. */
  lengthBars: number;
}

export interface Track {
  id: TrackId;
  /** Unique within the project; the arrangement refers to tracks by name. */
  name: string;
  code: string;
  color?: string;
  mix: TrackMix;
}

/** Mixer state is data, not code, so muting or fading never creates a code diff. */
export interface TrackMix {
  /** Linear gain, 1 = unity. */
  gain: number;
  /** -1 (left) .. 1 (right). */
  pan: number;
  mute: boolean;
  solo: boolean;
}
