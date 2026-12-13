import type { Knowledge } from '../lib/types'

// Shows what the reasoner knows (chords, weights, rules), straight from GET /api/knowledge.
export function KnowledgePanel({ knowledge }: { knowledge: Knowledge }) {
  return (
    <details className="panel">
      <summary>Knowledge base: what the reasoner knows</summary>
      <div className="kb-grid">
        <section>
          <h4>Diatonic triads in {knowledge.key}</h4>
          <ul>
            {knowledge.chords.map((c) => (
              <li key={c.roman}>
                <b>{c.roman}</b> {c.name}: {c.notes.join('–')} ({c.quality}, {c.function})
              </li>
            ))}
          </ul>
        </section>
        <section>
          <h4>Beat weights</h4>
          <ul>
            {Object.entries(knowledge.beat_weights).map(([beat, w]) => (
              <li key={beat}>
                Beat {beat}: {w}
              </li>
            ))}
          </ul>
          <h4>Phrase rules</h4>
          <ul>
            {knowledge.phrase_rules.map((r) => (
              <li key={r.id}>
                {r.description}: {r.weight}
              </li>
            ))}
          </ul>
        </section>
        <section>
          <h4>Progression preferences</h4>
          <ul>
            {knowledge.progressions.map((p) => (
              <li key={`${p.from}-${p.to}`}>
                {p.from} → {p.to} ({p.weight}): {p.description}
              </li>
            ))}
          </ul>
          <p className="muted">Tie-breaker: {knowledge.tie_breaker}</p>
        </section>
      </div>
    </details>
  )
}
