import type { Melody, Note } from './types'

// Helpers for the melody. The UI keeps it as 16 slots (index = measure * 4 + beat - 1),
// the API wants 4 lists of 4 notes, so these convert between the two.

export const MEASURES = 4
export const BEATS = 4
export const SLOTS = MEASURES * BEATS

export const emptyMelody = (): Melody => Array<Note | null>(SLOTS).fill(null)

export const isComplete = (m: Melody): m is Note[] => m.every((n) => n !== null)

export const toMeasures = (m: Note[]): Note[][] =>
  Array.from({ length: MEASURES }, (_, i) => m.slice(i * BEATS, i * BEATS + BEATS))

export const fromMeasures = (measures: Note[][]): Melody => measures.flat()

// Fallback range if /api/knowledge has not loaded yet (must match the backend).
export const DEFAULT_RANGE: Note[] = [
  'C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
  'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6',
]
