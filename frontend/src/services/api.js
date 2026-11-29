const env = import.meta.env ?? {}
const baseUrl = (env.VITE_API_URL?.trim() || 'http://127.0.0.1:8000').replace(/\/+$/, '')
const configuredTimeout = Number(env.VITE_API_TIMEOUT_MS)
const timeoutMs = Number.isFinite(configuredTimeout) && configuredTimeout > 0
  ? configuredTimeout
  : 360_000

const stages = ['analyzer', 'improver', 'evaluation']
const stageStatuses = ['started', 'completed', 'failed']

export class AnalysisRequestError extends Error {}

function validateResult(result) {
  if (!['complete', 'partial', 'failed'].includes(result?.workflow_status)) {
    throw new AnalysisRequestError('The server returned an unexpected workflow response. Please try again.')
  }
  return result
}

async function requestAnalysis(
  { original_script, target_audience, tone, platform, video_length },
  path,
  readResponse,
  signal,
) {
  const controller = new AbortController()
  const abortRequest = () => controller.abort()
  const timeout = setTimeout(abortRequest, timeoutMs)
  signal?.addEventListener('abort', abortRequest, { once: true })
  if (signal?.aborted) abortRequest()

  try {
    const response = await fetch(`${baseUrl}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ original_script, target_audience, tone, platform, video_length }),
      signal: controller.signal,
    })

    if (response.status === 429) {
      const retryAfter = Number(response.headers.get('Retry-After'))
      const wait = Number.isSafeInteger(retryAfter) && retryAfter > 0
        ? `in ${retryAfter} ${retryAfter === 1 ? 'second' : 'seconds'}`
        : 'shortly'
      throw new AnalysisRequestError(`The analysis service is busy. Please try again ${wait}.`)
    }
    if (response.status === 422) {
      throw new AnalysisRequestError('The server could not validate your submission. Check the script details and try again.')
    }
    if (!response.ok) {
      throw new AnalysisRequestError(`The analysis request could not be completed (HTTP ${response.status}). Please try again.`)
    }

    return await readResponse(response)
  } catch (error) {
    if (signal?.aborted) throw new AnalysisRequestError('The analysis request was canceled.')
    if (controller.signal.aborted) {
      throw new AnalysisRequestError('The analysis request timed out. Please try again.')
    }
    if (error instanceof AnalysisRequestError) throw error
    if (error instanceof SyntaxError) {
      throw new AnalysisRequestError('The server returned an unreadable response. Please try again.')
    }
    throw new AnalysisRequestError('Could not connect to the analysis service. Check your connection and try again.')
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', abortRequest)
  }
}

export function analyzeScript(payload) {
  return requestAnalysis(payload, '/api/analyze', async (response) => validateResult(await response.json()))
}

async function readAnalysisStream(response, onStage) {
  const contentType = response.headers.get('content-type')?.split(';')[0].trim()
  if (!response.body || contentType !== 'application/x-ndjson') {
    throw new AnalysisRequestError('The server returned an unexpected analysis stream. Please try again.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let pending = ''

  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) {
        throw new AnalysisRequestError('The analysis stream ended before results arrived. Please try again.')
      }

      const lines = (pending + decoder.decode(value, { stream: true })).split('\n')
      pending = lines.pop()

      for (const line of lines) {
        if (!line.trim()) continue
        const event = JSON.parse(line)
        if (event?.type === 'result') return validateResult(event.result)
        if (event?.type === 'error') {
          throw new AnalysisRequestError('The analysis could not be completed. Please try again.')
        }
        if (event?.type !== 'stage' || !stages.includes(event.stage) || !stageStatuses.includes(event.status)) {
          throw new AnalysisRequestError('The server returned an unexpected analysis event. Please try again.')
        }
        onStage?.({ stage: event.stage, status: event.status })
      }
    }
  } finally {
    // Stop consuming the response after a terminal event or parse failure.
    void reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}

export function streamAnalysis(payload, { onStage, signal } = {}) {
  return requestAnalysis(payload, '/api/analyze/stream', (response) => readAnalysisStream(response, onStage), signal)
}
