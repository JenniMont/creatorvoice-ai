import { useEffect, useRef, useState } from 'react'
import ResultsDashboard from '../components/ResultsDashboard.jsx'
import ScriptForm from '../components/ScriptForm.jsx'
import { AnalysisRequestError, streamAnalysis } from '../services/api.js'

function logWorkflowDiagnostics(result) {
  const criteria = ['Hook', 'Clarity', 'Engagement', 'Tone', 'Originality']
  const scores = criteria.map((criterion) => {
    const field = criterion.toLowerCase()
    const validScore = (score) => Number.isInteger(score) && score >= 1 && score <= 5 ? score : null
    return {
      Criterion: criterion,
      Original: validScore(result.analysis?.[field]),
      Improved: validScore(result.final_analysis?.[field]),
    }
  })
  const average = (column) => scores.every((row) => row[column] !== null)
    ? scores.reduce((sum, row) => sum + row[column], 0) / scores.length
    : null
  const original = average('Original')
  const improved = average('Improved')
  const difference = original === null || improved === null ? null : improved - original

  const timings = [
    ['Analyzer time (s)', result.analyzer_time],
    ['Improver time (s)', result.improver_time],
    ['Evaluation time (s)', result.evaluation_time],
  ].filter(([, value]) => Number.isFinite(value) && value >= 0)
  const times = Object.fromEntries(timings)
  const stageTotal = timings.length ? timings.reduce((sum, [, value]) => sum + value, 0) : null
  const reviewStatus = ['complete', 'unavailable'].includes(result.review_status)
    ? result.review_status
    : 'N/A'
  const findings = reviewStatus === 'complete' ? result.factual_issues : result.deterministic_issues
  const format = (value) => value?.toFixed(2) ?? 'N/A'

  console.groupCollapsed('CreatorVoice AI workflow diagnostics')
  console.table(scores.map(({ Criterion, Original, Improved }) => ({
    Criterion, Original: Original ?? 'N/A', Improved: Improved ?? 'N/A',
  })))
  console.table({
    'Workflow status': result.workflow_status,
    'Original average': format(original),
    'Improved average': format(improved),
    'Improvement (points)': format(difference),
    'Analyzer time (s)': format(times['Analyzer time (s)']),
    'Improver time (s)': format(times['Improver time (s)']),
    'Evaluation time (s)': format(times['Evaluation time (s)']),
    'Backend stage time (s)': format(stageTotal),
    'Review status': reviewStatus,
    'Factual finding count': Array.isArray(findings) ? findings.length : 'N/A',
  })
  console.groupEnd()
}

function CreatorStudio() {
  const [result, setResult] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [requestError, setRequestError] = useState(null)
  const [stageProgress, setStageProgress] = useState(null)
  const requestInFlight = useRef(null)

  useEffect(() => () => requestInFlight.current?.abort(), [])

  function clearResults() {
    setResult(null)
    setRequestError(null)
  }

  async function handleSubmit(payload) {
    if (requestInFlight.current) return
    const controller = new AbortController()
    requestInFlight.current = controller
    clearResults()
    setStageProgress(null)
    setIsLoading(true)

    try {
      const terminalResult = await streamAnalysis(payload, {
        signal: controller.signal,
        onStage: setStageProgress,
      })
      if (!controller.signal.aborted) {
        setResult(terminalResult)
        if (import.meta.env.DEV) logWorkflowDiagnostics(terminalResult)
      }
    } catch (error) {
      if (controller.signal.aborted) return
      setRequestError(error instanceof AnalysisRequestError
        ? error.message
        : 'Could not complete the analysis request. Please try again.')
    } finally {
      requestInFlight.current = null
      if (!controller.signal.aborted) {
        setIsLoading(false)
        setStageProgress(null)
      }
    }
  }

  return (
    <section className="studio-page" aria-labelledby="studio-title">
      <header className="studio-heading">
        <h1 id="studio-title">Creator Studio</h1>
        <p>Turn your ideas into engaging short-form video scripts.</p>
      </header>

      <div className="studio-grid">
        <ScriptForm onSubmit={handleSubmit} onClear={clearResults} isLoading={isLoading} />
        <ResultsDashboard
          result={result}
          isLoading={isLoading}
          requestError={requestError}
          stageProgress={stageProgress}
        />
      </div>
    </section>
  )
}

export default CreatorStudio
