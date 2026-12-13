import type { HarmonizeResponse } from '../lib/types'

// Collapsible panel with the solver stats and every scored rule, satisfied or not.
export function RuleTrace({ result }: { result: HarmonizeResponse }) {
  const satisfied = result.trace.filter((t) => t.satisfied).length
  return (
    <details className="panel">
      <summary>
        Reasoning trace: {satisfied} of {result.trace.length} soft rules satisfied, total score {result.total_score}
      </summary>
      <p className="stats">
        {result.stats.boolean_variables} Boolean variables · {result.stats.hard_constraints} hard constraints ·{' '}
        {result.stats.soft_constraints} weighted soft constraints · solved in {result.stats.solve_ms} ms
      </p>
      <table className="trace">
        <thead>
          <tr>
            <th />
            <th>Measure</th>
            <th>Rule</th>
            <th>Weight</th>
          </tr>
        </thead>
        <tbody>
          {result.trace.map((t) => (
            <tr key={t.id} className={t.satisfied ? 'sat' : 'unsat'}>
              <td>{t.satisfied ? '✓' : '✗'}</td>
              <td>{t.measure}</td>
              <td>{t.description}</td>
              <td>{t.weight}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  )
}
