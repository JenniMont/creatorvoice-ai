import { useEffect, useState } from 'react'

function findingsFor(result) {
  const reviewed = result.review_status === 'complete' && Array.isArray(result.factual_issues)
    ? result.factual_issues
    : []
  const local = Array.isArray(result.deterministic_issues) ? result.deterministic_issues : []
  const findings = new Map()

  for (const issue of [...reviewed, ...local]) {
    if (typeof issue?.evidence !== 'string' || !issue.evidence.trim()) continue
    const key = JSON.stringify([issue.field, issue.category, issue.evidence].map(
      (value) => String(value ?? '').trim().replace(/\s+/g, ' ').toLowerCase(),
    ))
    if (!findings.has(key)) findings.set(key, issue)
  }

  return [...findings]
}

const stageLabels = {
  analyzer: ['Analyzing your script…', 'Script analysis complete.', 'Script analysis could not finish.'],
  improver: ['Improving your script…', 'Script improvement complete.', 'Script improvement could not finish.'],
  evaluation: ['Reviewing your results…', 'Review complete.', 'The review could not finish.'],
}
const stageStatusIndex = { started: 0, completed: 1, failed: 2 }

function ResultsDashboard({ result, isLoading, requestError, stageProgress }) {
  const [copyFeedback, setCopyFeedback] = useState(null)

  useEffect(() => {
    if (!copyFeedback) return undefined
    const timeout = setTimeout(() => setCopyFeedback(null), 3000)
    return () => clearTimeout(timeout)
  }, [copyFeedback])

  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text)
      setCopyFeedback({ result, message: `${label} copied.` })
    } catch {
      setCopyFeedback({ result, message: 'Could not copy. Select the text to copy it manually.' })
    }
  }

  const improvement = result?.improvement
  const script = typeof improvement?.improved_script === 'string' ? improvement.improved_script : ''
  const hooks = Array.isArray(improvement?.hook_options)
    ? improvement.hook_options.filter((hook) => typeof hook === 'string' && hook.trim())
    : []
  const hasScript = Boolean(script.trim())
  const failed = result?.workflow_status === 'failed'
  const hasGeneratedContent = !failed && (hasScript || hooks.length > 0)
  const reviewComplete = result?.review_status === 'complete'
  const findings = result ? findingsFor(result) : []
  const reviewUnavailable = !reviewComplete || !Array.isArray(result?.factual_issues)

  return (
    <section className="studio-card studio-results" aria-labelledby="results-title">
      <h2 id="results-title">{hasGeneratedContent ? 'Here are your generated results' : 'Your results'}</h2>

      {isLoading && !result && (
        <p className="studio-loading" role="status">
          <span className="studio-spinner" aria-hidden="true" />
          {stageLabels[stageProgress?.stage]?.[stageStatusIndex[stageProgress?.status]]
            ?? 'Connecting to the analysis service…'}
        </p>
      )}

      {requestError && <p className="studio-notice studio-notice-error" role="alert">{requestError}</p>}

      {failed && (
        <p className="studio-notice studio-notice-error" role="alert">
          We couldn’t analyze your script. Please try again.
        </p>
      )}

      {result && !failed && (
        <div className="studio-summary">
          {result.workflow_status === 'partial' && (
            <p className="studio-notice studio-notice-warning" role="status">
              {hasGeneratedContent
                ? 'Some processing could not be completed. Your available content is shown below.'
                : 'We couldn’t finish improving your script. Please try again.'}
            </p>
          )}

          {hasScript && (
            <>
              <div className="result-action-row">
                <h3>Improved script</h3>
                <button className="result-copy" type="button" onClick={() => copyText(script, 'Script')}>Copy Script</button>
              </div>
              <p className="result-text result-script">{script}</p>
            </>
          )}

          {hooks.length > 0 && (
            <>
              <h3>Alternative hooks</h3>
              <ol className="result-hooks">
                {hooks.map((hook, index) => (
                  <li key={index}>
                    <div className="result-action-row">
                      <p className="result-text">{hook}</p>
                      <button className="result-copy" type="button" onClick={() => copyText(hook, `Hook ${index + 1}`)}>Copy hook {index + 1}</button>
                    </div>
                  </li>
                ))}
              </ol>
            </>
          )}

          {hasGeneratedContent && (
            <p className="result-copy-status" role="status">{copyFeedback?.result === result && copyFeedback.message}</p>
          )}

          {(findings.length > 0 || reviewUnavailable) && (
            <section className="result-review" aria-labelledby="publishing-review-title">
              <h3 id="publishing-review-title">Review before publishing</h3>
              {reviewUnavailable && (
                <p className="studio-notice studio-notice-warning">
                  {findings.length
                    ? 'The factual review is unavailable. These findings are from local checks only.'
                    : 'The factual review is unavailable. Check the script for unsupported claims before publishing.'}
                </p>
              )}
              {findings.length > 0 && (
                <>
                  <p>These findings are advisory. The checks compare the draft with your original script.</p>
                  <ul className="result-findings">
                    {findings.map(([key, issue]) => (
                      <li key={key}>
                        {typeof issue.category === 'string' && <h4 className="result-label">{issue.category.replaceAll('_', ' ')}</h4>}
                        <p className="result-text"><b>Evidence</b> {issue.evidence}</p>
                        {typeof issue.reason === 'string' && <p className="result-text"><b>Reason</b> {issue.reason}</p>}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>
          )}
        </div>
      )}

      {!result && !isLoading && !requestError && (
        <div className="studio-empty">
          <span className="feature-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7m-7 4h5" />
            </svg>
          </span>
          <h3>Ready when you are.</h3>
          <p>Add your script to receive personalized analysis, improvements, and creative hooks.</p>
        </div>
      )}
    </section>
  )
}

export default ResultsDashboard
