// Mirrors backend/app/schemas.py. Keep the two in sync.

export type Note = string // scientific pitch, e.g. "E4"
export type Melody = (Note | null)[] // 16 slots: index = measure * 4 + (beat - 1)

export interface ChordOut {
  measure: number
  roman: string
  name: string
  quality: 'major' | 'minor' | 'diminished'
  function: 'tonic' | 'subdominant' | 'dominant'
  notes: string[]
  voicing: string[]
}

export interface BeatOut {
  beat: number
  note: Note
  beat_strength: 'strong' | 'weak'
  weight: number
  in_chord: boolean
  role: 'chord tone' | 'passing tone' | 'neighbor tone' | 'non-chord tone'
  prev_note: Note | null
  next_note: Note | null
}

export interface RuleRef {
  id: string
  description: string
  weight: number
}

export interface AlternativeOut {
  roman: string
  name: string
  total_score: number
  score_difference: number
}

export interface MeasureExplanation {
  measure: number
  melody_points: { earned: number; possible: number }
  beats: BeatOut[]
  rules_applied: RuleRef[]
  rules_missed: RuleRef[]
  alternative: AlternativeOut | null
  summary: string
}

export interface TraceRule {
  id: string
  kind: 'melody' | 'progression' | 'start' | 'end' | 'avoid_dim'
  description: string
  weight: number
  satisfied: boolean
  measure: number
}

export interface HarmonizeResponse {
  key: string
  melody: Note[][]
  chords: ChordOut[]
  total_score: number
  explanations: MeasureExplanation[]
  trace: TraceRule[]
  stats: {
    boolean_variables: number
    hard_constraints: number
    soft_constraints: number
    solve_ms: number
  }
}

export interface Example {
  id: string
  title: string
  description: string
  measures: Note[][]
}

export interface Knowledge {
  key: string
  scale: string[]
  input_range: Note[]
  measures: number
  beats_per_measure: number
  chords: {
    roman: string
    name: string
    quality: string
    function: string
    notes: string[]
  }[]
  beat_weights: Record<string, number>
  progressions: { from: string; to: string; weight: number; description: string }[]
  phrase_rules: { id: string; description: string; weight: number }[]
  tie_breaker: string
}
