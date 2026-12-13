import type { ChordOut, MeasureExplanation } from '../lib/types'

// color for each note role in the beat table (passing and neighbor tones share one)
const ROLE_CLASS: Record<string, string> = {
  'chord tone': 'role-chord',
  'passing tone': 'role-passing',
  'neighbor tone': 'role-passing',
  'non-chord tone': 'role-nct',
}

// One card per measure: summary, beat table, rules applied/missed, and the next-best chord.
export function Explanations({ chords, explanations }: { chords: ChordOut[]; explanations: MeasureExplanation[] }) {
  return (
    <div className="explanations">
      {explanations.map((e, i) => {
        const chord = chords[i]
        return (
          <article key={e.measure} className="measure-card">
            <header>
              <span className="measure-no">Measure {e.measure}</span>
              <span className="chord-name">{chord.name}</span>
              <span className="chord-meta">
                {chord.roman} · {chord.quality} · {chord.function} · {chord.notes.join('–')}
              </span>
            </header>
            <p className="summary">{e.summary}</p>
            <table className="beats">
              <thead>
                <tr>
                  <th>Beat</th>
                  <th>Note</th>
                  <th>Weight</th>
                  <th>Role</th>
                </tr>
              </thead>
              <tbody>
                {e.beats.map((b) => (
                  <tr key={b.beat}>
                    <td className={b.beat_strength}>{b.beat}</td>
                    <td>{b.note}</td>
                    <td>{b.weight}</td>
                    <td className={ROLE_CLASS[b.role]}>{b.role}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="points">
              Melody fit: {e.melody_points.earned}/{e.melody_points.possible}
            </p>
            {e.rules_applied.length > 0 && (
              <ul className="rules ok">
                {e.rules_applied.map((r) => (
                  <li key={r.id}>
                    +{r.weight} {r.description}
                  </li>
                ))}
              </ul>
            )}
            {e.rules_missed.length > 0 && (
              <ul className="rules missed">
                {e.rules_missed.map((r) => (
                  <li key={r.id}>
                    −{r.weight} {r.description}
                  </li>
                ))}
              </ul>
            )}
            {e.alternative && (
              <p className="alternative">
                Next best: {e.alternative.name} ({e.alternative.roman}),{' '}
                {e.alternative.score_difference === 0 ? 'tied' : `−${e.alternative.score_difference}`}
              </p>
            )}
          </article>
        )
      })}
    </div>
  )
}
