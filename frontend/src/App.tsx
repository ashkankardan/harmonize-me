import { useEffect, useState } from 'react'
import { MelodyEditor } from './components/MelodyEditor'
import { Explanations } from './components/Explanations'
import { RuleTrace } from './components/RuleTrace'
import { KnowledgePanel } from './components/KnowledgePanel'
import { getExamples, getKnowledge, harmonize } from './lib/api'
import { play, previewNote, stop } from './lib/audio'
import { DEFAULT_RANGE, emptyMelody, fromMeasures, isComplete, SLOTS, toMeasures } from './lib/melody'
import type { Example, HarmonizeResponse, Knowledge, Melody, Note } from './lib/types'

export default function App() {
  // melody is a flat array of 16 slots (null = empty beat)
  const [melody, setMelody] = useState<Melody>(emptyMelody)
  const [result, setResult] = useState<HarmonizeResponse | null>(null)
  const [knowledge, setKnowledge] = useState<Knowledge | null>(null)
  const [examples, setExamples] = useState<Example[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [playingIndex, setPlayingIndex] = useState<number | null>(null) // beat being played, for the highlight

  // load the knowledge base and the example melodies once on start
  useEffect(() => {
    getKnowledge().then(setKnowledge).catch((e: Error) => setError(e.message))
    getExamples().then(setExamples).catch(() => undefined)
    return () => stop()
  }, [])

  const filled = melody.filter((n) => n !== null).length
  const complete = isComplete(melody)

  // every melody change goes through here (cell click, load example, clear)
  const updateMelody = (next: Melody) => {
    stop()
    setPlayingIndex(null)
    setMelody(next)
    setResult(null) // any edit makes the old harmonization stale
    setError(null)
  }

  const handleCell = (index: number, note: Note | null) => {
    const next = [...melody]
    next[index] = note
    updateMelody(next)
  }

  // send the 4 measures to the backend and show what comes back
  const handleHarmonize = async () => {
    if (!isComplete(melody)) return
    setLoading(true)
    setError(null)
    try {
      setResult(await harmonize(toMeasures(melody)))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }

  // melody alone, or melody + chords once we have a result
  const handlePlay = (withChords: boolean) => {
    if (!isComplete(melody)) return
    play(melody, withChords && result ? result.chords : null, setPlayingIndex).catch((e: Error) =>
      setError(`Audio error: ${e.message}`),
    )
  }

  const handleStop = () => {
    stop()
    setPlayingIndex(null)
  }

  return (
    <main className="app">
      <header className="app-header">
        <h1>Harmonize Me</h1>
        <p>
          Enter a four-measure melody in C major (four quarter notes per measure). A Z3 constraint solver picks one
          chord per measure from encoded music theory rules and explains why.
        </p>
      </header>

      {/* example melodies, clear, and the note counter */}
      <section className="toolbar">
        {examples.map((ex) => (
          <button key={ex.id} type="button" onClick={() => updateMelody(fromMeasures(ex.measures))} title={ex.description}>
            Load {ex.title}
          </button>
        ))}
        <button type="button" onClick={() => updateMelody(emptyMelody())}>
          Clear
        </button>
        <span className="count">
          {filled} / {SLOTS} notes
        </span>
      </section>

      <MelodyEditor
        melody={melody}
        range={knowledge?.input_range ?? DEFAULT_RANGE}
        chords={result?.chords ?? null}
        playingIndex={playingIndex}
        onChange={handleCell}
        onPreview={(n) => void previewNote(n)}
      />

      {/* Harmonize is disabled until all 16 beats have a note */}
      <section className="toolbar">
        <button type="button" className="primary" disabled={!complete || loading} onClick={handleHarmonize}>
          {loading ? 'Harmonizing…' : 'Harmonize'}
        </button>
        <button type="button" disabled={!complete} onClick={() => handlePlay(false)}>
          ▶ Melody
        </button>
        <button type="button" disabled={!complete || !result} onClick={() => handlePlay(true)}>
          ▶ Melody + chords
        </button>
        <button type="button" disabled={playingIndex === null} onClick={handleStop}>
          ■ Stop
        </button>
        {!complete && <span className="hint">Fill every beat to harmonize.</span>}
      </section>

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}

      {/* results: chord strip (colored by function), one card per measure, full rule trace */}
      {result && (
        <>
          <section className="progression">
            {result.chords.map((c) => (
              <div key={c.measure} className={`prog-chord fn-${c.function}`}>
                <span className="prog-name">{c.name}</span>
                <span className="prog-roman">{c.roman}</span>
              </div>
            ))}
          </section>
          <Explanations chords={result.chords} explanations={result.explanations} />
          <RuleTrace result={result} />
        </>
      )}

      {knowledge && <KnowledgePanel knowledge={knowledge} />}
    </main>
  )
}
