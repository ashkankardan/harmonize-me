import type { ChordOut, Melody, Note } from '../lib/types'
import { BEATS, MEASURES } from '../lib/melody'

interface Props {
  melody: Melody
  range: Note[] // low -> high
  chords: ChordOut[] | null
  playingIndex: number | null
  onChange: (index: number, note: Note | null) => void
  onPreview: (note: Note) => void
}

/** Piano-roll style grid: rows are pitches (high at top), columns are the 16 beats. */
export function MelodyEditor({ melody, range, chords, playingIndex, onChange, onPreview }: Props) {
  const rows = [...range].reverse()

  const handleClick = (index: number, note: Note) => {
    if (melody[index] === note) {
      onChange(index, null) // clicking the selected note clears the slot
    } else {
      onChange(index, note)
      onPreview(note)
    }
  }

  return (
    <div className="editor" role="grid" aria-label="Melody editor">
      <div className="editor-row editor-header">
        <div className="pitch-label" />
        {Array.from({ length: MEASURES }, (_, m) => (
          <div key={m} className="measure-header">
            <span>Measure {m + 1}</span>
            <span className="chord-badge">{chords ? `${chords[m].name} (${chords[m].roman})` : '–'}</span>
          </div>
        ))}
      </div>
      <div className="editor-row editor-beats">
        <div className="pitch-label" />
        {Array.from({ length: MEASURES * BEATS }, (_, i) => {
          const beat = (i % BEATS) + 1
          return (
            <div key={i} className={`beat-number ${beat === 1 || beat === 3 ? 'strong' : ''} ${i % BEATS === 0 ? 'bar' : ''}`}>
              {beat}
            </div>
          )
        })}
      </div>
      {rows.map((note) => (
        <div key={note} className={`editor-row ${note.startsWith('C') ? 'octave-c' : ''}`}>
          <div className="pitch-label">{note}</div>
          {Array.from({ length: MEASURES * BEATS }, (_, i) => {
            const selected = melody[i] === note
            const classes = [
              'cell',
              selected ? 'selected' : '',
              playingIndex === i ? 'playing' : '',
              i % BEATS === 0 ? 'bar' : '',
            ].join(' ')
            return (
              <button
                key={i}
                type="button"
                className={classes}
                aria-label={`Measure ${Math.floor(i / BEATS) + 1}, beat ${(i % BEATS) + 1}, ${note}${selected ? ' (selected)' : ''}`}
                onClick={() => handleClick(i, note)}
              >
                {selected ? note.slice(0, 1) : ''}
              </button>
            )
          })}
        </div>
      ))}
    </div>
  )
}
