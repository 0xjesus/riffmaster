import type {
  Health,
  Job,
  MasteryMap,
  PracticePreset,
  Song,
  SongMap,
  TabStructure,
} from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(path, init)
  if (!resp.ok) {
    let detail = resp.statusText
    try {
      detail = (await resp.json()).detail ?? detail
    } catch {
      /* cuerpo no-JSON */
    }
    throw new Error(detail)
  }
  return resp.json()
}

export const api = {
  health: () => request<Health>('/api/health'),

  listSongs: () => request<Song[]>('/api/songs'),
  getSong: (id: string) => request<Song>(`/api/songs/${id}`),
  createSong: (youtube_url: string, title = '', artist = '') =>
    request<Song>('/api/songs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ youtube_url, title, artist }),
    }),
  deleteSong: (id: string) => request<{ ok: boolean }>(`/api/songs/${id}`, { method: 'DELETE' }),

  uploadTab: (id: string, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<{ ok: boolean }>(`/api/songs/${id}/tab`, { method: 'POST', body: form })
  },

  findTab: (id: string) => request<{ job_id: string }>(`/api/songs/${id}/find-tab`, { method: 'POST' }),
  makeStems: (id: string) => request<{ job_id: string }>(`/api/songs/${id}/stems`, { method: 'POST' }),
  makeTranscription: (id: string) =>
    request<{ job_id: string }>(`/api/songs/${id}/transcribe`, { method: 'POST' }),

  analyze: (id: string, structure: TabStructure | null) =>
    request<SongMap>(`/api/songs/${id}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ structure }),
    }),
  getMap: (id: string) => request<SongMap>(`/api/songs/${id}/map`),

  getJob: (id: string) => request<Job>(`/api/jobs/${id}`),

  mastery: (songId: string) => request<MasteryMap>(`/api/review/mastery/${songId}`),

  listPresets: (songId: string) => request<PracticePreset[]>(`/api/songs/${songId}/presets`),
  createPreset: (songId: string, name: string, transpose: number, speed: number) =>
    request<PracticePreset>(`/api/songs/${songId}/presets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, transpose, speed }),
    }),
  deletePreset: (presetId: number) =>
    request<{ ok: boolean }>(`/api/presets/${presetId}`, { method: 'DELETE' }),
  rateSection: (song_id: string, section_id: string, rating: number) =>
    request<{ due_date: string; interval_days: number; ease: number }>('/api/review/rate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ song_id, section_id, rating }),
    }),
}

export const assetUrl = (songId: string, kind: string) => `/api/songs/${songId}/asset/${kind}`

/** Espera un job hasta que termine, reportando progreso. */
export async function waitForJob(
  jobId: string,
  onProgress?: (job: Job) => void,
  intervalMs = 1200,
): Promise<Job> {
  for (;;) {
    const job = await api.getJob(jobId)
    onProgress?.(job)
    if (job.status === 'done' || job.status === 'error') return job
    await new Promise((r) => setTimeout(r, intervalMs))
  }
}
