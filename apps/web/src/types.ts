export interface Song {
  id: string
  title: string
  artist: string
  youtube_url: string
  youtube_id: string
  thumbnail_url: string
  duration_sec: number
  created_at: string
  assets: string[]
  has_map: boolean
  job_id?: string
  tab_job_id?: string
}

export interface SectionMastery {
  strength: number
  reps: number
  due: string
  due_now: boolean
}

export type MasteryMap = Record<string, SectionMastery>

export interface Job {
  id: string
  song_id: string
  kind: string
  status: 'queued' | 'running' | 'done' | 'error'
  progress: number
  message: string
}

export interface SongSection {
  id: string
  name: string
  color: string
  startBar: number
  bars: number
  repeats: number
  timeSignature: string
  notes: string
  mnemonic: string
}

export interface QuizItem {
  question: string
  options: string[]
  answer: string
  explanation?: string
  sectionId: string
}

export interface SongMap {
  sections: SongSection[]
  warnings: string[]
  quiz: QuizItem[]
}

export interface ReviewEntry {
  song_id: string
  section_id: string
  title: string
  artist: string
  ease: number
  interval_days: number
  due_date: string
  reps: number
  lapses: number
  quiz: { question: string; options: string[]; answer: string }[]
}

/** Estructura extraída de la tab con alphaTab, se manda a la IA. */
export interface TabStructure {
  tempo: number
  barCount: number
  markers: { bar: number; text: string }[]
  timeSignatures: { bar: number; signature: string }[]
  tracks: string[]
}

export interface TuningInfo {
  name: string
  notes: string[]
}

export interface PracticePreset {
  id: number
  song_id: string
  name: string
  transpose: number
  speed: number
}

export interface Health {
  ok: boolean
  ai_configured: boolean
  ai_model: string
  extras: { demucs: boolean; basic_pitch: boolean }
}
