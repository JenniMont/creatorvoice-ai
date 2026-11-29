import assert from 'node:assert/strict'
import test from 'node:test'
import { analyzeScript, streamAnalysis } from '../src/services/api.js'

const payload = {
  original_script: 'Use good lighting and record clear audio.',
  target_audience: 'Creators',
  tone: 'Friendly',
  platform: 'TikTok',
  video_length: 30,
}
const headers = { 'Content-Type': 'application/x-ndjson' }
const started = { type: 'stage', stage: 'analyzer', status: 'started' }
const encode = (event) => JSON.stringify(event) + '\n'

function streamResponse(chunks) {
  return new Response(new ReadableStream({
    start(controller) {
      const encoder = new TextEncoder()
      for (const chunk of chunks) {
        controller.enqueue(typeof chunk === 'string' ? encoder.encode(chunk) : chunk)
      }
      controller.close()
    },
  }), { headers })
}

test('delivers actual stage events and preserves fragmented UTF-8 and final data', async (t) => {
  const completed = { ...started, status: 'completed' }
  const startedImprovement = { ...started, stage: 'improver' }
  const result = { workflow_status: 'complete', improvement: { improved_script: 'Here’s the draft.\nTry this.' } }
  const tail = new TextEncoder().encode(encode({ type: 'result', result }))
  const character = tail.indexOf(0xe2) // First byte of the curly apostrophe.
  const first = encode(started)
  const fetch = t.mock.method(globalThis, 'fetch', async (url, request) => {
    assert.match(url, /\/api\/analyze\/stream$/)
    assert.equal(request.method, 'POST')
    assert.equal(request.headers['Content-Type'], 'application/json')
    assert.deepEqual(JSON.parse(request.body), payload)
    return streamResponse([
      first.slice(0, 6),
      first.slice(6) + encode(completed) + encode(startedImprovement),
      tail.slice(0, character + 1),
      tail.slice(character + 1),
    ])
  })
  const stages = []
  assert.deepEqual(await streamAnalysis({ ...payload, internal: true }, { onStage: (stage) => stages.push(stage) }), result)
  assert.deepEqual(stages, [started, completed, startedImprovement].map(({ stage, status }) => ({ stage, status })))
  assert.equal(fetch.mock.callCount(), 1)
})

test('returns partial and failed workflow results without converting them into transport errors', async (t) => {
  const results = [
    { workflow_status: 'partial', review_status: 'unavailable', deterministic_issues: [{ evidence: 'Check this.' }] },
    { workflow_status: 'failed' },
  ]
  const fetch = t.mock.method(globalThis, 'fetch', async () => {
    const result = results[fetch.mock.callCount()]
    const event = { type: 'stage', stage: result.workflow_status === 'partial' ? 'evaluation' : 'analyzer', status: 'failed' }
    return streamResponse([encode(event) + encode({ type: 'result', result })])
  })
  for (const result of results) {
    const progress = []
    assert.deepEqual(await streamAnalysis(payload, { onStage: (event) => progress.push(event) }), result)
    assert.equal(progress[0].status, 'failed')
  }
  assert.equal(fetch.mock.callCount(), 2)
})

test('reports interrupted, malformed, invalid, and unexpected streams safely', async (t) => {
  const fetch = t.mock.method(globalThis, 'fetch')
  for (const [response, message] of [
    [streamResponse([encode(started), '{"type":"res']), /ended before results arrived/],
    [streamResponse(['{garbled}\n']), /unreadable response/],
    [streamResponse([encode({ ...started, stage: 'internal' })]), /unexpected analysis event/],
    [streamResponse([encode({ type: 'result', result: {} })]), /unexpected workflow response/],
    [streamResponse([encode({ type: 'error', code: 'private details' })]), /The analysis could not be completed/],
    [Response.json({}), /unexpected analysis stream/],
    [new Response(null, { status: 422 }), /could not validate/],
    [new Response(null, { status: 503 }), /HTTP 503/],
  ]) {
    fetch.mock.mockImplementation(async () => response)
    await assert.rejects(streamAnalysis(payload), { message })
  }
  fetch.mock.mockImplementation(async () => { throw new TypeError('private connection details') })
  await assert.rejects(streamAnalysis(payload), {
    message: 'Could not connect to the analysis service. Check your connection and try again.',
  })
  assert.equal(fetch.mock.callCount(), 9)
})

test('reports progress before the terminal record and handles a disconnect during reading', { timeout: 1000 }, async (t) => {
  let controller
  const response = () => new Response(new ReadableStream({
    start(streamController) {
      controller = streamController
      controller.enqueue(new TextEncoder().encode(encode(started)))
    },
  }), { headers })
  const fetch = t.mock.method(globalThis, 'fetch', async () => response())

  const result = { workflow_status: 'complete' }
  assert.deepEqual(await streamAnalysis(payload, {
    onStage() {
      controller.enqueue(new TextEncoder().encode(encode({ type: 'result', result })))
      controller.close()
    },
  }), result)

  await assert.rejects(streamAnalysis(payload, {
    onStage() { controller.error(new TypeError('private disconnect details')) },
  }), {
    message: 'Could not connect to the analysis service. Check your connection and try again.',
  })
  assert.equal(fetch.mock.callCount(), 2)
})

test('the timeout covers pending stream reads and caller cancellation stops reading', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const fetch = t.mock.method(globalThis, 'fetch', async (_, { signal }) => new Response(new ReadableStream({
    start(controller) {
      signal.addEventListener('abort', () => controller.error(signal.reason), { once: true })
    },
  }), { headers }))

  const timedOut = assert.rejects(streamAnalysis(payload), /timed out/)
  await Promise.resolve()
  t.mock.timers.tick(360_000)
  await timedOut

  const controller = new AbortController()
  const canceled = assert.rejects(streamAnalysis(payload, { signal: controller.signal }), /was canceled/)
  await Promise.resolve()
  controller.abort()
  await canceled
  assert.equal(fetch.mock.callCount(), 2)
})

test('the standard JSON service still uses the original endpoint', async (t) => {
  const result = { workflow_status: 'complete' }
  t.mock.method(globalThis, 'fetch', async (url) => {
    assert.match(url, /\/api\/analyze$/)
    return Response.json(result)
  })
  assert.deepEqual(await analyzeScript(payload), result)
})


test('both services display a friendly HTTP 429 message without retrying', async (t) => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => new Response('private details', {
    status: 429,
    headers: { 'Retry-After': '45' },
  }))
  for (const request of [analyzeScript, streamAnalysis]) {
    await assert.rejects(request(payload), {
      message: 'The analysis service is busy. Please try again in 45 seconds.',
    })
  }
  fetch.mock.mockImplementation(async () => new Response(null, { status: 429 }))
  await assert.rejects(streamAnalysis(payload), {
    message: 'The analysis service is busy. Please try again shortly.',
  })
  assert.equal(fetch.mock.callCount(), 3)
})
